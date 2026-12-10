"""Back-scatter of the sound-speed gradient (report Sec. 4.4).

    python acoustic_solver/runs/run_backscatter.py

The case of test_backscatter_scales_with_the_sound_speed_gradient (acoustic_solver/tests/
test_all.py): N = 101 nodes, M = 0, anechoic outlet, c = 1.2 + b x, the solver's default
forcing, run to t = 12. The upstream wave g (waves_mach) is zero at constant c; with a
gradient it is not. Recorded: the peak |g| over the duct for 8 <= t <= 12 at b = -0.4 and
b = -0.1, their ratio, and the peak |g| at the outlet node (what a leaking boundary would show).

Writes results/acoustic_solver/backscatter/{backscatter.json, PROVENANCE.json}.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig, solve_mach, waves_mach
from env.tools.provenance import git_state, write_provenance

OUT = ROOT / "results" / "acoustic_solver" / "backscatter"
GRADIENTS = (-0.4, -0.1)
T_FROM = 8.0


def case(b):
    cfg = MachConfig(nx=101, T=12.0, c_profile="linear", c_b=b, mach=0.0,
                     outlet="anechoic", save_dt=0.01)
    r = solve_mach(cfg, verbose=False)
    f, g = waves_mach(r.p, r.u, r.c)
    j0 = np.searchsorted(r.t, T_FROM)
    return dict(c_a=cfg.c_a, c_b=b, nx=cfg.nx, mach=cfg.mach, outlet=cfg.outlet, T=cfg.T,
                forcing=dict(he_cut=cfg.he_cut, amplitude=cfg.amplitude, seed=cfg.seed),
                peak_g=float(np.max(np.abs(g[:, j0:]))),
                peak_g_outlet=float(np.max(np.abs(g[-1, j0:]))),
                rms_f=float(np.sqrt(np.mean(f[:, j0:] ** 2))),
                window=[float(r.t[j0]), float(r.t[-1])])


def main():
    t0, git0 = time.time(), git_state()
    cases = {"b%g" % b: case(b) for b in GRADIENTS}
    a, b = cases["b-0.4"]["peak_g"], cases["b-0.1"]["peak_g"]
    out = dict(what="peak upstream wave |g| over the duct, 8 <= t <= 12, N = 101, M = 0, anechoic outlet",
               cases=cases, ratio_peak_g_b04_over_b01=a / b, gradient_ratio=4.0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "backscatter.json").write_text(json.dumps(out, indent=2))
    write_provenance(OUT, sys.argv, t_start=t0, git=git0)
    print("peak g: b = -0.4 %.3e, b = -0.1 %.3e, ratio %.3f" % (a, b, a / b))


if __name__ == "__main__":
    main()
