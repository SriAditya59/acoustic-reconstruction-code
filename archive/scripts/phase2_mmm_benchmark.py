"""MMM reflection error on the record length of the earlier benchmark.

A t = 20 record leaves a 5 s steady window, whose spectral resolution is coarser
than the band the forcing excites. This reruns each case at T = 200, cfl = 0.2,
save_dt = 0.005, as compare_victor_reference.py does, and scores it the same way.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "useless" / "scripts"))

from src.acoustic_solver_variable_c_mach import MachConfig, solve_mach, waves_mach
from src.baekf_bridge import mic_indices
from src import core_tools as tools
from src.mmm import mmm_reflection
from src.baekf_driver import victor_on_path

victor_on_path()

from run_baekf_plugin import A_TRUE, B_TRUE, Z, forcing_table
from phase2_truth_mmm import SUBSETS, rel_complex_error


def score(mach, T, cfl, save_dt, dimX=51):
    tt, ff = forcing_table(str(ROOT / "data" / "wave_forcing600_1.csv"))
    cfg = MachConfig(nx=dimX, T=T, gamma=1.4, c_profile="linear", c_a=A_TRUE,
                     c_b=B_TRUE, mach=mach, mach_mode="uniform", outlet="impedance",
                     z1p=Z["z_1p"], z2p=Z["z_2p"], z1u=Z["z_1u"], z2u=Z["z_2u"],
                     cfl=cfl, save_dt=save_dt)
    rows = mic_indices(dimX, 10, "baekf")
    res = solve_mach(cfg, forcing_fn=lambda t: np.interp(np.asarray(t, float), tt, ff),
                     verbose=False, save_rows=rows)
    finite = bool(np.all(np.isfinite(res.p)) and np.all(np.isfinite(res.u)))

    t_skip = tools.default_skip(c_min=float(res.c.min()), L=1.0)
    k0 = int(np.searchsorted(res.t, t_skip))
    dt_s = res.dt_save
    f, g = waves_mach(res.p[-1:, k0:], res.u[-1:, k0:], res.c[rows][-1:], gamma=1.4)
    he, R_full, coh = tools.reflection_from_waves(f[0], g[0], dt_s)
    lo, hi = tools.forcing_band(np.interp(res.t[k0:], tt, ff), dt_s)
    m = tools.band_mask(he, lo, hi)

    c_mmm = float(np.mean(res.c))
    x_mics = rows / (dimX - 1)
    mmm = {}
    for n, sel in SUBSETS.items():
        he_m, R_m, cond = mmm_reflection(res.p[sel, k0:], x_mics[sel], dt_s,
                                         L=1.0, gamma=1.4, c=c_mmm)
        mm = tools.band_mask(he_m, lo, hi)
        mmm[n] = dict(x=[float(v) for v in x_mics[sel]],
                      err=rel_complex_error(R_m, tools.reflection(he_m), mm),
                      cond_median=float(np.median(cond[mm])),
                      cond_max=float(np.max(cond[mm])), n_freq=int(mm.sum()))
    return dict(mach=mach, T=T, cfl=cfl, save_dt=save_dt, t_skip=t_skip,
                finite=finite, max_abs_p=float(np.max(np.abs(res.p))),
                energy_max=float(np.max(res.energy_t)), band=[lo, hi],
                full_field_R_err=rel_complex_error(R_full, tools.reflection(he), m),
                full_field_coherence=float(np.mean(coh[m])),
                full_field_n_freq=int(m.sum()), mmm_c=c_mmm, mmm=mmm)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--T", type=float, default=200.0)
    p.add_argument("--cfl", type=float, default=0.2)
    p.add_argument("--save-dt", dest="save_dt", type=float, default=0.005)
    p.add_argument("--out", default="useless/results/tuesday/phase2/mmm_benchmark.json")
    args = p.parse_args()

    rep = {"M%.2f" % M: score(M, args.T, args.cfl, args.save_dt)
           for M in (0.0, 0.1, 0.2, 0.3)}
    (ROOT / args.out).write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
