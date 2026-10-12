"""
python solver_new/comparisons/vs_victor/code/compare_field_plots.py 
p(x,t) and u(x,t) side by side, reference solver against the new one.

    1  Junting's case   c = 1, M = 0, orifice outlet.
                        her solver | new solver
    2  Victor's case    c(x) = 1.2 - 0.4x, M = 0, orifice, his forcing.
                        his scheme (FD6 + Euler) | new solver
    3  the new case     variable c AND variable M(x), which neither
                        predecessor can run. Shown alone, p and u.

Victor's scheme is driven with 2 (gamma/c0) ds/dt, the convention his
formulation expects. His notebook has that scaling commented out and
feeds s(t) instead, which makes his inlet integrate the signal.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

_T0 = time.time()
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from common.src.provenance import write_provenance
from solver_new.comparisons.vs_junting.code.junting_reference import SolverConfig, solve
from solver_new.src.acoustic_solver_variable_c_mach import (MachConfig, solve_mach,
                                                 local_mach)
from common.src.forcing_plotting import broadband_forcing, ForcingInterpolator
from solver_new.comparisons.vs_victor.code import victor_reference as vic

RESULTS = ROOT / "solver_new" / "comparisons" / "vs_victor" / "results" / "victor_case" / "field_plots"
FIGS = RESULTS / "figures"

VICTOR = dict(L=1.0, nx=51, gamma=1.4, c_a=1.2, c_b=-0.4,
              z1p=3.464, z2p=32.78, z1u=7.588, z2u=-0.5931)

rms = lambda a: float(np.sqrt(np.mean(np.asarray(a) ** 2)))


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def load_victor_forcing(T):
    """His broadband record (registry key victor_wave600); missing means an error."""
    for name in ("wave_forcing600_1.csv", "wave_forcing600 1.csv"):
        path = ROOT / "references" / "forcing" / name
        if path.exists():
            raw = np.loadtxt(path, delimiter=",", skiprows=1, usecols=(0, 1))
            t_gen, s_gen = raw[:, 0], raw[:, 1]
            keep = t_gen <= T + 1.0
            if keep.sum() > 10:
                t_gen, s_gen = t_gen[keep], s_gen[keep]
            print(f"  forcing: {path.name} ({len(t_gen)} samples)")
            return ForcingInterpolator(t_gen, s_gen), True
    # no synthetic stand-in: it would be a forcing outside the registry
    raise FileNotFoundError("references/forcing/wave_forcing600_1.csv (registry key "
                            "victor_wave600) is missing")


def on_grid(field, t_src, t_dst):
    """Resample an (nx, nt) field onto another time axis, row by row.

    Different solvers pick different dt, so their saved time levels do not line
    up; comparing by index would compare different instants.
    """
    return np.array([np.interp(t_dst, t_src, row) for row in field])


def compare_panels(x, t, ref, new, labels, title, sym, path, cmap="RdBu_r",
                   shared_scale=True):
    """Three panels: reference, new solver, and their difference.

    shared_scale=True is the honest default -- one colour scale, so amplitude
    differences are visible.  Set it False when the two codes are known to
    differ by an overall factor (Victor, Q5): each panel then gets its own
    scale so the STRUCTURE can still be compared, and the third panel shows
    the difference of the two fields after normalising each by its own peak.
    """
    a_ref = np.max(np.abs(ref)) or 1.0
    a_new = np.max(np.abs(new)) or 1.0

    if shared_scale:
        v_ref = v_new = max(a_ref, a_new)
        diff = new - ref
        diff_label = "difference (new - ref)"
    else:
        v_ref, v_new = a_ref, a_new
        diff = new / a_new - ref / a_ref
        diff_label = "difference of normalised fields"
        labels = [f"{labels[0]}\npeak = {a_ref:.3g}",
                  f"{labels[1]}\npeak = {a_new:.3g}"]
    dmax = np.max(np.abs(diff)) or 1.0

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.6), sharey=True)
    for ax, F, lab, vm, cm, cl in [
            (axes[0], ref, labels[0], v_ref, cmap, sym),
            (axes[1], new, labels[1], v_new, cmap, sym),
            (axes[2], diff, diff_label, dmax, "PuOr_r",
             sym if shared_scale else "normalised [-]")]:
        im = ax.pcolormesh(x, t, F.T, cmap=cm, vmin=-vm, vmax=vm,
                           shading="auto")
        ax.set_xlabel(r"$x$  [-]")
        ax.set_title(lab, fontsize=9)
        ax.grid(False)
        fig.colorbar(im, ax=ax, label=cl)
    axes[0].set_ylabel(r"$t$  [-]")
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path)
    plt.close(fig)
    print(f"    -> {path.name}")


def single_panels(x, t, p, u, title, path):
    """Pressure and velocity of one run, side by side."""
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.6), sharey=True)
    for ax, F, sym, lab in [(axes[0], p, r"$p$ [-]", r"pressure $p(x,t)$"),
                            (axes[1], u, r"$u$ [-]", r"velocity $u(x,t)$")]:
        vm = np.max(np.abs(F))
        im = ax.pcolormesh(x, t, F.T, cmap="RdBu_r", vmin=-vm, vmax=vm,
                           shading="auto")
        ax.set_xlabel(r"$x$  [-]")
        ax.set_title(lab, fontsize=9)
        ax.grid(False)
        fig.colorbar(im, ax=ax, label=sym)
    axes[0].set_ylabel(r"$t$  [-]")
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path)
    plt.close(fig)
    print(f"    -> {path.name}")


def metrics(ref, new):
    """Correlation, best-fit amplitude ratio and relative RMS difference."""
    denom = np.sqrt(np.sum(ref ** 2) * np.sum(new ** 2))
    return {"correlation": float(np.sum(ref * new) / denom) if denom else np.nan,
            "amplitude_ratio": float(np.sum(ref * new) / np.sum(new ** 2)),
            "rel_rms_difference": rms(new - ref) / max(rms(ref), 1e-30)}


def report_case(name, x, t, ref_p, new_p, ref_u, new_u, labels, title,
                stem, rep, caveat=None, shared_scale=True):
    """Plot p and u for one comparison case and record the metrics."""
    compare_panels(x, t, ref_p, new_p, labels,
                   f"{title} -- pressure", r"$p$ [-]",
                   FIGS / f"{stem}_pressure.png", shared_scale=shared_scale)
    compare_panels(x, t, ref_u, new_u, labels,
                   f"{title} -- velocity", r"$u$ [-]",
                   FIGS / f"{stem}_velocity.png", shared_scale=shared_scale)
    rep[name] = {"pressure": metrics(ref_p, new_p),
                 "velocity": metrics(ref_u, new_u),
                 "window": [float(t[0]), float(t[-1])]}
    if caveat:
        rep[name]["caveat"] = caveat
    mp, mu = rep[name]["pressure"], rep[name]["velocity"]
    print(f"    p: corr = {mp['correlation']:+.4f}, "
          f"rel.rms diff = {mp['rel_rms_difference']:.3e}")
    print(f"    u: corr = {mu['correlation']:+.4f}, "
          f"rel.rms diff = {mu['rel_rms_difference']:.3e}")


# ---------------------------------------------------------------------------
def main(quick=False, outlet="impedance", window=15.0):
    FIGS.mkdir(parents=True, exist_ok=True)
    rep = {"outlet": outlet}
    T = 40.0 if quick else 200.0

    # ==================================================== 1. JUNTING'S CASE
    print("=" * 70)
    print(f"1.  JUNTING'S CASE: c = 1, M = 0, {outlet} outlet, T = {T:g}")
    print("=" * 70)
    print("    Both codes drive f(0) = s(t), so these are directly comparable.")
    cfg_j = SolverConfig(nx=51, T=T, cfl=0.2, save_dt=0.005, outlet=outlet,
                         amplitude=0.1)
    fn_j = ForcingInterpolator(*broadband_forcing(cfg_j.T, he_cut=cfg_j.he_cut,
                                                  amplitude=cfg_j.amplitude,
                                                  seed=cfg_j.seed))
    r_ref = solve(cfg_j, forcing_fn=fn_j, verbose=True)

    cfg_jm = MachConfig(nx=51, T=T, cfl=0.2, save_dt=0.005, outlet=outlet,
                        c_profile="constant", c0=1.0, mach=0.0,
                        mach_mode="uniform", amplitude=0.1)
    r_new = solve_mach(cfg_jm, forcing_fn=fn_j, verbose=True)

    # last `window` time units, on the reference solver's time axis
    sel = r_ref.t >= (r_ref.t[-1] - window)
    tw = r_ref.t[sel]
    report_case("junting_case", r_ref.x, tw,
                r_ref.p[:, sel], on_grid(r_new.p, r_new.t, tw),
                r_ref.u[:, sel], on_grid(r_new.u, r_new.t, tw),
                ["Junting reference solver", "new solver (variable c, mean flow)"],
                f"Junting's case: c = 1, M = 0, {outlet} outlet",
                "40_junting_vs_new", rep)

    # ===================================================== 2. VICTOR'S CASE
    T_v = 20.0                      # his own T_total for the EKF comparison
    dt_v = 1e-4 if quick else 1e-5  # his convective case uses 1e-5
    print("\n" + "=" * 70)
    print(f"2.  VICTOR'S CASE: c(x) = 1.2 - 0.4x, M = 0, orifice, T = {T_v:g}")
    print("=" * 70)
    # Load for the LONGEST horizon used below (the T = 200 run further down),
    # not just T_v: the interpolator clips past the end of the record, so a
    # short load would freeze the forcing at a constant and drive a DC state.
    fn_v, is_real = load_victor_forcing(max(T_v, T))
    rep["used_victor_forcing_file"] = is_real

    # His formulation wants ds/dt at the inlet; his notebook's active line
    # feeds s(t) instead, so his inlet integrates the signal (Q5, resolved).
    # The one-sided closure at node 0 halves the drive, hence the factor 2.
    from scipy.interpolate import CubicSpline
    _sp = CubicSpline(fn_v.t, fn_v.s).derivative()
    _lo, _hi = fn_v.t[0], fn_v.t[-1]

    def fn_v_corrected(t):
        return 2.0 * (VICTOR["gamma"] / VICTOR["c_a"]) * _sp(
            np.clip(np.asarray(t, float), _lo, _hi))

    vres = vic.solve_victor(nx=VICTOR["nx"], L=VICTOR["L"], T=T_v, dt=dt_v,
                            gamma=VICTOR["gamma"], c_a=VICTOR["c_a"],
                            c_b=VICTOR["c_b"], forcing_fn=fn_v_corrected,
                            z1p=VICTOR["z1p"], z2p=VICTOR["z2p"],
                            z1u=VICTOR["z1u"], z2u=VICTOR["z2u"],
                            c2_placement="inside", integrator="euler",
                            save_dt=0.01, verbose=True)

    cfg_v = MachConfig(L=VICTOR["L"], nx=VICTOR["nx"], gamma=VICTOR["gamma"],
                       c_profile="linear", c_a=VICTOR["c_a"], c_b=VICTOR["c_b"],
                       c2_placement="inside", mach=0.0, mach_mode="uniform",
                       T=T_v, cfl=0.2, save_dt=0.005, outlet="impedance",
                       z1p=VICTOR["z1p"], z2p=VICTOR["z2p"],
                       z1u=VICTOR["z1u"], z2u=VICTOR["z2u"])
    r_vnew = solve_mach(cfg_v, forcing_fn=fn_v, verbose=True)

    if vres["blew_up"]:
        print(f"    his scheme blew up at t = {vres['blowup_time']:.4f}")
        rep["victor_case"] = {"victor_blew_up": True,
                              "blowup_time": vres["blowup_time"]}
    else:
        tv = vres["t"][vres["t"] <= min(vres["t"][-1], r_vnew.t[-1])]
        report_case("victor_case", vres["x"], tv,
                    on_grid(vres["p"], vres["t"], tv),
                    on_grid(r_vnew.p, r_vnew.t, tv),
                    on_grid(vres["u"], vres["t"], tv),
                    on_grid(r_vnew.u, r_vnew.t, tv),
                    ["Victor's scheme (FD6 + explicit Euler)",
                     "new solver (SBP-SAT + RK4)"],
                    "Victor's case: c(x) = 1.2 - 0.4x, M = 0 "
                    "(inlet convention reconciled, Q5)",
                    "41_victor_vs_new", rep,
                    caveat="His scheme driven with 2*(gamma/c0)*ds/dt, the "
                           "convention his formulation expects (Q5 resolved). "
                           "Residual difference is his own growth: max "
                           "Re(lambda) = +0.193, no discrete energy estimate.",
                    shared_scale=True)
        print("    Residual difference is his growth, not a convention issue.")

    # The new solver is not limited to his window -- same configuration, T long.
    print(f"\n    ...and the same configuration carried to T = {T:g}, which his")
    print("    scheme cannot reach (explicit Euler is unconditionally unstable).")
    cfg_vl = MachConfig(L=VICTOR["L"], nx=VICTOR["nx"], gamma=VICTOR["gamma"],
                        c_profile="linear", c_a=VICTOR["c_a"],
                        c_b=VICTOR["c_b"], c2_placement="inside", mach=0.0,
                        mach_mode="uniform", T=T, cfl=0.2, save_dt=0.005,
                        outlet="impedance", z1p=VICTOR["z1p"],
                        z2p=VICTOR["z2p"], z1u=VICTOR["z1u"],
                        z2u=VICTOR["z2u"])
    r_vl = solve_mach(cfg_vl, forcing_fn=fn_v, verbose=True)
    sel_l = r_vl.t >= (r_vl.t[-1] - window)
    single_panels(r_vl.x, r_vl.t[sel_l], r_vl.p[:, sel_l], r_vl.u[:, sel_l],
                  f"Victor's configuration on the new solver, T = {T:g} "
                  "(his scheme is no longer meaningful past t = 40)",
                  FIGS / "42_victor_config_new_solver_long.png")
    rep["victor_config_long_run"] = {
        "T": T, "energy_finite": bool(np.isfinite(r_vl.energy_t).all())}

    # ====================================================== 3. THE NEW CASE
    print("\n" + "=" * 70)
    print("3.  THE NEW CASE: variable c(x) AND variable M(x)")
    print("=" * 70)
    print("    Neither predecessor can run this, so there is nothing to")
    print("    compare against -- that is the point.")
    cfg_n = MachConfig(nx=51, T=T, cfl=0.2, save_dt=0.005, outlet=outlet,
                       c_profile="linear", c_a=1.2, c_b=-0.4,
                       c2_placement="inside", mach=0.2, mach_mode="linear",
                       mach_b=0.5, amplitude=0.1)
    fn_n = ForcingInterpolator(*broadband_forcing(T, amplitude=0.1, seed=2026))
    r_n = solve_mach(cfg_n, forcing_fn=fn_n, verbose=True)
    Mx = local_mach(r_n.ubar, r_n.c)
    sel_n = r_n.t >= (r_n.t[-1] - window)
    single_panels(r_n.x, r_n.t[sel_n], r_n.p[:, sel_n], r_n.u[:, sel_n],
                  rf"New solver: $c(x) = 1.2 - 0.4x$,  "
                  rf"$M(x) \in [{Mx.min():.2f}, {Mx.max():.2f}]$, "
                  f"{outlet} outlet",
                  FIGS / "43_new_case_variable_c_and_mach.png")
    rep["new_case"] = {"c_min": float(r_n.c.min()), "c_max": float(r_n.c.max()),
                       "local_M_min": float(Mx.min()),
                       "local_M_max": float(Mx.max()),
                       "energy_finite": bool(np.isfinite(r_n.energy_t).all())}
    print(f"    c(x) in [{r_n.c.min():.3f}, {r_n.c.max():.3f}], "
          f"local M(x) in [{Mx.min():.3f}, {Mx.max():.3f}]")

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "field_comparison_report.json"
    out.write_text(json.dumps(rep, indent=2))
    write_provenance(RESULTS, sys.argv, t_start=_T0)
    print("\n" + "=" * 70)
    print(f"report  -> {out}")
    print(f"figures -> {FIGS}")
    print("=" * 70)
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true",
                    help="short run (T = 40, coarser Victor dt)")
    ap.add_argument("--outlet", choices=["anechoic", "impedance"],
                    default="impedance")
    ap.add_argument("--window", type=float, default=15.0,
                    help="how many final time units to plot")
    a = ap.parse_args()
    main(quick=a.quick, outlet=a.outlet, window=a.window)
