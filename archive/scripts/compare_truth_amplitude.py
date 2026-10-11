"""Per-channel microphone amplitude, our truth against Victor's, same settings.

R0 is built from these maxima, so a systematic amplitude difference changes how
much the filter trusts the observations.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.baekf_bridge import mic_indices, mic_positions
from src.baekf_driver import victor_on_path

victor_on_path()

from run_baekf_plugin import A_TRUE, B_TRUE, Z, our_truth, victor_forcing


def victor_truth(cfg, forcing, mic_idx):
    from models_LEE import make_truth_and_filter
    engine, _ = make_truth_and_filter(cfg, forcing)
    engine.reset()
    Y = np.zeros((cfg.dimT_total, len(mic_idx)))
    for k in range(cfg.dimT_total):
        Y[k] = engine.split_state()[0][mic_idx]
        engine.step()
    return Y


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--t-stop", dest="t_stop", type=float, default=1.0)
    p.add_argument("--dt", type=float, default=1e-5)
    p.add_argument("--dimX", type=int, default=51)
    p.add_argument("--mach", type=float, default=0.15)
    p.add_argument("--convention", default="baekf")
    p.add_argument("--outdir", default="useless/results/baekf_plugin")
    args = p.parse_args()

    from models_LEE import LEEConvectiveTruthConfig

    csv_path = str(ROOT / "data" / "wave_forcing600_1.csv")
    dimT = int(np.round(args.t_stop / args.dt)) + 1
    mic_idx = mic_indices(args.dimX, 10, args.convention)

    truth, _, _ = our_truth(args.t_stop, args.dt, args.dimX, args.mach,
                            args.convention, 0, "global", csv_path)
    forcing = victor_forcing(truth["t"], csv_path)

    cfg = LEEConvectiveTruthConfig(L=1.0, dimX=args.dimX, T_total=args.t_stop,
                                   dimT_total=dimT, gamma=1.4, M=args.mach,
                                   c_a=A_TRUE, c_b=B_TRUE, Rin=0.0, Rout=0.0,
                                   **Z)
    Y_victor = victor_truth(cfg, forcing, mic_idx)
    Y_ours = np.asarray(truth["y_true"], float)

    amp_ours = np.max(np.abs(Y_ours), axis=0)
    amp_victor = np.max(np.abs(Y_victor), axis=0)
    ratio = amp_ours / amp_victor

    # R0 = 100 * (std_obs * max(1, amp))^2, so the floor at 1 matters
    r_ours = (0.02 * np.maximum(1.0, amp_ours)) ** 2 * 100
    r_victor = (0.02 * np.maximum(1.0, amp_victor)) ** 2 * 100

    out = dict(t_stop=args.t_stop, dt=args.dt, dimX=args.dimX, mach=args.mach,
               convention=args.convention,
               mic_x=mic_positions(mic_idx, args.dimX).tolist(),
               amp_ours=amp_ours.tolist(), amp_victor=amp_victor.tolist(),
               ratio=ratio.tolist(),
               ratio_median=float(np.median(ratio)),
               global_max_ours=float(np.abs(Y_ours).max()),
               global_max_victor=float(np.abs(Y_victor).max()),
               R0_diag_ours=r_ours.tolist(), R0_diag_victor=r_victor.tolist())
    path = ROOT / args.outdir / "truth_amplitude_report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
