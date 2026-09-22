"""SBP operators, wave splitting, orifice impedance, spectra, diagnostics."""

from __future__ import annotations

import numpy as np
from scipy.signal import csd, welch, coherence


# --- SBP(4,2) -------------------------------------------------------------

def sbp42(n: int, dx: float):
    """SBP(4,2) derivative on n points. Returns H, H^-1, D.

    H D + (H D)^T = diag(-1,0,...,0,1), which is what the energy estimate
    needs. 4th order interior, 2nd order at the walls. Strand 1994.
    """
    if n < 8:
        raise ValueError("SBP(4,2) needs at least 8 grid points, got %d" % n)

    h = np.ones(n)
    h[[0, 1, 2, 3]] = [17 / 48, 59 / 48, 43 / 48, 49 / 48]
    h[[-4, -3, -2, -1]] = [49 / 48, 43 / 48, 59 / 48, 17 / 48]
    H = np.diag(h) * dx
    HI = np.diag(1.0 / (h * dx))

    D = np.zeros((n, n))
    D[0, 0:4] = np.array([-24 / 17, 59 / 34, -4 / 17, -3 / 34]) / dx
    D[1, 0:3] = np.array([-1 / 2, 0.0, 1 / 2]) / dx
    D[2, 0:5] = np.array([4 / 43, -59 / 86, 0.0, 59 / 86, -4 / 43]) / dx
    D[3, 0:6] = np.array([3 / 98, 0.0, -59 / 98, 0.0, 32 / 49, -4 / 49]) / dx
    for i in range(4, n - 4):
        D[i, i - 2:i + 3] = np.array([1 / 12, -2 / 3, 0.0, 2 / 3, -1 / 12]) / dx

    for i in range(4):
        for j in range(n):
            if D[i, j] != 0.0:
                D[n - 1 - i, n - 1 - j] = -D[i, j]

    return H, HI, D


def check_sbp_property(H, D, tol: float = 1e-12) -> float:
    """Worst violation of the SBP identity. ~1e-16 if the operator is sound."""
    n = H.shape[0]
    B = np.zeros((n, n))
    B[0, 0] = -1.0
    B[-1, -1] = 1.0
    residual = H @ D + (H @ D).T - B
    return float(np.max(np.abs(residual)))


# --- characteristic waves -------------------------------------------------
# f downstream, g upstream, Yao & Silva Eq. 8:
#   f = 0.5 (c/gamma p + u),  g = 0.5 (c/gamma p - u)
# Victor drops the c (thesis Eq. 2.14); the two agree at c = 1.

def pu_to_fg(p, u, gamma: float = 1.4, c=1.0):
    """Split into f, g. Works on scalars, snapshots or (nx, nt) fields."""
    p = np.asarray(p)
    u = np.asarray(u)
    c = np.asarray(c)
    if c.ndim == 1 and p.ndim == 2:
        c = c[:, None]
    f = 0.5 * ((c / gamma) * p + u)
    g = 0.5 * ((c / gamma) * p - u)
    return f, g


def fg_to_pu(f, g, gamma: float = 1.4, c=1.0):
    f = np.asarray(f)
    g = np.asarray(g)
    c = np.asarray(c)
    if c.ndim == 1 and f.ndim == 2:
        c = c[:, None]
    p = (gamma / c) * (f + g)
    u = f - g
    return p, u


def victor_to_yao(f_v, g_v, c=1.0):
    """Victor's f, g -> ours. Identity at c = 1."""
    c = np.asarray(c)
    f_v = np.asarray(f_v)
    g_v = np.asarray(g_v)
    f = 0.5 * (c * (f_v + g_v) + (f_v - g_v))
    g = 0.5 * (c * (f_v + g_v) - (f_v - g_v))
    return f, g


def acoustic_energy(p, u, H, gamma: float = 1.4, c: float = 1.0) -> float:
    """E = 0.5 int ((c/gamma)^2 p^2 + u^2) dx."""
    return 0.5 * float(p @ H @ p * (c / gamma) ** 2 + u @ H @ u)


# --- orifice impedance ----------------------------------------------------
# Yao & Silva Eq. 28 / Table 1. Z(0) = z2u/z2p < 0, so |R(0)| = 1.037: the
# published fit is slightly ACTIVE near DC. Not a coding error, but it is why
# a naive time-domain outlet destabilises so easily. Open question Q1.

Z1P, Z2P, Z1U, Z2U = 3.464, 32.78, 7.588, -0.5931


def impedance(he, z1p=Z1P, z2p=Z2P, z1u=Z1U, z2u=Z2U):
    s = 1j * 2.0 * np.pi * np.asarray(he, dtype=float)
    return (z1u * s + z2u) / (s ** 2 + z1p * s + z2p)


def reflection(he, z1p=Z1P, z2p=Z2P, z1u=Z1U, z2u=Z2U):
    """R = (Z-1)/(Z+1), written so it does not blow up numerically."""
    s = 1j * 2.0 * np.pi * np.asarray(he, dtype=float)
    d1 = z1p + z1u
    d0 = z2p + z2u
    n1 = 2.0 * z1u
    n0 = 2.0 * z2u
    return -1.0 + (n1 * s + n0) / (s ** 2 + d1 * s + d0)


def state_space(z1p=Z1P, z2p=Z2P, z1u=Z1U, z2u=Z2U):
    """d1, d0, n1, n0 for x1' = x2, x2' = -d0 x1 - d1 x2 + f,
    g = -f + n1 x2 + n0 x1."""
    return z1p + z1u, z2p + z2u, 2.0 * z1u, 2.0 * z2u


def passivity_report(he_max: float = 5.0, n: int = 20001):
    """Where |R| > 1, i.e. where the fit returns more than it receives."""
    he = np.linspace(1e-6, he_max, n)
    R = reflection(he)
    mag = np.abs(R)
    active = mag > 1.0

    crossover = None
    if active[0]:
        idx = np.argmax(~active)
        if idx > 0:
            crossover = float(he[idx])

    return {
        "abs_R_at_zero": float(np.abs(reflection(1e-9))),
        "Re_Z_at_zero": float(np.real(impedance(1e-9))),
        "crossover_He": crossover,
        "max_abs_R": float(mag.max()),
        "fraction_of_band_active": float(active.mean()),
    }


# --- spectra --------------------------------------------------------------
# Welch, not one long FFT: the forcing is noise, so a single FFT has 100%
# variance per bin. H1 estimator R = S_fg/S_ff rather than g_hat/f_hat, which
# blows up wherever f_hat is small (Chung & Blaser 1980).

def _nperseg(n: int, n_segments: int = 12) -> int:
    return max(256, int(2 * n / (n_segments + 1)))


def h1_transfer(x: np.ndarray, y: np.ndarray, dt: float,
                n_segments: int = 12):
    """H1 estimate of y = T(omega) x. Returns he, T, coherence."""
    fs = 1.0 / dt
    nps = min(_nperseg(len(x), n_segments), len(x))

    freqs, Sxy = csd(x, y, fs=fs, nperseg=nps, noverlap=nps // 2)
    _, Sxx = welch(x, fs=fs, nperseg=nps, noverlap=nps // 2)
    _, coh = coherence(x, y, fs=fs, nperseg=nps, noverlap=nps // 2)

    T = Sxy / Sxx
    return freqs, T, coh


def reflection_from_waves(f_series: np.ndarray, g_series: np.ndarray,
                          dt: float, n_segments: int = 12):
    """R from f and g at the SAME station."""
    return h1_transfer(f_series, g_series, dt, n_segments=n_segments)


def forcing_band(forcing_series: np.ndarray, dt: float,
                 frac: float = 0.05, n_segments: int = 12,
                 he_floor: float = 0.1):
    """Band where the forcing PSD exceeds frac of its peak.

    Scoring a transfer function outside the excited band divides noise by
    noise. Using Junting's band on Victor's narrowband record once gave 107%
    error; on the right band the same run gives 1.6%. The floor matters too,
    since the orifice fit is non-passive near DC.
    """
    from scipy.signal import welch
    x = np.asarray(forcing_series, dtype=float)
    nps = _nperseg(len(x), n_segments)
    fr, S = welch(x, fs=1.0 / dt, nperseg=nps, noverlap=nps // 2)
    if S.max() <= 0:
        return 0.15, 2.2
    live = fr[S >= frac * S.max()]
    live = live[live > 0]
    if live.size < 2:
        return 0.15, 2.2
    lo, hi = float(max(live.min(), he_floor)), float(live.max())
    if hi <= lo:
        return 0.15, 2.2
    return lo, hi


def band_mask(he: np.ndarray, he_lo: float = 0.15, he_hi: float = 2.2):
    """Defaults are Junting's band; for other records use forcing_band()."""
    return (he >= he_lo) & (he <= he_hi)


# --- stability diagnostics ------------------------------------------------
# Three checks, increasing strictness: growth rate over the steady window,
# boundedness, and the unforced pulse. The last one is the decisive one.

def default_skip(c_min: float = 1.0, L: float = 1.0, n_transits: float = 8.0,
                 t_ramp: float = 5.0) -> float:
    """How long before a forced duct is statistically steady."""
    return float(t_ramp + n_transits * L / max(c_min, 1e-12))


def energy_growth_rate(t, E, t_skip: float = 0.0) -> float:
    """Slope of ln E over the steady window.

    Fit across the fill-up transient and even the exact anechoic case reports
    growth, because the duct starts empty.
    """
    t, E = np.asarray(t, float), np.asarray(E, float)
    k = (E > 0) & np.isfinite(E) & (t >= t_skip)
    if k.sum() < 10:
        return float("nan")
    return float(np.polyfit(t[k], np.log(E[k]), 1)[0])


def bounded_energy(t, E, t_skip: float = 0.0) -> dict:
    """Second half vs first half of the steady window; ratio should be ~1."""
    t, E = np.asarray(t, float), np.asarray(E, float)
    finite = bool(np.all(np.isfinite(E)))
    k = (t >= t_skip) & np.isfinite(E)
    if k.sum() < 10:
        return {"finite": finite, "ratio": float("nan"),
                "mean_first_half": float("nan"),
                "mean_second_half": float("nan"), "passed": finite}
    Ek = E[k]
    half = len(Ek) // 2
    a, b = float(np.mean(Ek[:half])), float(np.mean(Ek[half:]))
    ratio = b / a if a > 0 else float("nan")
    return {"finite": finite, "mean_first_half": a, "mean_second_half": b,
            "ratio": float(ratio),
            "passed": bool(finite and np.isfinite(ratio) and ratio < 3.0)}


def exchange_term_sign(ubar, c_x) -> int:
    """Sign of the exchange term in dE/dt = -(flux) + ubar int (c_x/c) P^2 dx.

    Physics, not a leak: a uniform ubar with varying c does not satisfy
    rho ubar = const. Returned as +1 source / -1 sink / 0 none so a test can
    predict the sign before measuring it. Monotone c(x) only.
    """
    ubar = np.asarray(ubar, float)
    c_x = np.asarray(c_x, float)
    val = float(np.mean(ubar * c_x))
    if abs(val) < 1e-14:
        return 0
    return 1 if val > 0 else -1


def gaussian_pulse(x, x0: float = 0.5, width: float = 0.06,
                   amplitude: float = 0.1):
    x = np.asarray(x, float)
    return amplitude * np.exp(-((x - x0) / width) ** 2)


def unforced_decay(solve_fn, cfg, x, amplitude: float = 0.1,
                   strict: bool = True) -> dict:
    """No forcing, one pulse, watch the energy. Nothing can feed it.

    strict=True demands monotone decay to machine precision. Right for the
    anechoic outlet (measured max rise ~1e-19), wrong for the impedance one:
    the orifice filter holds its own state, so field energy alone is not a
    Lyapunov function, and the published coefficients are non-passive below
    He ~ 0.14. There we only ask for bounded and overall contracting.
    """
    zero = lambda tt: np.zeros_like(np.asarray(tt, dtype=float))
    res = solve_fn(cfg, forcing_fn=zero, p0=gaussian_pulse(x, amplitude=amplitude),
                   u0=None, verbose=False)
    E = np.asarray(res.energy_t, float)
    t = np.asarray(res.energy_time, float)
    dE = np.diff(E)
    k = (E > 0) & np.isfinite(E)
    slope = float(np.polyfit(t[k], np.log(E[k]), 1)[0]) if k.sum() > 10 else float("nan")
    rel_max_increase = float(np.max(dE) / max(E[0], 1e-300)) if len(dE) else 0.0
    finite = bool(np.all(np.isfinite(E)))
    if strict:
        passed = bool(finite and rel_max_increase < 1e-6)
    else:
        passed = bool(finite and np.isfinite(slope) and slope < 0.0
                      and E[-1] <= E[0])
    return {"max_absolute_increase": float(np.max(dE)) if len(dE) else 0.0,
            "relative_max_increase": rel_max_increase,
            "log_energy_slope": slope,
            "E_initial": float(E[0]), "E_final": float(E[-1]),
            "monotone_decay": bool(np.all(dE <= 1e-14)),
            "strict": bool(strict),
            "passed": passed}
