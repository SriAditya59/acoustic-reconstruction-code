"""Repo root on sys.path, so `from common.src.core_tools import ...` style imports
resolve in tests exactly as in the drivers (which insert ROOT themselves)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
