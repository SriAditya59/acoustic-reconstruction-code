"""Can the outlet impedance coefficients be learned? Sensitivity and Cramer-Rao bound, solver runs only.

    python parameter_ekf/runs/impedance_sensitivity.py
    python parameter_ekf/runs/impedance_sensitivity.py --outdir results/parameter_ekf/impedance_sensitivity

Baseline: the thesis filter case, truth M = 0.15, c(x) = 1.2 - 0.4x, 51 nodes, orifice outlet,
forcing bb_s2026_r0.2, the 10 baekf mics, t = 0 to 20, observations every 0.01, noise
sigma = 0.02 max|y|. Parameters theta = (a, b, d1, d0, n1, n0), the outlet filter's own
coefficients (d1 = z1p + z1u, d0 = z2p + z2u, n1 = 2 z1u, n0 = 2 z2u, as in the solver's
LEEOperator). Column j of S is dy/dtheta_j over every mic and observation time, by central
differences with a step of 1e-3 theta_j (12 runs plus the baseline). With white noise of
variance sigma^2, F = S^T S / sigma^2 is the Fisher information and sqrt(diag(F^-1)) the
Cramer-Rao lower bound: the smallest standard deviation any unbiased estimator of theta can
reach from these data, for an exact model. a and b are included as the reference scale (the
EKF recovers them to 0.07 %).

Every run uses the baseline's time step: dt follows c(x) through the CFL condition, so a
changed a or b would otherwise move every observation time and the difference would measure a
time shift. The CFL number of each run is scaled so its dt is the baseline's exactly.

Writes <outdir>/impedance_sensitivity.json and PROVENANCE.json, prints the table. File the
result into results/results.json with
    python env/tools/harvest_results.py --add-study impedance_sensitivity results/parameter_ekf/impedance_sensitivity
"""

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig, build_operator
from acoustic_solver.src.forcing_registry import record
from parameter_ekf.src import ekf as E
from env.tools.provenance import git_state, write_provenance

NAMES = ("a", "b", "d1", "d0", "n1", "n0")
IMPEDANCE = NAMES[2:]
Z_NAMES = ("z1p", "z2p", "z1u", "z2u")
MICS = (0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1.0)
FORCING = "bb_s2026_r0.2"
MACH, T, ASSIM_DT, STD_OBS = 0.15, 20.0, 0.01, 0.02
REL_STEP = 1e-3
RCOND = 1e-12           # pinv cut-off relative to the largest singular value of F (relative units)
# verdict on the CRLB in percent of the true value; the cut-offs are this study's own choice
RECOVERABLE_PCT, MARGINAL_PCT = 1.0, 10.0


def z_from_dn(d1, d0, n1, n0):
    """The exact inverse of the solver's map (z1p, z2p, z1u, z2u) -> (d1, d0, n1, n0)."""
    return dict(z1p=d1 - n1 / 2, z2p=d0 - n0 / 2, z1u=n1 / 2, z2u=n0 / 2)


# rows: z1p, z2p, z1u, z2u; columns: d1, d0, n1, n0 (the map above is linear)
Z_OF_DN = np.array([[1.0, 0.0, -0.5, 0.0],
                    [0.0, 1.0, 0.0, -0.5],
                    [0.0, 0.0, 0.5, 0.0],
                    [0.0, 0.0, 0.0, 0.5]])


def baseline_theta():
    cfg = MachConfig()
    return np.array([1.2, -0.4, cfg.z1p + cfg.z1u, cfg.z2p + cfg.z2u, 2 * cfg.z1u, 2 * cfg.z2u])


def config(theta, cfl=0.2):
    a, b, d1, d0, n1, n0 = (float(v) for v in theta)
    if d1 <= 0.0 or d0 <= 0.0:
        # x1'' + d1 x1' + d0 x1 = f: the outlet filter is unstable for d1 <= 0 or d0 <= 0
        raise ValueError("outlet filter unstable: d1 = %g, d0 = %g (both must be > 0)" % (d1, d0))
    return MachConfig(nx=51, c_profile="linear", c_a=a, c_b=b, mach=MACH, outlet="impedance",
                      T=T, cfl=cfl, **z_from_dn(d1, d0, n1, n0))


def wave_speed_max(cfg):
    op = build_operator(cfg)
    return float(np.max(np.abs(op.ubar) + op.c))


def mic_series(theta, theta_ref, forcing):
    """Clean mic pressures (n_obs, n_mic) at the baseline's time step, and the observation record."""
    cfg_ref = config(theta_ref)
    # same dt_cfl as the baseline: cfl scaled by the ratio of the fastest wave speeds
    cfg = config(theta, cfl=cfg_ref.cfl * wave_speed_max(config(theta)) / wave_speed_max(cfg_ref))
    truth = E.generate_truth(cfg, *forcing, save_x=MICS)
    ob = E.observations(truth, ASSIM_DT, std_obs=STD_OBS, noise=False, mic_x=list(MICS))
    if not np.all(np.isfinite(ob["y_true"])):
        raise FloatingPointError("non-finite mic pressures for theta = %r" % (theta.tolist(),))
    return ob


def sensitivity(theta0, forcing):
    """S (n_obs * n_mic, 6), column j = dy/dtheta_j, central differences."""
    base = mic_series(theta0, theta0, forcing)
    y0 = base["y_true"]
    cols = []
    for j in range(len(NAMES)):
        h = REL_STEP * abs(theta0[j])
        tp, tm = theta0.copy(), theta0.copy()
        tp[j] += h
        tm[j] -= h
        op, om = mic_series(tp, theta0, forcing), mic_series(tm, theta0, forcing)
        if not (np.array_equal(op["t_obs"], base["t_obs"]) and np.array_equal(om["t_obs"], base["t_obs"])):
            raise ValueError("observation times moved for %s: the time step was not pinned" % NAMES[j])
        dy = op["y_true"] - om["y_true"]
        # a change at the level of rounding would make the derivative pure noise
        if np.max(np.abs(dy)) < 1e3 * np.finfo(float).eps * np.max(np.abs(y0)):
            raise ValueError("step for %s changes y by %.2e only, below floating-point noise"
                             % (NAMES[j], np.max(np.abs(dy))))
        cols.append(dy / (2 * h))
        print("  %-2s  h = %.3e  max|dy| = %.3e" % (NAMES[j], h, np.max(np.abs(dy))), flush=True)
    return base, np.stack(cols, axis=-1)          # (n_obs, n_mic, 6)


def crlb(S, sigma, theta, idx):
    """CRLB, correlations and conditioning for the parameters idx, in relative units:
    each column scaled by its true value, so F is well scaled and its bound is a fraction."""
    Sr = S[:, idx] * theta[idx]
    F = Sr.T @ Sr / sigma ** 2
    sv = np.linalg.svd(F, compute_uv=False)
    cov = np.linalg.pinv(F, rcond=RCOND, hermitian=True)
    sd = np.sqrt(np.diag(cov))
    corr = cov / np.outer(sd, sd)
    Fabs = S[:, idx].T @ S[:, idx] / sigma ** 2
    return dict(names=[NAMES[i] for i in idx],
                crlb_abs=(sd * np.abs(theta[idx])).tolist(), crlb_pct=(100 * sd).tolist(),
                corr=corr.tolist(),
                cond_relative=float(sv[0] / sv[-1]), cond_absolute=float(np.linalg.cond(Fabs)),
                rcond=RCOND, rank=int(np.sum(sv > RCOND * sv[0])), n_params=len(idx),
                cov_relative=cov.tolist())


def z_bounds(res, theta):
    """The CRLB of (d1, d0, n1, n0) carried through the linear map to (z1p, z2p, z1u, z2u)."""
    idx = [res["names"].index(n) for n in IMPEDANCE]
    th = theta[2:]
    cov_abs = np.array(res["cov_relative"])[np.ix_(idx, idx)] * np.outer(th, th)
    zc = Z_OF_DN @ cov_abs @ Z_OF_DN.T
    z = Z_OF_DN @ th
    sd = np.sqrt(np.diag(zc))
    return {n: dict(value=float(v), crlb_abs=float(s), crlb_pct=float(100 * s / abs(v)))
            for n, v, s in zip(Z_NAMES, z, sd)}


def outlet_filter(theta, forcing):
    """Natural frequency and damping of x1'' + d1 x1' + d0 x1 = f, against the forcing band."""
    from scipy.signal import welch
    d1, d0 = theta[2], theta[3]
    omega = float(np.sqrt(d0))
    he_n = omega / (2 * np.pi)                    # time unit L / c_ref: He = f L / c_ref = omega / 2 pi
    tg, sg = forcing
    he, psd = welch(sg, fs=1.0 / (tg[1] - tg[0]), nperseg=512)
    cum = np.cumsum(psd) / np.sum(psd)
    return dict(omega_n=omega, he_n=float(he_n), damping_ratio=float(d1 / (2 * omega)),
                forcing=FORCING, forcing_cutoff_he=2.33,
                forcing_he_90=float(he[np.searchsorted(cum, 0.90)]),
                forcing_he_99=float(he[np.searchsorted(cum, 0.99)]),
                forcing_power_below_he_n=float(np.interp(he_n, he, cum)))


def verdict(pct):
    if pct <= RECOVERABLE_PCT:
        return "recoverable"
    return "marginal" if pct <= MARGINAL_PCT else "not recoverable"


def analyse(theta, base, S):
    sigma = float(base["sigma"])
    n_obs, n_mic, _ = S.shape
    one_pct = S * (0.01 * theta)                  # mic change from a 1 % change of each parameter
    sens = dict(pooled={n: float(np.sqrt(np.mean(one_pct[..., j] ** 2)) / sigma) for j, n in enumerate(NAMES)},
                per_mic={n: (np.sqrt(np.mean(one_pct[..., j] ** 2, axis=0)) / sigma).tolist()
                         for j, n in enumerate(NAMES)},
                mic_x=list(MICS))
    flat = S.reshape(n_obs * n_mic, -1)
    six = crlb(flat, sigma, theta, list(range(6)))
    four = crlb(flat, sigma, theta, [2, 3, 4, 5])
    two = crlb(flat, sigma, theta, [0, 1])
    corr6 = np.array(six["corr"])
    cross = {"%s-%s" % (p, q): float(corr6[NAMES.index(p), NAMES.index(q)]) for p in ("a", "b") for q in IMPEDANCE}
    table = []
    for j, n in enumerate(NAMES):
        others = [(abs(corr6[j, k]), NAMES[k], corr6[j, k]) for k in range(6) if k != j]
        _, partner, r = max(others)
        row = dict(parameter=n, true=float(theta[j]), sensitivity_1pct_over_sigma=sens["pooled"][n],
                   crlb_abs=six["crlb_abs"][j], crlb_pct=six["crlb_pct"][j],
                   strongest_corr_with=partner, strongest_corr=float(r),
                   verdict=verdict(six["crlb_pct"][j]))
        if n in IMPEDANCE:
            k = four["names"].index(n)
            row.update(crlb_pct_if_ab_known=four["crlb_pct"][k], verdict_if_ab_known=verdict(four["crlb_pct"][k]))
        table.append(row)
    return dict(sigma=sigma, n_obs=int(n_obs), n_mic=int(n_mic), sensitivity=sens,
                crlb_6=six, crlb_4_impedance_only=four, crlb_2_ab_only=two,
                corr_ab_vs_impedance=cross,
                z_bounds_6=z_bounds(six, theta), z_bounds_4=z_bounds(four, theta),
                verdict_rule="CRLB <= %g %% of the true value: recoverable; <= %g %%: marginal; "
                             "above: not recoverable" % (RECOVERABLE_PCT, MARGINAL_PCT),
                table=table)


def print_table(res):
    print("\n%-3s %10s %12s %12s %10s %18s %10s  %s" % ("", "true", "1 % / sigma", "CRLB abs",
                                                       "CRLB %", "strongest corr", "CRLB % *", "verdict (6 / *)"))
    for r in res["table"]:
        print("%-3s %10.4f %12.3f %12.3e %10.3f %11s %+6.3f %10s  %s / %s" % (
            r["parameter"], r["true"], r["sensitivity_1pct_over_sigma"], r["crlb_abs"], r["crlb_pct"],
            r["strongest_corr_with"], r["strongest_corr"],
            "%.3f" % r["crlb_pct_if_ab_known"] if "crlb_pct_if_ab_known" in r else "-",
            r["verdict"], r.get("verdict_if_ab_known", "-")))
    print("* with a and b known (4-parameter bound)")
    print("z coefficients (6-parameter bound):",
          ", ".join("%s %.4g +- %.3g (%.3g %%)" % (n, v["value"], v["crlb_abs"], v["crlb_pct"])
                    for n, v in res["z_bounds_6"].items()))
    f = res["outlet_filter"]
    print("outlet filter: omega_n %.3f rad per time unit = He %.3f, damping ratio %.3f; forcing %s, "
          "cut-off He %.2f, 99 %% of its power below He %.2f, %.0f %% below He_n"
          % (f["omega_n"], f["he_n"], f["damping_ratio"], f["forcing"], f["forcing_cutoff_he"],
             f["forcing_he_99"], 100 * f["forcing_power_below_he_n"]))
    print("condition number of F (relative units): 6 params %.3e, 4 params %.3e"
          % (res["crlb_6"]["cond_relative"], res["crlb_4_impedance_only"]["cond_relative"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outdir", default="results/parameter_ekf/impedance_sensitivity")
    args = ap.parse_args()
    git0, t0 = git_state(), time.time()
    theta = baseline_theta()
    forcing = record(FORCING, T)
    base, S = sensitivity(theta, forcing)
    res = analyse(theta, base, S)
    res.update(theta=dict(zip(NAMES, theta.tolist())), z=z_from_dn(*theta[2:]),
               outlet_filter=outlet_filter(theta, forcing),
               setup=dict(mach=MACH, c="1.2 - 0.4x", nx=51, outlet="impedance", forcing_key=FORCING,
                          mic_x=list(MICS), t_end=T, assim_dt=ASSIM_DT, std_obs=STD_OBS,
                          rel_step=REL_STEP, solver_runs=1 + 2 * len(NAMES),
                          model="the truth's own model (M = 0.15): the bound assumes no model error"))
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "impedance_sensitivity.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    write_provenance(outdir, sys.argv, t_start=t0, git=git0, extra=dict(forcing_key=FORCING))
    print_table(res)


if __name__ == "__main__":
    main()
