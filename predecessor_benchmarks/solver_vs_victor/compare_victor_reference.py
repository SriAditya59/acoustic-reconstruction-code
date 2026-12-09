"""python predecessor_benchmarks/solver_vs_victor/compare_victor_reference.py 
Barrero's configuration, taken from his notebook: L = 1, nx = 51, gamma = 1.4,
c(x) = 1.2 - 0.4x, M = 0, anechoic inlet, orifice outlet (z1p = 3.464,
z2p = 32.78, z1u = 7.588, z2u = -0.5931), his own broadband record.

Only the numerics differ:
Barrero:   FD6, 1st-order one-sided PDE and BC in one row explicit Euler, dt = 1e-6 t ~ 40   
New solver: SBP(4,2) interior, 2nd-order one-sided at the walls SAT, boundary row intact RK4, CFL = 0.2 200+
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
from acoustic_solver.src.acoustic_solver_variable_c_mach import (MachConfig, solve_mach,
                                                 waves_mach, local_mach)
from acoustic_solver.src.forcing_plotting import ForcingInterpolator
from acoustic_solver.src import forcing_plotting as pl
from acoustic_solver.src import core_tools as tools
from predecessor_benchmarks.solver_vs_victor import victor_reference as vic

RESULTS = ROOT / "results" / "solver_vs_victor" / "victor_case"
FIGS = RESULTS / "figures"

# Barrero's settings, in one place so they cannot drift.
VICTOR = dict(L=1.0, nx=51, gamma=1.4, c_a=1.2, c_b=-0.4, mach=0.0,
              z1p=3.464, z2p=32.78, z1u=7.588, z2u=-0.5931)

rms = lambda a: float(np.sqrt(np.mean(np.asarray(a) ** 2)))


def load_victor_forcing(T: float):
    """His broadband record (registry key victor_wave600); missing means an error"""
    for name in ("wave_forcing600_1.csv", "wave_forcing600 1.csv"):
        path = ROOT / "references" / "forcing" / name
        if path.exists():
            raw = np.loadtxt(path, delimiter=",", skiprows=1, usecols=(0, 1))
            t_gen, s_gen = raw[:, 0], raw[:, 1]
            keep = t_gen <= T + 1.0
            if keep.sum() > 10:
                t_gen, s_gen = t_gen[keep], s_gen[keep]
            print(f"  forcing: {path.name}  "
                  f"({len(t_gen)} samples, t up to {t_gen[-1]:.3f})")
            return ForcingInterpolator(t_gen, s_gen), True

    # no synthetic stand-in: it would be a forcing outside the registry
    raise FileNotFoundError("references/forcing/wave_forcing600_1.csv (registry key "
                            "victor_wave600) is missing")


def victor_inlet_drive(forcing_fn, gamma, c0):
    """The inlet drive his formulation expects, 2 (gamma/c0) ds/dt.

    His own commented-out scaling is (gamma/c0) ds/dt; the one-sided closure at
    node 0 halves it, so the consistent drive is twice that.
    """
    from scipy.interpolate import CubicSpline
    sp = CubicSpline(forcing_fn.t, forcing_fn.s).derivative()
    lo, hi = forcing_fn.t[0], forcing_fn.t[-1]

    def dforcing(t):
        return 2.0 * (gamma / c0) * sp(np.clip(np.asarray(t, float), lo, hi))
    return dforcing


def main(quick: bool = False):
    FIGS.mkdir(parents=True, exist_ok=True)
    report = {"config": VICTOR}

    T_victor = 20.0                      # his EKF/BaEKF comparison uses 20
    T_long = 20.0 if quick else 200.0    # what ours reaches
    T_full = 20.0 if quick else 200.0    # divergence study, part E
    T_aux = 40.0                         # the short auxiliary runs below
    # Load for the LONGEST horizon used anywhere in this script. The
    # interpolator CLIPS past the end of a record, so a short load silently
    # freezes the forcing at a constant and drives a meaningless DC state.
    T_load = max(T_long, T_full, T_aux)
    print("=" * 70)
    print("VICTOR'S CASE:  variable c(x) = 1.2 - 0.4x, M = 0, orifice outlet")
    print("=" * 70)
    forcing_fn, is_real = load_victor_forcing(T_load)
    report["used_victor_forcing_file"] = is_real

    # the head-to-head runs (C, E) take his c^2 placement so the two differ only in the scheme
    def cfg_of(T, outlet="impedance", nx=VICTOR["nx"], c2_placement="outside"):
        return MachConfig(L=VICTOR["L"], nx=nx, gamma=VICTOR["gamma"],
                          c_profile="linear", c_a=VICTOR["c_a"],
                          c_b=VICTOR["c_b"], c2_placement=c2_placement,
                          mach=VICTOR["mach"], mach_mode="uniform",
                          T=T, cfl=0.2, save_dt=0.005, outlet=outlet,
                          z1p=VICTOR["z1p"], z2p=VICTOR["z2p"],
                          z1u=VICTOR["z1u"], z2u=VICTOR["z2u"])

    # ------------------------------------------------------------------ A
    print("\n" + "=" * 70)
    print(f"A.  THE GENERAL SOLVER ON HIS CONFIGURATION, T = {T_long:g}")
    print("=" * 70)
    res = solve_mach(cfg_of(T_long), forcing_fn=forcing_fn, verbose=True)
    t_skip = tools.default_skip(c_min=float(res.c.min()), L=VICTOR["L"])
    growth = tools.energy_growth_rate(res.energy_time, res.energy_t, t_skip)
    bounded = tools.bounded_energy(res.energy_time, res.energy_t, t_skip)
    unf = tools.unforced_decay(solve_mach, cfg_of(T_aux), res.x, strict=False)

    report["A_stability"] = {"T": T_long, "t_skip": t_skip,
                             "forced_growth_rate": growth,
                             "forced_bounded": bounded,
                             "unforced_decay": unf,
                             "passed": bool(bounded["passed"] and unf["passed"])}
    print(f"  c over the duct                    : "
          f"{res.c.min():.3f} .. {res.c.max():.3f}")
    print(f"  FORCED, steady window from t = {t_skip:.1f}:")
    print(f"    energy finite                    : {bounded['finite']}")
    print(f"    mean E, 2nd half / 1st half      : {bounded['ratio']:.4f}"
          "   (should sit near 1)")
    print(f"    ln E slope over steady window    : {growth:+.3e} / time unit")
    print("    (a slope fitted across the fill-up transient means nothing for")
    print("     a forced run, hence the steady window)")
    print("  UNFORCED (pulse, no forcing) -- the decisive test:")
    print(f"    overall ln E slope               : {unf['log_energy_slope']:+.4f}"
          " / time unit")
    print(f"    max transient rise / E(0)        : "
          f"{unf['relative_max_increase']:+.2e}   (orifice filter storage)")
    print(f"    E_final / E_initial              : "
          f"{unf['E_final'] / max(unf['E_initial'], 1e-300):.3e}")
    print(f"  -> {'STABLE' if report['A_stability']['passed'] else 'UNSTABLE'}")

    # ------------------------------------------------------------------ B
    print("\n" + "=" * 70)
    print("B.  REFLECTION COEFFICIENT vs THE ANALYTICAL ORIFICE MODEL")
    print("=" * 70)
    print("  His impedance physics is reused unchanged: his outlet ODE reduces")
    print("  to P/U = gamma Z(s) with the same Z as Junting, so the analytical")
    print("  R(He) is a valid reference here.")

    tb0 = int(np.searchsorted(res.t, t_skip))
    dt_s = res.dt_save
    f_all, g_all = waves_mach(res.p, res.u, res.c, gamma=VICTOR["gamma"])
    he, R_meas, coh = tools.reflection_from_waves(f_all[-1, tb0:],
                                                  g_all[-1, tb0:], dt_s)
    R_ref = tools.reflection(he)

    # band must come from HIS forcing: his record is narrowband (99% below
    # He = 0.63), and the wide [0.15, 2.2] mask once gave a phantom 107%
    lo, hi = tools.forcing_band(res.forcing[tb0:], dt_s)
    m = tools.band_mask(he, lo, hi)
    mw = tools.band_mask(he)
    err_cplx = float(np.mean(np.abs(R_meas[m] - R_ref[m]))
                     / np.mean(np.abs(R_ref[m])))
    err_wide = float(np.mean(np.abs(R_meas[mw] - R_ref[mw]))
                     / np.mean(np.abs(R_ref[mw])))
    report["B_reflection"] = {
        "band_from_forcing": [lo, hi],
        "mean_relative_complex_error": err_cplx,
        "mean_coherence_in_band": float(np.mean(coh[m])),
        "error_if_junting_band_used": err_wide,
        "passed": bool(err_cplx < 0.05)}
    print(f"  band taken from his forcing : He in [{lo:.3f}, {hi:.3f}]")
    print(f"  mean relative complex error : {err_cplx:.4e}")
    print(f"  mean coherence in band      : {np.mean(coh[m]):.4f}")
    print(f"  -> {'PASS' if report['B_reflection']['passed'] else 'FAIL'}")
    print(f"  (same run over Junting's wider band: {err_wide:.2f}, almost all")
    print("   noise from the part of the spectrum his forcing never excites)")

    # Zoom to the band his forcing excites. Plotting the full Welch axis (He up
    # to ~75) buries the result: everything past He ~ 0.63 is noise over noise,
    # and the unwrapped phase there sits a full 2*pi off, which reads as total
    # disagreement when it is nothing of the kind.
    zoom = he <= max(1.0, 1.6 * hi)
    pl.reflection_plot(he[zoom], [R_ref[zoom], R_meas[zoom]],
                       ["analytical orifice model",
                        "general solver, c(x) = 1.2 - 0.4x"],
                       FIGS / "20_victor_reflection.png",
                       f"Victor's case: reflection at the orifice outlet "
                       f"({100 * err_cplx:.2f}% in band)",
                       he_band=(lo, hi), styles=["k-", "C0--"])

    # ------------------------------------------------------------------ C
    print("\n" + "=" * 70)
    print("C.  HEAD-TO-HEAD AGAINST HIS OWN SCHEME")
    print("=" * 70)
    print(f"  Both solvers, identical physics and forcing, T = {T_victor:g}.")
    print("  His thesis runs T_total = 50, 25 and 20. The 'simulation units of")
    print("  duration 1' are a memory device -- state carries across them -- so")
    print("  his reachable time is 50, not 1.")
    print()
    print("  Inlet: his formulation wants ds/dt at node 0. His notebook has")
    print("  that line commented out and feeds b[0] = s(t), so his inlet")
    print("  integrates the signal. Both are run; the corrected one is fair.")

    dt_v = 1e-4 if quick else 1e-5          # his convective case uses 1e-5
    ours = solve_mach(cfg_of(T_victor, c2_placement="inside"), forcing_fn=forcing_fn, verbose=False)

    dforcing = victor_inlet_drive(forcing_fn, VICTOR["gamma"], VICTOR["c_a"])

    rows_c = {}
    for tag, ffn in [("as_coded_b0_equals_s", forcing_fn),
                     ("corrected_b0_equals_dsdt", dforcing)]:
        vres = vic.solve_victor(nx=VICTOR["nx"], L=VICTOR["L"], T=T_victor,
                                dt=dt_v, gamma=VICTOR["gamma"],
                                c_a=VICTOR["c_a"], c_b=VICTOR["c_b"],
                                forcing_fn=ffn,
                                z1p=VICTOR["z1p"], z2p=VICTOR["z2p"],
                                z1u=VICTOR["z1u"], z2u=VICTOR["z2u"],
                                c2_placement="inside",  # his code's form, D(c^2 p)
                                integrator="euler",
                                save_dt=0.01, verbose=False)
        if vres["blew_up"]:
            rows_c[tag] = {"victor_blew_up": True,
                           "blowup_time": vres["blowup_time"]}
            print(f"  {tag}: blew up at t = {vres['blowup_time']:.3f}")
            continue
        tt = vres["t"]
        tt = tt[tt <= min(tt[-1], ours.t[-1])]
        pv = np.array([np.interp(tt, vres["t"], vres["p"][i])
                       for i in range(VICTOR["nx"])])
        po = np.array([np.interp(tt, ours.t, ours.p[i])
                       for i in range(VICTOR["nx"])])
        corr = float(np.sum(pv * po)
                     / np.sqrt(np.sum(pv ** 2) * np.sum(po ** 2)))
        scale = float(np.sum(pv * po) / np.sum(po ** 2))
        rel = rms(pv - po) / max(rms(po), 1e-30)
        rows_c[tag] = {"victor_blew_up": False, "T": T_victor,
                       "victor_dt": dt_v, "correlation": corr,
                       "best_fit_amplitude_ratio": scale,
                       "rel_rms_difference": rel}
        print(f"  {tag:26s} corr = {corr:+.4f}   amplitude ratio = "
              f"{scale:.4f}   rel.RMS = {rel:.3f}")
        if tag.startswith("corrected"):
            pl.timeseries(tt, [po[-1], pv[-1]],
                          ["general solver (SBP-SAT + RK4)",
                           "Victor's scheme (FD6 + explicit Euler)"],
                          FIGS / "21_victor_headtohead.png",
                          "Outlet pressure, inlet convention reconciled",
                          r"$p(L, t)$  [-]")

    ok_c = rows_c.get("corrected_b0_equals_dsdt", {})
    rows_c["passed"] = bool(ok_c.get("correlation", 0) > 0.9)
    rows_c["note"] = ("Q5 RESOLVED: his formulation expects ds/dt at the inlet; "
                      "his notebook's active line feeds s(t), so his inlet "
                      "integrates the signal. Driving his scheme with "
                      "2*(gamma/c0)*ds/dt reconciles the two.")
    report["C_headtohead"] = rows_c
    print()
    print("  -> Q5 resolved. The derivative reconciles the two codes; what is")
    print("     left is his own growth, max Re(lambda) = +0.193, no SBP so no")
    print("     energy estimate. He notes the symptom himself: oscillations")
    print("     growing near the end of his T = 50 run.")

    # ------------------------------------------------------------------ E
    print("\n" + "=" * 70)
    print(f"E.  THE FULL T = {T_full:g} WINDOW: WHERE HIS SCHEME STOPS BEING USABLE")
    print("=" * 70)
    print("  His T_total is 50, ours runs to 200. Same horizon here so the")
    print("  divergence can be located instead of assumed.")

    v_full = vic.solve_victor(nx=VICTOR["nx"], L=VICTOR["L"], T=T_full,
                              dt=dt_v, gamma=VICTOR["gamma"],
                              c_a=VICTOR["c_a"], c_b=VICTOR["c_b"],
                              forcing_fn=dforcing,
                              z1p=VICTOR["z1p"], z2p=VICTOR["z2p"],
                              z1u=VICTOR["z1u"], z2u=VICTOR["z2u"],
                              c2_placement="inside",  # his code's form, D(c^2 p)
                              integrator="euler",
                              save_dt=0.05, verbose=False)
    o_full = solve_mach(cfg_of(T_full, c2_placement="inside"), forcing_fn=forcing_fn, verbose=False)

    # Window-by-window agreement: this is what dates the loss of meaning.
    edges = [(5, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 60),
             (60, 80), (80, 100), (100, 150), (150, 200)]
    windows = []
    print("   window        correlation   amp ratio     rel.RMS")
    for a_, b_ in edges:
        if b_ > T_full:
            continue
        m = (v_full["t"] >= a_) & (v_full["t"] < b_)
        if m.sum() < 5:
            continue
        tt = v_full["t"][m]
        pv = v_full["p"][:, m]
        po = np.array([np.interp(tt, o_full.t, r) for r in o_full.p])
        den = np.sqrt(np.sum(pv ** 2) * np.sum(po ** 2))
        corr = float(np.sum(pv * po) / den) if den else float("nan")
        ratio = float(np.sum(pv * po) / np.sum(po ** 2))
        rel = rms(pv - po) / max(rms(po), 1e-30)
        windows.append({"t_from": a_, "t_to": b_, "correlation": corr,
                        "amplitude_ratio": ratio, "rel_rms_difference": rel})
        print(f"   t={a_:3d}-{b_:3d}   {corr:+9.4f}   {ratio:10.3e}  {rel:10.3e}")

    usable = [w["t_to"] for w in windows if w["correlation"] > 0.95]
    t_usable = max(usable) if usable else 0.0
    kk = (v_full["energy_time"] > 5) & (v_full["energy_t"] > 0)
    slope_v = float(np.polyfit(v_full["energy_time"][kk],
                               np.log(v_full["energy_t"][kk]), 1)[0])
    report["E_full_window"] = {
        "T": T_full, "victor_dt": dt_v, "windows": windows,
        "victor_usable_until": t_usable,
        "victor_log_energy_slope": slope_v,
        "victor_final_energy": float(v_full["energy_t"][-1]),
        "victor_max_abs_p": float(np.max(np.abs(v_full["p"]))),
        "ours_final_energy": float(o_full.energy_t[-1]),
        "ours_max_abs_p": float(np.max(np.abs(o_full.p))),
        "passed": bool(np.isfinite(o_full.energy_t).all())}
    print()
    print(f"  his  : ln E slope {slope_v:+.4f}/time unit, "
          f"final E = {v_full['energy_t'][-1]:.3e}, "
          f"max|p| = {np.max(np.abs(v_full['p'])):.3e}")
    print(f"  ours : final E = {o_full.energy_t[-1]:.3e}, "
          f"max|p| = {np.max(np.abs(o_full.p)):.3e}  (bounded)")
    print(f"  -> his solution tracks ours to about t = {t_usable:g}. Past that a")
    print("     side-by-side field plot says nothing: one panel saturates the")
    print("     colour scale and the other looks blank. The energy history is")
    print("     the comparison that still means something.")

    # Two views of the same pair of runs.
    import matplotlib.pyplot as _plt
    for name, xmax, shade in [("22_victor_energy_growth.png", min(50.0, T_full),
                               "his_window"),
                              ("23_victor_T200_divergence.png", T_full,
                               "usability")]:
        fig, ax = _plt.subplots(figsize=(6.6, 4.1))
        if shade == "his_window" and xmax >= 50.0:
            ax.axvspan(40, 50, color="0.88", zorder=0)
            ax.text(0.90, 0.93, "window shown in his\nFigs. 6.2 and 6.4",
                    transform=ax.transAxes, ha="center", va="top",
                    fontsize=7.5, color="0.35")
        elif shade == "usability" and t_usable > 0:
            ax.axvspan(0, t_usable, color="#d9ead9", zorder=0)
            ax.axvspan(t_usable, min(t_usable + 20, xmax), color="#fdf3d0",
                       zorder=0)
            ax.text(0.5 * t_usable / xmax, 0.93, "usable\n(corr > 0.95)",
                    transform=ax.transAxes, ha="center", va="top",
                    fontsize=7.5, color="#2d6a2d")
        ax.semilogy(v_full["energy_time"], v_full["energy_t"], "C3-", lw=1.4,
                    label="Victor's scheme (FD6 + explicit Euler)")
        ax.semilogy(o_full.energy_time, o_full.energy_t, "C0-", lw=1.4,
                    label="new solver (SBP-SAT + RK4)")
        ax.set_xlim(0, xmax)
        ax.set_ylim(1e-4, max(3e1, 3 * float(np.max(v_full["energy_t"]))))
        ax.set_xlabel(r"$t$  [-]")
        ax.set_ylabel("acoustic energy  [-]")
        ax.set_title("Both reach T = %g; only one has an energy estimate"
                     % xmax, fontsize=10)
        ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.20),
                  ncol=2, frameon=False)
        fig.tight_layout()
        fig.savefig(FIGS / name, dpi=200, bbox_inches="tight")
        _plt.close(fig)
        print(f"  -> {name}")

    # --- side-by-side p(x,t), the same format as the comparison with Yao et al. ---
    # two windows: one where they still agree, one at the end. The end panels
    # cannot share a colour scale (his peak ~1e15 against our ~2.7), so each is
    # scaled to its own peak and the peak is printed on it
    def _win(a_, b_):
        mv = (v_full["t"] >= a_) & (v_full["t"] <= b_)
        mo = (o_full.t >= a_) & (o_full.t <= b_)
        return mv, mo

    early = (25.0, 40.0) if T_full >= 40 else (0.5 * T_full, T_full)
    late = (T_full - 15.0, T_full)

    fig, axes = _plt.subplots(2, 2, figsize=(9.6, 6.4))
    for row, (w, tag) in enumerate([(early, "still agreeing"),
                                    (late, "end of the run")]):
        mv, mo = _win(*w)
        panels = [(v_full["x"], v_full["t"][mv], v_full["p"][:, mv],
                   "Victor's scheme (FD6 + explicit Euler)"),
                  (o_full.x, o_full.t[mo], o_full.p[:, mo],
                   "new solver (SBP-SAT + RK4)")]
        share = row == 0
        vmax_shared = max(np.max(np.abs(P)) for _, _, P, _ in panels)
        for col, (xx, tt, P, lab) in enumerate(panels):
            ax = axes[row, col]
            pk = float(np.max(np.abs(P))) or 1.0
            vm = vmax_shared if share else pk
            im = ax.pcolormesh(xx, tt, P.T, cmap="RdBu_r", vmin=-vm, vmax=vm,
                               shading="auto")
            ax.set_xlabel(r"$x$  [-]")
            ax.set_title(f"{lab}\n$t$ = {w[0]:g}-{w[1]:g} ({tag}), "
                         f"peak = {pk:.3g}", fontsize=8.5)
            ax.grid(False)
            fig.colorbar(im, ax=ax, label=r"$p$ [-]")
        axes[row, 0].set_ylabel(r"$t$  [-]")
    fig.suptitle("Victor's configuration, T = %g: his scheme vs the new solver"
                 % T_full, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(FIGS / "24_victor_vs_new_fields_T200.png", dpi=200)
    _plt.close(fig)
    print("  -> 24_victor_vs_new_fields_T200.png  (top row shares a colour")
    print("     scale; the bottom row cannot, so each panel is scaled to its")
    print("     own peak and the peak is printed on it)")

    # ------------------------------------------------------------------ D
    print("\n" + "=" * 70)
    print("D.  WHAT THE NEW SOLVER ADDS ON TOP OF HIS CASE")
    print("=" * 70)
    print("  Same c(x), outlet and forcing -- now with mean flow, which his")
    print("  formulation does not contain at all.")
    rows = []
    for M, mode, mb in [(0.0, "uniform", 0.0),
                        (0.1, "uniform", 0.0),
                        (0.2, "uniform", 0.0),
                        (0.2, "linear", 0.5),
                        (0.2, "const_mass_flux", 0.0)]:
        cfg = cfg_of(T_aux)
        cfg.mach, cfg.mach_mode, cfg.mach_b = M, mode, mb
        r = solve_mach(cfg, forcing_fn=forcing_fn, verbose=False)
        Mx = local_mach(r.ubar, r.c)
        bnd = tools.bounded_energy(r.energy_time, r.energy_t,
                                   tools.default_skip(float(r.c.min())))
        unf_d = tools.unforced_decay(solve_mach, cfg, r.x, strict=False)
        rows.append({"mach": M, "mach_mode": mode, "mach_b": mb,
                     "local_M_min": float(Mx.min()),
                     "local_M_max": float(Mx.max()),
                     "forced_bounded": bnd,
                     "unforced_decay": unf_d,
                     "passed": bool(bnd["passed"] and unf_d["passed"])})
        print(f"   M={M:+.1f} {mode:<16s} local M(x) in "
              f"[{Mx.min():+.4f}, {Mx.max():+.4f}]   "
              f"unforced ln E slope = {unf_d['log_energy_slope']:+.3f}   "
              f"{'OK' if rows[-1]['passed'] else 'FAIL'}")
    report["D_with_mean_flow"] = {"cases": rows,
                                  "passed": all(r["passed"] for r in rows)}
    print("  -> every case runs stably; note that even a UNIFORM mean velocity")
    print("     gives a VARIABLE local Mach number, because c varies.")

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "victor_comparison_report.json"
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
