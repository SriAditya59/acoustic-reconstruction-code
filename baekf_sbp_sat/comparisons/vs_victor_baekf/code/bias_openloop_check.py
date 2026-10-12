"""Open-loop (teacher-forced) check of the trained ESN bias models, after Victor's Fig. 6.23.

    python baekf_sbp_sat/comparisons/vs_victor_baekf/code/bias_openloop_check.py

Victor's Fig. 6.23 shows ESN-predicted bias tracking the true bias at the
second microphone (x = 0.12), while his filter's in-loop bias is identically
zero (WHY_VICTOR_BAEKF_FAILS.pdf). One reading: the figure is an offline,
teacher-forced evaluation. This driver makes that evaluation for this repo's
ESNs on the held-out validation duct (1.15, -0.5, seed 105, never trained on)
and sets it beside the same ESN's closed-loop liveness numbers.

Teacher-forced: the reservoir is driven from rest by the duct's recorded model
forecast y_model, exactly as in training; prediction b_f = readout. Target
y_obs - y_model (noisy, what training fits) and y_true - y_model (the bias
alone). NMSE = mean((b_f - target)^2) / mean(target^2) over the steps after
the washout. The all-channel noisy NMSE is the number train_bias_esn.py
recorded as teacher_forced_val_nmse; this driver checks that it reproduces.

Writes baekf_sbp_sat/comparisons/vs_victor_baekf/results/openloop_fig623/{openloop.json, openloop_M*.npz,
figures/fig623_M*.png, PROVENANCE.json}.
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
from baekf_sbp_sat.src.bias_esn import ESN

OUT = ROOT / "baekf_sbp_sat" / "comparisons" / "vs_victor_baekf" / "results" / "openloop_fig623"
DATA = ROOT / "baekf_sbp_sat" / "results" / "bias_esn_training" / "data"
X_FIG = 0.12            # Victor's Fig. 6.23: second microphone

# (Mach, ESN, held-out duct data, closed-loop run whose report holds the liveness record)
CASES = [
    (0.1, "baekf_sbp_sat/results/bias_esn_training/n20/esn_M0.1.npz", "M0.1_a1.15_b-0.5_s105_T20.npz",
     "baekf_sbp_sat/results/bias_stage2b_esn/n20/on_M0.1/report.json"),
    (0.15, "baekf_sbp_sat/results/bias_esn_training/n20_M0.15/esn_M0.15.npz",
     "M0.15_a1.15_b-0.5_s105_T20_mthesis_nx51.npz",
     "baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings/C_biason_Q0/report.json"),
    (0.2, "baekf_sbp_sat/results/bias_esn_training/n20/esn_M0.2.npz", "M0.2_a1.15_b-0.5_s105_T20.npz",
     "baekf_sbp_sat/results/bias_stage2b_esn/n20/on_M0.2/report.json"),
    (0.3, "baekf_sbp_sat/results/bias_esn_training/n20/esn_M0.3.npz", "M0.3_a1.15_b-0.5_s105_T20.npz",
     "baekf_sbp_sat/results/bias_stage2b_esn/n20/on_M0.3/report.json"),
]
LEGACY_MICS = (0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1.0)


def nmse(pred, target):
    return float(np.mean((pred - target) ** 2) / np.mean(target ** 2))


def one(mach, esn_rel, data_name, closed_rel):
    esn_npz = np.load(ROOT / esn_rel)
    esn = ESN.from_npz(ROOT / esn_rel)
    mics = esn_npz["mic_x"] if "mic_x" in esn_npz.files else np.array(LEGACY_MICS)
    d = np.load(DATA / data_name)
    if float(d["a"]) != 1.15 or float(d["b"]) != -0.5 or int(d["seed"]) != 105:
        raise ValueError("%s is not the held-out validation duct" % data_name)
    U, t = d["y_model"], d["t"]
    tgt_obs, tgt_true = d["y_obs"] - U, d["y_true"] - U
    w = esn.cfg.n_wash
    R = esn.states(U)
    pred = np.hstack([R, np.full((R.shape[0], 1), esn.cfg.bias_out)]) @ esn.W_out
    j = int(np.argmin(np.abs(mics - X_FIG)))
    s = slice(w, None)
    rec = dict(
        mach=mach, esn=esn_rel, data=(DATA / data_name).relative_to(ROOT).as_posix(),
        mic_x=[float(v) for v in mics], fig_channel=j, fig_x=float(mics[j]),
        n_wash=w, n_steps=int(U.shape[0]), t_end=float(t[-1]),
        nmse_all_vs_noisy=nmse(pred[s], tgt_obs[s]),
        nmse_all_vs_bias=nmse(pred[s], tgt_true[s]),
        nmse_fig_vs_noisy=nmse(pred[s, j], tgt_obs[s, j]),
        nmse_fig_vs_bias=nmse(pred[s, j], tgt_true[s, j]),
        corr_fig_vs_bias=float(np.corrcoef(pred[s, j], tgt_true[s, j])[0, 1]),
        bias_rms_fig=float(np.sqrt(np.mean(tgt_true[s, j] ** 2))),
        sigma_obs=float(d["sigma"]))
    trained = json.loads((ROOT / esn_rel).with_suffix(".json").read_text())
    rec["teacher_forced_val_nmse_recorded"] = trained["best"]["teacher_forced_val_nmse"]
    rec["reproduces_recorded"] = bool(abs(rec["nmse_all_vs_noisy"]
                                          - rec["teacher_forced_val_nmse_recorded"]) < 1e-9)
    closed = json.loads((ROOT / closed_rel).read_text())["bias"]
    rec["closed_loop"] = dict(run=closed_rel, max_abs_bf=closed["max_abs_bf"],
                              max_abs_J=closed["max_abs_J"],
                              bf_rms_last_unit=closed["bf_rms_last_unit"])
    np.savez(OUT / ("openloop_M%g.npz" % mach), t=t, pred=pred[:, j],
             target_noisy=tgt_obs[:, j], target_bias=tgt_true[:, j], n_wash=w,
             x=mics[j])
    return rec


def plot(rec):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = np.load(OUT / ("openloop_M%g.npz" % rec["mach"]))
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(d["t"], d["target_noisy"], color="0.75", lw=0.5, label="y_obs − y_model (noisy target)")
    ax.plot(d["t"], d["target_bias"], color="k", lw=0.9, label="y_true − y_model (bias)")
    ax.plot(d["t"], d["pred"], color="C3", lw=0.9, ls="--", label="ESN, teacher-forced")
    ax.axvline(d["t"][int(d["n_wash"])], color="0.5", lw=0.6, ls=":")
    ax.set_xlabel("t")
    ax.set_ylabel("bias at x = %.2f" % float(d["x"]))
    ax.set_title("M = %g, held-out duct, NMSE vs bias %.3f" % (rec["mach"], rec["nmse_fig_vs_bias"]),
                 fontsize=9)
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "figures" / ("fig623_M%g.png" % rec["mach"]), dpi=140)
    plt.close(fig)


def main():
    git0 = git_state()
    OUT.mkdir(parents=True, exist_ok=True)
    recs = [one(*c) for c in CASES]
    for r in recs:
        plot(r)
    (OUT / "openloop.json").write_text(json.dumps(recs, indent=2))
    print("| M | NMSE x=0.12 vs bias | NMSE all vs bias | NMSE all vs noisy (recorded) "
          "| corr x=0.12 | closed-loop max|b_f| | max|J| | b_f RMS last unit |")
    for r in recs:
        c = r["closed_loop"]
        print("| %g | %.4f | %.4f | %.4f (%.4f) | %.3f | %.3f | %.3f | %.4f |"
              % (r["mach"], r["nmse_fig_vs_bias"], r["nmse_all_vs_bias"],
                 r["nmse_all_vs_noisy"], r["teacher_forced_val_nmse_recorded"],
                 r["corr_fig_vs_bias"], c["max_abs_bf"], c["max_abs_J"],
                 c["bf_rms_last_unit"]))
    write_provenance(OUT, sys.argv, t_start=_T0, git=git0)


if __name__ == "__main__":
    main()
