"""Level 2: Victor's a(t), b(t) against ours, from his prior (4, -2), on one set of axes.

    python baekf_sbp_sat/comparisons/vs_victor_baekf/code/level2_trajectories.py

His trajectories are data, not pixels: references/victor_extracted/victor_ab_trajectory.csv
(his 6.3 BaEKF log, every 2500 steps, 4 decimals; his 6.3 EKF log, start of each unit).
Ours: ab_history.npz of the runs on his conditions (vs_victor_ekf: his EKF's; his_conditions:
his BaEKF's, noise seed 1, since seed 0 diverges before the ESN washout). For each trajectory: first time a crosses 1.2 and b crosses -0.4
(both start on the far side), the largest excursion past truth after that crossing, and the
final values with his metric 0.5(da^2 + db^2) and the MSE over c(x).

Writes results/level2/{level2.json, level2_trajectories.png, PROVENANCE.json}.
"""

import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

_T0 = time.time()
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from common.src.provenance import git_state, write_provenance
from ekf.src.ekf import mse_ab, mse_c

A_T, B_T = 1.2, -0.4
OUT = ROOT / "baekf_sbp_sat" / "comparisons" / "vs_victor_baekf" / "results" / "level2"
EKFC = "ekf/comparisons/vs_victor_ekf/results"
BAC = "baekf_sbp_sat/comparisons/vs_victor_baekf/results/his_conditions"
OURS = [  # (label, run dir, his counterpart)
    ("ours, his EKF conditions, our P0", EKFC + "/EKF_his_prior", "EKF"),
    ("ours, his EKF conditions, his EKF cov.", EKFC + "/EKF_his_cov", "EKF"),
    ("ours, his BaEKF conditions, bias off", BAC + "/off/seed1", "BaEKF"),
    ("ours, his BaEKF cond., ESN (broadband)", BAC + "/esn_bb/seed1", "BaEKF"),
    ("ours, his BaEKF cond., ESN (his record)", BAC + "/esn_victor/seed1", "BaEKF"),
    ("ours, his BaEKF cov., bias off", BAC + "/hiscov_off/seed1", "BaEKF"),
    ("ours, his BaEKF cov., ESN (his record)", BAC + "/hiscov_esn_victor/seed1", "BaEKF"),
]


def crossing(t, v, truth, from_above):
    """First time v reaches truth, and the largest excursion past it afterwards."""
    past = v <= truth if from_above else v >= truth
    if not past.any():
        return None, None
    i = int(np.argmax(past))
    after = v[i:]
    over = float(truth - after.min()) if from_above else float(after.max() - truth)
    return float(t[i]), max(over, 0.0)


def describe(t, a, b, source, complete=True):
    ta, oa = crossing(t, a, A_T, from_above=True)
    tb, ob = crossing(t, b, B_T, from_above=False)
    x = np.linspace(0.0, 1.0, 51)
    return dict(source=source, t_end=float(t[-1]), a_end=float(a[-1]), b_end=float(b[-1]),
                mse_ab_end=mse_ab(a[-1], b[-1], A_T, B_T), mse_c_end=mse_c(a[-1], b[-1], A_T, B_T, x),
                a_crosses_truth_at=ta, a_overshoot=oa, b_crosses_truth_at=tb, b_overshoot=ob,
                complete=complete)


def main():
    git0 = git_state()
    rows = list(csv.DictReader(open(ROOT / "references" / "victor_extracted" / "victor_ab_trajectory.csv")))
    his = {}
    for name, src in (("BaEKF", "BaEKF_ab_acoustic_forcing_c_param_convective_test"),
                      ("EKF", "EKF_acoustic_forcing_c_param_copy")):
        r = [x for x in rows if x["source"] == src]
        his[name] = (np.array([float(x["t"]) for x in r]), np.array([float(x["a"]) for x in r]),
                     np.array([float(x["b"]) for x in r]))
    out = {"his_BaEKF": describe(*his["BaEKF"], "victor_ab_trajectory.csv, 6.3 BaEKF log"),
           "his_EKF": describe(*his["EKF"], "victor_ab_trajectory.csv, 6.3 EKF log (unit starts; "
                               "t = 20 not printed)", complete=False)}
    curves = []
    for label, run, counterpart in OURS:
        d = ROOT / run
        if (d / "ab_history.npz").exists():
            h = np.load(d / "ab_history.npz")
            t = np.concatenate([[0.0], h["t"]])
            prior = json.loads((d / "report.json").read_text())["prior"]
            a = np.concatenate([[prior["a0"]], h["a"]])
            b = np.concatenate([[prior["b0"]], h["b"]])
            out[label] = describe(t, a, b, run)
            curves.append((label, t, a, b, counterpart))
        elif (d / "diverged.json").exists():
            x = json.loads((d / "diverged.json").read_text())
            out[label] = dict(source=run, diverged_at=x["t_failed_forecast_to"], a=x["a"], b=x["b"])
        else:
            out[label] = dict(source=run, status="NOT RUN")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "level2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    for key, ls, col in (("BaEKF", "-", "k"), ("EKF", "--", "0.45")):
        t, a, b = his[key]
        ax[0].plot(t, a, ls, color=col, lw=1.6, label="Victor %s (his log)" % key)
        ax[1].plot(t, b, ls, color=col, lw=1.6)
    for i, (label, t, a, b, _) in enumerate(curves):
        ax[0].plot(t, a, lw=1.0, color="C%d" % i, label=label)
        ax[1].plot(t, b, lw=1.0, color="C%d" % i)
    for axi, v, lab in ((ax[0], A_T, "a"), (ax[1], B_T, "b")):
        axi.axhline(v, color="r", ls=":", lw=1)
        axi.set_ylabel(lab)
    ax[1].set_xlabel("t")
    ax[0].legend(fontsize=7, ncol=2)
    ax[0].set_title("From his prior (4, -2): his logs against our filter on his conditions", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "level2_trajectories.png", dpi=140)
    for k, v in out.items():
        print("%-42s %s" % (k, {kk: (round(vv, 4) if isinstance(vv, float) else vv)
                                for kk, vv in v.items() if kk not in ("source",)}))
    write_provenance(OUT, sys.argv, t_start=_T0, git=git0,
                     extra=dict(forcing_key="victor_wave600", prior=dict(a0=4.0, b0=-2.0)))


if __name__ == "__main__":
    main()
