"""The mismatched filter with a and b known: how much of the field error is the missing mean flow alone.

    python parameter_ekf/runs/known_ab_mismatch.py [--work DIR] [--workers 3]

Case of report Sec. 6.5: truth M = 0.15 on 51 nodes, orifice outlet, forcing bb_s2026_r0.2,
t = 20; filter at M = 0 on the same grid, the ten mics, noise 2 %, noise seeds 0, 1, 2.
a and b start at the truth (1.2, -0.4) with variance 1e-12, so they stay there; the impedance
is known and Q = 0. Every analysis is logged (--log-fields 1).

The truth is the shared full-field truth of env/tools/export_figures.py (make_truth, truth_path),
and the field error is integrated with the same function as its field_errors, so the p and u
errors compare directly with deliverables/field_runs/integrated_squared_error.

Writes results/parameter_ekf/known_ab_mismatch/summary.json and PROVENANCE.json; the runs
themselves go to results/parameter_ekf/known_ab_mismatch/seed<s>/. File the summary into
results.json with
    python env/tools/harvest_results.py --add-study known_ab_mismatch results/parameter_ekf/known_ab_mismatch
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from env.tools import export_figures as X
from env.tools.provenance import git_state, write_provenance

OUT = ROOT / "results" / "parameter_ekf" / "known_ab_mismatch"
SEEDS = (0, 1, 2)
A0, B0, P0 = 1.2, -0.4, 1e-12
DRIVER = "parameter_ekf/runs/run_ekf.py"


def command(work, seed):
    return [X.PY, DRIVER, "--mach", "0.15", "--t-stop", "20", "--truth-nx", "51",
            "--forcing", "broadband", "--forcing-seed", "2026", "--t-ramp", "0.2",
            "--std-obs", "0.02", "--a0", str(A0), "--b0", str(B0),
            "--p0-a", str(P0), "--p0-b", str(P0), "--q-state", "0", "--q-param", "0",
            "--assim-dt", "0.01", "--report-times", "5,10,20", "--log-fields", "1",
            "--mach-filter", "0", "--mic-x", ",".join("%g" % v for v in X.MICS10),
            "--noise-seed", str(seed), "--truth-path", str(X.truth_path(work)),
            "--outdir", (OUT / ("seed%d" % seed)).relative_to(ROOT).as_posix()]


def field_error(run, truth):
    """p and u squared error over x and t, analysis times matched to truth samples."""
    fl = np.load(run / "fields.npz")
    k = np.searchsorted(truth["t"], fl["t"] - 1e-9)
    if np.max(np.abs(truth["t"][k] - fl["t"])) > 1e-9 or not np.array_equal(fl["x"], truth["x"]):
        raise ValueError("analysis times or grid of %s are not truth samples" % run)
    return {q: X.integrated_squared_error(fl[q].T, truth[q][:, k], truth["x"], fl["t"])
            for q in ("p", "u")}


def seed_result(run, truth):
    rep = json.loads((run / "report.json").read_text())
    fin = rep["final"]
    err = field_error(run, truth)
    return dict(a=fin["a"], b=fin["b"], a_err_pct=fin["a_err_pct"], b_err_pct=fin["b_err_pct"],
                sd_a=fin["sd_a"], sd_b=fin["sd_b"],
                innov_rms_over_sigma=rep["innov_rms_last_unit"] / rep["filter"]["sigma_obs"],
                p_error=err["p"], u_error=err["u"], t_end=fin["t"],
                seconds=rep["seconds"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", default=str(Path(tempfile.gettempdir()) / "acoustic_thesis_work"),
                    help="folder of the shared truth (as export_figures.py --work)")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    t0, git0 = time.time(), git_state()
    work = Path(args.work)

    X.make_truth(work)
    X.launch([("seed%d" % s, command(work, s), OUT / ("seed%d" % s)) for s in SEEDS], args.workers)
    truth = np.load(X.truth_path(work))
    seeds = {}
    for s in SEEDS:
        run = OUT / ("seed%d" % s)
        if not (run / "report.json").exists():
            raise RuntimeError("seed %d left no report.json; see %s" % (s, run / "run.log"))
        seeds["seed%d" % s] = seed_result(run, truth)

    keys = ("a", "b", "a_err_pct", "b_err_pct", "sd_a", "sd_b", "innov_rms_over_sigma", "p_error", "u_error")
    summary = dict(
        case="truth M = 0.15, 51 nodes, orifice outlet, forcing bb_s2026_r0.2, t = 20; filter M = 0, "
             "same grid, 10 mics, noise 2 %; a, b start at the truth with variance 1e-12, impedance "
             "known, Q = 0, assimilation every 0.01",
        mic_x=list(X.MICS10), noise_seeds=list(SEEDS),
        prior=dict(a0=A0, b0=B0, p0_a=P0, p0_b=P0),
        truth=dict(X.TRUTH, path="<work>/" + X.truth_path(work).name,
                   made_by="env/tools/export_figures.py make_truth"),
        field_error="(f - f_true)^2 integrated over x, then t (trapezoid); export_figures.integrated_squared_error, "
                    "as deliverables/field_runs/integrated_squared_error",
        innovation="innov_rms_last_unit / sigma_obs of each run's report.json",
        commands={"seed%d" % s: " ".join(Path(c).name if i == 0 else c
                                         for i, c in enumerate(command(Path("<work>"), s)))
                  for s in SEEDS},
        seeds=seeds,
        median={k: float(np.median([seeds[s][k] for s in seeds])) for k in keys})
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    write_provenance(OUT, sys.argv, t_start=t0, git=git0)
    print(json.dumps(summary["median"], indent=2))


if __name__ == "__main__":
    main()
