"""Barrero's convective scheme against this solver at his M = 0.15 (the comparison of report
Sec. 4.7, there at M = 0).

    python predecessor_benchmarks/solver_vs_victor/compare_victor_convective.py

His duct c = 1.2 - 0.4x, his mean flow (constant velocity M = 0.15; mach_mode "uniform" of
this solver is the same), his orifice outlet, N = 51, his forcing record victor_wave600.
His scheme: victor_convective_reference.py (explicit Euler, dt = 1e-5). As at M = 0, his inlet
row is a condition on the time derivative of the boundary state, so it is driven with
2 (gamma/c0) ds/dt (compare_victor_reference.victor_inlet_drive); the run as coded
(b[0] = s) is recorded too, for t <= 20.

Recorded, for the whole field (all nodes, his saved instants; ours interpolated to them):
correlation, amplitude ratio his/ours (least-squares, sum(p_his p_ours) / sum(p_ours^2)) and
relative RMS difference rms(his - ours) / rms(ours), for p in the windows 5-10, ..., 50-60 and
for u in the same windows and over the whole run; the run to t = 200, energy (the norm of
victor_reference.py, 0.5 sum(p^2/gamma + gamma u^2/c^2) dx, for both) and peak |p|; the
largest real part of the eigenvalues of his semi-discrete operator (growth rate of -A) and
of this solver's.

Writes victor_convective_case/{report.json, PROVENANCE.json} next to this file and the
t <= 20 fields for the figure to results/data/fields/solver_victor_convective_t20.npz.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig, build_operator, solve_mach
from acoustic_solver.src.forcing_plotting import ForcingInterpolator
from acoustic_solver.src.forcing_registry import record
from env.tools.provenance import git_state, write_provenance
from predecessor_benchmarks.solver_vs_victor import victor_convective_reference as vc
from predecessor_benchmarks.solver_vs_victor.compare_victor_reference import VICTOR, victor_inlet_drive

OUT = Path(__file__).resolve().parent / "victor_convective_case"
FIELDS = ROOT / "results" / "data" / "fields" / "solver_victor_convective_t20.npz"
MACH = 0.15
DT = 1e-5
T_LONG = 200.0
T_MAP = 20.0
SAVE_DT = 0.005
WINDOWS = ((5, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 60))
ZKEYS = ("z1p", "z2p", "z1u", "z2u")


def rms(a):
    return float(np.sqrt(np.mean(np.asarray(a) ** 2)))


def metrics(his, ours):
    """Whole-field agreement of two (nx, nt) arrays on the same instants."""
    den = np.sqrt(np.sum(his ** 2) * np.sum(ours ** 2))
    return dict(correlation=float(np.sum(his * ours) / den) if den else None,
                amplitude_ratio=float(np.sum(his * ours) / np.sum(ours ** 2)),
                rel_rms_difference=rms(his - ours) / max(rms(ours), 1e-300),
                max_abs_his=float(np.max(np.abs(his))), max_abs_ours=float(np.max(np.abs(ours))))


def on(t, res_t, field):
    return np.array([np.interp(t, res_t, r) for r in field])


def his_norm(p, u, c, dx, gamma):
    return float(0.5 * (np.sum(p ** 2 / gamma) + np.sum(gamma * u ** 2 / c ** 2)) * dx)


def eig_his(mach):
    A = vc.build_victor_convective_A(nx=VICTOR["nx"], L=VICTOR["L"], gamma=VICTOR["gamma"], mach=mach,
                                     c_a=VICTOR["c_a"], c_b=VICTOR["c_b"], **{k: VICTOR[k] for k in ZKEYS})[0]
    lam = -np.linalg.eigvals(A)                       # dQ/dt = -A Q
    euler = np.log(np.abs(1.0 + DT * lam)) / DT       # per time unit, one Euler step of dt
    return dict(max_real_part=float(np.max(lam.real)), n_modes=int(lam.size),
                n_unstable_modes=int(np.sum(lam.real > 1e-12)),
                max_growth_with_euler_dt=float(np.max(euler)))


def eig_ours(mach):
    lam = np.linalg.eigvals(build_operator(cfg(1.0, mach)).matrix())
    return dict(max_real_part=float(np.max(lam.real)), n_modes=int(lam.size),
                n_unstable_modes=int(np.sum(lam.real > 1e-12)))


def cfg(T, mach=MACH):
    return MachConfig(L=VICTOR["L"], nx=VICTOR["nx"], gamma=VICTOR["gamma"], c_profile="linear",
                      c_a=VICTOR["c_a"], c_b=VICTOR["c_b"], mach=mach, mach_mode="uniform", T=T,
                      cfl=0.2, save_dt=SAVE_DT, outlet="impedance", **{k: VICTOR[k] for k in ZKEYS})


def his(T, forcing_fn):
    return vc.solve_victor_convective(nx=VICTOR["nx"], L=VICTOR["L"], T=T, dt=DT, gamma=VICTOR["gamma"],
                                      mach=MACH, c_a=VICTOR["c_a"], c_b=VICTOR["c_b"], forcing_fn=forcing_fn,
                                      save_dt=SAVE_DT, verbose=True, **{k: VICTOR[k] for k in ZKEYS})


def main():
    t0, git0 = time.time(), git_state()
    gamma = VICTOR["gamma"]
    tg, sg = record("victor_wave600", T_LONG)
    fn = ForcingInterpolator(tg, sg)
    drive = victor_inlet_drive(fn, gamma, VICTOR["c_a"])

    ours = solve_mach(cfg(T_LONG), forcing_fn=fn, verbose=False)
    rv = his(T_LONG, drive)
    tv = rv["t"]
    po, uo = on(tv, ours.t, ours.p), on(tv, ours.t, ours.u)
    print("his run: blew up %s, %.0f s" % (rv["blew_up"], time.time() - t0), flush=True)

    def window(a, b):
        m = (tv >= a) & (tv < b)
        if m.sum() < 5:
            return None
        return dict(t_from=a, t_to=b, p=metrics(rv["p"][:, m], po[:, m]), u=metrics(rv["u"][:, m], uo[:, m]))

    whole = tv <= T_LONG
    m20 = tv <= T_MAP
    as_coded = his(T_MAP, fn)
    pa = on(as_coded["t"], ours.t, ours.p)

    i_end = -1
    report = dict(
        config=dict(VICTOR, mach=MACH, mach_meaning="constant mean velocity 0.15 in both schemes",
                    forcing_key="victor_wave600", his_dt=DT, save_dt=SAVE_DT,
                    his_inlet_drive="2 (gamma/c0) ds/dt (victor_inlet_drive), as in the M = 0 comparison",
                    ours=dict(scheme="SBP(4,2)-SAT, RK4, CFL 0.2", mach_mode="uniform")),
        headtohead_t20=dict(p=metrics(rv["p"][:, m20], po[:, m20]), u=metrics(rv["u"][:, m20], uo[:, m20]),
                            as_coded_b0_equals_s=dict(p=metrics(as_coded["p"], pa))),
        windows=[w for w in (window(a, b) for a, b in WINDOWS) if w],
        whole_run=dict(t_from=0.0, t_to=float(tv[whole][-1]),
                       p=metrics(rv["p"][:, whole], po[:, whole]), u=metrics(rv["u"][:, whole], uo[:, whole])),
        long_run=dict(T=T_LONG, his_blew_up=bool(rv["blew_up"]), his_blowup_time=rv["blowup_time"],
                      his_t_end=float(tv[-1]),
                      his_energy_end=his_norm(rv["p"][:, i_end], rv["u"][:, i_end], rv["c"], rv["x"][1], gamma),
                      ours_energy_end=his_norm(po[:, i_end], uo[:, i_end], ours.c, ours.x[1], gamma),
                      ours_energy_end_solver_norm=float(ours.energy_t[-1]),
                      his_max_abs_p=float(np.max(np.abs(rv["p"]))),
                      ours_max_abs_p=float(np.max(np.abs(ours.p))),
                      his_log_energy_slope=float(np.polyfit(
                          rv["energy_time"][(rv["energy_time"] > 5) & (rv["energy_t"] > 0)],
                          np.log(rv["energy_t"][(rv["energy_time"] > 5) & (rv["energy_t"] > 0)]), 1)[0]),
                      energy_norm="0.5 sum(p^2/gamma + gamma u^2/c^2) dx at the last saved instant, both"),
        eigenvalues=dict(his_M015=eig_his(MACH), his_M0=eig_his(0.0), ours_M015=eig_ours(MACH),
                         ours_M0=eig_ours(0.0),
                         note="his: eigenvalues of -A (dQ/dt = b - A Q); ours: of the semi-discrete operator; "
                              "max_growth_with_euler_dt: ln|1 + dt lambda| / dt at dt = 1e-5"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(report, indent=2))
    FIELDS.parent.mkdir(parents=True, exist_ok=True)
    np.savez(FIELDS, x=rv["x"], t=tv[m20], p_ref=rv["p"][:, m20], p_ours=po[:, m20],
             u_ref=rv["u"][:, m20], u_ours=uo[:, m20])
    write_provenance(OUT, sys.argv, t_start=t0, git=git0)
    for w in report["windows"]:
        print("t %3d-%3d  p corr %+.4f ratio %.3g relRMS %.3g | u corr %+.4f"
              % (w["t_from"], w["t_to"], w["p"]["correlation"], w["p"]["amplitude_ratio"],
                 w["p"]["rel_rms_difference"], w["u"]["correlation"]))
    print(json.dumps(report["long_run"], indent=1))
    print(json.dumps(report["eigenvalues"], indent=1))


if __name__ == "__main__":
    main()
