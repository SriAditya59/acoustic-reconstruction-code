"""Our EKF on the conditions of Victor's section 6.3 EKF, truth from our solver.

    python ekf/comparisons/vs_victor_ekf/code/run_his_conditions.py

His EKF, from his code (references/victor_extracted/victor_settings_extracted.json, EKF_6_3):
truth M = 0.15, filter M = 0, T = 20, Nx = 51, his forcing record (victor_wave600), mics
eq. (6.10) (--convention thesis), noise-free data, prior (a, b) = (4, -2). Every run here
uses exactly those data conditions; they differ only in the filter's own settings:

  EKF_ours_prior   our filter, Q = 0, P0 (0, 0.25, 0.25), prior (1, 0)   - the prior effect
  EKF_his_prior    our filter, Q = 0, P0 (0, 0.25, 0.25), prior (4, -2)
  EKF_his_cov      his EKF covariances: P0 0.25 on everything, R 2.5e-3, Q 2.5e-11 per
                   step on state and (a, b) = 2.5e-6 per unit time; prior (4, -2)

Noise-free data: each configuration is one deterministic run, no noise seeds.
Writes ekf/comparisons/vs_victor_ekf/results/<run>/ (run_ekf.py output + PROVENANCE.json).
"""

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RES = "ekf/comparisons/vs_victor_ekf/results"
COMMON = ["--mach", "0.15", "--mach-filter", "0", "--t-stop", "20", "--truth-nx", "51",
          "--nx", "51", "--convention", "thesis", "--outlet", "impedance",
          "--a-true", "1.2", "--b-true", "-0.4", "--assim-dt", "0.01",
          "--forcing", "victor_wave600", "--no-noise",
          "--truth-path", RES + "/truth_M0.15_T20_victor.npz",
          "--report-times", "1,2,5,10,15,20"]
OURS_P0 = ["--p0-state", "0", "--p0-a", "0.25", "--p0-b", "0.25", "--q-param", "0"]
RUNS = {
    "EKF_ours_prior": ["--a0", "1.0", "--b0", "0.0"] + OURS_P0,
    "EKF_his_prior": ["--a0", "4.0", "--b0", "-2.0"] + OURS_P0,
    "EKF_his_cov": ["--a0", "4.0", "--b0", "-2.0", "--p0-state", "0.25", "--p0-a", "0.25",
                    "--p0-b", "0.25", "--r-abs", "2.5e-3", "--q-state", "2.5e-6",
                    "--q-param", "2.5e-6"],
}


def main():
    py = sys.executable
    (ROOT / RES / "logs").mkdir(parents=True, exist_ok=True)
    # the truth once, by the first run; the others reuse it
    first, *rest = RUNS
    cmd = [py, "ekf/runs/run_ekf.py"] + COMMON + RUNS[first] + ["--outdir", "%s/%s" % (RES, first)]
    t0 = time.time()
    with open(ROOT / RES / "logs" / (first + ".log"), "w") as log:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    print(first, "exit", rc, "%.0f s" % (time.time() - t0), flush=True)
    procs = {}
    for name in rest:
        cmd = [py, "ekf/runs/run_ekf.py"] + COMMON + RUNS[name] + ["--outdir", "%s/%s" % (RES, name)]
        log = open(ROOT / RES / "logs" / (name + ".log"), "w")
        procs[name] = (subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT), log)
    for name, (p, log) in procs.items():
        print(name, "exit", p.wait(), flush=True)
        log.close()


if __name__ == "__main__":
    main()
