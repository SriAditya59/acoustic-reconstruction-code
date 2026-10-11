"""Drive Victor's BaEKF with our solver's data.

    python scripts/run_baekf_plugin.py --steps 2000
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.acoustic_solver_variable_c_mach import MachConfig, solve_mach
from src.baekf_bridge import mic_indices, build_truth
from src.baekf_driver import (victor_on_path, build_discretisation,
                              build_A_from_state_ab, numerical_Phi, batched_Phi)

# At import, not inside run(): his Model spawns a pool, and each child re-imports
# this module without ever calling run(), so the lend has to happen up here.
victor_on_path()

A_TRUE, B_TRUE = 1.2, -0.4
A0, B0 = 4.0, -2.0
Z = dict(z_1p=3.464, z_2p=32.78, z_1u=7.588, z_2u=-0.5931)

_TABLE = {}


def forcing_table(csv_path):
    if csv_path not in _TABLE:
        import pandas as pd
        df = pd.read_csv(csv_path)
        _TABLE[csv_path] = (df.t.values.astype(float), df.f.values.astype(float))
    return _TABLE[csv_path]


def victor_forcing(t_grid, csv_path):
    """The CSV runs to t=686, so on a 0-20 grid np.interp clamps rather than extrapolates."""
    tt, ff = forcing_table(csv_path)
    return np.interp(np.asarray(t_grid, float), tt, ff)


def our_truth(t_stop, dt, dimX, mach, convention, seed, noise_scaling, csv_path):
    """Our solver at the truth Mach number, projected onto Victor's time grid."""
    dx = 1.0 / (dimX - 1)
    cfl = 0.5 * dt * (A_TRUE * (1.0 + mach)) / dx
    cfg = MachConfig(nx=dimX, T=t_stop, gamma=1.4, c_profile="linear",
                     c_a=A_TRUE, c_b=B_TRUE, mach=mach, mach_mode="uniform",
                     outlet="impedance", z1p=Z["z_1p"], z2p=Z["z_2p"],
                     z1u=Z["z_1u"], z2u=Z["z_2u"], cfl=cfl, save_dt=dt)
    tt, ff = forcing_table(csv_path)
    res = solve_mach(cfg, forcing_fn=lambda t: np.interp(np.asarray(t, float), tt, ff),
                     verbose=False)
    idx = mic_indices(dimX, 10, convention)
    truth = build_truth(res.t, res.p, idx, dt=dt, t_stop=t_stop, seed=seed,
                        noise_scaling=noise_scaling)
    return truth, idx, res


def build_bias_model(cfg_truth, forcing, mic_idx, truth, dt):
    """Victor's ESN training block, settings unchanged."""
    from src.create import create_ensemble, create_bias_model
    from src.models_physical import LEE
    from src.bias import ESN

    tmp = create_ensemble(model=LEE, m=1, dt=dt, filter="BA_EKF_stub",
                          est_a=None, std_psi=0.0, alpha_distr="uniform",
                          inflation=1.0, regularization_factor=0.0,
                          convective=False, cfg=cfg_truth, forcing=forcing,
                          Nq=len(mic_idx), mic_idx=mic_idx, psi0=None)
    train_params = dict(bias_model=ESN, upsample=3, N_units=50, N_wash=10,
                        t_train=tmp.t_CR * 10, t_val=tmp.t_CR * 1,
                        t_test=tmp.t_CR * 1, augment_data=True,
                        biased_observations=True,
                        correlation_based_training=True, L=10,
                        rho_range=(0.4, 0.9),
                        sigma_in_range=(np.log10(1e-7), np.log10(1e-3)),
                        tikh_range=[1e-16], plot_train_dataset=False)

    t_all = np.asarray(truth["t"], float)
    y_raw = np.asarray(truth["y_raw"], float)
    n_pre = max(1, train_params["upsample"] * train_params["N_wash"])
    idx0 = int(np.searchsorted(t_all, float(truth["t_obs"][0]), side="left"))
    i0 = max(0, idx0 - n_pre)
    wash_t, wash_obs = t_all[i0:idx0 + 1], y_raw[i0:idx0 + 1]

    truth.setdefault("noise_type", "gauss,additive")
    train_params = {**train_params, "noise_type": truth["noise_type"],
                    "std_obs": truth["std_obs"]}
    bias_model, wo, wt = create_bias_model(tmp, bias_params=train_params,
                                          training_dataset=truth,
                                          wash_t=wash_t, wash_obs=wash_obs)
    if wt is not None and len(wt):
        wash_t = wt
    if wo is not None and len(wo):
        wash_obs = wo
    return bias_model.copy(), wash_t, wash_obs


def push_innovation_to_esn(bias_model, ia, t_k):
    ia = np.asarray(ia, float).reshape(-1)
    n_dim = int(getattr(bias_model, "N_dim", ia.size))
    n_ens = int(getattr(bias_model, "N_ens", 1))
    if getattr(bias_model, "biased_observations", True):
        target_idx = list(bias_model.bias_idx)
    else:
        target_idx = list(getattr(bias_model, "observed_idx", range(ia.size)))
    b_full = np.zeros((n_dim, n_ens), float)
    for j in range(min(len(target_idx), ia.size)):
        b_full[target_idx[j], :] = ia[j]
    bias_model.update_history(b=b_full, t=np.array([float(t_k)]),
                              update_last_state=True)


def run(args):
    from models_LEE import LEEConvectiveTruthConfig
    from src.models_physical import LEE
    from EKF_adaptive_bias_aware_VdP import BaEKF

    outdir = ROOT / args.outdir
    (outdir / "chunks").mkdir(parents=True, exist_ok=True)
    (outdir / "logs").mkdir(parents=True, exist_ok=True)

    dimX, dt = args.dimX, args.dt
    dimT = int(np.round(args.t_stop / dt)) + 1
    csv_path = str(ROOT / "data" / "wave_forcing600_1.csv")

    t0 = time.time()
    truth, mic_idx, _ = our_truth(args.t_stop, dt, dimX, args.mach_truth,
                                  args.convention, args.seed,
                                  args.noise_scaling, csv_path)
    t_solver = time.time() - t0

    cfg_truth = LEEConvectiveTruthConfig(L=1.0, dimX=dimX, T_total=args.t_stop,
                                         dimT_total=dimT, gamma=1.4,
                                         M=args.mach_truth, c_a=A_TRUE,
                                         c_b=B_TRUE, Rin=0.0, Rout=0.0, **Z)
    forcing = victor_forcing(truth["t"], csv_path)

    t0 = time.time()
    ekf_bias, wash_t, wash_obs = build_bias_model(cfg_truth, forcing, mic_idx,
                                                  truth, dt)
    t_esn = time.time() - t0

    Nq = truth["y_obs"].shape[1]
    n_base = 2 * dimX + 1
    n_ext = n_base + 2
    i_a, i_b = n_base, n_base + 1

    H = np.zeros((Nq, n_ext), float)
    for i, idx in enumerate(mic_idx):
        H[i, idx] = 1.0

    disc = build_discretisation(dimX, L=1.0, Rin=0.0, gamma=1.4)
    params_lee = dict(
        A=LEE(convective=False, cfg=cfg_truth, forcing=forcing, Nq=Nq,
              mic_idx=mic_idx).A,
        dimX=dimX, dt=dt, t_grid=np.asarray(truth["t"], float),
        mic_idx=np.asarray(mic_idx, int))
    if args.forcing_in_filter:
        params_lee["forcing"] = forcing

    def rk4_step(t, x, params):
        k1 = np.asarray(LEE.time_derivative(t, x, **params), float).reshape(-1)
        k2 = np.asarray(LEE.time_derivative(t + 0.5 * dt, x + 0.5 * dt * k1, **params), float).reshape(-1)
        k3 = np.asarray(LEE.time_derivative(t + 0.5 * dt, x + 0.5 * dt * k2, **params), float).reshape(-1)
        k4 = np.asarray(LEE.time_derivative(t + dt, x + dt * k3, **params), float).reshape(-1)
        return x + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

    def f_one_step(X, t_k):
        X = np.asarray(X, float).reshape(-1)
        A_here = build_A_from_state_ab(X, disc, dimX, Z["z_1p"], Z["z_2p"],
                                       Z["z_1u"], Z["z_2u"])
        psi1 = rk4_step(t_k, X[:n_base], dict(params_lee, A=A_here))
        return np.concatenate([psi1, X[n_base:]]).reshape(-1, 1)

    x0 = np.zeros((n_ext, 1), float)
    x0[i_a, 0], x0[i_b, 0] = A0, B0
    P0 = np.block([[5e-3 * np.eye(n_base), np.zeros((n_base, 2))],
                   [np.zeros((2, n_base)), np.diag([0.2 ** 2, 0.1 ** 2])]])
    Q = np.block([[5e-6 * np.eye(n_base), np.zeros((n_base, 2))],
                  [np.zeros((2, n_base)), np.diag([5e-6, 5e-6])]])

    amps = np.maximum(1.0, np.max(np.abs(truth["y_obs"]), axis=0))
    Cdd = np.diag((truth["std_obs"] * amps) ** 2)
    R0, T0 = Cdd.copy() * 100, Cdd.copy()
    eps_jitter = 1e-12

    ekf = BaEKF(dim_x=n_ext, dim_z=Nq, dim_b=Nq)
    ekf.x, ekf.P = x0.copy(), P0.copy()
    ekf.Q, ekf.R, ekf.T = Q.copy(), R0.copy(), T0.copy()
    ekf.B, ekf.k = np.zeros((n_ext, 1), float), 1.0

    def predict_bias(true_x, x):
        b = np.asarray(ekf_bias.get_current_bias, float)
        if b.ndim == 2:
            b = b.mean(axis=-1)
        b = np.nan_to_num(b, nan=0.0, posinf=0.0, neginf=0.0).reshape(-1)
        if b.size == 1:
            b = np.full(Nq, float(b[0]))
        return b.reshape(Nq, 1)

    # His wrapper swallows whatever state_derivative raises and substitutes zeros.
    # Keep that, but record the reason once so the zero J is attributable.
    jacobian_error = []

    def bias_jacobian(x):
        if jacobian_error:
            return np.zeros((Nq, Nq), float)
        try:
            J = np.asarray(ekf_bias.state_derivative(), float)
        except Exception as exc:
            jacobian_error.append("%s: %s" % (type(exc).__name__, exc))
            print("ESN state_derivative failed, J is zero from here on -- "
                  + jacobian_error[0])
            return np.zeros((Nq, Nq), float)
        if J.ndim != 2 or J.shape != (Nq, Nq):
            jacobian_error.append("state_derivative returned shape %r, wanted %r"
                                  % (J.shape, (Nq, Nq)))
            return np.zeros((Nq, Nq), float)
        return np.clip(np.nan_to_num(J, nan=0.0, posinf=0.0, neginf=0.0), -1e6, 1e6)

    # The notebook wraps this in a bare except. It raises, and the run continues
    # either way, so keep his behaviour but say so instead of hiding it.
    warmup_error = None
    try:
        ekf_bias.time_integrate(t=wash_t, y=wash_obs, wash_t=wash_t,
                                wash_obs=wash_obs)
    except Exception as exc:
        warmup_error = "%s: %s" % (type(exc).__name__, exc)
        print("ESN warmup failed, continuing as the notebook does -- " + warmup_error)

    t_obs = np.asarray(truth["t"], float)
    y_obs = np.asarray(truth["y_raw"], float)
    n_steps = min(args.steps, t_obs.size) if args.steps else t_obs.size

    alpha_ia = 0.15
    ia_ewma = None
    max_b, max_J = 0.0, 0.0
    trace_t, trace_a, trace_b = [], [], []

    t0 = time.time()
    for k in range(n_steps):
        tk = float(t_obs[k])
        z_col = y_obs[k].reshape(Nq, 1)

        A_k = build_A_from_state_ab(ekf.x.reshape(-1), disc, dimX, Z["z_1p"],
                                    Z["z_2p"], Z["z_1u"], Z["z_2u"])

        def f_map(xx, _t=tk):
            return f_one_step(xx, _t)

        if args.jacobian == "batched":
            ekf.Phi = batched_Phi(f_map, ekf.x.reshape(-1), A_k, dt, n_base)
        else:
            ekf.Phi = numerical_Phi(f_map, ekf.x.reshape(-1))

        if k == 0:
            phi_fd = numerical_Phi(f_map, ekf.x.reshape(-1))
            phi_ba = batched_Phi(f_map, ekf.x.reshape(-1), A_k, dt, n_base)
            jac_absdiff = float(np.max(np.abs(phi_ba - phi_fd)))
            jac_reldiff = jac_absdiff / float(np.max(np.abs(phi_fd)))

        ekf.Q = Q
        ekf.R = R0 + eps_jitter * np.eye(Nq)
        ekf.T = T0 + eps_jitter * np.eye(Nq)

        ekf.predict_update_baekf(z=z_col, H=H, filter_dynamics=f_map,
                                 predict_bias=predict_bias,
                                 compute_bias_jacobian=bias_jacobian,
                                 true_x=None, u=0.0)

        xv = ekf.x.reshape(-1)
        xv[i_a] = np.clip(xv[i_a], -1.0, 10.0)
        xv[i_b] = np.clip(xv[i_b], -5.0, 5.0)
        ekf.x = xv.reshape(-1, 1)

        ia = z_col - (H @ ekf.x)
        ia_ewma = ia.copy() if ia_ewma is None else (1 - alpha_ia) * ia_ewma + alpha_ia * ia
        push_innovation_to_esn(ekf_bias, ia_ewma, tk)

        max_b = max(max_b, float(np.max(np.abs(np.asarray(ekf.b, float)))))
        max_J = max(max_J, float(np.max(np.abs(bias_jacobian(ekf.x)))))
        if k % args.save_every == 0 or k == n_steps - 1:
            trace_t.append(tk)
            trace_a.append(float(ekf.x[i_a, 0]))
            trace_b.append(float(ekf.x[i_b, 0]))
    t_loop = time.time() - t0

    np.savez(outdir / "chunks" / "short_run.npz", t=np.array(trace_t),
             a=np.array(trace_a), b=np.array(trace_b))
    report = dict(steps=n_steps, dt=dt, t_stop=args.t_stop, dimX=dimX,
                  convention=args.convention, jacobian=args.jacobian,
                  forcing_in_filter=bool(args.forcing_in_filter),
                  a_final=trace_a[-1], b_final=trace_b[-1],
                  a_start=A0, b_start=B0, a_true=A_TRUE, b_true=B_TRUE,
                  max_abs_bias=max_b, max_abs_J=max_J,
                  jacobian_absdiff=jac_absdiff, jacobian_reldiff=jac_reldiff,
                  esn_warmup_error=warmup_error,
                  esn_jacobian_error=(jacobian_error[0] if jacobian_error else None),
                  wash_len=int(len(wash_t)),
                  seconds=dict(solver=t_solver, esn=t_esn, loop=t_loop))
    (outdir / args.report).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--steps", type=int, default=2000)
    p.add_argument("--t-stop", dest="t_stop", type=float, default=0.5)
    p.add_argument("--dt", type=float, default=1e-5)
    p.add_argument("--dimX", type=int, default=51)
    p.add_argument("--mach-truth", dest="mach_truth", type=float, default=0.15)
    p.add_argument("--convention", default="baekf")
    p.add_argument("--noise-scaling", dest="noise_scaling", default="global")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--jacobian", default="batched", choices=["batched", "fd"])
    p.add_argument("--forcing-in-filter", dest="forcing_in_filter",
                   action="store_true")
    p.add_argument("--save-every", dest="save_every", type=int, default=10)
    p.add_argument("--outdir", default="useless/results/baekf_plugin")
    p.add_argument("--report", default="short_run_report.json")
    run(p.parse_args())


if __name__ == "__main__":
    main()
