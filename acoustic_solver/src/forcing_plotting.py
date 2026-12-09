"""Inlet forcing and the plotting helpers used by the scripts."""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import butter, filtfilt


# --- forcing --------------------------------------------------------------
# Band-limited white noise, He in [0, 2.33] (0-800 Hz at c0 = 343, L = 1).
# Two things that are not optional: filter on a coarse grid and interpolate
# afterwards (designing the Butterworth at the solver dt gives a normalised
# cut-off ~1e-4 and useless coefficients), and filtfilt for zero phase, since
# phase distortion would show up as a fake phase in R(omega).

def smooth_ramp(t: np.ndarray, t_ramp: float) -> np.ndarray:
    """C-inf ramp 0 -> 1 on [0, t_ramp].

    The duct starts at rest. Forcing that jumps straight to its first random
    value launches a real discontinuity, which converges at ~O(dx^0.5) and
    hides the ~O(dx^3) of the scheme. An earlier convergence study stalled at order
    0.5 because of this.
    """
    tau = np.clip(np.asarray(t, dtype=float) / t_ramp, 0.0, 1.0)
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        a = np.where(tau > 0, np.exp(-1.0 / np.maximum(tau, 1e-300)), 0.0)
        b = np.where(tau < 1, np.exp(-1.0 / np.maximum(1.0 - tau, 1e-300)), 0.0)
    out = np.where(a + b > 0, a / (a + b), 0.0)
    return np.where(tau >= 1.0, 1.0, out)


def broadband_forcing(T: float,
                      he_cut: float = 2.33,
                      dt_gen: float = 0.01,
                      amplitude: float = 0.1,
                      order: int = 4,
                      t_ramp: float = 5.0,
                      seed: int = 2026):
    """Band-limited noise on [0, T]. Returns t_gen, s_gen.

    amplitude stays at 0.1 so the linearised equations hold; seed is fixed so
    runs are reproducible.
    """
    fs = 1.0 / dt_gen
    if he_cut >= 0.5 * fs:
        raise ValueError("dt_gen too coarse: cut-off above Nyquist frequency.")

    n = int(np.ceil(T / dt_gen)) + 2
    t_gen = np.arange(n) * dt_gen

    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n)

    b, a = butter(order, he_cut / (0.5 * fs), btype="low")
    s = filtfilt(b, a, white)

    # a non-zero mean is a steady pressure bias, not sound
    s = s - s.mean()
    s = s / np.max(np.abs(s))

    if t_ramp > 0:
        s = s * smooth_ramp(t_gen, t_ramp)

    return t_gen, amplitude * s


class ForcingInterpolator:
    """Forcing at arbitrary times, since RK4 needs t, t+dt/2, t+dt.

    Cubic, not linear. The same interpolator builds the analytical reference
    p = (gamma/c) s(t - x/c), and linear leaves an O(dt_gen^2) ~ 1e-2 floor
    that does not shrink with the grid, so convergence stalls there and reads
    as order ~0.5. Cubic drops it to ~1e-6.
    """

    def __init__(self, t_gen: np.ndarray, s_gen: np.ndarray, kind: str = "cubic"):
        self.t = np.asarray(t_gen)
        self.s = np.asarray(s_gen)
        self.kind = kind
        self._warned = False
        if kind == "cubic":
            from scipy.interpolate import CubicSpline
            self._spline = CubicSpline(self.t, self.s, extrapolate=False)
        else:
            self._spline = None

    def __call__(self, t):
        if self._spline is None:
            return np.interp(t, self.t, self.s,
                             left=self.s[0], right=self.s[-1])
        t = np.asarray(t, dtype=float)
        # past the record the value is clipped, i.e. frozen at a constant,
        # which is a steady push rather than sound. That silently drove the
        # duct to a DC state once and produced a meaningless figure.
        if not self._warned and np.any(t > self.t[-1] + 1e-9):
            import warnings
            warnings.warn(
                f"forcing queried at t={float(np.max(t)):.3f} but the record "
                f"ends at t={self.t[-1]:.3f}; values are frozen past that "
                f"point. Load the record for the longest horizon you run.",
                RuntimeWarning, stacklevel=2)
            self._warned = True
        val = self._spline(np.clip(t, self.t[0], self.t[-1]))
        return np.where(t < self.t[0], 0.0, val)   # causal


# --- plotting -------------------------------------------------------------

plt.rcParams.update({
    "figure.dpi": 130,
    "savefig.dpi": 200,
    "font.size": 9,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "lines.linewidth": 1.3,
})


def xt_field(x, t, field, title, cbar_label, path, cmap="RdBu_r"):
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    vmax = np.max(np.abs(field))
    im = ax.pcolormesh(x, t, field.T, cmap=cmap, vmin=-vmax, vmax=vmax,
                       shading="auto")
    ax.set_xlabel(r"$x$  [-]")
    ax.set_ylabel(r"$t$  [-]")
    ax.set_title(title)
    ax.grid(False)
    fig.colorbar(im, ax=ax, label=cbar_label)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def reflection_plot(he, R_list, labels, path, title, he_band=(0.15, 2.2),
                    styles=None):
    fig, axes = plt.subplots(2, 1, figsize=(5.4, 4.6), sharex=True)
    styles = styles or ["-"] * len(R_list)
    for R, lab, st in zip(R_list, labels, styles):
        axes[0].plot(he, np.abs(R), st, label=lab)
        axes[1].plot(he, np.unwrap(np.angle(R)), st, label=lab)

    for ax in axes:
        ax.axvspan(0, he_band[0], color="0.85", zorder=0)
        ax.axvspan(he_band[1], he[-1], color="0.85", zorder=0)
    axes[0].set_ylabel(r"$|R|$  [-]")
    axes[1].set_ylabel(r"$\angle R$  [rad]")
    axes[1].set_xlabel(r"Helmholtz number  $He$  [-]")
    axes[0].set_title(title)
    axes[0].legend(fontsize=8)
    axes[0].set_xlim(0, he[-1])
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def timeseries(t, series, labels, path, title, ylabel, xlim=None):
    fig, ax = plt.subplots(figsize=(5.6, 2.8))
    for s, lab in zip(series, labels):
        ax.plot(t, s, label=lab)
    ax.set_xlabel(r"$t$  [-]")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if xlim:
        ax.set_xlim(*xlim)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def spectrum(he, S_list, labels, path, title, ylabel):
    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    for S, lab in zip(S_list, labels):
        ax.semilogy(he, S, label=lab)
    ax.set_xlabel(r"Helmholtz number  $He$  [-]")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def convergence_plot(dx, err, order, path, title):
    dx = np.asarray(dx, float)
    err = np.asarray(err, float)
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    ax.loglog(dx, err, "o-", label=f"measured (order {order:.2f})")
    ax.loglog(dx, err[0] * (dx / dx[0]) ** 3, "k--", label="ideal 3rd order")
    ax.set_xlabel(r"grid spacing $\Delta x$")
    ax.set_ylabel("relative error")
    ax.set_title(title)
    ax.legend(fontsize=8)
    ax.invert_xaxis()
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
