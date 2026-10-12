"""Direct collapse check: the new solver at c = 1, M = 0 against src/junting_reference.py.

    python solver_new/comparisons/vs_junting/code/solver_collapse.py

Both are SBP(4,2) + SAT + RK4, so with the same grid, step, forcing and outlet
they should agree to round-off; anything larger means the variable-c / mean-flow
code changed Junting's case. Runs nx = 51, T = 20, cfl 0.2, save_dt 0.005, the
same broadband forcing, for the anechoic and the orifice outlet, and reports the
relative RMS difference of p and u over every saved sample, and the step sizes.

Victor's case is not checked here: src/victor_reference.py is his FD6 + Euler
scheme, so the new solver at M = 0 can only reproduce his equations, not his
numbers. That collapse is the exactly-zero mean flow at M = 0
(run_v3_verification.py, A_collapse/victor_ubar_is_exactly_zero) plus the
head-to-head in solver_new/comparisons/vs_victor (compare_victor_reference.py).

Writes solver_new/comparisons/vs_junting/results/collapse/{collapse.json, PROVENANCE.json}.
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
from solver_new.src.acoustic_solver_variable_c_mach import MachConfig, solve_mach
from solver_new.comparisons.vs_junting.code.junting_reference import SolverConfig, solve
from common.src.forcing_plotting import ForcingInterpolator, broadband_forcing

OUT = ROOT / "solver_new" / "comparisons" / "vs_junting" / "results" / "collapse"
T, NX, CFL, SAVE = 20.0, 51, 0.2, 0.005


def rel(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)) / np.sqrt(np.mean(b ** 2)))


def main():
    git0 = git_state()
    OUT.mkdir(parents=True, exist_ok=True)
    tg, sg = broadband_forcing(T, amplitude=0.1, seed=2026)
    fn = ForcingInterpolator(tg, sg)
    out = dict(T=T, nx=NX, cfl=CFL, save_dt=SAVE, cases={})
    for outlet in ("anechoic", "impedance"):
        rj = solve(SolverConfig(nx=NX, T=T, cfl=CFL, save_dt=SAVE, outlet=outlet),
                   forcing_fn=fn, verbose=False)
        rn = solve_mach(MachConfig(nx=NX, T=T, cfl=CFL, save_dt=SAVE, outlet=outlet,
                                   c_profile="constant", mach=0.0),
                        forcing_fn=fn, verbose=False)
        n = min(rj.t.size, rn.t.size)
        dt_t = float(np.max(np.abs(rj.t[:n] - rn.t[:n])))
        out["cases"][outlet] = dict(
            n_saved=n, n_saved_junting=int(rj.t.size), n_saved_new=int(rn.t.size),
            max_time_mismatch=dt_t,
            rel_rms_p=rel(rn.p[:, :n], rj.p[:, :n]),
            rel_rms_u=rel(rn.u[:, :n], rj.u[:, :n]),
            max_abs_p_diff=float(np.max(np.abs(rn.p[:, :n] - rj.p[:, :n]))))
        print(outlet, out["cases"][outlet])
    (OUT / "collapse.json").write_text(json.dumps(out, indent=2))
    write_provenance(OUT, sys.argv, t_start=_T0, git=git0)


if __name__ == "__main__":
    main()
