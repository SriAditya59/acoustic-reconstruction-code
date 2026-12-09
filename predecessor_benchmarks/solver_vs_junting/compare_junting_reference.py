"""
python predecessor_benchmarks/solver_vs_junting/compare_junting_reference.py 
The benchmark of Yao et al. Same duct, grid, bandwidth and T = 200 as Yao & Silva,
on the reference solver (constant c, no mean flow).

    A  passivity check of the published orifice coefficients
    B  anechoic outlet, which has an exact solution p = (gamma/c) s(t - x/c)
       with g == 0. Turns "looks plausible" into a number.
    C  grid convergence of that error. If it falls like dx^3 the residue is
       discretisation error, not a bug.
    D  orifice outlet: measured R(He) against the model. An earlier outlet
       treatment failed here; the outlet is now a reflection filter on the incoming
       characteristic rather than an ODE on the boundary pressure.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

_T0 = time.time()
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from env.tools.provenance import write_provenance
from predecessor_benchmarks.solver_vs_junting.junting_reference import SolverConfig, solve
from acoustic_solver.src.forcing_plotting import broadband_forcing, ForcingInterpolator
from acoustic_solver.src import forcing_plotting as pl
from acoustic_solver.src import core_tools as tools

RESULTS = ROOT / "results" / "solver_vs_junting" / "junting_case"
FIGS = RESULTS / "figures"

rms = lambda a: float(np.sqrt(np.mean(np.asarray(a) ** 2)))


def rel_error_vs_analytic(r, forcing, gamma, c, t_skip, chunk=2000):
    """Relative RMS error of p against p = (gamma/c) s(t - x/c).

    Accumulated over time slices rather than on the whole (nx, nt) field at
    once: at nx = 401, T = 200 the meshgrid and its temporaries run to well
    over a gigabyte.  Same quantity, a fraction of the memory.
    """
    j0 = np.searchsorted(r.t, t_skip)
    num = den = 0.0
    n = 0
    for a in range(j0, len(r.t), chunk):
        b = min(a + chunk, len(r.t))
        p_ex = (gamma / c) * forcing(r.t[None, a:b] - r.x[:, None] / c)
        num += float(np.sum((r.p[:, a:b] - p_ex) ** 2))
        den += float(np.sum(p_ex ** 2))
        n += p_ex.size
    return float(np.sqrt(num / n) / np.sqrt(den / n))


def main(quick: bool = False):
    FIGS.mkdir(parents=True, exist_ok=True)
    report = {}

    T = 50.0 if quick else 200.0
    cfg = SolverConfig(nx=51, T=T, cfl=0.2, save_dt=0.005,
                       outlet="anechoic", amplitude=0.1)
    gamma, c, L = cfg.gamma, cfg.c, cfg.L

    # One forcing realisation, shared by every run so comparisons are fair.
    t_gen, s_gen = broadband_forcing(cfg.T, he_cut=cfg.he_cut,
                                     amplitude=cfg.amplitude, seed=cfg.seed)
    forcing = ForcingInterpolator(t_gen, s_gen)

    # ------------------------------------------------------- A. passivity
    print("=" * 70)
    print("A.  PASSIVITY AUDIT OF THE PUBLISHED ORIFICE COEFFICIENTS")
    print("=" * 70)
    pas = tools.passivity_report()
    report["passivity"] = pas
    print(f"  |R| at He -> 0            : {pas['abs_R_at_zero']:.4f}")
    print(f"  Re Z at He -> 0           : {pas['Re_Z_at_zero']:+.5f}")
    print(f"  |R| > 1 up to He          : {pas['crossover_He']}")
    print(f"  max |R| over 0 <= He <= 5 : {pas['max_abs_R']:.4f}")
    if pas["abs_R_at_zero"] > 1.0:
        print("  -> the fit returns more than it receives near DC, i.e. it is")
        print("     marginally active there. Tuned mid-band and extrapolated.")
        print("     Q1 for Silva: expected, or refit with a passivity constraint?")

    # -------------------------------------------- B. anechoic, vs analytic
    print("\n" + "=" * 70)
    print("B.  ANECHOIC OUTLET (R = 0) vs THE EXACT ANALYTICAL SOLUTION")
    print("=" * 70)
    res = solve(cfg, forcing_fn=forcing)
    dt = res.dt_save

    # E(t) is just the last L/c of forcing in flight, so comparing halves
    # measures the noise. Compare against the exact history instead,
    # E_exact(t) = int_0^L s(t - x/c)^2 dx, same quadrature weights.
    _, dx_h = np.linspace(0.0, cfg.L, cfg.nx, retstep=True)
    H_q, _, _ = tools.sbp42(cfg.nx, dx_h)
    hw = np.diag(H_q)
    f_ex_mon = forcing(res.energy_time[:, None] - res.x[None, :] / c)
    E_exact = (f_ex_mon ** 2) @ hw

    t_skip = 5.0 + 2.0 * L / c
    keep_E = res.energy_time >= t_skip
    E = res.energy_t[keep_E]
    Eex = E_exact[keep_E]
    dev = float(np.max(np.abs(E - Eex)) / np.max(Eex))
    growth = float(np.polyfit(res.energy_time[keep_E], E - Eex, 1)[0])

    report["energy_vs_exact"] = {
        "max_relative_deviation_from_exact_energy": dev,
        "linear_growth_rate_of_energy_error": growth,
        "mean_energy": float(E.mean()),
        "passed": bool(dev < 0.02 and np.isfinite(E).all()),
    }
    print(f"  max |E - E_exact| / max(E_exact) = {dev:.3e}   "
          f"(error growth {growth:+.2e} / time unit)"
          f"   -> {'PASS' if report['energy_vs_exact']['passed'] else 'FAIL'}")

    pl.timeseries(res.energy_time[keep_E], [E, Eex],
                  ["SBP-SAT solver", "exact (all energy in flight)"],
                  FIGS / "10_junting_energy.png",
                  "Energy history, anechoic duct (must track the exact curve)",
                  r"$E(t)$  [-]")

    # skip the ramp and first two transits, before which this is mostly zeros
    Xg, Tg = np.meshgrid(res.x, res.t, indexing="ij")
    s_exact = forcing(Tg - Xg / c)
    p_exact = (gamma / c) * s_exact
    u_exact = s_exact

    t0 = np.searchsorted(res.t, t_skip)
    rel_p = rms(res.p[:, t0:] - p_exact[:, t0:]) / rms(p_exact[:, t0:])
    rel_u = rms(res.u[:, t0:] - u_exact[:, t0:]) / rms(u_exact[:, t0:])

    report["travelling_wave"] = {
        "relative_rms_error_p": rel_p,
        "relative_rms_error_u": rel_u,
        "passed": bool(rel_p < 0.05 and rel_u < 0.05),
    }
    print(f"  relative RMS error vs analytical: p = {rel_p:.3e}, u = {rel_u:.3e}"
          f"   -> {'PASS' if report['travelling_wave']['passed'] else 'FAIL'}")

    window = (res.t > res.t[-1] - 15) & (res.t <= res.t[-1])
    ix = int(np.argmin(np.abs(res.x - 0.52)))
    pl.timeseries(res.t[window],
                  [res.p[ix, window], p_exact[ix, window]],
                  ["SBP-SAT solver", r"analytical $(\gamma/c)\,s(t-x/c)$"],
                  FIGS / "11_junting_pressure_vs_analytic.png",
                  rf"Pressure at $x = {res.x[ix]:.2f}$ (last 15 time units)",
                  r"$p$  [-]")
    pl.xt_field(res.x, res.t[window], res.p[:, window],
                r"Pressure field $p(x,t)$, anechoic outlet",
                r"$p$ [-]", FIGS / "12_junting_pressure_field_anechoic.png")

    # Residual reflection from the solver's own f and g.
    f_all, g_all = tools.pu_to_fg(res.p, res.u, gamma=gamma, c=c)
    f_out, g_out = f_all[-1, t0:], g_all[-1, t0:]
    he0, R_anech, coh0 = tools.reflection_from_waves(f_out, g_out, dt)
    m0 = tools.band_mask(he0)
    absR = float(np.mean(np.abs(R_anech[m0])))
    report["R_anechoic"] = {
        "mean_abs_R_in_band": absR,
        "max_abs_R_in_band": float(np.max(np.abs(R_anech[m0]))),
        "rms_g_at_outlet": rms(g_out), "rms_f_at_outlet": rms(f_out),
        "passed": bool(absR < 0.05)}
    print(f"  |R| from solver f, g: mean = {absR:.4e} in He in [0.15, 2.2]"
          f"   -> {'PASS' if report['R_anechoic']['passed'] else 'FAIL'}")
    if absR < 1e-12:
        print("  |R| is machine zero, and not by accident: at constant c the")
        print("  discrete equations split exactly into f_t = -c D f and")
        print("  g_t = +c D g, and the outlet SAT touches only g. With g(0) = 0")
        print("  the g-equation is homogeneous, so g stays zero. The anechoic")
        print("  outlet is exact, not approximate; what is left is transport error.")

    # ------------------------------------------------- C. grid convergence
    print("\n" + "=" * 70)
    print("C.  GRID CONVERGENCE OF THE TRANSPORT ERROR")
    print("=" * 70)
    conv = []
    for nx in ([51, 101] if quick else [51, 101, 201, 401]):
        c2 = SolverConfig(nx=nx, T=cfg.T, cfl=0.2, save_dt=0.005,
                          outlet="anechoic", amplitude=cfg.amplitude)
        r2 = solve(c2, forcing_fn=forcing, verbose=False)

        e2 = rel_error_vs_analytic(r2, forcing, gamma, c, t_skip)

        j0 = np.searchsorted(r2.t, t_skip)
        _, g2 = tools.pu_to_fg(r2.p[-1], r2.u[-1], gamma=gamma, c=c)
        gres = rms(g2[j0:])

        conv.append({"nx": nx, "dx": c2.L / (nx - 1),
                     "rel_rms_error_p": e2, "rms_g_at_outlet": gres})
        print(f"  nx = {nx:4d}  dx = {c2.L / (nx - 1):.5f}  "
              f"rel.err(p) = {e2:.4e}   rms(g@outlet) = {gres:.3e}")
        del r2, g2

    dxs = np.array([cc["dx"] for cc in conv])
    errs = np.array([cc["rel_rms_error_p"] for cc in conv])
    order = float(np.polyfit(np.log(dxs), np.log(errs), 1)[0])
    report["convergence"] = {"levels": conv, "observed_order": order,
                             "quantity": "relative RMS error of p vs analytic",
                             "passed": bool(order > 2.5)}
    print(f"  observed order = {order:.2f}  (SBP(4,2) design ~3)   "
          f"-> {'PASS' if report['convergence']['passed'] else 'FAIL'}")
    pl.convergence_plot(dxs, errs, order,
                        FIGS / "13_junting_convergence.png",
                        "Convergence, anechoic duct with constant $c$")

    # -------------------------------------------- D. impedance vs analytic
    print("\n" + "=" * 70)
    print("D.  ORIFICE IMPEDANCE OUTLET: MEASURED R(He) vs THE MODEL")
    print("=" * 70)
    cfg_i = SolverConfig(nx=51, T=T, cfl=0.2, save_dt=0.005,
                         outlet="impedance", amplitude=0.1)
    res_i = solve(cfg_i, forcing_fn=forcing)
    dt_i = res_i.dt_save

    # looser unforced test here: the orifice filter holds its own state and
    # the published coefficients are non-passive near DC
    t_skip_i = tools.default_skip(c_min=float(c), L=float(L))
    bounded = tools.bounded_energy(res_i.energy_time, res_i.energy_t, t_skip_i)
    growth_i = tools.energy_growth_rate(res_i.energy_time, res_i.energy_t,
                                        t_skip_i)
    unf = tools.unforced_decay(solve, cfg_i, res_i.x, strict=False)
    report["stability_impedance"] = {
        "energy_finite": bool(np.isfinite(res_i.energy_t).all()),
        "steady_window_from": t_skip_i,
        "log_energy_slope_steady_window": growth_i,
        "bounded_energy": bounded, "unforced_decay": unf,
        "passed": bool(bounded["passed"] and unf["passed"])}
    print(f"  mean E, 2nd half / 1st half        : {bounded['ratio']:.4f}")
    print(f"  ln E slope over steady window      : {growth_i:+.3e} / time unit")
    print(f"  unforced pulse: overall ln E slope : "
          f"{unf['log_energy_slope']:+.4f} / time unit")
    print(f"  -> {'STABLE' if report['stability_impedance']['passed'] else 'UNSTABLE'}")

    t0i = np.searchsorted(res_i.t, 5.0 + 4.0 * L / c)
    f_i, g_i = tools.pu_to_fg(res_i.p, res_i.u, gamma=gamma, c=c)
    he, R_meas, coh = tools.reflection_from_waves(f_i[-1, t0i:],
                                                  g_i[-1, t0i:], dt_i)
    R_ref = tools.reflection(he)
    m = tools.band_mask(he)
    err_mag = float(np.mean(np.abs(np.abs(R_meas[m]) - np.abs(R_ref[m]))))
    err_cplx = float(np.mean(np.abs(R_meas[m] - R_ref[m]))
                     / np.mean(np.abs(R_ref[m])))
    report["reflection_vs_model"] = {
        "mean_abs_magnitude_error": err_mag,
        "mean_relative_complex_error": err_cplx,
        "mean_coherence_in_band": float(np.mean(coh[m])),
        "passed": bool(err_cplx < 0.05)}
    print(f"  mean |  |R|_meas - |R|_model  |  = {err_mag:.4e}")
    print(f"  mean relative complex error      = {err_cplx:.4e}")
    print(f"  mean coherence in band           = {np.mean(coh[m]):.4f}")
    print(f"  -> {'PASS' if report['reflection_vs_model']['passed'] else 'FAIL'}")

    sel = he <= 3.0
    pl.reflection_plot(he[sel], [R_ref[sel], R_meas[sel]],
                       ["analytical model (Yao & Silva Eq. 28)",
                        "measured from solver f, g"],
                       FIGS / "14_junting_reflection.png",
                       "Outlet reflection with the orifice impedance",
                       styles=["k-", "C0--"])

    win_i = res_i.t > res_i.t[-1] - 15
    pl.timeseries(res_i.t[win_i], [f_i[-1, win_i], g_i[-1, win_i]],
                  [r"$f$ (incident)", r"$g$ (reflected)"],
                  FIGS / "15_junting_fg_at_outlet.png",
                  "Incident and reflected waves at the outlet",
                  "amplitude  [-]")
    pl.xt_field(res_i.x, res_i.t[win_i], res_i.p[:, win_i],
                r"Pressure field $p(x,t)$, impedance outlet",
                r"$p$ [-]", FIGS / "16_junting_pressure_field_impedance.png")

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "junting_comparison_report.json"
    out.write_text(json.dumps(report, indent=2))
    write_provenance(RESULTS, sys.argv, t_start=_T0)

    ok = all(v.get("passed", True) for v in report.values()
             if isinstance(v, dict))
    print("\n" + "=" * 70)
    print("OVERALL:", "ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    if quick:
        print("QUICK MODE: thresholds are calibrated for the full run; a short")
        print("record starves the Welch spectra, so use this as a smoke test.")
    print(f"report  -> {out}")
    print(f"figures -> {FIGS}")
    print("=" * 70)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    main(quick=ap.parse_args().quick)
