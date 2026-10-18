"""Bias-aware EKF: run_ekf.py with the ESN bias model plugged in. Same arguments.

    python bias_aware_ekf/runs/run_baekf.py --mach 0.15 --mach-filter 0 --t-stop 20 \\
        --bias-esn results/bias_aware_ekf/bias_esn_training/n20_M0.15/esn_M0.15.npz \\
        --outdir results/bias_aware_ekf/<run>

Everything except the bias model (truth, observations, chunks, resume, report) is
parameter_ekf/runs/run_ekf.py; this file supplies the ESN, checks it fits the run, and makes a
dead bias a hard error after the run (bias_esn.assert_bias_live).

With --estimate beyond a, b the outlet impedance goes into the state as in
parameter_ekf/runs/run_ekf_impedance.py, whose priors this file passes on (--imp-offset): the
bias-aware filter with the impedance estimated (case E of parameter_ekf/runs/impedance_estimation.py).
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parameter_ekf.runs import run_ekf
from parameter_ekf.runs.run_ekf_impedance import impedance_prior
from bias_aware_ekf.src.bias_esn import ESN, ESNBias, assert_bias_live

# the mics every ESN was trained on before train_bias_esn.py stored mic_x
LEGACY_ESN_MICS = (0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1.0)


def load_bias(args, H, obs, tcfg):
    """(ESNBias, report fields) for --bias-esn; raises if the ESN does not fit the run."""
    esn_path = ROOT / args.bias_esn
    esn = ESN.from_npz(esn_path)
    if esn.n_in != H.shape[0]:
        raise ValueError("ESN at %s takes %d mics, this run has %d"
                         % (esn_path, esn.n_in, H.shape[0]))
    d_esn = np.load(esn_path)
    esn_mach = float(d_esn["mach"])
    esn_mach_mismatch = esn_mach != tcfg["mach"]
    if esn_mach_mismatch and not args.allow_esn_mach_mismatch:
        raise ValueError("ESN at %s was trained for truth M = %g, this truth "
                         "has M = %g; --allow-esn-mach-mismatch for a "
                         "deliberate off-design test"
                         % (esn_path, esn_mach, tcfg["mach"]))
    if esn_mach_mismatch:
        print("WARNING: ESN trained for M = %g, truth M = %g (deliberate, "
              "recorded as esn_mach_mismatch)" % (esn_mach, tcfg["mach"]))
    esn_mics = (d_esn["mic_x"] if "mic_x" in d_esn.files
                else np.array(LEGACY_ESN_MICS))
    if esn_mics.shape != obs["mic_x"].shape or \
            np.max(np.abs(esn_mics - obs["mic_x"])) > 1e-9:
        raise ValueError("ESN at %s was trained on mics %r, this run has %r"
                         % (esn_path, esn_mics.tolist(), obs["mic_x"].tolist()))
    return ESNBias(esn), dict(n_wash=esn.cfg.n_wash, esn_mach=esn_mach,
                              esn_mach_mismatch=bool(esn_mach_mismatch))


if __name__ == "__main__":
    run_ekf.main(load_bias=load_bias, check_bias=assert_bias_live, impedance_prior=impedance_prior)
