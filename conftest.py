"""Repo root on sys.path, so `from acoustic_solver.src.core_tools import ...` style imports
resolve in tests exactly as in the drivers (which insert ROOT themselves).

It sits at the root because pytest only reads a conftest.py on the path from the rootdir
to a test file; one in env/ would never be loaded. Plain `pytest -q` from the root then
collects acoustic_solver/, parameter_ekf/, bias_aware_ekf/ and predecessor_benchmarks/, and skips references/ (Barrero's code has
an EKF_adaptive_test.py that is his script, not a test).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

collect_ignore = ["references", "report", "results"]
