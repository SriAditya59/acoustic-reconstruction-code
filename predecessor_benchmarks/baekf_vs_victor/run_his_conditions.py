"""Our filter, bias-off and bias-aware, on the conditions of Victor's section 6.3 BaEKF.

    python predecessor_benchmarks/baekf_vs_victor/run_his_conditions.py [config ...]

His BaEKF, from his code (references/victor_extracted/victor_settings_extracted.json,
BaEKF_6_3): truth M = 0.15, filter M = 0, T = 20, Nx = 51, his forcing record
(victor_wave600), mics linspace(1, 50, 10) -> x = 0.02 ... 1.00 (--convention baekf on 51
nodes), noise 0.02 max|y| (global), prior (a, b) = (4, -2). Every run uses those data
conditions, truth from our solver, noise seeds 0-5:

  off_ours_prior     bias off, Q = 0, P0 (0, 0.25, 0.25), prior (1, 0)      - prior effect
  off                bias off, Q = 0, P0 (0, 0.25, 0.25), prior (4, -2)
  esn_bb             + ESN trained on broadband ducts
  esn_victor         + ESN trained on ducts forced by his record
  esn_*_ours_prior   the two ESN runs from prior (1, 0)
  hiscov_off         his BaEKF covariances: P0 5e-3 state / 0.04 a / 0.01 b, Q 5e-6 per
                     step = 0.5 per unit time on state and (a, b), R 0.04; bias off
  hiscov_esn_bb      + ESN broadband
  hiscov_esn_victor  + ESN his record

Writes results/baekf_vs_victor/his_conditions/<config>/seed<k>/.
"""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = "results/baekf_vs_victor/his_conditions"
ESN = "results/bias_aware_ekf/bias_esn_training/n20_M0.15_baekfmics_%s/esn_M0.15.npz"
COMMON = ["--mach", "0.15", "--mach-filter", "0", "--t-stop", "20", "--truth-nx", "51",
          "--nx", "51", "--convention", "baekf", "--outlet", "impedance",
          "--a-true", "1.2", "--b-true", "-0.4", "--assim-dt", "0.01",
          "--forcing", "victor_wave600", "--std-obs", "0.02",
          "--truth-path", RES + "/truth_M0.15_T20_victor.npz",
          "--report-times", "1,2,5,10,15,20"]
OURS = ["--p0-state", "0", "--p0-a", "0.25", "--p0-b", "0.25", "--q-param", "0"]
HIS = ["--p0-state", "5e-3", "--p0-a", "0.04", "--p0-b", "0.01", "--q-state", "0.5",
       "--q-param", "0.5", "--r-abs", "0.04"]
HISPRIOR = ["--a0", "4.0", "--b0", "-2.0"]
CONFIGS = {
    "off_ours_prior": ["--a0", "1.0", "--b0", "0.0"] + OURS,
    "off": HISPRIOR + OURS,
    "esn_bb": HISPRIOR + OURS + ["--bias-esn", ESN % "bb"],
    "esn_victor": HISPRIOR + OURS + ["--bias-esn", ESN % "victor"],
    # the bias model without his prior: separates a prior failure from a bias-model one
    "esn_bb_ours_prior": ["--a0", "1.0", "--b0", "0.0"] + OURS + ["--bias-esn", ESN % "bb"],
    "esn_victor_ours_prior": ["--a0", "1.0", "--b0", "0.0"] + OURS + ["--bias-esn", ESN % "victor"],
    "hiscov_off": HISPRIOR + HIS,
    "hiscov_esn_bb": HISPRIOR + HIS + ["--bias-esn", ESN % "bb"],
    "hiscov_esn_victor": HISPRIOR + HIS + ["--bias-esn", ESN % "victor"],
}
SEEDS = range(6)


def one(config, seed):
    out = "%s/%s/seed%d" % (RES, config, seed)
    (ROOT / out).mkdir(parents=True, exist_ok=True)
    # bias-aware configs need the ESN, which only run_baekf.py supplies
    driver = ("bias_aware_ekf/runs/run_baekf.py" if "--bias-esn" in CONFIGS[config]
              else "parameter_ekf/runs/run_ekf.py")
    cmd = ([sys.executable, driver] + COMMON + CONFIGS[config]
           + ["--noise-seed", str(seed), "--outdir", out])
    with open(ROOT / out / "run.log", "w") as log:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    print("%-20s seed %d exit %d" % (config, seed, rc), flush=True)
    return rc


def main():
    configs = sys.argv[1:] or list(CONFIGS)
    for c in configs:
        if c not in CONFIGS:
            sys.exit("unknown config %r" % c)
    if not (ROOT / RES / "truth_M0.15_T20_victor.npz").exists():
        one(configs[0], 0)                 # makes the shared truth
    jobs = [(c, s) for c in configs for s in SEEDS
            if not (ROOT / RES / c / ("seed%d" % s) / "report.json").exists()
            and not (ROOT / RES / c / ("seed%d" % s) / "diverged.json").exists()]
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda j: one(*j), jobs))


if __name__ == "__main__":
    main()
