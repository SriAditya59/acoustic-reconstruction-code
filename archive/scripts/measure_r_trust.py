"""Per-channel amplitude, R and R / signal power for our truth and Victor's.

Uses the same R0 expression as the notebook, applied to each dataset.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "useless" / "scripts"))

from src.baekf_bridge import mic_indices
from src.baekf_driver import victor_on_path

victor_on_path()

from run_baekf_plugin import A_TRUE, B_TRUE, Z, victor_forcing


def notebook_R0(amp_max, std_obs=0.02):
    return (std_obs * np.maximum(1.0, amp_max)) ** 2 * 100


def stats(y, t, t_windows):
    out = {}
    for tw in t_windows:
        m = t <= tw + 1e-12
        yy = np.asarray(y[m], float)
        out[str(tw)] = dict(amp_max=np.abs(yy).max(axis=0),
                            power=np.mean(yy ** 2, axis=0))
    return out


def victor_truth_stats(t_stop, dt, dimX, mach, convention, t_windows):
    """Run his engine without storing the field, only running max and mean square."""
    from models_LEE import LEEConvectiveTruthConfig, LEEConvectiveTruth

    dimT = int(np.round(t_stop / dt)) + 1
    t_total = np.linspace(0.0, t_stop, dimT)
    forcing = victor_forcing(t_total, str(ROOT / "data" / "wave_forcing600_1.csv"))
    cfg = LEEConvectiveTruthConfig(L=1.0, dimX=dimX, T_total=t_stop, dimT_total=dimT,
                                   gamma=1.4, M=mach, c_a=A_TRUE, c_b=B_TRUE,
                                   Rin=0.0, Rout=0.0, **Z)
    rows = mic_indices(dimX, 10, convention)
    engine = LEEConvectiveTruth(cfg, forcing)
    engine.reset()

    ends = {tw: int(np.round(tw / dt)) for tw in t_windows}
    amp = np.zeros(rows.size)
    sq = np.zeros(rows.size)
    out = {}
    for k in range(dimT):
        y = engine.split_state()[0][rows]
        np.maximum(amp, np.abs(y), out=amp)
        sq += y * y
        for tw, kend in ends.items():
            if k == kend:
                out[str(tw)] = dict(amp_max=amp.copy(), power=sq / (k + 1))
        if k < dimT - 1:
            engine.step()
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--t-stop", dest="t_stop", type=float, default=20.0)
    p.add_argument("--dt", type=float, default=1e-5)
    p.add_argument("--ours", default="useless/results/baekf_plugin/truth_full_ours.npz")
    p.add_argument("--out", default="useless/results/baekf_rsweep/r_trust_report.json")
    args = p.parse_args()

    windows = (3.0, args.t_stop)

    d = np.load(ROOT / args.ours, mmap_mode="r")
    ours = stats(d["y_true"], np.asarray(d["t"]), windows)
    victor = victor_truth_stats(args.t_stop, args.dt, 51, 0.15, "baekf", windows)

    report = {}
    for name, s in (("ours", ours), ("victor", victor)):
        # R0 is built from the max over the whole truth handed to the filter
        R0 = notebook_R0(s[str(args.t_stop)]["amp_max"])
        entry = dict(R0=R0.tolist())
        for tw in windows:
            P = s[str(tw)]["power"]
            A = s[str(tw)]["amp_max"]
            entry["t<=%g" % tw] = dict(amp_max=A.tolist(), power=P.tolist(),
                                       R_over_power=(R0 / P).tolist(),
                                       R_over_amp2=(R0 / A ** 2).tolist())
        report[name] = entry

    for tw in windows:
        key = "t<=%g" % tw
        ratio = (np.array(report["victor"][key]["R_over_power"])
                 / np.array(report["ours"][key]["R_over_power"]))
        report["victor_over_ours_R_over_power_" + key] = ratio.tolist()
        report["matching_R_scale_" + key] = float(np.median(ratio))

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))

    np.set_printoptions(precision=4, linewidth=130)
    for name in ("ours", "victor"):
        print("==", name, "  R0 =", np.array(report[name]["R0"]))
        for tw in windows:
            e = report[name]["t<=%g" % tw]
            print("   t<=%-4g amp_max" % tw, np.array(e["amp_max"]))
            print("           power  ", np.array(e["power"]))
            print("           R/power", np.array(e["R_over_power"]))
    for tw in windows:
        key = "t<=%g" % tw
        print("victor/ours R/power", key, np.array(report["victor_over_ours_R_over_power_" + key]),
              " median", report["matching_R_scale_" + key])


if __name__ == "__main__":
    main()
