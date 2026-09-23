"""Do a, b mean the same thing in Victor's forecast model and in our solver?

Applies both spatial operators to the same smooth field with c(x) = 1.2 - 0.4 x
and compares the resulting time derivatives against the closed forms
    p_t = -M p_x - gamma u_x,    u_t = -M u_x - (c^2 p)_x / gamma.
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.acoustic_solver_variable_c_mach import MachConfig, solve_mach
from src.baekf_driver import victor_on_path

victor_on_path()

GAMMA, A, B = 1.4, 1.2, -0.4


def closed_form(x, p, u, px, ux, M):
    c = A + B * x
    cx = B
    c2p_x = 2 * c * cx * p + c ** 2 * px
    return -M * px - GAMMA * ux, -M * ux - c2p_x / GAMMA


def victor_rates(nx, M, p, u):
    from models_LEE import LEEConvectiveTruthConfig, LEEConvectiveTruth
    cfg = LEEConvectiveTruthConfig(L=1.0, dimX=nx, T_total=1.0, dimT_total=3,
                                   gamma=GAMMA, M=M, c_a=A, c_b=B)
    eng = LEEConvectiveTruth(cfg, np.zeros(3))
    Q = np.concatenate([p, u, [0.0]])
    rate = -eng.A @ Q                        # dQ/dt = b - A Q, b = 0
    return rate[:nx], rate[nx:2 * nx], eng.c


def our_rates(nx, M, p, u):
    """One RK4 step of our solver from (p, u), forcing off, difference quotient."""
    cfg = MachConfig(nx=nx, T=2e-7, c_profile="linear", c_a=A, c_b=B, mach=M,
                     mach_mode="uniform", outlet="anechoic", cfl=1e-4, save_dt=1e-12)
    zero = lambda t: 0.0 * np.asarray(t, float)
    r = solve_mach(cfg, forcing_fn=zero, p0=p, u0=u, verbose=False)
    dt = r.t[1] - r.t[0]
    return (r.p[:, 1] - r.p[:, 0]) / dt, (r.u[:, 1] - r.u[:, 0]) / dt, r.c


def main():
    nx = 401
    x = np.linspace(0.0, 1.0, nx)
    k = 2 * np.pi
    p, px = 0.01 * np.sin(k * x), 0.01 * k * np.cos(k * x)
    u, ux = 0.01 * np.cos(k * x), -0.01 * k * np.sin(k * x)
    interior = slice(20, nx - 20)            # keep boundary closures out of it

    out = {}
    for M in (0.0, 0.15):
        pt_ex, ut_ex = closed_form(x, p, u, px, ux, M)
        rows = {}
        for name, fn in (("victor", victor_rates), ("ours", our_rates)):
            pt, ut, c = fn(nx, M, p, u)
            rows[name] = dict(
                c_at_x0=float(c[0]), c_at_x1=float(c[-1]),
                rel_err_pt=float(np.max(np.abs(pt - pt_ex)[interior]) / np.max(np.abs(pt_ex))),
                rel_err_ut=float(np.max(np.abs(ut - ut_ex)[interior]) / np.max(np.abs(ut_ex))))
        out["M=%g" % M] = rows
    print(json.dumps(out, indent=2))
    (ROOT / "useless" / "results" / "tuesday").mkdir(parents=True, exist_ok=True)
    (ROOT / "useless" / "results" / "tuesday" / "ab_definitions.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
