"""Inside vs outside c^2, same solver, same pulse. Writes results/c2_placement_check.json.

    python acoustic_solver_outside/runs/check_c2_placement.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.core_tools import sbp42
from acoustic_solver_outside.src.acoustic_solver_variable_c_mach import (
    MachConfig, build_operator, solve_mach)

GAMMA = 1.4
ZERO = lambda t: np.zeros_like(np.asarray(t, dtype=float))


def physical_energy(r, nx):
    """E = 0.5 int (p^2/gamma + gamma u^2/c^2) dx, the energy of the outside system."""
    H = np.diag(sbp42(nx, 1.0 / (nx - 1))[0])
    c = r.c[:, None]
    return 0.5 * np.sum(H[:, None] * (r.p ** 2 / GAMMA + GAMMA * r.u ** 2 / c ** 2), axis=0)


def pulse_energy(place, c_profile, nx=201, T=3.0):
    x = np.linspace(0.0, 1.0, nx)
    p0 = 0.1 * np.exp(-((x - 0.5) / 0.06) ** 2)
    cfg = MachConfig(nx=nx, T=T, save_dt=0.01, c_profile=c_profile, mach=0.0,
                     c2_placement=place, outlet="anechoic")
    r = solve_mach(cfg, forcing_fn=ZERO, p0=p0, verbose=False)
    E = physical_energy(r, nx)
    dE = np.diff(E)
    return dict(E_max_over_E0=float(E.max() / E[0]),
                largest_rise_over_E0=float(dE.max() / E[0]),
                n_rising_steps=int((dE > 1e-12 * E[0]).sum()),
                E_end_over_E0=float(E[-1] / E[0])), r.p


def symmetrised_energy_rate(mach):
    cfg = MachConfig(nx=51, c_profile="linear", mach=mach, c2_placement="outside",
                     outlet="anechoic")
    op = build_operator(cfg)
    A = op.matrix()
    n = 2 * cfg.nx
    h = np.diag(op.H)
    HA = np.concatenate([h, h])[:, None] * A[:n, :n]
    return float(np.linalg.eigvalsh(0.5 * (HA + HA.T)).max())


def mean_flow_term(mach=0.15, nx=401):
    """Max deviation of the outside operator's u_t from -ubar u_x - (c^2/gamma) p_x,
    with and without the extra term ubar (c_x/c) u."""
    cfg = MachConfig(nx=nx, c_profile="linear", mach=mach, c2_placement="outside",
                     outlet="anechoic")
    op = build_operator(cfg)
    x, c, ub, cx = op.x, op.c, op.ubar[0], cfg.c_b
    p = np.sin(3 * x) + 0.3 * x
    u = 0.5 * np.cos(2 * x)
    p_x = 3 * np.cos(3 * x) + 0.3
    u_x = -np.sin(2 * x)
    Q = np.concatenate([p / np.sqrt(GAMMA), np.sqrt(GAMMA) * u / c, [0.0, 0.0]])
    dU = op.rhs_forced(Q, 0.0)[nx:2 * nx]
    u_t = c * dU / np.sqrt(GAMMA)
    plain = -ub * u_x - (c ** 2 / GAMMA) * p_x
    s = slice(60, -60)
    return dict(M=mach,
                dev_from_plain_outside=float(np.max(np.abs(u_t - plain)[s])),
                dev_with_extra_term=float(np.max(np.abs(u_t - (plain + ub * (cx / c) * u))[s])))


def main():
    out = {}
    for prof in ("constant", "linear"):
        ins, p_in = pulse_energy("inside", prof)
        outs, p_out = pulse_energy("outside", prof)
        out["pulse_" + prof + "_c_M0"] = dict(
            inside=ins, outside=outs,
            max_abs_p_difference=float(np.max(np.abs(p_in - p_out))))
    out["outside_symmetrised_energy_rate_max_eig"] = {
        "M=%g" % m: symmetrised_energy_rate(m) for m in (0.0, 0.15, 0.3)}
    out["outside_mean_flow_term"] = mean_flow_term()
    path = ROOT / "acoustic_solver_outside" / "results" / "c2_placement_check.json"
    path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
