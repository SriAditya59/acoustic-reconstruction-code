"""Turn a run of our solver into the truth dict Barrero's BaEKF notebook builds by hand."""

from __future__ import annotations

from typing import Optional

import numpy as np

MIC_CONVENTIONS = ("thesis", "baekf")


def mic_indices(dimX: int, n_mic: int = 10, convention: str = "thesis"):
    """Microphone indices on the p-grid. 'thesis' stops short of the outlet."""
    if convention == "thesis":
        stop = dimX - 2
    elif convention == "baekf":
        stop = dimX - 1
    else:
        raise ValueError("convention must be one of %r, got %r"
                         % (MIC_CONVENTIONS, convention))
    return np.linspace(1, stop, n_mic, dtype=int)


def mic_positions(idx, dimX: int, L: float = 1.0):
    return np.asarray(idx, dtype=int) * (L / (dimX - 1))


def victor_time_grid(t_stop: float, dt: float = 1e-5):
    """The grid models_LEE integrates on. dt_eff differs from dt when t_stop/dt is not integral."""
    dimT = int(np.round(t_stop / dt)) + 1
    t = np.linspace(0.0, float(t_stop), dimT)
    return t, float(t_stop) / (dimT - 1)


def resample_to_grid(t_src, field, t_dst):
    """Linear interpolation of an (nt_src, nq) block onto t_dst. No extrapolation."""
    t_src = np.asarray(t_src, dtype=float)
    field = np.asarray(field, dtype=float)
    t_dst = np.asarray(t_dst, dtype=float)
    if field.shape[0] != t_src.size:
        raise ValueError("field has %d rows but t_src has %d entries"
                         % (field.shape[0], t_src.size))
    tol = 1e-9 * max(1.0, abs(t_src[-1]))          # roundoff only, not a real gap
    if t_dst[0] < t_src[0] - tol or t_dst[-1] > t_src[-1] + tol:
        raise ValueError("target grid [%g, %g] leaves the solver window [%g, %g]"
                         % (t_dst[0], t_dst[-1], t_src[0], t_src[-1]))
    out = np.empty((t_dst.size, field.shape[1]))
    for q in range(field.shape[1]):
        out[:, q] = np.interp(t_dst, t_src, field[:, q])
    return out


def observation_noise(y_true, std_obs: float = 0.02, seed: int = 0,
                      scaling: str = "global"):
    """Barrero scales by one global max; R0 is built from per-channel maxima.

    Quiet channels therefore carry more noise than R assumes. 'global'
    reproduces that, 'per_channel' removes it.
    """
    y_true = np.asarray(y_true, dtype=float)
    rng = np.random.default_rng(seed)
    if scaling == "global":
        scale = std_obs * np.abs(y_true).max()
    elif scaling == "per_channel":
        scale = std_obs * np.abs(y_true).max(axis=0)
    else:
        raise ValueError("scaling must be 'global' or 'per_channel', got %r" % scaling)
    return rng.normal(scale=scale, size=y_true.shape)


def build_truth(t, p, mic_idx, dt: float = 1e-5, t_stop: Optional[float] = None,
                seed: int = 0, std_obs: float = 0.02,
                noise_scaling: str = "global", model: str = "LEEConvective"):
    """Build the BaEKF truth dict from our solver's saved pressure field.

    p is (nx, nt) as MachResult stores it; the dict wants (nt, nq).
    """
    t = np.asarray(t, dtype=float)
    p = np.asarray(p, dtype=float)
    mic_idx = np.asarray(mic_idx, dtype=int)
    if p.shape[1] != t.size:
        raise ValueError("p is %r but t has %d entries; expected (nx, nt)"
                         % (p.shape, t.size))
    if mic_idx.min() < 0 or mic_idx.max() >= p.shape[0]:
        raise ValueError("mic indices %r fall outside a grid of %d points"
                         % (mic_idx, p.shape[0]))

    if t_stop is None:
        t_stop = float(t[-1])
    t_total, dt_eff = victor_time_grid(t_stop, dt)
    y_true = resample_to_grid(t, p[mic_idx, :].T, t_total)
    y_raw = y_true + observation_noise(y_true, std_obs, seed, noise_scaling)

    return dict(
        t=t_total, dt=dt_eff,
        y_true=y_true,
        y_raw=y_raw,
        t_obs=t_total, y_obs=y_true,
        std_obs=float(std_obs),
        model=model,
    )


def truth_from_result(res, n_mic: int = 10, convention: str = "thesis",
                      dt: float = 1e-5, t_stop: Optional[float] = None,
                      seed: int = 0, std_obs: float = 0.02,
                      noise_scaling: str = "global",
                      model: str = "LEEConvective"):
    """build_truth for a MachResult, picking the microphones off its own grid."""
    idx = mic_indices(res.x.size, n_mic, convention)
    truth = build_truth(res.t, res.p, idx, dt, t_stop, seed, std_obs,
                        noise_scaling, model)
    return truth, idx
