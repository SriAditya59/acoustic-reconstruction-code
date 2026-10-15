"""EKF that also estimates the outlet impedance: run_ekf.py with the impedance priors plugged in.

    python parameter_ekf/runs/run_ekf_impedance.py --mach 0.15 --t-stop 20 \\
        --estimate d1,d0,n1,n0 --imp-offset 0.05 --outdir results/parameter_ekf/impedance_estimation/<run>

Same arguments as run_ekf.py. --estimate names the parameters in the state, from a, b and the
outlet filter's d1, d0, n1, n0 (d1 = z1p + z1u, d0 = z2p + z2u, n1 = 2 z1u, n0 = 2 z2u; the
basis of parameter_ekf/runs/impedance_sensitivity.py); a parameter left out keeps the truth's
value. --imp-offset sets every estimated impedance coefficient's prior to the truth moved by
that relative offset, with the sign alternating d1 +, d0 -, n1 +, n0 -, so the prior is not a
plain rescaling, and its variance to the square of that offset, so the prior covers the truth.
a and b keep run_ekf.py's prior (--a0, --b0, --p0-a, --p0-b).

An analysis that drives d1 or d0 to zero or below makes the outlet filter unstable: the model
raises, and run_ekf.py writes diverged.json and fails, as it does for c(x) <= 0.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parameter_ekf.runs import run_ekf
from parameter_ekf.src.ekf import IMPEDANCE

SIGNS = dict(d1=+1.0, d0=-1.0, n1=+1.0, n0=-1.0)


def impedance_prior(args, model, tcfg):
    """{name: (prior, variance)} for every estimated impedance coefficient."""
    if args.imp_offset is None or args.imp_offset <= 0.0:
        raise SystemExit("--imp-offset must be a positive relative offset, e.g. 0.05")
    true = dict(d1=tcfg["z1p"] + tcfg["z1u"], d0=tcfg["z2p"] + tcfg["z2u"],
                n1=2 * tcfg["z1u"], n0=2 * tcfg["z2u"])
    return {k: (true[k] * (1.0 + SIGNS[k] * args.imp_offset), (args.imp_offset * true[k]) ** 2)
            for k in model.params if k in IMPEDANCE}


if __name__ == "__main__":
    run_ekf.main(impedance_prior=impedance_prior)
