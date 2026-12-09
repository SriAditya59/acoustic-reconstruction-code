"""python -m pytest acoustic_solver_outside -q"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.core_tools import sbp42
from acoustic_solver_outside.src.acoustic_solver_variable_c_mach import (
    MachConfig, build_operator, solve_mach)

G = 1.4
ZERO = lambda t: np.zeros_like(np.asarray(t, dtype=float))


def _pulse(place, c_profile, nx=101, T=2.0):
    x = np.linspace(0.0, 1.0, nx)
    cfg = MachConfig(nx=nx, T=T, save_dt=0.01, c_profile=c_profile, mach=0.0,
                     c2_placement=place, outlet="anechoic")
    r = solve_mach(cfg, forcing_fn=ZERO, p0=0.1 * np.exp(-((x - 0.5) / 0.06) ** 2),
                   verbose=False)
    H = np.diag(sbp42(nx, 1.0 / (nx - 1))[0])
    E = 0.5 * np.sum(H[:, None] * (r.p ** 2 / G + G * r.u ** 2 / r.c[:, None] ** 2), axis=0)
    return r, E


def test_outside_is_the_default():
    assert MachConfig().c2_placement == "outside"


def test_outside_never_creates_acoustic_energy_at_variable_c():
    _, E = _pulse("outside", "linear")
    assert np.max(np.diff(E)) <= 1e-9 * E[0]


def test_inside_creates_acoustic_energy_at_variable_c():
    _, E = _pulse("inside", "linear")
    assert np.max(np.diff(E)) > 1e-4 * E[0]


def test_placements_agree_at_constant_c():
    r_in, _ = _pulse("inside", "constant")
    r_out, _ = _pulse("outside", "constant")
    assert np.max(np.abs(r_in.p - r_out.p)) < 1e-12


def test_outside_operator_is_eq_2_4_at_zero_mach():
    nx = 401
    cfg = MachConfig(nx=nx, c_profile="linear", mach=0.0, c2_placement="outside",
                     outlet="anechoic")
    op = build_operator(cfg)
    x, c = op.x, op.c
    p = np.sin(3 * x) + 0.3 * x
    u = 0.5 * np.cos(2 * x)
    Q = np.concatenate([p / np.sqrt(G), np.sqrt(G) * u / c, [0.0, 0.0]])
    dQ = op.rhs_forced(Q, 0.0)
    s = slice(60, -60)
    p_t = np.sqrt(G) * dQ[:nx]
    u_t = c * dQ[nx:2 * nx] / np.sqrt(G)
    p_x = 3 * np.cos(3 * x) + 0.3
    u_x = -np.sin(2 * x)
    assert np.max(np.abs(p_t + G * u_x)[s]) < 1e-8
    assert np.max(np.abs(u_t + (c ** 2 / G) * p_x)[s]) < 1e-8


def test_outside_symmetrised_energy_rate_is_nonpositive_with_mean_flow():
    for mach in (0.0, 0.15, 0.3):
        cfg = MachConfig(nx=51, c_profile="linear", mach=mach, c2_placement="outside",
                         outlet="anechoic")
        op = build_operator(cfg)
        h = np.diag(op.H)
        n = 2 * cfg.nx
        HA = np.concatenate([h, h])[:, None] * op.matrix()[:n, :n]
        assert np.linalg.eigvalsh(0.5 * (HA + HA.T)).max() < 1e-12


def test_launcher_puts_the_outside_solver_under_the_filter():
    import subprocess
    code = ("import sys; sys.path.insert(0, %r);"
            "from acoustic_solver_outside.runs import with_outside; with_outside.install();"
            "from parameter_ekf.src import ekf; print(ekf.MachConfig().c2_placement)"
            % str(ROOT))
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=ROOT, check=True)
    assert out.stdout.strip() == "outside"
