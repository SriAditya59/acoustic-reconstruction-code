"""
python acoustic_solver/runs/run_main_new_case.py 
New solver on the case neither predecessor has: variable c(x) = 1.2 - 0.4x
and non-zero Mach, T = 200, both outlets.

anechoic  R_out = 0, so whatever |R| is left is the discretisation error of
          the boundary treatment, the floor no reconstruction method can go
          below.
impedance the orifice fit of Yao et al. Measured R(He) is compared with the model,
          though with mean flow and dc/dx the two are not expected to match:
          the duct itself is now partly reflective.

Both runs give a pressure field, an energy history and the measured R.
Stability: bounded energy on the forced run, plus the unforced pulse (strict
for anechoic, bounded-and-contracting for impedance, which stores energy in
its own filter state).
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
from acoustic_solver.src.forcing_plotting import broadband_forcing, ForcingInterpolator
from acoustic_solver.src import forcing_plotting as pl
from acoustic_solver.src import core_tools as tools

RESULTS = ROOT / "results" / "acoustic_solver" / "self_verification" / "main_new_case"
FIGS = RESULTS / "figures"


def main(quick: bool = False):
    FIGS.mkdir(parents=True, exist_ok=True)
    report = {}

    T = 50.0 if quick else 200.0
    NX, MACH = 51, 0.2

    fn = ForcingInterpolator(*broadband_forcing(T, amplitude=0.1, seed=2026))

    def cfg_of(outlet, T_run=T):
        return MachConfig(nx=NX, T=T_run, cfl=0.2, save_dt=0.005,
                          c_profile="linear", c_a=1.2, c_b=-0.4,
                          c2_placement="inside", mach=MACH,
                          mach_mode="uniform", outlet=outlet, amplitude=0.1)

    print("=" * 70)
    print(f"NEW CASE: c(x) = 1.2 - 0.4x,  M = {MACH} (uniform),  T = {T:g}")
    print("=" * 70)

    R_curves, labels = [], []
    he_ref = None

    for outlet, strict, tag in [("anechoic", True, "anechoic"),
                                ("impedance", False, "impedance")]:
        print("\n" + "-" * 70)
        print(f"OUTLET = {outlet.upper()}")
        print("-" * 70)
        cfg = cfg_of(outlet)
        res = solve_mach(cfg, forcing_fn=fn, verbose=True)
        dt = res.dt_save
        Mx = local_mach(res.ubar, res.c)

        # --- stability -------------------------------------------------
        t_skip = tools.default_skip(c_min=float(res.c.min()), L=cfg.L)
        bounded = tools.bounded_energy(res.energy_time, res.energy_t, t_skip)
        growth = tools.energy_growth_rate(res.energy_time, res.energy_t, t_skip)
        unf = tools.unforced_decay(solve_mach, cfg_of(outlet, 40.0), res.x,
                                   strict=strict)

        print(f"  c(x) in [{res.c.min():.3f}, {res.c.max():.3f}],  "
              f"local M(x) in [{Mx.min():.4f}, {Mx.max():.4f}]")
        print(f"  energy finite                 : {bounded['finite']}")
        print(f"  mean E, 2nd half / 1st half   : {bounded['ratio']:.4f}")
        print(f"  ln E slope, steady window     : {growth:+.3e} / time unit")
        print(f"  unforced pulse ln E slope     : "
              f"{unf['log_energy_slope']:+.4f} / time unit "
              f"({'strict' if strict else 'bounded'})")
        print(f"  unforced E_final / E_initial  : "
              f"{unf['E_final'] / max(unf['E_initial'], 1e-300):.3e}")

        # --- reflection at the outlet ----------------------------------
        t0 = int(np.searchsorted(res.t, t_skip))
        f_all, g_all = waves_mach(res.p, res.u, res.c, gamma=cfg.gamma)
        he, R, coh = tools.reflection_from_waves(f_all[-1, t0:],
                                                 g_all[-1, t0:], dt)
        m = tools.band_mask(he)
        absR = float(np.mean(np.abs(R[m])))
        print(f"  mean |R| in band              : {absR:.4e}")
        print(f"  mean coherence in band        : {np.mean(coh[m]):.4f}")

        entry = {"outlet": outlet, "T": T, "nx": NX, "mach": MACH,
                 "local_M_min": float(Mx.min()), "local_M_max": float(Mx.max()),
                 "steady_window_from": t_skip,
                 "log_energy_slope_steady_window": growth,
                 "bounded_energy": bounded, "unforced_decay": unf,
                 "mean_abs_R_in_band": absR,
                 "mean_coherence_in_band": float(np.mean(coh[m]))}

        if outlet == "anechoic":
            # A perfect absorber: what is left is the boundary-treatment error.
            entry["passed"] = bool(bounded["passed"] and unf["passed"]
                                   and absR < 0.05)
        else:
            # No analytical reference here -- mean flow and dc/dx both change
            # what the duct does -- so we only record the deviation.
            R_model = tools.reflection(he)
            dev = float(np.mean(np.abs(R[m] - R_model[m]))
                        / np.mean(np.abs(R_model[m])))
            entry["deviation_from_no_flow_model"] = dev
            entry["passed"] = bool(bounded["passed"] and unf["passed"])
            print(f"  deviation from no-flow model  : {dev:.4f}")
        report[f"{tag}_outlet"] = entry
        print(f"  -> {'PASS' if entry['passed'] else 'FAIL'}")

        # --- figures ---------------------------------------------------
        keep = res.energy_time >= t_skip
        pl.timeseries(res.energy_time[keep], [res.energy_t[keep]],
                      ["acoustic energy"],
                      FIGS / f"01_main_energy_{outlet}.png",
                      f"Energy history, {outlet} outlet (c(x), M = {MACH})",
                      r"$E(t)$  [-]")

        # Pressure field over the last 15 time units, for BOTH outlets.
        win = (res.t > res.t[-1] - 15) & (res.t <= res.t[-1])
        pl.xt_field(res.x, res.t[win], res.p[:, win],
                    rf"Pressure field $p(x,t)$, {outlet} outlet",
                    r"$p$ [-]",
                    FIGS / f"02_main_pressure_field_{outlet}.png")

        if he_ref is None:
            he_ref = he
        R_curves.append(np.interp(he_ref, he, R.real)
                        + 1j * np.interp(he_ref, he, R.imag))
        labels.append(f"measured, {outlet} outlet")

    # Both measured curves plus the no-flow analytical model, on one axis.
    R_curves.append(tools.reflection(he_ref))
    labels.append("analytical orifice model (no flow, c = 1)")
    sel = he_ref <= 3.0
    pl.reflection_plot(he_ref[sel], [R[sel] for R in R_curves], labels,
                       FIGS / "03_main_reflection.png",
                       "Outlet reflection, new case: variable c(x) and mean flow",
                       styles=["C0-", "C2--", "k:"])

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "main_new_case_report.json"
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
