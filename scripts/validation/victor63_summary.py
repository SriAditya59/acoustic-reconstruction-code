"""Tabulate validation/05_filter_vs_victor_published: every run's MSE_c against
Victor's published 6.3 values, plus the noise-seed spread.

    python scripts/validation/victor63_summary.py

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
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.reporting.provenance import git_state, write_provenance

V = ROOT / "validation" / "05_filter_vs_victor_published"
PUBLISHED = dict(MSEc_EKF=6.029e-4, MSEc_BaEKF=5.677e-4)   # [V] p. 71, REFERENCE_VALUES.md
RUNS = [
    ("A", "A_biasoff_Q0_P0ours", "bias off, Q = 0, P0 ours"),
    ("B", "B_biasoff_Qvictor", "bias off, his Q_c = 0.5/unit time"),
    ("C", "C_biason_Q0", "ESN M = 0.15, Q = 0"),
    ("D", "D_biason_Qvictor", "ESN M = 0.15, his Q_c"),
    ("E", "E_biasoff_Q0_P0victor", "bias off, his P0 = 0.5 (state and a, b)"),
    ("E2", "E2_biasoff_Q0_P0abvictor", "bias off, P0 = 0.5 on a, b only"),
    ("F", "F_biasoff_Q0_Rvictor", "A + his R = 5e-4 absolute"),
    ("G", "G_biasoff_Q0_Qxvictor", "A + his state noise Qx = 0.5/unit time"),
    ("H", "H_biasoff_allvictor", "his P0, R, Qx, Q_c together"),
]
SEEDED = ("C", "G", "H")


def load(d):
    if (d / "report.json").exists():
        r = json.loads((d / "report.json").read_text())
        f = r["final"]
        return dict(diverged=False, t=f["t"], a=f["a"], b=f["b"],
                    a_err_pct=f["a_err_pct"], b_err_pct=f["b_err_pct"],
                    mse_c=f["mse_c"], rms_c=f["rms_c"], mse_c_mics=f["mse_c_mics"],
                    sd_a=f["sd_a"], sd_b=f["sd_b"],
                    innov_over_sigma=f["innov_rms_window"] / r["filter"]["sigma_obs"],
                    loop_s=r["seconds"]["loop"],
                    bias=r["bias"], noise_seed=r["filter"]["noise_seed"],
                    table={round(x["t"], 6): x["mse_c"] for x in r["table"]})
    x = json.loads((d / "diverged.json").read_text())
    return dict(diverged=True, t_fail=x["t_failed_forecast_to"], a=x["a"], b=x["b"],
                min_c=x["min_c"])


def main():
    git0 = git_state()
    runs = {k: dict(dir=name, what=what, **load(V / name)) for k, name, what in RUNS}
    seeds = {}
    for k in SEEDED:
        vals = [runs[k]] + [load(V / "seeds" / ("%s_seed%d" % (k, s))) for s in range(1, 6)]
        m = np.array([v["mse_c"] for v in vals if not v["diverged"]])
        seeds[k] = dict(n=len(vals), n_diverged=sum(v["diverged"] for v in vals),
                        mse_c=m.tolist(), median=float(np.median(m)),
                        min=float(m.min()), max=float(m.max()),
                        max_over_min=float(m.max() / m.min()),
                        a=[v["a"] for v in vals], b=[v["b"] for v in vals])
    out = dict(published=PUBLISHED, runs=runs, seeds=seeds,
               published_gap_pct=100 * (PUBLISHED["MSEc_EKF"] - PUBLISHED["MSEc_BaEKF"])
               / PUBLISHED["MSEc_EKF"])
    (V / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    md = ["| run | setting | a(20) | b(20) | MSE_c(20) | RMS_c(20) | MSE_c / Victor EKF | innov RMS / sigma | loop s |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, _, _ in RUNS:
        r = runs[k]
        if r["diverged"]:
            md.append("| %s | %s | diverged: c(x) < 0 at t = %.3f (a = %.3f, b = %.3f) | | — | — | — | — | — |"
                      % (k, r["what"], r["t_fail"], r["a"], r["b"]))
        else:
            md.append("| %s | %s | %.5f | %.5f | %.3e | %.3e | %.2f | %.2f | %.0f |"
                      % (k, r["what"], r["a"], r["b"], r["mse_c"], r["rms_c"],
                         r["mse_c"] / PUBLISHED["MSEc_EKF"], r["innov_over_sigma"], r["loop_s"]))
    md.append("| Victor EKF | published, not reproduced here | | | %.3e | %.3e | 1.00 | | |"
              % (PUBLISHED["MSEc_EKF"], PUBLISHED["MSEc_EKF"] ** 0.5))
    md.append("| Victor BaEKF | published, not reproduced here | | | %.3e | %.3e | %.2f | | |"
              % (PUBLISHED["MSEc_BaEKF"], PUBLISHED["MSEc_BaEKF"] ** 0.5,
                 PUBLISHED["MSEc_BaEKF"] / PUBLISHED["MSEc_EKF"]))
    md += ["", "| config | noise seeds | MSE_c(20) per seed (0..5) | median | min | max | max/min |",
           "|---|---|---|---|---|---|---|"]
    for k in SEEDED:
        s = seeds[k]
        md.append("| %s | %d (%d diverged) | %s | %.3e | %.3e | %.3e | %.1f |"
                  % (k, s["n"], s["n_diverged"], ", ".join("%.2e" % v for v in s["mse_c"]),
                     s["median"], s["min"], s["max"], s["max_over_min"]))
    (V / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    write_provenance(V, sys.argv, t_start=_T0, git=git0, name="PROVENANCE_summary.json")


if __name__ == "__main__":
    main()
