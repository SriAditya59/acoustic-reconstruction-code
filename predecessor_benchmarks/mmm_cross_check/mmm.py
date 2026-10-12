"""
mmm.py
======

The Multi-Microphone Method (MMM), the classical benchmark that the data-
assimilation methods (EKF, PINN) are supposed to beat.

THE IDEA IN ONE PARAGRAPH
-------------------------
You have pressure recordings at a handful of positions x_1 ... x_M along the
duct.  You do NOT have velocity anywhere -- measuring acoustic velocity in a
combustor is impractical, which is the whole reason this research exists.
MMM assumes the field is a sum of two harmonic plane waves,

        (c/gamma) * p_hat(x, omega) = f0 * exp(-i k x)  +  g0 * exp(+i k x),
        k = omega / c

For each frequency omega separately this is a linear system with two unknowns
(f0, g0) and M equations -- one per microphone.  With M > 2 it is
over-determined, so you solve it in the least-squares sense, and then the
reflection coefficient at the outlet follows from

        R_out(omega) = g(L) / f(L) = (g0 * e^{+ikL}) / (f0 * e^{-ikL})

STRENGTHS AND WEAKNESSES (this is what the thesis is comparing)
--------------------------------------------------------------
+ Extremely cheap, no model of the interior needed, an industry standard.
- It BAKES IN the plane-wave assumption.  Anything the assumption misses --
  damping, mean flow, a varying speed of sound -- shows up as error.
- It is ill-conditioned whenever k*dx_mic is close to a multiple of pi
  (including k -> 0).  At those frequencies the two columns
  [e^{-ikx}, e^{+ikx}] become nearly parallel and the least-squares solution
  is dominated by noise.  Yao & Silva analyse this in their Appendix E; we
  reproduce the condition number here so the effect is visible rather than
  mysterious.
"""

from __future__ import annotations

import numpy as np


def mmm_decompose(p_mics: np.ndarray, x_mics: np.ndarray, dt: float,
                  gamma: float = 1.4, c: float = 1.0,
                  he_max: float = 3.0):
    """Decompose microphone pressures into f0, g0 at every frequency.

    Parameters
    ----------
    p_mics : (M, N) ndarray
        Pressure time series, one row per microphone.
    x_mics : (M,) ndarray
        Microphone positions.
    dt : float
        Sampling interval of the time series.
    he_max : float
        Only frequencies up to this Helmholtz number are returned.

    Returns
    -------
    he : (nf,) ndarray            frequency axis (Helmholtz number)
    f0 : (nf,) complex ndarray    downstream wave amplitude referenced to x = 0
    g0 : (nf,) complex ndarray    upstream   wave amplitude referenced to x = 0
    cond : (nf,) ndarray          condition number of the 2-column system
    """
    p_mics = np.atleast_2d(np.asarray(p_mics))
    x_mics = np.asarray(x_mics)
    M, N = p_mics.shape

    # One-sided FFT of every microphone signal.
    P = np.fft.rfft(p_mics, axis=1) / N
    freqs = np.fft.rfftfreq(N, d=dt)          # already in Helmholtz number
    keep = freqs <= he_max
    freqs = freqs[keep]
    P = P[:, keep]

    b = (c / gamma) * P                        # RHS of the linear system

    nf = len(freqs)
    f0 = np.zeros(nf, dtype=complex)
    g0 = np.zeros(nf, dtype=complex)
    cond = np.zeros(nf)

    for j, he in enumerate(freqs):
        k = 2.0 * np.pi * he / c
        A = np.column_stack([np.exp(-1j * k * x_mics),
                             np.exp(+1j * k * x_mics)])
        cond[j] = np.linalg.cond(A)
        sol, *_ = np.linalg.lstsq(A, b[:, j], rcond=None)
        f0[j], g0[j] = sol

    return freqs, f0, g0, cond


def mmm_reflection(p_mics, x_mics, dt, L: float = 1.0,
                   gamma: float = 1.4, c: float = 1.0, he_max: float = 3.0):
    """Outlet reflection coefficient estimated from microphones only."""
    he, f0, g0, cond = mmm_decompose(p_mics, x_mics, dt, gamma, c, he_max)
    k = 2.0 * np.pi * he / c
    f_L = f0 * np.exp(-1j * k * L)
    g_L = g0 * np.exp(+1j * k * L)
    with np.errstate(divide="ignore", invalid="ignore"):
        R = g_L / f_L
    return he, R, cond


def mmm_reconstruct_fields(he, f0, g0, x, t, gamma=1.4, c=1.0):
    """Rebuild p(x, t) and u(x, t) from the MMM wave amplitudes.

    Useful for the field-reconstruction accuracy comparison against EKF/PINN.
    t is measured from the start of the record mmm_decompose was given.
    The time factor is exp(+i omega t), the inverse of numpy's rfft; it was
    exp(-i omega t) until 2026-10-11, which returned the field reversed in
    time (predecessor_benchmarks/mmm_cross_check/test_mmm.py). Nothing called this function before the fix.
    """
    k = 2.0 * np.pi * he / c
    omega = 2.0 * np.pi * he
    # phase matrices: (nx, nf) and (nf, nt)
    Ef = np.exp(-1j * np.outer(x, k))
    Eg = np.exp(+1j * np.outer(x, k))
    Et = np.exp(+1j * np.outer(omega, t))

    f_xt = 2.0 * np.real((Ef * f0[None, :]) @ Et)
    g_xt = 2.0 * np.real((Eg * g0[None, :]) @ Et)

    p = (gamma / c) * (f_xt + g_xt)
    u = f_xt - g_xt
    return p, u
