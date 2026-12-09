"""EKF for c(x) = a + b x on the SBP-SAT solver, with an optional bias model (see below).

State x = [p (nx), u (nx), s1, s2, a, b], physical variables on the filter
grid; s1, s2 are the impedance outlet's filter states (zero and inert for an
anechoic outlet). Physical, not symmetrised, because P = c p / sqrt(gamma)
changes meaning when (a, b) move; p does not.

The forecast between two observations is the solver itself, open loop, with
(a, b) held fixed. Assimilation is every `assim_dt`, not every solver step:
Barrero's filter corrected the 102-DOF state at every dt = 1e-5 step, so the state
absorbed whatever a wrong c(x) produced and (a, b) never had to explain
anything. Here a wrong c(x) runs free for a whole interval and shows up in the prediction.

Parameters are constants: their process noise defaults to 0.

Jacobian of the interval map. The system is affine in the state,
dQ/dt = A(a, b) Q + B f(t), so the state block of one RK4 step is exactly
R(dt A) = I + z + z^2/2 + z^3/6 + z^4/24, z = dt A, and n steps give R^n.
In physical variables Q = S q, so that block is S^-1 R^n S. Only the two
parameter columns are differenced (central).

Bias slot. `bias` is None for the plain EKF. A bias model is any object with
    forecast(y_model, t) -> (b_f, J)
        b_f  (n_obs,)         forecast bias, added to the model's mic pressures
        J    (n_obs, n_obs)   d b_f / d y_model
    update(innovation, t) -> None
        called after each analysis with the innovation y - (H x + b_f)
The prediction is then y = H x + b_f and the linearised observation operator
(I + J) H. Shapes are checked; no exception is caught.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Optional

import numpy as np

from acoustic_solver.src.acoustic_solver_variable_c_mach import (MachConfig, MachResult,
                                              build_operator, rk4_step,
                                              solve_mach)
from parameter_ekf.src.baekf_bridge import mic_indices, mic_positions, observation_noise
from acoustic_solver.src.forcing_plotting import ForcingInterpolator, broadband_forcing


# --- forecast model -------------------------------------------------------

def rk4_polynomial(z: np.ndarray) -> np.ndarray:
    """R(z) = I + z + z^2/2 + z^3/6 + z^4/24, the RK4 step matrix of dQ/dt = A Q."""
    n = z.shape[0]
    M = np.eye(n)
    term = np.eye(n)
    for k in range(1, 5):
        term = term @ z / k
        M = M + term
    return M


# parameters the state can carry: c(x) = a + b x, and the outlet filter
# x1'' + d1 x1' + d0 x1 = f, g = -f + n1 x2 + n0 x1 (the solver's LEEOperator)
PARAMETERS = ("a", "b", "d1", "d0", "n1", "n0")
IMPEDANCE = ("d1", "d0", "n1", "n0")


def z_from_dn(d1, d0, n1, n0):
    """The solver's z coefficients from the outlet filter's; exact inverse of
    d1 = z1p + z1u, d0 = z2p + z2u, n1 = 2 z1u, n0 = 2 z2u."""
    return dict(z1p=d1 - n1 / 2, z2p=d0 - n0 / 2, z1u=n1 / 2, z2u=n0 / 2)


class ForecastModel:
    """The solver as a map from one observation time to the next.

    `template` fixes everything the state does not carry: grid, gamma, Mach,
    outlet, and every parameter not in `params`. `params` names the parameters
    appended to the state, in that order; ("a", "b") by default. A parameter not
    estimated keeps the template's value as it is (its z fields are never
    recomputed), so the default model is exactly the two-parameter one.
    """

    def __init__(self, template: MachConfig, forcing_fn: Callable,
                 dt: Optional[float] = None, params=("a", "b")):
        params = tuple(params)
        if not params or len(set(params)) != len(params) or not set(params) <= set(PARAMETERS):
            raise ValueError("params must be distinct names from %r, got %r" % (PARAMETERS, params))
        self.template = replace(template, c_profile="linear")
        self.forcing_fn = forcing_fn
        self.dt = dt                         # None: from the CFL of the current c
        self.params = params
        self.nx = template.nx
        self.nq = 2 * template.nx + 2
        self.n = self.nq + len(params)
        self.index = {p: self.nq + k for k, p in enumerate(params)}
        if "a" in self.index:
            self.i_a = self.index["a"]
        if "b" in self.index:
            self.i_b = self.index["b"]

    def base(self):
        """Every parameter's value in the template."""
        t = self.template
        return dict(a=t.c_a, b=t.c_b, d1=t.z1p + t.z1u, d0=t.z2p + t.z2u, n1=2 * t.z1u, n0=2 * t.z2u)

    def config(self, *values):
        """The template with the estimated parameters set to `values` (in `params` order)."""
        v = dict(zip(self.params, (float(x) for x in values)))
        kw = {k: v[p] for p, k in (("a", "c_a"), ("b", "c_b")) if p in v}
        if any(p in v for p in IMPEDANCE):
            full = dict(self.base(), **v)
            if full["d1"] <= 0.0 or full["d0"] <= 0.0:
                raise ValueError("outlet filter unstable: d1 = %g, d0 = %g (both must be > 0)"
                                 % (full["d1"], full["d0"]))
            kw.update(z_from_dn(full["d1"], full["d0"], full["n1"], full["n0"]))
        return replace(self.template, **kw)

    def operator(self, *values):
        return build_operator(self.config(*values), self.forcing_fn)

    @property
    def x_grid(self):
        return np.linspace(0.0, self.template.L, self.nx)

    def substeps(self, op, gap: float):
        """Equal RK4 steps covering [t, t + gap]."""
        if self.dt is not None:
            n = int(round(gap / self.dt))
            if n < 1 or abs(n * self.dt - gap) > 1e-9 * max(1.0, gap):
                raise ValueError("observation gap %.6g is not a multiple of "
                                 "dt = %.6g" % (gap, self.dt))
        else:
            n = int(np.ceil(gap / op.dt_cfl() - 1e-9))
        return n, gap / n

    def propagate_params(self, q, values, t0: float, gap: float, op=None):
        """q (physical, length nq) from t0 to t0 + gap with the parameters fixed."""
        op = self.operator(*values) if op is None else op
        n, dt = self.substeps(op, gap)
        s = op.sym_scale()
        Q = s * np.asarray(q, float)
        for k in range(n):
            Q = rk4_step(op, Q, t0 + k * dt, dt)
        return Q / s

    def propagate(self, q, a, b, t0: float, gap: float, op=None):
        """The two-parameter form: (a, b) fixed."""
        return self.propagate_params(q, (a, b), t0, gap, op)

    def interval(self, x, t0: float, gap: float, eps: float = 1e-6):
        """x at t0 + gap and the Jacobian F of that map, (n, n)."""
        x = np.asarray(x, float)
        q, p = x[:self.nq], x[self.nq:]
        op = self.operator(*p)
        n, dt = self.substeps(op, gap)

        q1 = self.propagate_params(q, p, t0, gap, op)

        F = np.zeros((self.n, self.n))
        s = op.sym_scale()
        Rn = np.linalg.matrix_power(rk4_polynomial(dt * op.matrix()), n)
        F[:self.nq, :self.nq] = Rn * s[None, :] / s[:, None]

        # the perturbed forecasts must take the same steps as the nominal one,
        # or the difference picks up a change of dt
        fixed = ForecastModel(self.template, self.forcing_fn, dt=dt, params=self.params)
        for k in range(len(self.params)):
            j = self.nq + k
            h = eps * max(1.0, abs(x[j]))
            pp, pm = p.copy(), p.copy()
            pp[k] += h
            pm[k] -= h
            qp = fixed.propagate_params(q, pp, t0, gap)
            qm = fixed.propagate_params(q, pm, t0, gap)
            F[:self.nq, j] = (qp - qm) / (2.0 * h)
            F[j, j] = 1.0

        x1 = np.concatenate([q1, p])
        return x1, F


# --- observations ---------------------------------------------------------

def observation_matrix(x_grid, mic_x, n_state: int) -> np.ndarray:
    """Pressure at mic_x, linearly interpolated on the filter grid.

    On the same grid as the truth every mic sits on a node and the row is a
    single 1.
    """
    x_grid = np.asarray(x_grid, float)
    mic_x = np.asarray(mic_x, float)
    if mic_x.min() < x_grid[0] - 1e-12 or mic_x.max() > x_grid[-1] + 1e-12:
        raise ValueError("microphones %r leave the grid [%g, %g]"
                         % (mic_x, x_grid[0], x_grid[-1]))
    dx = x_grid[1] - x_grid[0]
    H = np.zeros((mic_x.size, n_state))
    for i, xm in enumerate(mic_x):
        s = (xm - x_grid[0]) / dx
        j = int(np.clip(np.floor(s + 1e-9), 0, x_grid.size - 2))
        w = s - j
        if abs(w) < 1e-9:
            H[i, j] = 1.0
        elif abs(w - 1.0) < 1e-9:
            H[i, j + 1] = 1.0
        else:
            H[i, j], H[i, j + 1] = 1.0 - w, w
    return H


# --- filter ---------------------------------------------------------------

class EKF:
    """Forecast open loop to each observation time, then one analysis.

    q_state and q_param are process-noise variances per unit time, so the
    added noise does not change meaning with the assimilation interval.
    """

    def __init__(self, model: ForecastModel, H: np.ndarray, R: np.ndarray,
                 x0: np.ndarray, P0: np.ndarray, t0: float = 0.0,
                 q_state: float = 0.0, q_param: float = 0.0,
                 bias=None, eps_fd: float = 1e-6):
        self.model = model
        self.H = np.asarray(H, float)
        self.R = np.asarray(R, float)
        self.x = np.asarray(x0, float).copy()
        self.P = np.asarray(P0, float).copy()
        self.t = float(t0)
        self.q_state = float(q_state)
        self.q_param = float(q_param)
        self.bias = bias
        self.eps_fd = eps_fd
        n = model.n
        if self.x.shape != (n,) or self.P.shape != (n, n):
            raise ValueError("x0 %r / P0 %r do not match a state of %d"
                             % (self.x.shape, self.P.shape, n))
        if self.H.shape[1] != n or self.R.shape != (self.H.shape[0],) * 2:
            raise ValueError("H %r / R %r inconsistent with state %d"
                             % (self.H.shape, self.R.shape, n))

    def forecast(self, t1: float):
        gap = t1 - self.t
        if gap <= 0.0:
            raise ValueError("forecast target t = %g is not after t = %g"
                             % (t1, self.t))
        self.x, F = self.model.interval(self.x, self.t, gap, self.eps_fd)
        Qp = np.zeros(self.model.n)
        Qp[:self.model.nq] = self.q_state * gap
        Qp[self.model.nq:] = self.q_param * gap
        self.P = F @ self.P @ F.T + np.diag(Qp)
        self.P = 0.5 * (self.P + self.P.T)
        self.t = float(t1)

    def predict_obs(self):
        """Predicted mics and the linearised observation operator."""
        y = self.H @ self.x
        if self.bias is None:
            return y, self.H
        b_f, J = self.bias.forecast(y, self.t)
        b_f = np.asarray(b_f, float)
        J = np.asarray(J, float)
        m = y.size
        if b_f.shape != (m,) or J.shape != (m, m):
            raise ValueError("bias.forecast returned b_f %r, J %r; expected "
                             "(%d,) and (%d, %d)" % (b_f.shape, J.shape, m, m, m))
        return y + b_f, (np.eye(m) + J) @ self.H

    def update(self, y_obs):
        """Joseph-form analysis. Returns the innovation."""
        y_obs = np.asarray(y_obs, float)
        y_pred, Hk = self.predict_obs()
        innov = y_obs - y_pred
        PHt = self.P @ Hk.T
        S = Hk @ PHt + self.R
        K = np.linalg.solve(S, PHt.T).T
        self.x = self.x + K @ innov
        IKH = np.eye(self.model.n) - K @ Hk
        self.P = IKH @ self.P @ IKH.T + K @ self.R @ K.T
        self.P = 0.5 * (self.P + self.P.T)
        if self.bias is not None:
            self.bias.update(innov, self.t)
        return innov

    def step(self, t1: float, y_obs):
        self.forecast(t1)
        return self.update(y_obs)

    @property
    def ab(self):
        """(a, b): from the state where estimated, otherwise the model's fixed values."""
        base, m = self.model.base(), self.model
        return tuple(float(self.x[m.index[k]]) if k in m.index else float(base[k]) for k in ("a", "b"))

    @property
    def ab_cov(self):
        """2x2 covariance of (a, b); a parameter held fixed has zero variance."""
        m = self.model
        if "a" in m.index and "b" in m.index:
            i = [m.i_a, m.i_b]
            return self.P[np.ix_(i, i)]
        C = np.zeros((2, 2))
        for r, k in enumerate(("a", "b")):
            if k in m.index:
                C[r, r] = self.P[m.index[k], m.index[k]]
        return C

    @property
    def theta(self):
        """Every estimated parameter's current value, by name."""
        return {k: float(self.x[j]) for k, j in self.model.index.items()}

    @property
    def theta_var(self):
        return {k: float(self.P[j, j]) for k, j in self.model.index.items()}


def initial_state(model: ForecastModel, a0: float, b0: float,
                  p0_state: float, p0_a: float, p0_b: float, extra=None):
    """Duct at rest, prior (a0, b0), P0 variances as given. extra = {name: (prior, variance)}
    for any other parameter the model estimates; every estimated parameter needs a prior."""
    prior = dict(a=(a0, p0_a), b=(b0, p0_b), **(extra or {}))
    missing = [k for k in model.params if k not in prior]
    if missing:
        raise ValueError("no prior for estimated parameters %r" % missing)
    x0 = np.zeros(model.n)
    for k, j in model.index.items():
        x0[j] = prior[k][0]
    P0 = np.diag(np.concatenate([np.full(model.nq, float(p0_state)),
                                 [float(prior[k][1]) for k in model.params]]))
    return x0, P0


# --- truth and observations ----------------------------------------------

def default_forcing(T: float, t_ramp: float = 0.2, seed: int = 2026,
                    amplitude: float = 0.1, he_cut: float = 2.33):
    """Band-limited broadband forcing, returned as (t_gen, s_gen)."""
    return broadband_forcing(T, he_cut=he_cut, amplitude=amplitude,
                             t_ramp=t_ramp, seed=seed)


def generate_truth(cfg: MachConfig, t_gen, s_gen, save_x=None) -> dict:
    """Run the solver and keep every step, so observation times fall on samples.

    save_dt below the step forces stride 1. save_x keeps only the grid nodes
    at those positions (the mics), which is what makes a T = 200 truth on a
    fine grid fit in memory; x is reduced to match.
    """
    cfg = replace(cfg, save_dt=1e-12)
    rows = None
    if save_x is not None:
        xg = np.linspace(0.0, cfg.L, cfg.nx)
        rows = np.array([int(np.argmin(np.abs(xg - xm))) for xm in save_x])
        off = np.abs(xg[rows] - np.asarray(save_x, float))
        if off.max() > 1e-9:
            raise ValueError("save_x %r are not grid nodes (off by up to %g)"
                             % (list(save_x), off.max()))
    res: MachResult = solve_mach(cfg, ForcingInterpolator(t_gen, s_gen),
                                 verbose=False, save_rows=rows)
    return dict(t=res.t, x=res.x, p=res.p, u=res.u, dt=float(res.t[1] - res.t[0]),
                forcing_t=np.asarray(t_gen), forcing_s=np.asarray(s_gen),
                config=cfg.as_dict())


def observations(truth: dict, assim_dt: float, n_mic: int = 10,
                 convention: str = "baekf", std_obs: float = 0.02,
                 noise: bool = True, seed: int = 0,
                 noise_scaling: str = "global", t_stop: Optional[float] = None,
                 mic_x=None):
    """Mic pressures every assim_dt (rounded to whole truth samples).

    Noise and mic placement come from baekf_bridge. mic_x overrides the
    placement with explicit positions, which must sit on truth nodes; that
    keeps the same mics when the truth grid changes. Returns a dict with
    t_obs, y_obs (noisy or clean), y_true, mic_x, R (variance matched to the
    noise), and the actual interval.
    """
    t = np.asarray(truth["t"], float)
    p = np.asarray(truth["p"], float)
    dt = float(truth["dt"])
    stride = max(1, int(round(assim_dt / dt)))
    k_end = t.size - 1 if t_stop is None else int(np.floor(t_stop / dt + 1e-9))
    k = np.arange(stride, k_end + 1, stride)     # t = 0 is the known rest state

    if mic_x is None:
        if p.shape[0] != truth["config"]["nx"]:
            raise ValueError("truth keeps only %d rows; pass mic_x"
                             % p.shape[0])
        idx = mic_indices(p.shape[0], n_mic, convention)
        x_mic = mic_positions(idx, p.shape[0], float(truth["x"][-1]))
    else:
        xg = np.asarray(truth["x"], float)
        idx = np.array([int(np.argmin(np.abs(xg - xm))) for xm in mic_x])
        off = np.abs(xg[idx] - np.asarray(mic_x, float))
        if off.max() > 1e-9:
            raise ValueError("mic positions %r are not truth nodes (off by up "
                             "to %g)" % (list(mic_x), off.max()))
        x_mic = xg[idx]
    y_true = p[idx][:, k].T
    sigma = std_obs * np.abs(y_true).max()
    y_obs = y_true + (observation_noise(y_true, std_obs, seed, noise_scaling)
                      if noise else 0.0)
    return dict(t_obs=t[k], y_obs=y_obs, y_true=y_true,
                mic_x=x_mic,
                mic_idx=idx, R=np.eye(idx.size) * sigma ** 2,
                interval=stride * dt, sigma=sigma)


# --- metrics ---------------------------------------------------------------

def mse_c(a: float, b: float, a_true: float, b_true: float, x) -> float:
    """Mean squared error of c(x) = a + b x against the truth, over the nodes x.

    Barrero's thesis reports this in section 6.1 (his 7.376e-8); section 6.3 reports mse_ab. The
    value depends on the nodes averaged over: run_ekf.py reports it on the
    filter grid (its nx nodes on [0, L]) as mse_c and on the mic positions
    as mse_c_mics, so a grid convention cannot silently change a comparison.
    """
    x = np.asarray(x, float)
    return float(np.mean(((a - a_true) + (b - b_true) * x) ** 2))


def mse_ab(a: float, b: float, a_true: float, b_true: float) -> float:
    """Barrero's "MSE_c" of his thesis section 6.3: the mean squared error of the two
    parameters, 0.5 ((a - a_true)^2 + (b - b_true)^2)
    (his comparison/plot_comparison.ipynb, cell 16). Not an MSE over c(x);
    his 6.029e-4 / 5.677e-4 are in this metric, his 6.1 value 7.376e-8 in mse_c's.
    """
    return 0.5 * ((a - a_true) ** 2 + (b - b_true) ** 2)
