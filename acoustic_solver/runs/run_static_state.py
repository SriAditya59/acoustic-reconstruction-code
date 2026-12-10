"""The static state of a held inlet push and the smallest eigenvalue of the orifice operator
(report Sec. 4.8).

    python acoustic_solver/runs/run_static_state.py

A forcing record that ends before the run is held at its last value f0 by the interpolator.
A constant inlet push drives the duct to the steady state of A Q + F f0 = 0, with A the
semi-discrete operator and F its forcing vector (LEEOperator.matrix, forcing_vector). For
c = 1.2 - 0.4x, N = 51 and the orifice outlet this records, at M = 0 and M = 0.15:

- the smallest eigenvalue modulus of A (no eigenvalue near zero: the state is forced, not a mode);
- the steady p and u per unit f0, how far p is from linear in x and u from constant, and p/u
  at the outlet;
- the zero-frequency outlet value gamma Z(0) / c(1), with Z(0) = (1 + R(0)) / (1 - R(0)) and
  R(0) = -1 + n0 / d0 the reflection of the outlet filter at s = 0.

Writes results/acoustic_solver/static_state/{static_state.json, PROVENANCE.json}.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig, build_operator
from env.tools.provenance import git_state, write_provenance

OUT = ROOT / "results" / "acoustic_solver" / "static_state"


def case(mach):
    cfg = MachConfig(nx=51, c_profile="linear", c_a=1.2, c_b=-0.4, mach=mach,
                     outlet="impedance", T=1.0)
    op = build_operator(cfg)
    A, F = op.matrix(), op.forcing_vector()
    lam = np.linalg.eigvals(A)
    Q = np.linalg.solve(A, -F)                       # f0 = 1
    phys = Q / op.sym_scale()
    p, u = phys[:op.nx], phys[op.nx:2 * op.nx]
    x = op.x
    fit = np.polyfit(x, p, 1)
    r0 = -1.0 + op.n0 / op.d0
    z0 = (1.0 + r0) / (1.0 - r0)
    return dict(mach=mach, nx=cfg.nx, c_a=cfg.c_a, c_b=cfg.c_b, outlet=cfg.outlet,
                n_eigenvalues=int(lam.size),
                smallest_eigenvalue_modulus=float(np.min(np.abs(lam))),
                least_damped_real_part=float(np.max(lam.real)),
                per_unit_push=dict(p_inlet=float(p[0]), p_outlet=float(p[-1]),
                                   u_min=float(u.min()), u_max=float(u.max()),
                                   p_linear_fit=[float(v) for v in fit],
                                   p_max_dev_from_linear=float(np.max(np.abs(p - np.polyval(fit, x)))),
                                   p_over_u_outlet=float(p[-1] / u[-1])),
                outlet_zero_frequency=dict(R0=float(r0), Z0=float(z0),
                                           gamma_Z0_over_c1=float(cfg.gamma * z0 / op.c[-1])))


def main():
    t0, git0 = time.time(), git_state()
    out = dict(what="steady state of a constant inlet push (per unit forcing) and the smallest "
                    "eigenvalue modulus of the orifice operator, c = 1.2 - 0.4x, N = 51",
               cases={"M%g" % m: case(m) for m in (0.0, 0.15)})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "static_state.json").write_text(json.dumps(out, indent=2))
    write_provenance(OUT, sys.argv, t_start=t0, git=git0)
    for k, v in out["cases"].items():
        print(k, "min |lambda| %.4f" % v["smallest_eigenvalue_modulus"],
              "p/u outlet %.5f" % v["per_unit_push"]["p_over_u_outlet"],
              "gamma Z0/c1 %.5f" % v["outlet_zero_frequency"]["gamma_Z0_over_c1"],
              "u per unit push %.4f..%.4f" % (v["per_unit_push"]["u_min"], v["per_unit_push"]["u_max"]))


if __name__ == "__main__":
    main()
