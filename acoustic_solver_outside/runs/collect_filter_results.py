"""Outside-form filter runs next to the stored inside-form runs (results/results.json).

    python acoustic_solver_outside/runs/collect_filter_results.py
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "acoustic_solver_outside" / "results" / "runs"
STORED = json.loads((ROOT / "results" / "results.json").read_text())["filters"]
SW = "bias_aware_ekf/bandwidth_sweep/He2.33_prior1_0_%s/seed%d"

CASES = {  # name -> (outside run folder, stored inside key)
    ("bias off", 0): ("He2.33_ekf_off", SW % ("off", 0)),
    ("bias off", 1): ("He2.33_ekf_off_seed1", SW % ("off", 1)),
    ("bias off", 2): ("He2.33_ekf_off_seed2", SW % ("off", 2)),
    ("bias on", 0): ("He2.33_baekf_on_seed0", SW % ("on", 0)),
    ("bias on", 1): ("He2.33_baekf_on_seed1", SW % ("on", 1)),
    ("bias on", 2): ("He2.33_baekf_on_seed2", SW % ("on", 2)),
}


def outside(folder):
    f = json.loads((RUNS / folder / "report.json").read_text())["final"]
    return dict(a=f["a"], b=f["b"], mse_ab=f["mse_ab"], mse_c=f["mse_c"])


def inside(key):
    s = STORED[key]["summary"]
    return dict(a=s["a"], b=s["b"], mse_ab=s["mse_ab"], mse_c=s["mse_c"])


def main():
    rows, out = [], {}
    for (name, seed), (folder, key) in CASES.items():
        o, i = outside(folder), inside(key)
        out["%s seed%d" % (name, seed)] = dict(outside=o, inside_stored=i)
        rows.append((name, seed, i, o))
    summary = {}
    for name in ("bias off", "bias on"):
        sel = [r for r in rows if r[0] == name]
        summary[name] = dict(
            inside_median_mse_ab=float(np.median([r[2]["mse_ab"] for r in sel])),
            outside_median_mse_ab=float(np.median([r[3]["mse_ab"] for r in sel])))
    ratio = lambda k: summary["bias off"][k] / summary["bias on"][k]
    summary["ratio_off_over_on"] = dict(inside=ratio("inside_median_mse_ab"),
                                        outside=ratio("outside_median_mse_ab"))
    out["summary"] = summary
    (ROOT / "acoustic_solver_outside" / "results" / "filter_comparison.json").write_text(
        json.dumps(out, indent=2))
    print("%-9s %-4s | %-22s | %-22s | mse_ab in -> out" % ("", "seed", "inside a, b", "outside a, b"))
    for name, seed, i, o in rows:
        print("%-9s %-4d | %8.4f %9.4f | %8.4f %9.4f | %.5f -> %.5f"
              % (name, seed, i["a"], i["b"], o["a"], o["b"], i["mse_ab"], o["mse_ab"]))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
