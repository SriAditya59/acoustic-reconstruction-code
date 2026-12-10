"""acoustic_solver/src/forcing_registry.py: only registered forcings, and each is what it says.
    python -m pytest parameter_ekf/tests/test_forcing_registry.py -q
"""

import hashlib
from pathlib import Path

import numpy as np
import pytest

from acoustic_solver.src.forcing_registry import VICTOR_CSV, check, key_broadband, record
from parameter_ekf.src import ekf as E

ROOT = Path(__file__).resolve().parents[2]


def test_victor_record_is_his_file():
    """Byte for byte Barrero's record: the SHA-256 of the file as stored (git keeps it unconverted,
    .gitattributes) is that of wave_forcing600_1.csv in the manifest of his handover; first value
    held from t = 0."""
    manifest = (ROOT / "references" / "victor_original.sha256").read_text().splitlines()
    want = next(line.split()[0] for line in manifest if line.endswith(" wave_forcing600_1.csv"))
    assert hashlib.sha256(VICTOR_CSV.read_bytes()).hexdigest() == want
    t, s = record("victor_wave600", 20.0)
    d = np.genfromtxt(VICTOR_CSV, delimiter=",", skip_header=1, usecols=(0, 1))
    assert t[0] == 0.0 and s[0] == d[0, 1]
    assert np.array_equal(t[1:], d[:t.size - 1, 0]) and np.array_equal(s[1:], d[:s.size - 1, 1])
    assert t[-1] >= 20.0


def test_generated_key_is_default_forcing():
    """bb_s2026_r0.2 is bit-identical to the forcing every EKF run so far used."""
    t1, s1 = record(key_broadband(2026, 0.2), 20.0)
    t2, s2 = E.default_forcing(20.0)
    assert np.array_equal(t1, t2) and np.array_equal(s1, s2)


def test_unregistered_forcing_raises():
    for key in ("bb_s7_r0.2", "bb_s2026_r1", "junting_forcing_intense1", "sine"):
        with pytest.raises(KeyError, match="not in references/README.md"):
            check(key)
    check("bb_s105_r0.2")                 # a training duct
