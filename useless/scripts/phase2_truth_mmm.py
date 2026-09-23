"""Truth to t=20 at one Mach number, sanity checks, and MMM reflection error.

    python scripts/phase2_truth_mmm.py --mach 0.1
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "useless" / "scripts"))

from src.acoustic_solver_variable_c_mach import MachConfig, solve_mach, waves_mach
from src.baekf_bridge import mic_indices, build_truth
from src import core_tools as tools
from src.mmm import mmm_reflection
from src.baekf_driver import victor_on_path

victor_on_path()

from run_baekf_plugin import A_TRUE, B_TRUE, Z, forcing_table

# subsets of the ten baekf positions, evenly spread, both ends kept
SUBSETS = {10: list(range(10)), 5: [0, 2, 4, 7, 9], 3: [0, 4, 9]}


def rel_complex_error(R, R_ref, m):
    return float(np.mean(np.abs(R[m] - R_ref[m])) / np.mean(np.abs(R_ref[m])))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mach", type=float, required=True)
    p.add_argument("--t-stop", dest="t_stop", type=float, default=20.0)
    p.add_argument("--t-skip", dest="t_skip", type=float, default=None)
    p.add_argument("--dt", type=float, default=1e-5)
    p.add_argument("--dimX", type=int, default=51)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--outdir", default="useless/results/tuesday/phase2")
    args = p.parse_args()

    out = ROOT / args.outdir
    out.mkdir(parents=True, exist_ok=True)
    tag = "M%.2f" % args.mach

    # identical to make_truth in run_baekf_full.py except the Mach number
    tt, ff = forcing_table(str(ROOT / "data" / "wave_forcing600_1.csv"))
    dx = 1.0 / (args.dimX - 1)
    # same solver step as the plug-in truth (M = 0.15) at every Mach number
    dt_solver = 0.5 * args.dt * (A_TRUE * 1.15) / dx * dx / (0.15 + A_TRUE)
    cfl = dt_solver * (args.mach + A_TRUE) / dx
    cfg = MachConfig(nx=args.dimX, T=args.t_stop + 1e-3, gamma=1.4,
                     c_profile="linear", c_a=A_TRUE, c_b=B_TRUE, mach=args.mach,
                     mach_mode="uniform", outlet="impedance", z1p=Z["z_1p"],
                     z2p=Z["z_2p"], z1u=Z["z_1u"], z2u=Z["z_2u"],
                     cfl=cfl, save_dt=args.dt)
    rows = mic_indices(args.dimX, 10, "baekf")
    t0 = time.time()
    res = solve_mach(cfg, forcing_fn=lambda t: np.interp(np.asarray(t, float), tt, ff),
                     verbose=False, save_rows=rows)
    t_solve = time.time() - t0

    finite = bool(np.all(np.isfinite(res.p)) and np.all(np.isfinite(res.u))
                  and np.all(np.isfinite(res.energy_t)))
    truth = build_truth(res.t, res.p, np.arange(rows.size), dt=args.dt,
                        t_stop=args.t_stop, seed=args.seed)
    np.savez(out / ("truth_%s.npz" % tag), t=truth["t"], y_true=truth["y_true"],
             y_raw=truth["y_raw"], dt=truth["dt"], std_obs=truth["std_obs"],
             mic_idx=rows, mach=args.mach)

    c_rows = res.c[rows]
    t_skip = args.t_skip if args.t_skip is not None else \
        tools.default_skip(c_min=float(res.c.min()), L=1.0)
    k0 = int(np.searchsorted(res.t, t_skip))
    dt_s = res.dt_save

    # reference: full-field f, g at the outlet node, as in the earlier benchmark
    f, g = waves_mach(res.p[-1:, k0:], res.u[-1:, k0:], c_rows[-1:], gamma=1.4)
    he, R_full, coh = tools.reflection_from_waves(f[0], g[0], dt_s)
    forcing_steady = np.interp(res.t[k0:], tt, ff)
    lo, hi = tools.forcing_band(forcing_steady, dt_s)
    m = tools.band_mask(he, lo, hi)
    err_full = rel_complex_error(R_full, tools.reflection(he), m)

    # MMM assumes constant c and no mean flow; c = mean c over the duct = 1.0
    c_mmm = float(np.mean(res.c))
    x_mics = rows * dx
    mmm = {}
    for n, sel in SUBSETS.items():
        he_m, R_m, cond = mmm_reflection(res.p[sel, k0:], x_mics[sel], dt_s,
                                         L=1.0, gamma=1.4, c=c_mmm)
        mm = tools.band_mask(he_m, lo, hi)
        mmm[n] = dict(x=[float(v) for v in x_mics[sel]],
                      err=rel_complex_error(R_m, tools.reflection(he_m), mm),
                      cond_median=float(np.median(cond[mm])),
                      cond_max=float(np.max(cond[mm])), n_freq=int(mm.sum()))

    rep = dict(mach=args.mach, t_stop=args.t_stop, t_skip=t_skip, finite=finite,
               energy_max=float(np.max(res.energy_t)),
               energy_final=float(res.energy_t[-1]),
               max_abs_p=float(np.max(np.abs(res.p))),
               max_abs_p_per_mic=np.max(np.abs(res.p), axis=1).tolist(),
               band=[lo, hi], full_field_R_err=err_full,
               full_field_coherence=float(np.mean(coh[m])),
               mmm_c=c_mmm, mmm=mmm, solver_seconds=t_solve,
               n_saved=int(res.t.size), dt_save=dt_s)
    (out / ("report_%s.json" % tag)).write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
