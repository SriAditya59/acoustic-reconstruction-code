"""Open-loop (teacher-forced) check of the report ESNs on their validation duct.

    python bias_aware_ekf/runs/openloop_check.py

For each report ESN (ten mics, 20 training ducts; M = 0.1, 0.15, 0.2, 0.3) the reservoir is
driven from rest by the recorded model forecast y_model of the held-out validation duct
(a, b = 1.15, -0.5, seed 105, never trained on), exactly as in training; the prediction is
the readout. Targets: y_obs - y_model (noisy, what training fits) and y_true - y_model (the
bias alone). NMSE = mean((pred - target)^2) / mean(target^2) and the correlation are taken
after the washout. The all-channel noisy NMSE is the teacher_forced_val_nmse that
train_bias_esn.py recorded for the chosen candidate; it must reproduce. The microphone
reported is x = 0.12 (Barrero's Fig. 6.23).

The validation-duct data is train_bias_esn.py's cache (results/bias_aware_ekf/
bias_esn_training/data); a missing file is regenerated with its own make_case.

Writes results/bias_aware_ekf/openloop_check/{openloop.json, PROVENANCE.json}.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from bias_aware_ekf.runs import train_bias_esn as T
from bias_aware_ekf.src.bias_esn import ESN
from env.tools.provenance import git_state, write_provenance

OUT = ROOT / "results" / "bias_aware_ekf" / "openloop_check"
DATA = ROOT / "results" / "bias_aware_ekf" / "bias_esn_training" / "data"
X_FIG = 0.12
# Mach -> (model id in results/models and results.json, truth grid of its training data)
CASES = {0.1: ("esn_n20_M0.1", 201), 0.15: ("esn_n20_M0.15_baekfmics_bb", 51),
         0.2: ("esn_n20_M0.2", 201), 0.3: ("esn_n20_M0.3", 201)}


def nmse(pred, target):
    return float(np.mean((pred - target) ** 2) / np.mean(target ** 2))


def validation_data(mach, truth_nx, mics):
    """The held-out duct's cached training-data file, made if missing."""
    a, b, seed = T.VAL[0]
    if tuple(mics) != T.MICS:
        raise ValueError("ESN mics %r are not the default set" % (mics,))
    tag = "" if truth_nx == 201 else "_nx%d" % truth_nx
    path = DATA / ("M%g_a%g_b%g_s%d_T%g%s.npz" % (mach, a, b, seed, 20.0, tag))
    if not path.exists():
        args = dict(truth_nx=truth_nx, t_train=20.0, nx=51, assim_dt=0.01, std_obs=0.02,
                    forcing="broadband", he_cut=None, mics=T.MICS)
        DATA.mkdir(parents=True, exist_ok=True)
        T.make_case((mach, T.VAL[0], args, str(path)))
    return path


def one(mach, model_id, truth_nx, models):
    esn_path = ROOT / "results" / "models" / ("%s.npz" % model_id)
    npz = np.load(esn_path)
    esn = ESN.from_npz(esn_path)
    mics = [float(v) for v in npz["mic_x"]]
    if abs(float(npz["mach"]) - mach) > 1e-12:
        raise ValueError("%s is trained at M = %g" % (model_id, float(npz["mach"])))
    path = validation_data(mach, truth_nx, mics)
    d = np.load(path)
    if (float(d["a"]), float(d["b"]), int(d["seed"])) != T.VAL[0]:
        raise ValueError("%s is not the held-out validation duct" % path)
    U, t = d["y_model"], d["t"]
    tgt_obs, tgt_true = d["y_obs"] - U, d["y_true"] - U
    w = esn.cfg.n_wash
    R = esn.states(U)
    pred = np.hstack([R, np.full((R.shape[0], 1), esn.cfg.bias_out)]) @ esn.W_out
    j = int(np.argmin(np.abs(np.array(mics) - X_FIG)))
    s = slice(w, None)
    summary = next(v for k, v in models[model_id]["files"].items() if k.rsplit("/", 1)[-1].startswith("esn_M"))
    recorded = summary["best"]["teacher_forced_val_nmse"]
    rec = dict(mach=mach, esn="results/models/%s.npz" % model_id,
               hyperparameters=dict(rho=esn.cfg.rho, sigma_in=esn.cfg.sigma_in, tikh=esn.cfg.tikh),
               data=path.relative_to(ROOT).as_posix(), mic_x=mics, fig_channel=j, fig_x=mics[j],
               n_wash=w, n_steps=int(U.shape[0]), t_end=float(t[-1]),
               nmse_all_vs_noisy=nmse(pred[s], tgt_obs[s]),
               nmse_all_vs_bias=nmse(pred[s], tgt_true[s]),
               nmse_fig_vs_noisy=nmse(pred[s, j], tgt_obs[s, j]),
               nmse_fig_vs_bias=nmse(pred[s, j], tgt_true[s, j]),
               corr_fig_vs_bias=float(np.corrcoef(pred[s, j], tgt_true[s, j])[0, 1]),
               bias_rms_fig=float(np.sqrt(np.mean(tgt_true[s, j] ** 2))),
               pred_rms_fig=float(np.sqrt(np.mean(pred[s, j] ** 2))),
               sigma_obs=float(d["sigma"]),
               teacher_forced_val_nmse_recorded=recorded)
    rec["reproduces_recorded"] = bool(abs(rec["nmse_all_vs_noisy"] - recorded) < 1e-9)
    return rec


def main():
    t0, git0 = time.time(), git_state()
    models = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))["models"]
    recs = [one(m, mid, nx, models) for m, (mid, nx) in CASES.items()]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "openloop.json").write_text(json.dumps(dict(
        what="teacher-forced ESN bias on the validation duct (1.15, -0.5, seed 105); "
             "correlation and NMSE at the mic x = 0.12 against y_true - y_model, after the washout",
        cases=recs), indent=2))
    write_provenance(OUT, sys.argv, t_start=t0, git=git0)
    for r in recs:
        print("M = %g: corr x=0.12 %.3f, NMSE x=0.12 vs bias %.3f, all vs noisy %.4f (recorded %.4f, %s)"
              % (r["mach"], r["corr_fig_vs_bias"], r["nmse_fig_vs_bias"], r["nmse_all_vs_noisy"],
                 r["teacher_forced_val_nmse_recorded"], r["reproduces_recorded"]))


if __name__ == "__main__":
    main()
