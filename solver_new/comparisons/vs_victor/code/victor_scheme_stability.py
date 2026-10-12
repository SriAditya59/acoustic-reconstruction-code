"""Eigenvalue stability of Victor's semi-discrete operator vs this solver's.

    .venv_baekf/Scripts/python.exe solver_new/comparisons/vs_victor/code/victor_scheme_stability.py

Victor integrates dpsi/dt = b - A psi (sixth-order central FD, his row-0 inlet
condition, Junting's orifice outlet). Mode i grows at Re(-lambda_i(A)). This
assembles his A with src/baekf_driver.py at a = 1.2, b = -0.4, 51 nodes, with
his inlet and with the SAT inlet override, and the operator of this repo's
solver (SBP(4,2)-SAT, dQ/dt = A Q, growth Re(lambda)) for the same duct.
Re-measures the +0.19327 of WHY_VICTOR_BAEKF_FAILS.pdf section 6 with
provenance. Needs numpy < 2 (Victor's code): use .venv_baekf.

Writes solver_new/comparisons/vs_victor/results/scheme_stability/{stability.json, PROVENANCE.json}.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

_T0 = time.time()
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from common.src.provenance import git_state, write_provenance
from solver_new.src.acoustic_solver_variable_c_mach import MachConfig, build_operator
from common.src.baekf_driver import (victor_on_path, build_discretisation,
                              build_A_from_state_ab, sat_inlet)

OUT = ROOT / "solver_new" / "comparisons" / "vs_victor" / "results" / "scheme_stability"
A_TRUE, B_TRUE, DIMX, GAMMA = 1.2, -0.4, 51, 1.4
Z = dict(z_1p=3.464, z_2p=32.78, z_1u=7.588, z_2u=-0.5931)   # [J] Table 1


def rates(growth):
    """Summary of a vector of modal growth rates."""
    g = float(np.max(growth))
    return dict(max_growth_rate=g, n_modes=int(growth.size),
                n_unstable_modes=int(np.sum(growth > 1e-12)),
                e_fold_time=float(1.0 / g) if g > 0 else None,
                amplification_at_t20=float(np.exp(g * 20.0)),
                amplification_at_t40=float(np.exp(g * 40.0)),
                amplification_at_t200=float(np.exp(min(g * 200.0, 700.0))))


def main():
    git0 = git_state()
    victor_on_path()
    disc = build_discretisation(DIMX, L=1.0, Rin=0.0, gamma=GAMMA)
    x = np.concatenate([np.zeros(2 * DIMX + 1), [A_TRUE, B_TRUE]])
    A_v = build_A_from_state_ab(x, disc, DIMX, Z["z_1p"], Z["z_2p"], Z["z_1u"], Z["z_2u"])
    A_sat = sat_inlet(A_v.copy(), x, disc, DIMX)[0]
    out = dict(a=A_TRUE, b=B_TRUE, nx=DIMX,
               victor_inlet=rates(-np.linalg.eigvals(A_v).real),
               victor_sat_inlet=rates(-np.linalg.eigvals(A_sat).real))
    cfg = MachConfig(nx=DIMX, c_profile="linear", c_a=A_TRUE, c_b=B_TRUE, mach=0.0,
                     outlet="impedance", T=1.0)
    lam = np.linalg.eigvals(build_operator(cfg).matrix())
    out["this_solver_M0"] = rates(lam.real)
    cfg15 = MachConfig(nx=DIMX, c_profile="linear", c_a=A_TRUE, c_b=B_TRUE, mach=0.15,
                       outlet="impedance", T=1.0)
    out["this_solver_M0.15"] = rates(np.linalg.eigvals(build_operator(cfg15).matrix()).real)
    out["reference"] = dict(source="WHY_VICTOR_BAEKF_FAILS.pdf section 6",
                            victor_inlet=0.19327, victor_sat_inlet=0.19336)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stability.json").write_text(json.dumps(out, indent=2))
    print("| operator | max growth rate | unstable modes | x at t = 20 | x at t = 200 |")
    for k in ("victor_inlet", "victor_sat_inlet", "this_solver_M0", "this_solver_M0.15"):
        r = out[k]
        print("| %s | %+.5f | %d of %d | %.3g | %.3g |"
              % (k, r["max_growth_rate"], r["n_unstable_modes"], r["n_modes"],
                 r["amplification_at_t20"], r["amplification_at_t200"]))
    write_provenance(OUT, sys.argv, t_start=_T0, git=git0)


if __name__ == "__main__":
    main()
