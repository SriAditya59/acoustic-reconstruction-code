"""Full-length BaEKF run on our data, chunked and resumable.

    python scripts/run_baekf_full.py --t-stop 20.0
"""

import argparse
import ctypes
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "useless" / "scripts"))

from src.acoustic_solver_variable_c_mach import MachConfig, solve_mach
from src.baekf_bridge import mic_indices, build_truth, observation_noise
from src.baekf_driver import (victor_on_path, build_discretisation,
                              build_A_from_state_ab, numerical_Phi, batched_Phi,
                              sat_inlet)

victor_on_path()

from run_baekf_plugin import (A_TRUE, B_TRUE, A0, B0, Z, forcing_table,
                              victor_forcing, build_bias_model,
                              push_innovation_to_esn)


class _MemCounters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]


def peak_memory_mb():
    fn = ctypes.windll.psapi.GetProcessMemoryInfo
    fn.argtypes = [wintypes.HANDLE, ctypes.POINTER(_MemCounters), wintypes.DWORD]
    fn.restype = wintypes.BOOL
    c = _MemCounters()
    c.cb = ctypes.sizeof(c)
    if not fn(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return c.PeakWorkingSetSize / 2 ** 20


def make_truth(args, path):
    """Solver run keeping only the microphone rows, so 2e6 samples fit in memory."""
    csv_path = str(ROOT / "data" / "wave_forcing600_1.csv")
    tt, ff = forcing_table(csv_path)
    dx = 1.0 / (args.dimX - 1)
    cfl = 0.5 * args.dt * (A_TRUE * (1.0 + args.mach_truth)) / dx
    # the save stride can land the last sample up to one stride short of T, so
    # simulate a little past the window rather than extrapolate into it
    cfg = MachConfig(nx=args.dimX, T=args.t_stop + args.solver_margin,
                     gamma=1.4, c_profile="linear",
                     c_a=A_TRUE, c_b=B_TRUE, mach=args.mach_truth,
                     mach_mode="uniform", outlet="impedance", z1p=Z["z_1p"],
                     z2p=Z["z_2p"], z1u=Z["z_1u"], z2u=Z["z_2u"],
                     cfl=cfl, save_dt=args.dt)
    rows = mic_indices(args.dimX, 10, args.convention)
    res = solve_mach(cfg, forcing_fn=lambda t: np.interp(np.asarray(t, float), tt, ff),
                     verbose=False, save_rows=rows)
    truth = build_truth(res.t, res.p, np.arange(rows.size), dt=args.dt,
                        t_stop=args.t_stop, seed=args.seed,
                        noise_scaling=args.noise_scaling)
    np.savez(path, t=truth["t"], y_true=truth["y_true"], y_raw=truth["y_raw"],
             dt=truth["dt"], std_obs=truth["std_obs"], mic_idx=rows)
    return rows


def make_truth_victor(args, path):
    """His own engine, so the driver can be checked against his reference numbers."""
    from models_LEE import LEEConvectiveTruthConfig, LEEConvectiveTruth

    csv_path = str(ROOT / "data" / "wave_forcing600_1.csv")
    dimT = int(np.round(args.t_stop / args.dt)) + 1
    t_total = np.linspace(0.0, args.t_stop, dimT)
    forcing = victor_forcing(t_total, csv_path)
    cfg = LEEConvectiveTruthConfig(L=1.0, dimX=args.dimX, T_total=args.t_stop,
                                   dimT_total=dimT, gamma=1.4,
                                   M=args.mach_truth, c_a=A_TRUE, c_b=B_TRUE,
                                   Rin=0.0, Rout=0.0, **Z)
    rows = mic_indices(args.dimX, 10, args.convention)
    engine = LEEConvectiveTruth(cfg, forcing)
    engine.reset()
    y_true = np.zeros((dimT, rows.size))
    for k in range(dimT):
        y_true[k] = engine.split_state()[0][rows]
        engine.step()
    y_raw = y_true + observation_noise(y_true, 0.02, args.seed,
                                       args.noise_scaling)
    np.savez(path, t=t_total, y_true=y_true, y_raw=y_raw,
             dt=args.t_stop / (dimT - 1), std_obs=0.02, mic_idx=rows)
    return rows


def make_truth_twin(args, path):
    """Truth from the filter's own forecast model (--inlet sat), so model error is zero."""
    from src.models_physical import LEE
    from src.baekf_driver import build_discretisation, build_A_from_state_ab, sat_inlet

    dimX, dt = args.dimX, args.dt
    dimT = int(np.round(args.t_stop / dt)) + 1
    t_total = np.linspace(0.0, args.t_stop, dimT)
    forcing = victor_forcing(t_total, str(ROOT / "data" / "wave_forcing600_1.csv"))
    rows = mic_indices(dimX, 10, args.convention)

    disc = build_discretisation(dimX, L=1.0, Rin=0.0, gamma=1.4)
    x_ext = np.concatenate([np.zeros(2 * dimX + 1), [A_TRUE, B_TRUE]])
    A = build_A_from_state_ab(x_ext, disc, dimX, Z["z_1p"], Z["z_2p"], Z["z_1u"], Z["z_2u"])
    A, B = sat_inlet(A, x_ext, disc, dimX)
    params = dict(A=A, B=B, dimX=dimX, dt=dt, t_grid=t_total, mic_idx=rows,
                  forcing=forcing)
    f = LEE.time_derivative

    psi = np.zeros(2 * dimX + 1)
    y_true = np.zeros((dimT, rows.size))
    for k, t in enumerate(t_total):
        y_true[k] = psi[rows]
        k1 = f(t, psi, **params)
        k2 = f(t + 0.5 * dt, psi + 0.5 * dt * k1, **params)
        k3 = f(t + 0.5 * dt, psi + 0.5 * dt * k2, **params)
        k4 = f(t + dt, psi + dt * k3, **params)
        psi = psi + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        if not np.all(np.isfinite(psi)):
            raise FloatingPointError("twin truth went non-finite at t = %g" % t)
    y_raw = y_true + observation_noise(y_true, 0.02, args.seed, args.noise_scaling)
    np.savez(path, t=t_total, y_true=y_true, y_raw=y_raw,
             dt=args.t_stop / (dimT - 1), std_obs=0.02, mic_idx=rows)
    return rows


def load_truth(path):
    d = np.load(path, mmap_mode="r")
    return dict(t=d["t"], dt=float(d["dt"]), y_true=d["y_true"],
                y_raw=d["y_raw"], t_obs=d["t"], y_obs=d["y_true"],
                std_obs=float(d["std_obs"]), model="LEEConvective"), d["mic_idx"]


def run(args):
    from models_LEE import LEEConvectiveTruthConfig
    from src.models_physical import LEE
    from EKF_adaptive_bias_aware_VdP import BaEKF

    outdir = ROOT / args.outdir
    chunkdir = outdir / "chunks"
    for d in (chunkdir, outdir / "logs", outdir / "figures"):
        d.mkdir(parents=True, exist_ok=True)

    dimX, dt = args.dimX, args.dt
    dimT = int(np.round(args.t_stop / dt)) + 1
    csv_path = str(ROOT / "data" / "wave_forcing600_1.csv")
    truth_path = (Path(args.truth_path) if args.truth_path
                  else outdir / ("truth_full_%s.npz" % args.truth_source))

    t0 = time.time()
    if not truth_path.exists():
        if args.truth_source == "victor":
            make_truth_victor(args, truth_path)
        elif args.truth_source == "twin":
            make_truth_twin(args, truth_path)
        else:
            make_truth(args, truth_path)
    t_solver = time.time() - t0

    truth, mic_idx = load_truth(truth_path)
    forcing = victor_forcing(np.asarray(truth["t"]), csv_path)

    cfg_truth = LEEConvectiveTruthConfig(L=1.0, dimX=dimX, T_total=args.t_stop,
                                         dimT_total=dimT, gamma=1.4,
                                         M=args.mach_truth, c_a=A_TRUE,
                                         c_b=B_TRUE, Rin=0.0, Rout=0.0, **Z)

    # his LEE engine asserts len(forcing) == dimT_total, so the trainer gets the
    # whole dataset materialised rather than a window
    t_esn0 = time.time()
    train_truth = dict(truth)
    for key in ("t", "t_obs", "y_true", "y_raw", "y_obs"):
        train_truth[key] = np.array(truth[key])
    ekf_bias, wash_t, wash_obs = build_bias_model(cfg_truth, forcing, mic_idx,
                                                  train_truth, dt)
    del train_truth
    t_esn = time.time() - t_esn0

    Nq = truth["y_true"].shape[1]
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

    def forecast_operator(X):
        A_here = build_A_from_state_ab(X, disc, dimX, Z["z_1p"], Z["z_2p"],
                                       Z["z_1u"], Z["z_2u"])
        if args.inlet == "sat":
            A_here, B_here = sat_inlet(A_here, X, disc, dimX)
            return A_here, dict(params_lee, A=A_here, B=B_here, forcing=forcing)
        return A_here, dict(params_lee, A=A_here)

    def f_one_step(X, t_k):
        X = np.asarray(X, float).reshape(-1)
        _, params_here = forecast_operator(X)
        psi1 = rk4_step(t_k, X[:n_base], params_here)
        return np.concatenate([psi1, X[n_base:]]).reshape(-1, 1)

    x0 = np.zeros((n_ext, 1), float)
    x0[i_a, 0], x0[i_b, 0] = A0, B0
    P0 = np.block([[args.p0_base_scale * 5e-3 * np.eye(n_base), np.zeros((n_base, 2))],
                   [np.zeros((2, n_base)),
                    args.p0_scale * np.diag([0.2 ** 2, 0.1 ** 2])]])
    Q = np.block([[args.q_base_scale * 5e-6 * np.eye(n_base), np.zeros((n_base, 2))],
                  [np.zeros((2, n_base)),
                   args.q_scale * np.diag([5e-6, 5e-6])]])

    amps = np.maximum(1.0, np.max(np.abs(np.asarray(truth["y_true"])), axis=0))
    Cdd = np.diag((truth["std_obs"] * amps) ** 2)
    R0, T0 = Cdd.copy() * 100, Cdd.copy()
    # overrides replace R only; T is left on the notebook value, and with J = 0 it
    # never reaches the update anyway
    if args.r_diag:
        R0 = np.diag(np.broadcast_to(np.array([float(v) for v in args.r_diag.split(",")]),
                                     (Nq,)).astype(float))
    elif args.r_scale is not None:
        R0 = R0 * args.r_scale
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

    jacobian_error = []

    def bias_jacobian(x):
        if jacobian_error:
            return np.zeros((Nq, Nq), float)
        try:
            J = np.asarray(ekf_bias.state_derivative(), float)
        except Exception as exc:
            jacobian_error.append("%s: %s" % (type(exc).__name__, exc))
            return np.zeros((Nq, Nq), float)
        if J.ndim != 2 or J.shape != (Nq, Nq):
            jacobian_error.append("state_derivative returned %r" % (J.shape,))
            return np.zeros((Nq, Nq), float)
        return np.clip(np.nan_to_num(J, nan=0.0, posinf=0.0, neginf=0.0), -1e6, 1e6)

    warmup_error = None
    try:
        ekf_bias.time_integrate(t=wash_t, y=wash_obs, wash_t=wash_t,
                                wash_obs=wash_obs)
    except Exception as exc:
        warmup_error = "%s: %s" % (type(exc).__name__, exc)

    t_obs = np.asarray(truth["t"], float)
    K_total = t_obs.size
    steps_per_chunk = int(round(args.chunk_t / dt))
    n_chunks = int(np.ceil(K_total / steps_per_chunk))
    if args.max_chunks:
        n_chunks = min(n_chunks, args.max_chunks)

    # resume from the last completed chunk. The ESN state is not restored, which
    # is inconsequential only because b and J are identically zero; if that ever
    # changes, a resumed run is no longer equivalent to a continuous one.
    start_chunk = 0
    for i in range(n_chunks):
        f = chunkdir / ("baekf_chunk_%04d.npz" % i)
        if not f.exists():
            break
        d = np.load(f)
        ekf.x, ekf.P = d["x_end"].reshape(-1, 1), d["P_end"]
        start_chunk = i + 1

    alpha_ia = 0.15
    ia_ewma = None
    max_b, max_J = 0.0, 0.0
    sq_err, n_err = 0.0, 0
    jac_absdiff = jac_reldiff = None

    t_loop0 = time.time()
    for ichunk in range(start_chunk, n_chunks):
        k0 = ichunk * steps_per_chunk
        k1 = min((ichunk + 1) * steps_per_chunk, K_total)
        ts, as_, bs, innov = [], [], [], []

        for k in range(k0, k1):
            tk = float(t_obs[k])
            z_col = np.asarray(truth["y_raw"][k], float).reshape(Nq, 1)
            xv = ekf.x.reshape(-1)

            A_k, _ = forecast_operator(xv)

            def f_map(xx, _t=tk):
                return f_one_step(xx, _t)

            f0 = f_map(xv)
            ekf.Phi = batched_Phi(f_map, xv, A_k, dt, n_base, f0=f0)

            if k == 0:
                phi_fd = numerical_Phi(f_map, xv)
                jac_absdiff = float(np.max(np.abs(ekf.Phi - phi_fd)))
                jac_reldiff = jac_absdiff / float(np.max(np.abs(phi_fd)))

            ekf.Q = Q
            ekf.R = R0 + eps_jitter * np.eye(Nq)
            ekf.T = T0 + eps_jitter * np.eye(Nq)

            cached = [xv.copy(), f0]

            def dynamics(X, _c=cached, _f=f_map):
                Xf = np.asarray(X, float).reshape(-1)
                return _c[1] if np.array_equal(Xf, _c[0]) else _f(Xf)

            ekf.predict_update_baekf(z=z_col, H=H, filter_dynamics=dynamics,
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

            resid = (H @ ekf.x).reshape(-1) - np.asarray(truth["y_true"][k], float)
            sq_err += float(resid @ resid)
            n_err += resid.size

            max_b = max(max_b, float(np.max(np.abs(np.asarray(ekf.b, float)))))
            max_J = max(max_J, float(np.max(np.abs(bias_jacobian(ekf.x)))))

            if (k - k0) % args.save_every == 0 or k == k1 - 1:
                ts.append(tk)
                as_.append(float(ekf.x[i_a, 0]))
                bs.append(float(ekf.x[i_b, 0]))
                innov.append(float(np.sqrt(np.mean(np.asarray(ekf.y, float) ** 2))))

        np.savez(chunkdir / ("baekf_chunk_%04d.npz" % ichunk),
                 t=np.array(ts), a=np.array(as_), b=np.array(bs),
                 innov_rms=np.array(innov), x_end=ekf.x.reshape(-1), P_end=ekf.P,
                 sq_err=sq_err, n_err=n_err)
    t_loop = time.time() - t_loop0

    t_all, a_all, b_all, innov_all = [], [], [], []
    for i in range(n_chunks):
        d = np.load(chunkdir / ("baekf_chunk_%04d.npz" % i))
        t_all.append(d["t"])
        a_all.append(d["a"])
        b_all.append(d["b"])
        innov_all.append(d["innov_rms"])
    t_all = np.concatenate(t_all)
    a_all = np.concatenate(a_all)
    b_all = np.concatenate(b_all)
    innov_all = np.concatenate(innov_all)
    np.savez(outdir / "ab_history.npz", t=t_all, a=a_all, b=b_all,
             innov_rms=innov_all, R0_diag=np.diag(R0), save_every=args.save_every)

    t_end = float(t_all[-1])                  # not args.t_stop: --max-chunks stops early
    last_unit = t_all >= t_end - 1.0

    def first_within(trace, target, frac=0.05):
        hit = np.abs(trace - target) <= frac * abs(target)
        return float(t_all[np.argmax(hit)]) if hit.any() else None

    y_true = np.asarray(truth["y_true"])
    report = dict(
        t_stop=args.t_stop, dt=dt, dimX=dimX, steps=int(K_total),
        truth_source=args.truth_source,
        r_scale=args.r_scale, r_diag=args.r_diag, R0_diag=np.diag(R0).tolist(),
        convention=args.convention, jacobian="batched",
        forcing_in_filter=bool(args.forcing_in_filter), inlet=args.inlet,
        p0_scale=args.p0_scale, q_scale=args.q_scale,
        p0_base_scale=args.p0_base_scale, q_base_scale=args.q_base_scale,
        P0_base=float(np.diag(P0)[0]), Q_base=float(np.diag(Q)[0]),
        P0_ab=np.diag(P0)[n_base:].tolist(), Q_ab=np.diag(Q)[n_base:].tolist(),
        chunks=n_chunks, chunk_t=args.chunk_t, save_every=args.save_every,
        resumed_from_chunk=start_chunk,
        a_final=float(a_all[-1]), b_final=float(b_all[-1]),
        a_err_pct=float(100 * (a_all[-1] - A_TRUE) / A_TRUE),
        b_err_pct=float(100 * (b_all[-1] - B_TRUE) / abs(B_TRUE)),
        a_t_within_5pct=first_within(a_all, A_TRUE),
        b_t_within_5pct=first_within(b_all, B_TRUE),
        a_ref=1.169, b_ref=-0.387,
        a_minus_ref=float(a_all[-1] - 1.169), b_minus_ref=float(b_all[-1] + 0.387),
        a_last_unit_min=float(a_all[last_unit].min()),
        a_last_unit_max=float(a_all[last_unit].max()),
        b_last_unit_min=float(b_all[last_unit].min()),
        b_last_unit_max=float(b_all[last_unit].max()),
        max_abs_bias=max_b, max_abs_J=max_J,
        jacobian_absdiff=jac_absdiff, jacobian_reldiff=jac_reldiff,
        esn_warmup_error=warmup_error,
        esn_jacobian_error=(jacobian_error[0] if jacobian_error else None),
        innov_rms_final=float(innov_all[-1]),
        mic_pressure_mse=(sq_err / n_err if n_err else None),
        mic_amp=np.max(np.abs(y_true), axis=0).tolist(),
        peak_memory_mb=peak_memory_mb(),
        seconds=dict(solver=t_solver, esn=t_esn, loop=t_loop))
    (outdir / args.report).write_text(json.dumps(report, indent=2))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(7, 6), sharex=True)
    ax[0].plot(t_all, a_all, lw=0.8)
    ax[0].axhline(A_TRUE, color="k", ls="--", lw=0.8)
    ax[0].set_ylabel("a")
    ax[1].plot(t_all, b_all, lw=0.8)
    ax[1].axhline(B_TRUE, color="k", ls="--", lw=0.8)
    ax[1].set_ylabel("b")
    ax[1].set_xlabel("t")
    fig.tight_layout()
    fig.savefig(outdir / "figures" / args.figure, dpi=140)
    print(json.dumps(report, indent=2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--t-stop", dest="t_stop", type=float, default=20.0)
    p.add_argument("--dt", type=float, default=1e-5)
    p.add_argument("--dimX", type=int, default=51)
    p.add_argument("--mach-truth", dest="mach_truth", type=float, default=0.15)
    p.add_argument("--convention", default="baekf")
    p.add_argument("--noise-scaling", dest="noise_scaling", default="global")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--chunk-t", dest="chunk_t", type=float, default=1.0)
    p.add_argument("--save-every", dest="save_every", type=int, default=10)
    p.add_argument("--solver-margin", dest="solver_margin", type=float, default=1e-3)
    p.add_argument("--forcing-in-filter", dest="forcing_in_filter",
                   action="store_true")
    p.add_argument("--inlet", default="victor", choices=["victor", "sat"],
                   help="sat: forcing sets the incoming wave, as in our solver")
    p.add_argument("--p0-scale", dest="p0_scale", type=float, default=1.0,
                   help="multiply the prior variance on (a, b)")
    p.add_argument("--q-scale", dest="q_scale", type=float, default=1.0,
                   help="multiply the process noise on (a, b)")
    p.add_argument("--p0-base-scale", dest="p0_base_scale", type=float, default=1.0,
                   help="multiply the prior variance on the physical state block")
    p.add_argument("--q-base-scale", dest="q_base_scale", type=float, default=1.0,
                   help="multiply the process noise on the physical state block")
    p.add_argument("--truth-path", dest="truth_path", default=None)
    p.add_argument("--r-scale", dest="r_scale", type=float, default=None,
                   help="multiply the notebook R0 by this factor")
    p.add_argument("--r-diag", dest="r_diag", default=None,
                   help="explicit R diagonal: one value, or one per microphone")
    p.add_argument("--max-chunks", dest="max_chunks", type=int, default=0)
    p.add_argument("--truth-source", dest="truth_source", default="ours",
                   choices=["ours", "victor", "twin"])
    p.add_argument("--outdir", default="useless/results/baekf_plugin")
    p.add_argument("--report", default="full_run_report.json")
    p.add_argument("--figure", default="full_run_ab.png")
    run(p.parse_args())


if __name__ == "__main__":
    main()
