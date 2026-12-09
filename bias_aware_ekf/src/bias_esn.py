"""Echo state network bias model for parameter_ekf/src/ekf.py.

The model's mic forecast y_model drives the reservoir; the readout is the
forecast bias b_f, the part of the observation the model misses:

    r_k   = (1 - leak) r_{k-1} + leak tanh(sigma_in W_in [(y_k - mu)/s; bias_in] + rho W r_{k-1})
    b_f,k = W_out^T [r_k; bias_out]
    J_k   = d b_f,k / d y_k = W_out[:N]^T diag(leak (1 - tanh^2)) sigma_in W_in[:, :m] diag(1/s)

Input is the model's signal, not the innovation. A reservoir driven by
innovations can learn to predict and cancel any residual, including the one
a wrong (a, b) leaves, which puts the parameters out of reach of the data
again. Driven by y_model, the network can only represent a map from the
model's own signal to its error, which is what missing physics is.

The architecture follows Barrero's EchoStateNetwork.py (read, not imported):
sparse W_in with one non-zero per row, U(-1, 1); Erdos-Renyi W, 3
connections per unit, U(-1, 1), scaled to spectral radius 1 and then rho;
input bias 0.1, output bias 1.0; ridge readout. Where this differs is said
in ESNConfig.

The reservoir state is ESN.r and nowhere else. forecast() advances it once
per analysis time; update() only records the innovation. No exception is caught.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass
class ESNConfig:
    n_units: int = 200         # Barrero: 50 (his run) / 100 (class default); 10 inputs with memory need more
    rho: float = 0.9           # Barrero: searched over (0.4, 0.9); chosen here by validation
    sigma_in: float = 1e-2     # Barrero: searched over 1e-7 .. 1e-3; chosen here by validation
    leak: float = 1.0          # Barrero has no leak term, i.e. 1.0
    connect: int = 3           # as Barrero
    bias_in: float = 0.1       # as Barrero
    bias_out: float = 1.0      # as Barrero
    n_wash: int = 50           # analysis steps; Barrero: 10 ESN steps of 3 model steps each
    tikh: float = 1e-8         # Barrero: 1e-16; chosen here by validation
    seed: int = 0


class ESN:
    """Reservoir plus linear readout. One state, self.r."""

    def __init__(self, n_in: int, n_out: int, cfg: ESNConfig,
                 mu=None, scale=None):
        self.cfg = cfg
        self.n_in, self.n_out = n_in, n_out
        self.mu = np.zeros(n_in) if mu is None else np.asarray(mu, float)
        self.scale = np.ones(n_in) if scale is None else np.asarray(scale, float)
        if np.any(self.scale <= 0.0):
            raise ValueError("input scale must be positive, got %r" % self.scale)

        rng = np.random.default_rng(cfg.seed)
        N = cfg.n_units
        self.W_in = np.zeros((N, n_in + 1))
        for j in range(N):
            self.W_in[j, rng.integers(n_in + 1)] = rng.uniform(-1.0, 1.0)
        p = cfg.connect / (N - 1)
        W = rng.uniform(-1.0, 1.0, (N, N)) * (rng.random((N, N)) < p)
        radius = float(np.max(np.abs(np.linalg.eigvals(W))))
        if radius == 0.0:
            raise ValueError("reservoir matrix is empty; raise connect or n_units")
        self.W = W / radius

        self.W_out = np.zeros((N + 1, n_out))
        self.r = np.zeros(N)

    def reset(self):
        self.r = np.zeros(self.cfg.n_units)

    def _pre(self, u, r):
        u_aug = np.concatenate([(np.asarray(u, float) - self.mu) / self.scale,
                                [self.cfg.bias_in]])
        return self.cfg.sigma_in * (self.W_in @ u_aug) + self.cfg.rho * (self.W @ r)

    def advance(self, u):
        """Drive the reservoir one step with input u. Returns the tanh argument."""
        pre = self._pre(u, self.r)
        self.r = (1.0 - self.cfg.leak) * self.r + self.cfg.leak * np.tanh(pre)
        return pre

    def readout(self):
        return self.W_out.T @ np.concatenate([self.r, [self.cfg.bias_out]])

    def jacobian(self, pre):
        """d readout / d u at the step whose tanh argument was pre."""
        N = self.cfg.n_units
        dr_du = (self.cfg.leak * (1.0 - np.tanh(pre) ** 2))[:, None] \
            * self.cfg.sigma_in * self.W_in[:, :self.n_in] / self.scale[None, :]
        return self.W_out[:N].T @ dr_du

    def states(self, U):
        """Teacher-forced reservoir states for an input sequence U (T, n_in), from rest."""
        self.reset()
        R = np.empty((U.shape[0], self.cfg.n_units))
        for k, u in enumerate(U):
            self.advance(u)
            R[k] = self.r
        self.reset()
        return R

    def fit(self, U_list, Y_list, tikh=None):
        """Ridge readout over several sequences, each washed out separately.

        Returns the design matrix and targets so callers can re-solve cheaply.
        """
        tikh = self.cfg.tikh if tikh is None else tikh
        A, Y = self.design(U_list, Y_list)
        self.W_out = ridge(A, Y, tikh)
        return A, Y

    def design(self, U_list, Y_list):
        rows, targets = [], []
        for U, Yk in zip(U_list, Y_list):
            if U.shape[0] != Yk.shape[0]:
                raise ValueError("input has %d steps, target %d"
                                 % (U.shape[0], Yk.shape[0]))
            if U.shape[0] <= self.cfg.n_wash:
                raise ValueError("sequence of %d steps is not longer than the "
                                 "washout %d" % (U.shape[0], self.cfg.n_wash))
            R = self.states(U)[self.cfg.n_wash:]
            rows.append(np.hstack([R, np.full((R.shape[0], 1), self.cfg.bias_out)]))
            targets.append(Yk[self.cfg.n_wash:])
        return np.vstack(rows), np.vstack(targets)

    def to_npz(self, path, **extra):
        np.savez(path, W_in=self.W_in, W=self.W, W_out=self.W_out, mu=self.mu,
                 scale=self.scale, n_in=self.n_in, n_out=self.n_out,
                 **{"cfg_" + k: v for k, v in asdict(self.cfg).items()}, **extra)

    @classmethod
    def from_npz(cls, path):
        d = np.load(path)
        cfg = ESNConfig(**{k[4:]: d[k].item() for k in d.files if k.startswith("cfg_")})
        esn = cls(int(d["n_in"]), int(d["n_out"]), cfg, d["mu"], d["scale"])
        esn.W_in, esn.W, esn.W_out = d["W_in"], d["W"], d["W_out"]
        return esn


def ridge(A, Y, tikh: float):
    G = A.T @ A
    G.ravel()[::G.shape[1] + 1] += tikh
    return np.linalg.solve(G, A.T @ Y)


class ESNBias:
    """The bias interface src/ekf.py expects.

    forecast(y_model, t) drives the reservoir with the model's forecast at
    the mics and returns (b_f, J). During the first n_wash analysis steps the
    reservoir is only being washed in: b_f = 0 and J = 0. update() records
    the innovation; it does not touch the reservoir.

    max_abs_bf and max_abs_J are the liveness record: if either stays 0 over
    a run, the bias model never contributed.
    """

    def __init__(self, esn: ESN):
        self.esn = esn
        self.steps = 0
        self.t_last = None
        self.b_f = np.zeros(esn.n_out)
        self.max_abs_bf = 0.0
        self.max_abs_J = 0.0
        self.last_innovation = None

    @property
    def washed_out(self):
        return self.steps >= self.esn.cfg.n_wash

    def forecast(self, y_model, t: float):
        if self.t_last is not None and t <= self.t_last:
            raise ValueError("bias forecast at t = %g after t = %g: the reservoir "
                             "advances once per analysis time" % (t, self.t_last))
        y_model = np.asarray(y_model, float)
        if y_model.shape != (self.esn.n_in,):
            raise ValueError("y_model has shape %r, the ESN takes %d inputs"
                             % (y_model.shape, self.esn.n_in))
        pre = self.esn.advance(y_model)
        self.steps += 1
        self.t_last = float(t)
        m = self.esn.n_out
        if self.washed_out:
            self.b_f = self.esn.readout()
            J = self.esn.jacobian(pre)
        else:
            self.b_f = np.zeros(m)
            J = np.zeros((m, self.esn.n_in))
        self.max_abs_bf = max(self.max_abs_bf, float(np.max(np.abs(self.b_f))))
        self.max_abs_J = max(self.max_abs_J, float(np.max(np.abs(J))))
        return self.b_f.copy(), J

    def update(self, innovation, t: float):
        if t != self.t_last:
            raise ValueError("bias update at t = %g but the last forecast was at "
                             "t = %s" % (t, self.t_last))
        self.last_innovation = np.asarray(innovation, float).copy()

    def get_bias(self):
        return self.b_f.copy()

    # chunked runs must carry the reservoir across a restart
    def get_state(self):
        return dict(esn_r=self.esn.r.copy(), esn_steps=self.steps,
                    esn_t_last=np.nan if self.t_last is None else self.t_last,
                    esn_b_f=self.b_f.copy(), esn_max_abs_bf=self.max_abs_bf,
                    esn_max_abs_J=self.max_abs_J)

    def set_state(self, d):
        self.esn.r = np.asarray(d["esn_r"], float).copy()
        self.steps = int(d["esn_steps"])
        t_last = float(d["esn_t_last"])
        self.t_last = None if np.isnan(t_last) else t_last
        self.b_f = np.asarray(d["esn_b_f"], float).copy()
        self.max_abs_bf = float(d["esn_max_abs_bf"])
        self.max_abs_J = float(d["esn_max_abs_J"])


def assert_bias_live(bias) -> None:
    """Raise if a bias model never contributed over a run.

    Barrero's BaEKF code produced a bias that was identically zero: two
    swallowed exceptions kept get_current_bias from ever updating, so every
    "bias-aware" run was a plain EKF (README.md, "Not pursued"). This makes
    that failure impossible to report silently: a run whose bias model gave
    max|b_f| = 0 or max|J| = 0 throughout is an error, not a result.
    """
    if bias.max_abs_bf == 0.0 or bias.max_abs_J == 0.0:
        raise RuntimeError("bias model never contributed: max|b_f| = %g, max|J| = %g"
                           % (bias.max_abs_bf, bias.max_abs_J))
