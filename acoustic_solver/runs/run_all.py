"""Run every solver validation driver.
    python acoustic_solver/runs/run_all.py            # full, ~2 h (Victor's T = 200 is pure Python)
    python acoustic_solver/runs/run_all.py --quick    # ~4 min smoke test, checks will fail
    python acoustic_solver/runs/run_all.py --zip      # full, then write submission.zip

Each driver writes its report, figures and PROVENANCE.json into its own folder
(SCRIPTS below: results/acoustic_solver/ for our own, results/solver_vs_*/
for the predecessor comparisons); logs and this run's provenance go to
results/acoustic_solver/run_all_logs/.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "results" / "acoustic_solver" / "run_all_logs"
sys.path.insert(0, str(ROOT))

from env.tools.provenance import write_provenance

# code and results live in different trees since move 3
JUN, JUN_R = "predecessor_benchmarks/solver_vs_junting", "results/solver_vs_junting"
VIC, VIC_R = "predecessor_benchmarks/solver_vs_victor", "results/solver_vs_victor"
# (name, driver, report it writes); order matters only for readability
SCRIPTS = [
    ("run_main_new_case", "acoustic_solver/runs/run_main_new_case.py",
     "results/acoustic_solver/self_verification/main_new_case/main_new_case_report.json"),
    ("compare_junting_reference", JUN + "/compare_junting_reference.py",
     JUN_R + "/junting_case/junting_comparison_report.json"),
    ("compare_victor_reference", VIC + "/compare_victor_reference.py",
     VIC_R + "/victor_case/victor_comparison_report.json"),
    ("compare_field_plots", VIC + "/compare_field_plots.py",
     VIC_R + "/victor_case/field_plots/field_comparison_report.json"),
    ("run_v3_verification", "acoustic_solver/runs/run_v3_verification.py",
     "results/acoustic_solver/self_verification/v3_verification_report.json"),
]

# numbers the full run must reproduce; loose tolerances, these are tripwires
# for "something moved", not accuracy checks
EXPECTED = [
    (JUN_R + "/junting_case/junting_comparison_report.json", ["reflection_vs_model",
                                        "mean_relative_complex_error"],
     0.0129, 0.002),
    (JUN_R + "/junting_case/junting_comparison_report.json", ["convergence", "observed_order"],
     3.06, 0.10),
    (VIC_R + "/victor_case/victor_comparison_report.json", ["B_reflection",
                                       "mean_relative_complex_error"],
     0.0162, 0.003),
    (VIC_R + "/victor_case/victor_comparison_report.json", ["C_headtohead",
                                       "corrected_b0_equals_dsdt",
                                       "correlation"], 0.977, 0.02),
]


def dig(obj, keys):
    for k in keys:
        if not isinstance(obj, dict) or k not in obj:
            return None
        obj = obj[k]
    return obj


def run(cmd, log_path):
    """Run a command, tee its output to a file, return (ok, seconds)."""
    t0 = time.time()
    with open(log_path, "w") as fh:
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True,
                                bufsize=1)
        for line in proc.stdout:
            sys.stdout.write(line)
            fh.write(line)
        proc.wait()
    return proc.returncode == 0, time.time() - t0


def main(quick=False, do_zip=False, skip_tests=False):
    t_start = time.time()
    LOGS.mkdir(parents=True, exist_ok=True)

    csv = ROOT / "references" / "forcing" / "wave_forcing600_1.csv"
    if not csv.exists():
        print("WARNING: references/forcing/wave_forcing600_1.csv not found.")
        print("The Victor comparisons will fall back to a synthetic signal and")
        print("the 1.62% and 0.977 numbers will not reproduce. Add the file")
        print("before submitting.\n")

    rows = []

    if not skip_tests:
        print("=" * 70)
        print("pytest")
        print("=" * 70)
        ok, secs = run([sys.executable, "-m", "pytest", "-q"],
                       LOGS / "pytest.log")
        rows.append(("pytest", ok, secs))
        if not ok:
            print("\ntests failed -- stopping before the scripts.")
            return 1

    for name, script, _ in SCRIPTS:
        print("\n" + "=" * 70)
        print(name + (" --quick" if quick else ""))
        print("=" * 70)
        cmd = [sys.executable, script] + (["--quick"] if quick else [])
        ok, secs = run(cmd, LOGS / f"{name}.log")
        rows.append((name, ok, secs))

    # did every report actually land?
    missing = [j for _, _, j in SCRIPTS if not (ROOT / j).exists()]
    figures = [f for _, _, j in SCRIPTS for f in (ROOT / j).parent.glob("figures/*.png")]

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for name, ok, secs in rows:
        print(f"  {name:<28s} {'ok' if ok else 'FAILED':>7s}  {secs / 60:5.1f} min")
    print(f"\n  reports : {len(SCRIPTS) - len(missing)}/{len(SCRIPTS)}"
          + (f"   MISSING: {missing}" if missing else ""))
    print(f"  figures : {len(figures)}")
    print(f"  logs    : {LOGS}")

    # spot-check the headline numbers, full runs only
    if not quick:
        print("\n  headline numbers:")
        for fname, keys, want, tol in EXPECTED:
            path = ROOT / fname
            got = dig(json.load(open(path)), keys) if path.exists() else None
            if got is None:
                print(f"    {'/'.join(keys):<45s} not found")
                continue
            mark = "ok" if abs(got - want) <= tol else "CHECK"
            print(f"    {'/'.join(keys):<45s} {got:.4f} "
                  f"(expected ~{want}) {mark}")

    failed = [n for n, ok, _ in rows if not ok]
    if do_zip and not failed and not missing:
        stamp = time.strftime("%Y%m%d")
        # nothing but the project notes and conftest.py sits at the root
        out = LOGS.parent / f"submission_{stamp}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for pattern in ("new_*/src/*.py", "new_*/runs/*.py", "new_*/tests/*.py",
                            "predecessor_benchmarks/*/*.py", "env/tools/*.py", "*.py",
                            "results/acoustic_solver/**/*.json", "results/solver_vs_*/**/*.json",
                            "results/acoustic_solver/**/figures/*.png",
                            "results/solver_vs_*/**/figures/*.png"):
                for f in sorted(ROOT.glob(pattern)):
                    z.write(f, f.relative_to(ROOT))
        print(f"\n  packed  : {out}  ({out.stat().st_size / 1e6:.1f} MB)")
        print("  note: references/ is not included -- Victor's forcing record is his.")
    elif do_zip:
        print("\n  not packing: something failed above.")

    if quick:
        print("\n  QUICK MODE -- some checks fail by design. Not for submission.")
    print("=" * 70)
    write_provenance(LOGS, sys.argv, t_start=t_start, extra=dict(
        steps=[dict(name=n, ok=ok, seconds=round(sec, 1)) for n, ok, sec in rows],
        quick=quick))
    return 1 if (failed or missing) else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--zip", action="store_true", dest="do_zip")
    ap.add_argument("--skip-tests", action="store_true")
    a = ap.parse_args()
    sys.exit(main(quick=a.quick, do_zip=a.do_zip, skip_tests=a.skip_tests))
