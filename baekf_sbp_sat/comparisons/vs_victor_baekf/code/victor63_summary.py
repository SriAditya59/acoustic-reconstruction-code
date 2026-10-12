"""Tabulate baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings: every run's MSE_c against
Victor's published 6.3 values, plus the noise-seed spread.

    python baekf_sbp_sat/comparisons/vs_victor_baekf/code/victor63_summary.py

Reads each run's report.json (or diverged.json) and writes summary.json and
summary.md next to them. The seed-0 run of a configuration is its main run
(A..H); seeds 1-5 live in seeds/<cfg>_seed<s>/.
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

V = ROOT / "baekf_sbp_sat" / "comparisons" / "vs_victor_baekf" / "results" / "prose_settings"
# his published 6.3 values; the metric is 0.5((a - 1.2)^2 + (b + 0.4)^2), a parameter
# MSE (his comparison/plot_comparison.ipynb cell 16), not an MSE over c(x)
PUBLISHED = dict(MSEab_EKF=6.029e-4, MSEab_BaEKF=5.677e-4)
RUNS = [
    ("A", "A_biasoff_Q0_P0ours", "bias off, Q = 0, P0 ours"),
    ("B", "B_biasoff_Qvictor", "bias off, Q_c = 0.5/unit time (thesis prose)"),
    ("C", "C_biason_Q0", "ESN M = 0.15, Q = 0"),
    ("D", "D_biason_Qvictor", "ESN M = 0.15, Q_c = 0.5/unit time"),
    ("E", "E_biasoff_Q0_P0victor", "bias off, P0 = 0.5 (prose) on state and a, b"),
    ("E2", "E2_biasoff_Q0_P0abvictor", "bias off, P0 = 0.5 on a, b only"),
    ("F", "F_biasoff_Q0_Rvictor", "A + R = 5e-4 absolute (prose)"),
    ("G", "G_biasoff_Q0_Qxvictor", "A + state noise Qx = 0.5/unit time"),
    ("H", "H_biasoff_allvictor", "prose P0, R, Qx, Q_c together"),
]
SEEDED = ("C", "G", "H")


def mse_ab(a, b):
    return 0.5 * ((a - 1.2) ** 2 + (b + 0.4) ** 2)


def load(d):
    if (d / "report.json").exists():
        r = json.loads((d / "report.json").read_text())
        f = r["final"]
        return dict(diverged=False, t=f["t"], a=f["a"], b=f["b"],
                    a_err_pct=f["a_err_pct"], b_err_pct=f["b_err_pct"],
                    mse_ab=mse_ab(f["a"], f["b"]),
                    mse_c=f["mse_c"], rms_c=f["rms_c"], mse_c_mics=f["mse_c_mics"],
                    sd_a=f["sd_a"], sd_b=f["sd_b"],
                    innov_over_sigma=f["innov_rms_window"] / r["filter"]["sigma_obs"],
                    loop_s=r["seconds"]["loop"],
                    bias=r["bias"], noise_seed=r["filter"]["noise_seed"],
                    table={round(x["t"], 6): x["mse_c"] for x in r["table"]})
    x = json.loads((d / "diverged.json").read_text())
    return dict(diverged=True, t_fail=x["t_failed_forecast_to"], a=x["a"], b=x["b"],
                min_c=x["min_c"])


def spread(v):
    v = np.asarray(v)
    return dict(values=v.tolist(), median=float(np.median(v)), min=float(v.min()),
                max=float(v.max()), max_over_min=float(v.max() / v.min()))


def main():
    git0 = git_state()
    runs = {k: dict(dir=name, what=what, **load(V / name)) for k, name, what in RUNS}
    seeds = {}
    for k in SEEDED:
        vals = [runs[k]] + [load(V / "seeds" / ("%s_seed%d" % (k, s))) for s in range(1, 6)]
        ok = [v for v in vals if not v["diverged"]]
        seeds[k] = dict(n=len(vals), n_diverged=len(vals) - len(ok),
                        mse_ab=spread([v["mse_ab"] for v in ok]),
                        mse_c=spread([v["mse_c"] for v in ok]),
                        a=[v["a"] for v in vals], b=[v["b"] for v in vals])
    out = dict(published=PUBLISHED, published_metric="0.5((a-1.2)^2 + (b+0.4)^2)",
               runs=runs, seeds=seeds,
               published_gap_pct=100 * (PUBLISHED["MSEab_EKF"] - PUBLISHED["MSEab_BaEKF"])
               / PUBLISHED["MSEab_EKF"])
    (V / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    md = ["| run | setting | a(20) | b(20) | MSE(a,b) his metric | / his BaEKF | MSE over c(x) | innov RMS / sigma |",
          "|---|---|---|---|---|---|---|---|"]
    for k, _, _ in RUNS:
        r = runs[k]
        if r["diverged"]:
            md.append("| %s | %s | diverged: c(x) < 0 at t = %.3f (a = %.3f, b = %.3f) | | — | — | — | — |"
                      % (k, r["what"], r["t_fail"], r["a"], r["b"]))
        else:
            md.append("| %s | %s | %.5f | %.5f | %.3e | %.2f | %.3e | %.2f |"
                      % (k, r["what"], r["a"], r["b"], r["mse_ab"],
                         r["mse_ab"] / PUBLISHED["MSEab_BaEKF"], r["mse_c"], r["innov_over_sigma"]))
    md.append("| Victor EKF | published, not reproduced here | | | %.3e | %.2f | not published | |"
              % (PUBLISHED["MSEab_EKF"], PUBLISHED["MSEab_EKF"] / PUBLISHED["MSEab_BaEKF"]))
    md.append("| Victor BaEKF | published, not reproduced here | | | %.3e | 1.00 | not published | |"
              % PUBLISHED["MSEab_BaEKF"])
    md += ["", "| config | metric | per seed 0..5 | median | min | max | max/min |",
           "|---|---|---|---|---|---|---|"]
    for k in SEEDED:
        for m, lab in (("mse_ab", "MSE(a,b)"), ("mse_c", "MSE over c(x)")):
            s = seeds[k][m]
            md.append("| %s | %s | %s | %.3e | %.3e | %.3e | %.1f |"
                      % (k, lab, ", ".join("%.2e" % v for v in s["values"]),
                         s["median"], s["min"], s["max"], s["max_over_min"]))
    (V / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    write_provenance(V, sys.argv, t_start=_T0, git=git0)


if __name__ == "__main__":
    main()
