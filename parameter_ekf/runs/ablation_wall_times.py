"""Wall times of the process-noise / analysis-interval ablation (report Table 6.3).

    python parameter_ekf/runs/ablation_wall_times.py

The six runs A, B, C, D, C2, D2 are filed in results/results.json under
filters/parameter_ekf/ablation_Q/<run>; their run folders no longer exist. Each report.json
recorded `seconds` (truth, loop) and each PROVENANCE.json `wall_seconds`. This collects them
per run: loop time (the filter alone), report total (truth + loop) and the wall time of the
whole process.

Writes results/parameter_ekf/ablation_wall_times/{wall_times.json, PROVENANCE.json}; file it with
    python env/tools/harvest_results.py --add-study ablation_wall_times results/parameter_ekf/ablation_wall_times
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from env.tools.provenance import git_state, write_provenance

RUNS = ("A", "B", "C", "D", "C2", "D2")
OUT = ROOT / "results" / "parameter_ekf" / "ablation_wall_times"


def main():
    t0, git0 = time.time(), git_state()
    doc = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))
    runs = {}
    for r in RUNS:
        key = "parameter_ekf/ablation_Q/%s" % r
        files = doc["filters"][key]["files"]
        sec = files["report"]["seconds"]
        flt = files["report"]["filter"]
        runs[r] = dict(source="results.json /filters/%s/files" % key.replace("/", "~1"),
                       assim_dt=flt.get("assim_dt"), q_param=flt.get("q_param"),
                       n_updates=flt.get("n_updates"),
                       truth_seconds=sec["truth"], loop_seconds=sec["loop"],
                       total_seconds=sec["truth"] + sec["loop"],
                       process_wall_seconds=files["PROVENANCE"]["wall_seconds"],
                       hostname=files["PROVENANCE"].get("hostname"), utc=files["PROVENANCE"].get("utc"))
    out = dict(what="wall times of the Table 6.3 runs: loop (filter only), total = truth + loop "
                    "(report.json seconds), process wall time (PROVENANCE.json)",
               runs=runs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "wall_times.json").write_text(json.dumps(out, indent=2))
    write_provenance(OUT, sys.argv, t_start=t0, git=git0)
    for r, v in runs.items():
        print("%-3s loop %6.1f s  total %6.1f s  process %6.1f s"
              % (r, v["loop_seconds"], v["total_seconds"], v["process_wall_seconds"]))


if __name__ == "__main__":
    main()
