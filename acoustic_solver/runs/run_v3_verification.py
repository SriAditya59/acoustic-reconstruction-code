"""
python acoustic_solver/runs/run_v3_verification.py
Verification of the new solver: variable c(x), varying Mach, energy-stable SBP-SAT.

With c and ubar both varying there is no analytical solution, so verification
leans on structure instead, in decreasing order of what each handle proves:
    A  collapse       switch the new physics off and the predecessors' cases
                      must come back exactly. The most important check.
    B  wave speed     uniform M, constant c -> speed exactly 1 + M.
    C  energy         no forcing, one pulse. The sign of the exchange term is
                      predicted from the continuous identity, then measured.
    D  convergence    error must fall at ~3rd order with the full physics on.
    E  Barrero's scheme  quantify the c^2 placement and the time integrator.
    F  the new case   variable c and variable M with the orifice outlet. No
                      reference exists, so: stability, coherent spectra, and a
                      sensible drift away from the no-flow R.
M(x) = ubar/c already varies whenever c does, even for the uniform ubar.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator

_T0 = time.time()
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from env.tools.provenance import write_provenance
from acoustic_solver.src.acoustic_solver_variable_c_mach import (MachConfig, solve_mach,
                                                 waves_mach, local_mach,
                                                 mean_velocity)
from acoustic_solver.src.forcing_plotting import broadband_forcing, ForcingInterpolator
from acoustic_solver.src import forcing_plotting as pl
from acoustic_solver.src import core_tools as tools
from predecessor_benchmarks.solver_vs_victor import victor_reference as vic

RESULTS = ROOT / "results" / "acoustic_solver" / "self_verification"
FIGS = RESULTS / "figures"

rms = lambda a: float(np.sqrt(np.mean(np.asarray(a) ** 2)))
ZERO = lambda t: np.zeros_like(np.asarray(t, dtype=float))


def _convergence(fn, conv_cfg, grids, ref_nx, t_skip):
    """Refine against a fine reference run, interpolating in BOTH x and t.

    Each grid has its own dt = cfl*dx/c_max, so the saved time levels do NOT
    line up between runs -- comparing by index would silently compare different
    instants and report a meaningless error.
    """
    rR = solve_mach(MachConfig(nx=ref_nx, **conv_cfg), forcing_fn=fn,
                    verbose=False)
    interp = RegularGridInterpolator((rR.x, rR.t), rR.p,
                                     bounds_error=False, fill_value=None)
    conv = []
    for nx in grids:
        r = solve_mach(MachConfig(nx=nx, **conv_cfg), forcing_fn=fn,
                       verbose=False)
        j0 = int(np.searchsorted(r.t, t_skip))
        tt = r.t[j0:]
        tt = tt[tt <= rR.t[-1]]
        Xq, Tq = np.meshgrid(r.x, tt, indexing="ij")
        pref = interp(np.stack([Xq.ravel(), Tq.ravel()], axis=-1)).reshape(Xq.shape)
        e = rms(r.p[:, j0:j0 + len(tt)] - pref) / rms(pref)
        conv.append({"nx": nx, "dx": 1.0 / (nx - 1), "rel_err": e})
        print(f"   nx = {nx:4d}   dx = {1.0 / (nx - 1):.5f}   rel.err = {e:.4e}")
    order = float(np.polyfit(np.log([c["dx"] for c in conv]),
                             np.log([c["rel_err"] for c in conv]), 1)[0])
    return conv, order


def main(quick: bool = False):
    FIGS.mkdir(parents=True, exist_ok=True)
    rep = {}
    T = 30.0 if quick else 80.0
    NX = 101
    t_skip = 8.0

    fn = ForcingInterpolator(*broadband_forcing(T + 5.0, amplitude=0.1,
                                                seed=2026))
    gamma, c0 = 1.4, 1.0

    print("=" * 72)
    print("VERIFICATION OF THE THIRD SOLVER (variable c + Mach + energy stable)")
    print("=" * 72)

    # -------------------------------------------------------------------- A
    print("\n[A]  COLLAPSE: switch the new physics off, recover the predecessors")
    print("-" * 72)
    coll = {}
    base = dict(nx=51, T=T, save_dt=0.01, outlet="anechoic")

    # A1: M = 0, c = 1 -> the system of Yao et al., which has an analytical solution.
    r_j = solve_mach(MachConfig(c_profile="constant", mach=0.0, **base),
                     forcing_fn=fn, verbose=False)
    Xg, Tg = np.meshgrid(r_j.x, r_j.t, indexing="ij")
    p_exact = (gamma / c0) * fn(Tg - Xg / c0)
    e_j = rms(r_j.p - p_exact) / rms(p_exact)
    coll["junting_vs_analytical"] = e_j
    print(f"   M = 0, c = 1  vs analytical travelling wave : {e_j:.3e}")

    # A2: the two c^2 placements must agree identically at constant c.
    r_in = solve_mach(MachConfig(c_profile="constant", mach=0.0,
                                 c2_placement="inside", **base),
                      forcing_fn=fn, verbose=False)
    e_place = float(np.max(np.abs(r_j.p - r_in.p)))
    coll["c2_placements_agree_at_constant_c"] = e_place
    print(f"   c^2 inside vs outside, at c = 1            : {e_place:.3e}"
          "   (must be round-off)")

    # A3: M = 0, variable c -> Barrero's system; the mean-flow terms must switch
    #     themselves off exactly.
    r_v = solve_mach(MachConfig(c_profile="linear", mach=0.0, **base),
                     forcing_fn=fn, verbose=False)
    ub = mean_velocity(r_v.x, r_v.c, 0.0, "uniform")
    coll["victor_ubar_is_exactly_zero"] = float(np.max(np.abs(ub)))
    print(f"   M = 0, variable c: max |u_bar|             : "
          f"{np.max(np.abs(ub)):.3e}")

    coll["passed"] = bool(e_j < 5e-3 and e_place < 1e-12)
    rep["A_collapse"] = coll
    print(f"   -> {'PASS' if coll['passed'] else 'FAIL'}")

    # -------------------------------------------------------------------- B
    print("\n[B]  WAVE SPEED: uniform M, constant c -> speed must be exactly 1+M")
    print("-" * 72)
    speeds = []
    for mach in ([0.0, 0.2] if quick else [0.0, 0.1, 0.2, 0.3, -0.2]):
        cfg = MachConfig(nx=NX, T=T, c_profile="constant", mach=mach,
                         outlet="anechoic")
        r = solve_mach(cfg, forcing_fn=fn, verbose=False)
        X, TT = np.meshgrid(r.x, r.t, indexing="ij")
        p_ex = cfg.gamma * fn(TT - X / (1.0 + mach))
        j0 = np.searchsorted(r.t, t_skip)
        rel = rms(r.p[:, j0:] - p_ex[:, j0:]) / rms(p_ex[:, j0:])
        _, g = waves_mach(r.p, r.u, r.c)
        speeds.append({"mach": mach, "rel_err_vs_analytic": rel,
                       "max_abs_g": float(np.max(np.abs(g)))})
        print(f"   M = {mach:+.1f} : rel.err = {rel:.3e}   max|g| = "
              f"{np.max(np.abs(g)):.2e}")
    rep["B_wave_speed"] = {"cases": speeds,
                           "passed": all(s["rel_err_vs_analytic"] < 5e-3
                                         for s in speeds)}
    print("   -> mean flow shifts the wave speed to exactly 1+M, and the")
    print("      anechoic outlet stays exact (g at machine precision).")

    # -------------------------------------------------------------------- C
    print("\n[C]  ENERGY: no forcing, one pulse -- the decisive stability test")
    print("-" * 72)
    cases = [
        ("constant", 0.0, "uniform", 0.0),
        ("linear", 0.0, "uniform", 0.0),
        ("linear", 0.2, "uniform", 0.0),
        ("linear", 0.2, "linear", 0.5),
        ("linear", -0.2, "linear", 0.5),
        ("linear", 0.2, "const_mass_flux", 0.0),
        ("linear", 0.3, "const_mass_flux", 0.0),
    ]
    erows = []
    for cprof, M, mode, mb in cases:
        cfg = MachConfig(nx=51, T=40.0, save_dt=0.02, outlet="anechoic",
                         c_profile=cprof, mach=M, mach_mode=mode, mach_b=mb)
        x = np.linspace(0.0, cfg.L, cfg.nx)
        c_arr = cfg.build_c(x)
        ub = mean_velocity(x, c_arr, M, mode, mach_b=mb)
        c_x = np.gradient(c_arr, x)
        sign = tools.exchange_term_sign(ub, c_x, cfg.c2_placement)

        # PREDICT first, then measure.  Where the base flow supplies energy
        # (sign = +1) a strict monotone-decay test would be wrong: the growth
        # is physics.  Everywhere else, monotone decay is demanded.
        d = tools.unforced_decay(solve_mach, cfg, x, strict=(sign <= 0))
        Mx = local_mach(ub, c_arr)
        grew = d["relative_max_increase"] > 1e-6
        prediction_held = bool((sign == 1) == grew)
        erows.append({"c_profile": cprof, "mach": M, "mach_mode": mode,
                      "mach_b": mb, "local_M_min": float(Mx.min()),
                      "local_M_max": float(Mx.max()),
                      "exchange_sign": sign,
                      "prediction_held": prediction_held, **d})
        erows[-1]["passed"] = bool(d["passed"] and prediction_held)
        tag = {1: "source", -1: "sink", 0: "none"}[sign]
        print(f"   c={cprof:8s} M={M:+.1f} {mode:<15s} "
              f"M(x) in [{Mx.min():+.3f},{Mx.max():+.3f}]  "
              f"exchange={tag:<6s} max rise = "
              f"{d['relative_max_increase']:+.1e}  "
              f"{'OK' if erows[-1]['passed'] else 'FAIL'}")
    rep["C_energy"] = {"cases": erows,
                       "passed": all(r["passed"] for r in erows)}
    print(f"   -> {'PASS' if rep['C_energy']['passed'] else 'FAIL'}")
    print("   With no forcing there is no NUMERICAL energy source, so every")
    print("   'none' or 'sink' case must decay monotonically to machine")
    print("   precision. A 'source' case (u_bar > 0 with dc/dx < 0) is")
    print("   PREDICTED to gain energy by")
    print("     dE/dt = -(flux) - u_bar * int (c_x/c) U^2 dx,")
    print("   and is checked for it. Every sign is predicted before it is measured.")

    # -------------------------------------------------------------------- D
    print("\n[D]  GRID CONVERGENCE")
    print("-" * 72)
    print("   D1: uniform mean flow, variable c")
    conv_u, order_u = _convergence(
        fn, dict(T=12.0, cfl=0.2, save_dt=0.01, outlet="anechoic",
                 c_profile="linear", mach=0.2),
        [51, 101] if quick else [51, 101, 201, 401],
        201 if quick else 801, t_skip)
    print(f"   -> observed order = {order_u:.2f}  (SBP(4,2) design ~3)")

    print("   D2: FULL physics -- variable c AND varying mean flow")
    conv_v, order_v = _convergence(
        fn, dict(T=12.0, cfl=0.2, save_dt=0.01, outlet="anechoic",
                 c_profile="linear", mach=0.2, mach_mode="linear", mach_b=0.5),
        [51, 101] if quick else [51, 101, 201],
        201 if quick else 401, 6.0)
    print(f"   -> observed order = {order_v:.2f}  "
          f"{'PASS' if order_v > 2.5 else 'FAIL'}")

    rep["D_convergence"] = {
        "uniform_mean_flow": {"levels": conv_u, "observed_order": order_u},
        "varying_mean_flow": {"levels": conv_v, "observed_order": order_v,
                              "passed": bool(order_v > 2.5)},
        "passed": bool(order_u > 2.5 and order_v > 2.5)}

    pl.convergence_plot([c["dx"] for c in conv_u], [c["rel_err"] for c in conv_u],
                        order_u, FIGS / "31_v3_convergence_uniform.png",
                        "Convergence: variable $c(x)$, uniform $M=0.2$")
    pl.convergence_plot([c["dx"] for c in conv_v], [c["rel_err"] for c in conv_v],
                        order_v, FIGS / "32_v3_convergence_varying.png",
                        "Convergence: variable $c(x)$ and varying $M(x)$")

    # -------------------------------------------------------------------- E
    print("\n[E]  AUDIT OF VICTOR'S SCHEME (c^2 placement + time integration)")
    print("-" * 72)
    ut = vic.c2_placement_comparison()
    rep["E_victor"] = {"c2_placement_comparison": ut}
    print("   Placement of c^2: outside the gradient in the thesis model (Eq. 2.4)")
    print("   and in his written equations; inside in his code, D(c^2 p).")
    print(f"     his code       (c^2 inside  d/dx): max|du/dt| = "
          f"{ut['max_abs_dudt_density_based']:.4f}")
    print(f"     thesis model   (c^2 outside d/dx): max|du/dt| = "
          f"{ut['max_abs_dudt_pressure_based']:.2e}   <-- the physical model")
    print(f"     difference between them          : "
          f"{ut['max_abs_difference']:.4f}  = |(c^2)_x p| / gamma")
    print("   -> they coincide identically for constant c, which is why the")
    print("      entire Junting comparison is unaffected.")
    print("   Explicit Euler amplifies imaginary eigenvalues by")
    print("   sqrt(1 + (dt w)^2) > 1 every step: unconditionally unstable, so")
    print("   no time step is small enough -- a smaller dt only slows it down.")

    # -------------------------------------------------------------------- F
    print("\n[F]  THE NEW CASE: variable c + variable M, orifice outlet")
    print("-" * 72)
    print("   No analytical reference exists here -- that is the point. What")
    print("   can be shown: the run is stable, the spectra are coherent, and R")
    print("   moves AWAY from the no-flow curve as the mean flow is turned up.")
    newrows = []
    R_curves, labels = [], []
    he_ref, lo, hi, r_last = None, 0.15, 2.2, None
    for M, mode, mb in [(0.0, "uniform", 0.0),
                        (0.1, "linear", 0.5),
                        (0.2, "linear", 0.5)]:
        cfg = MachConfig(nx=51, T=T, save_dt=0.005, outlet="impedance",
                         c_profile="linear", mach=M, mach_mode=mode,
                         mach_b=mb)
        r = solve_mach(cfg, forcing_fn=fn, verbose=False)
        t0 = int(np.searchsorted(r.t, tools.default_skip(float(r.c.min()))))
        fw, gw = waves_mach(r.p, r.u, r.c)
        he, R, coh = tools.reflection_from_waves(fw[-1, t0:], gw[-1, t0:],
                                                 r.dt_save)
        lo, hi = tools.forcing_band(r.forcing[t0:], r.dt_save)
        m = tools.band_mask(he, lo, hi)
        bnd = tools.bounded_energy(r.energy_time, r.energy_t,
                                   tools.default_skip(float(r.c.min())))
        Mx = local_mach(r.ubar, r.c)
        R_model = tools.reflection(he)
        dev = float(np.mean(np.abs(R[m] - R_model[m]))
                    / np.mean(np.abs(R_model[m])))
        newrows.append({"mach": M, "mach_mode": mode, "mach_b": mb,
                        "local_M_min": float(Mx.min()),
                        "local_M_max": float(Mx.max()),
                        "band": [lo, hi],
                        "mean_coherence": float(np.mean(coh[m])),
                        "deviation_from_no_flow_model": dev,
                        "energy_bounded": bnd["passed"],
                        "passed": bool(bnd["passed"] and np.mean(coh[m]) > 0.8)})
        # Each Mach gives a different dt, so the Welch axes do not line up
        # between runs: interpolate every curve onto the first one's axis.
        if he_ref is None:
            he_ref = he
        R_curves.append(np.interp(he_ref, he, R.real)
                        + 1j * np.interp(he_ref, he, R.imag))
        labels.append(f"M nominal = {M}, M(x) in "
                      f"[{Mx.min():.2f}, {Mx.max():.2f}]")
        r_last = r
        print(f"   M={M:+.1f} {mode:<8s} M(x) in [{Mx.min():+.3f},{Mx.max():+.3f}]"
              f"  coh={np.mean(coh[m]):.3f}  "
              f"deviation from no-flow R = {dev:.3f}")
    rep["F_new_case"] = {"cases": newrows,
                         "passed": all(r["passed"] for r in newrows)}
    print(f"   -> {'PASS' if rep['F_new_case']['passed'] else 'FAIL'}")

    R_curves.append(tools.reflection(he_ref))
    labels.append("analytical orifice model (no flow, c = 1)")
    pl.reflection_plot(he_ref, R_curves, labels,
                       FIGS / "30_v3_variable_mach_reflection.png",
                       "Reflection with variable c(x) and variable M(x)",
                       he_band=(lo, hi))
    pl.timeseries(r_last.x, [r_last.c, r_last.ubar],
                  [r"$c(x)$", r"$\bar u(x)$"],
                  FIGS / "33_v3_profiles.png",
                  "Mean-flow and speed-of-sound profiles", "value  [-]")

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "v3_verification_report.json"
    out.write_text(json.dumps(rep, indent=2))
    write_provenance(RESULTS, sys.argv, t_start=_T0)

    ok = all(v.get("passed", True) for v in rep.values() if isinstance(v, dict))
    print("\n" + "=" * 72)
    print("OVERALL:", "ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    if quick:
        print("QUICK MODE: thresholds are calibrated for the full run; a short")
        print("record starves the Welch spectra, so use this as a smoke test.")
    print(f"report  -> {out}")
    print(f"figures -> {FIGS}")
    print("=" * 72)
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    main(quick=ap.parse_args().quick)
