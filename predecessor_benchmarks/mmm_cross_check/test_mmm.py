"""src/mmm.py on fields whose answer is known exactly.
    python -m pytest predecessor_benchmarks/mmm_cross_check/test_mmm.py -q
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from predecessor_benchmarks.mmm_cross_check.mmm import mmm_decompose, mmm_reconstruct_fields, mmm_reflection

GAMMA, C, L = 1.4, 1.0, 1.0
N, DT = 2000, 0.005                       # record of 10 time units
BINS = (7, 23)                            # exact FFT bins (He 0.7, 2.3): no leakage
# he_max = 3 stays below He = 5, where 0.1-spaced mics make MMM singular
MICS = np.array([0.02, 0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.92])


def two_waves(x, t, amp_f, amp_g):
    """(c/gamma) p = f + g, u = f - g; f right-going, g left-going, one
    complex amplitude per bin, referenced to x = 0."""
    f = np.zeros((x.size, t.size))
    g = np.zeros((x.size, t.size))
    for b, A, B in zip(BINS, amp_f, amp_g):
        w = 2 * np.pi * b / (N * DT)
        k = w / C
        f += np.real(A * np.exp(1j * (w * t[None, :] - k * x[:, None])))
        g += np.real(B * np.exp(1j * (w * t[None, :] + k * x[:, None])))
    return (GAMMA / C) * (f + g), f - g


def test_reconstruction_is_not_time_reversed():
    """Decompose mic pressures of an exact two-wave field and rebuild p, u,
    including at positions that are not mics. Before the sign fix the result
    was the field reversed in time and this failed by O(1)."""
    t = np.arange(N) * DT
    amp_f = (0.8 * np.exp(0.3j), 0.5 * np.exp(-1.1j))
    amp_g = (0.4 * np.exp(2.0j), 0.2 * np.exp(0.7j))
    p_mic, _ = two_waves(MICS, t, amp_f, amp_g)
    he, f0, g0, _ = mmm_decompose(p_mic, MICS, DT, gamma=GAMMA, c=C, he_max=3.0)
    x_all = np.linspace(0.0, L, 51)
    p_rec, u_rec = mmm_reconstruct_fields(he, f0, g0, x_all, t, gamma=GAMMA, c=C)
    p_ref, u_ref = two_waves(x_all, t, amp_f, amp_g)
    assert np.max(np.abs(p_rec - p_ref)) < 1e-9 * np.max(np.abs(p_ref))
    assert np.max(np.abs(u_rec - u_ref)) < 1e-9 * np.max(np.abs(u_ref))


def test_reflection_of_a_known_ratio():
    """g(L)/f(L) recovered exactly at the excited bins."""
    t = np.arange(N) * DT
    R_true = 0.6 * np.exp(-0.9j)
    amp_f = (1.0, 0.7 * np.exp(0.4j))
    # g0 = R f(L) e^{-ikL}, so that g(L) / f(L) = R at both bins
    amp_g = tuple(R_true * A * np.exp(-2j * 2 * np.pi * b / (N * DT) / C * L)
                  for b, A in zip(BINS, amp_f))
    p_mic, _ = two_waves(MICS, t, amp_f, amp_g)
    he, R, _ = mmm_reflection(p_mic, MICS, DT, L=L, gamma=GAMMA, c=C, he_max=3.0)
    for b in BINS:
        assert abs(R[b] - R_true) < 1e-9
