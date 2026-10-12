"""Tabulate the runs on Victor's 6.3 conditions (both filters), both metrics, all seeds.

    python baekf_sbp_sat/comparisons/vs_victor_baekf/code/his_conditions_summary.py

Reads ekf/comparisons/vs_victor_ekf/results/<run>/ and
baekf_sbp_sat/comparisons/vs_victor_baekf/results/his_conditions/<config>/seed<k>/;
writes results/his_conditions/summary.{json,md}. His published values (parameter MSE,
0.5((a-1.2)^2 + (b+0.4)^2)): EKF 6.029e-4, BaEKF 5.677e-4.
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

PUB = dict(EKF=6.029e-4, BaEKF=5.677e-4)
EKFR = ROOT / "ekf/comparisons/vs_victor_ekf/results"
BAR = ROOT / "baekf_sbp_sat/comparisons/vs_victor_baekf/results/his_conditions"
EKF_RUNS = ("EKF_ours_prior", "EKF_his_prior", "EKF_his_cov")
BA_CONFIGS = ("off_ours_prior", "esn_bb_ours_prior", "esn_victor_ours_prior", "off", "esn_bb",
              "esn_victor", "hiscov_off", "hiscov_esn_bb", "hiscov_esn_victor")


def load(d):
    if (d / "report.json").exists():
        r = json.loads((d / "report.json").read_text())
        f = r["final"]
        return dict(ok=True, a=f["a"], b=f["b"], mse_ab=f["mse_ab"], mse_c=f["mse_c"],
                    mse_c_mics=f["mse_c_mics"], sd_a=f["sd_a"],
                    innov=f["innov_rms_window"] / r["filter"]["sigma_obs"],
                    bias=None if r["bias"] is None else dict(max_abs_bf=r["bias"]["max_abs_bf"],
                                                             max_abs_J=r["bias"]["max_abs_J"]))
    x = json.loads((d / "diverged.json").read_text())
    return dict(ok=False, t_fail=x["t_failed_forecast_to"], a=x["a"], b=x["b"])


def stats(vals, key):
    v = np.array([x[key] for x in vals if x["ok"]])
    return None if v.size == 0 else dict(median=float(np.median(v)), min=float(v.min()),
                                         max=float(v.max()), n=int(v.size))


def main():
    git0 = git_state()
    out = dict(published=PUB, metric="0.5((a-1.2)^2 + (b+0.4)^2)", ekf={}, baekf={})
    for r in EKF_RUNS:
        out["ekf"][r] = load(EKFR / r)
    for c in BA_CONFIGS:
        seeds = [load(BAR / c / ("seed%d" % s)) for s in range(6)]
        out["baekf"][c] = dict(seeds=seeds, n_diverged=sum(not s["ok"] for s in seeds),
                               mse_ab=stats(seeds, "mse_ab"), mse_c=stats(seeds, "mse_c"),
                               a=stats(seeds, "a"), b=stats(seeds, "b"))
    (BAR / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    md = ["His EKF conditions (eq. 6.10 mics, noise-free; one deterministic run each):", "",
          "| run | a(20) | b(20) | MSE(a,b) | / his EKF 6.029e-4 | MSE over c(x) | innov / sigma |",
          "|---|---|---|---|---|---|---|"]
    for r in EKF_RUNS:
        x = out["ekf"][r]
        md.append("| %s | %.5f | %.5f | %.3e | %.1f | %.3e | %.2f |" % (r, x["a"], x["b"], x["mse_ab"],
                  x["mse_ab"] / PUB["EKF"], x["mse_c"], x["innov"]))
    md += ["", "His BaEKF conditions (mics to x = 1.00, noise 0.02 max|y|; 6 noise seeds each):", "",
           "| config | diverged | MSE(a,b) median [min, max] | / his BaEKF 5.677e-4 (median) | MSE over c(x) median | a median | b median |",
           "|---|---|---|---|---|---|---|"]
    for c in BA_CONFIGS:
        x = out["baekf"][c]
        if x["mse_ab"] is None:
            md.append("| %s | %d of 6 | — | — | — | — | — |" % (c, x["n_diverged"]))
            continue
        m = x["mse_ab"]
        md.append("| %s | %d of 6 | %.3e [%.3e, %.3e] | %.2f | %.3e | %.4f | %.4f |"
                  % (c, x["n_diverged"], m["median"], m["min"], m["max"], m["median"] / PUB["BaEKF"],
                     x["mse_c"]["median"], x["a"]["median"], x["b"]["median"]))
    (BAR / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    write_provenance(BAR, sys.argv, t_start=_T0, git=git0,
                     extra=dict(forcing_key="victor_wave600"), name="PROVENANCE_summary.json")


if __name__ == "__main__":
    main()
