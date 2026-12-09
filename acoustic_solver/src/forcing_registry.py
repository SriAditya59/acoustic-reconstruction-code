"""Forcing records by registry key (references/README.md). No other forcing is allowed.

    t_gen, s_gen = record("victor_wave600", T)
    t_gen, s_gen = record("bb_s2026_r0.2", T)
    t_gen, s_gen = record("bw_he0.64_s2026_r0.2", T)
"""

import re
from pathlib import Path

import numpy as np

from acoustic_solver.src.forcing_plotting import broadband_forcing

ROOT = Path(__file__).resolve().parents[2]
VICTOR_CSV = ROOT / "references" / "forcing" / "wave_forcing600_1.csv"
# generated keys in the registry: the two seed-2026 records and the ESN training ducts
TRAINING_SEEDS = set(range(101, 106)) | set(range(201, 217))
# the bandwidth sweep: bb_s2026_r0.2 with the low-pass cut-off moved, rescaled to one rms
SWEEP_HE = (0.3, 0.5, 0.64, 1.0, 1.5, 2.33)
BW = r"bw_he([0-9.]+)_s(\d+)_r([0-9.]+)"


def key_broadband(seed, t_ramp):
    return "bb_s%d_r%g" % (seed, t_ramp)


def key_bandlimited(he_cut, seed, t_ramp):
    return "bw_he%g_s%d_r%g" % (he_cut, seed, t_ramp)


def rms_reference(T):
    """rms of bb_s2026_r0.2 on [0, T]: every bw_ record is scaled to it, so the forcing's
    bandwidth is the only thing that differs between them (at he 2.33 the record is
    bb_s2026_r0.2 itself)."""
    s = broadband_forcing(T, t_ramp=0.2, seed=2026)[1]
    return float(np.sqrt(np.mean(s ** 2)))


def check(key):
    """Raise unless key names a registered record."""
    if key == "victor_wave600":
        return
    m = re.fullmatch(r"bb_s(\d+)_r([0-9.]+)", key)
    if m:
        seed, ramp = int(m.group(1)), float(m.group(2))
        if (seed == 2026 and ramp in (0.2, 5.0)) or (seed in TRAINING_SEEDS and ramp == 0.2):
            return
    m = re.fullmatch(BW, key)
    # seed 2026: the sweep's truths; the training-duct seeds: the sweep's ESNs
    if m and float(m.group(1)) in SWEEP_HE and float(m.group(3)) == 0.2 and             (int(m.group(2)) == 2026 or int(m.group(2)) in TRAINING_SEEDS):
        return
    raise KeyError("forcing %r is not in references/README.md" % key)


def record(key, T):
    """(t_gen, s_gen) of a registered forcing on [0, T]."""
    check(key)
    if key == "victor_wave600":
        d = np.genfromtxt(VICTOR_CSV, delimiter=",", skip_header=1, usecols=(0, 1))
        if d[-1, 0] < T:
            raise ValueError("victor_wave600 ends at t = %g < T = %g" % (d[-1, 0], T))
        # Barrero's record starts at t = 0.0343; his np.interp holds f(0.0343) on [0, 0.0343),
        # so the same value is prepended at t = 0
        keep = d[:, 0] <= T + 1.0
        return np.concatenate([[0.0], d[keep, 0]]), np.concatenate([[d[0, 1]], d[keep, 1]])
    m = re.fullmatch(BW, key)
    if m:
        t, s = broadband_forcing(T, he_cut=float(m.group(1)), t_ramp=float(m.group(3)),
                                 seed=int(m.group(2)))
        return t, s * (rms_reference(T) / float(np.sqrt(np.mean(s ** 2))))
    m = re.fullmatch(r"bb_s(\d+)_r([0-9.]+)", key)
    return broadband_forcing(T, t_ramp=float(m.group(2)), seed=int(m.group(1)))
