"""1D LEE with variable c(x) and mean flow, SBP-SAT + RK4.

    p_t = -ubar p_x - gamma u_x
    u_t = -ubar u_x - ubar_x u - (c^2/gamma) p_x                     (thesis Eq. 2.4)

c^2 multiplies the gradient. It comes from 1/rho_bar = c^2/(gamma p_bar) with
uniform mean pressure, and 1/rho_bar is not differentiated. At ubar = 0 this
gives p_tt = d/dx (c^2 p_x), Barrero's written Eqs. 2.9-2.10, and the acoustic
energy 0.5 int (p^2/gamma + gamma u^2/c^2) dx changes only through the
boundaries. docs/c2_derivation.md has the derivation.

c2_placement="inside", u_t = ... - (1/gamma) d(c^2 p)/dx, is kept only to
reproduce Barrero's code (np.tile(c, (n, 1))**2 * D, i.e. D(c^2 p)) and the
submitted results. It differs by (2 c c_x/gamma) p and does not conserve the
acoustic energy. Both placements agree exactly at constant c, so the comparison
with Yao et al. (c = 1, ubar = 0) does not depend on it.

Non-uniform ubar (mach_mode "linear", "const_mass_flux"): the outside form keeps
ubar_x u, the inside form does not, and neither has the gamma ubar_x p term of
the pressure equation. The thesis uses uniform ubar only.

Symmetrised so the energy is a plain L2 norm and A is symmetric:
    outside:  P = p / sqrt(gamma),    U = sqrt(gamma) u / c
    inside :  P = c p / sqrt(gamma),  U = sqrt(gamma) u
Either way E = 0.5 int (P^2 + U^2) dx, q_t + A q_x + B0 q = 0 with
A = [[ubar, c], [c, ubar]]. Only B0 differs between the placements. In the
outside form the convective term ubar u_x becomes ubar U_x + ubar (c_x/c) U,
because U carries the factor 1/c; that is the ubar (c_x/c) entry of B0.

Split form, because A q_x with variable A does not telescope into a boundary
term and the leftover volume terms leak energy:
    A q_x == 0.5 [A q_x + (A q)_x] - 0.5 A_x q
The discrete energy rate then matches the continuous one term for term. For
uniform ubar:
    outside: dE/dt = -(flux) - ubar int (c_x/c) U^2 dx
    inside : dE/dt = -(flux) + ubar int (c_x/c) P^2 dx
The volume term is physical, the effect of a uniform ubar meeting a varying c.
In the outside form it adds energy when ubar c_x < 0, as in the thesis duct,
at a rate bounded by 2 ubar max(-c_x/c) E.

A has eigenvalues ubar +/- c with eigenvectors (1,1) and (1,-1), so
w+ = (P+U)/2 goes downstream and w- = (P-U)/2 upstream. The SAT penalises the
incoming characteristic only. sigma = |lambda|, which is dissipative (the
estimate closes for sigma >= |lambda|/2).

RK4: Euler amplifies imaginary eigenvalues by
sqrt(1 + (dt w)^2) > 1 every step, so it is unconditionally unstable here.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Callable, Optional

import numpy as np

from acoustic_solver.src.core_tools import sbp42
from acoustic_solver.src.forcing_plotting import ForcingInterpolator


# --- profiles -------------------------------------------------------------

def c_constant(x, c0: float = 1.0):
    return np.full_like(x, float(c0))


def c_linear(x, a: float = 1.2, b: float = -0.4):
    """Barrero's profile at a = 1.2, b = -0.4."""
    return a + b * np.asarray(x, dtype=float)


def mean_velocity(x, c, mach: float, mode: str = "uniform",
                  c_ref: float = 1.0, mach_b: float = 0.0):
    """ubar(x), non-dimensionalised by c_ref.
    Nothing downstream assumes ubar is constant: ubar and ubar_x are grid
    arrays and ubar_x uses the same D.
    """
    x = np.asarray(x, dtype=float)
    c = np.asarray(c, dtype=float)
    if mach == 0.0:
        return np.zeros_like(x)
    if mode == "uniform":
        return np.full_like(x, mach * c_ref)
    if mode == "linear":
        return mach * c_ref * (1.0 + mach_b * x)
    if mode == "const_mass_flux":
        return mach * c_ref * (c / c[0]) ** 2
    raise ValueError("mode must be 'uniform', 'linear' or 'const_mass_flux'")


def local_mach(ubar, c):
    """M(x) = ubar/c. Already varies for uniform ubar, because c varies."""
    return np.asarray(ubar, dtype=float) / np.asarray(c, dtype=float)


# --- config / result ------------------------------------------------------

@dataclass
class MachConfig:
    L: float = 1.0
    nx: int = 51
    gamma: float = 1.4

    c_profile: str = "constant"     # constant | linear
    c0: float = 1.0
    c_a: float = 1.2
    c_b: float = -0.4

    c2_placement: str = "outside"   # Eq. 2.4; "inside" only to reproduce Barrero's code

    mach: float = 0.0
    mach_mode: str = "uniform"      # uniform | linear | const_mass_flux
    mach_b: float = 0.0

    T: float = 200.0
    cfl: float = 0.2
    save_dt: float = 0.005

    outlet: str = "anechoic"        # anechoic | impedance
    z1p: float = 3.464
    z2p: float = 32.78
    z1u: float = 7.588
    z2u: float = -0.5931

    he_cut: float = 2.33
    amplitude: float = 0.1
    seed: int = 2026

    mic_x: tuple = (0.02, 0.12, 0.22, 0.32, 0.42,
                    0.52, 0.62, 0.72, 0.82, 0.92)

    def build_c(self, x):
        if self.c_profile == "constant":
            return c_constant(x, self.c0)
        if self.c_profile == "linear":
            return c_linear(x, self.c_a, self.c_b)
        raise ValueError("c_profile must be 'constant' or 'linear'")

    def as_dict(self):
        return asdict(self)


@dataclass
class MachResult:
    x: np.ndarray
    t: np.ndarray
    p: np.ndarray
    u: np.ndarray
    c: np.ndarray
    ubar: np.ndarray
    forcing: np.ndarray
    energy_t: np.ndarray
    energy_time: np.ndarray
    config: dict = field(default_factory=dict)

    @property
    def dt_save(self):
        return float(self.t[1] - self.t[0])

    def mic_indices(self, mic_x):
        return np.array([int(np.argmin(np.abs(self.x - xm))) for xm in mic_x])


# --- operator -------------------------------------------------------------

@dataclass
class LEEOperator:
    """The semi-discrete system dQ/dt = rhs(Q, t) in the symmetrised variables
    Q = [P, U, s1, s2]; s1, s2 are the impedance outlet's filter states.

    Built once per c(x). solve_mach integrates it over a whole run; rk4_step
    and the EKF take it one step at a time.
    """
    cfg: MachConfig
    x: np.ndarray
    dx: float
    H: np.ndarray
    D: object                                # scipy csr
    c: np.ndarray
    ubar: np.ndarray
    c_x: np.ndarray
    ubar_x: np.ndarray
    forcing_fn: Callable

    def __post_init__(self):
        cfg = self.cfg
        h = np.diag(self.H)
        self.nx = cfg.nx
        self.nq = 2 * cfg.nx + 2
        self.sig_in = self.ubar[0] + self.c[0]
        self.sig_out = self.c[-1] - self.ubar[-1]
        self.hi0, self.hiN = 1.0 / h[0], 1.0 / h[-1]

        if cfg.c2_placement not in ("inside", "outside"):
            raise ValueError("c2_placement must be 'inside' or 'outside'")
        self.inside = (cfg.c2_placement == "inside")
        # only the f <-> w+ scale differs between the placements
        if self.inside:
            self.w_in_scale = np.sqrt(cfg.gamma)
        else:
            self.w_in_scale = np.sqrt(cfg.gamma) / self.c[0]

        if cfg.outlet not in ("anechoic", "impedance"):
            raise ValueError("outlet must be 'anechoic' or 'impedance'")
        self.use_imp = (cfg.outlet == "impedance")
        self.d1 = cfg.z1p + cfg.z1u
        self.d0 = cfg.z2p + cfg.z2u
        self.n1 = 2.0 * cfg.z1u
        self.n0 = 2.0 * cfg.z2u

    def dt_cfl(self, cfl: Optional[float] = None) -> float:
        cfl = self.cfg.cfl if cfl is None else cfl
        return cfl * self.dx / np.max(np.abs(self.ubar) + self.c)

    def rhs(self, Q, t):
        return self.rhs_forced(Q, self.forcing_fn(t))

    def rhs_forced(self, Q, f):
        """rhs with the inlet forcing value f given directly. Linear in (Q, f)."""
        nx = self.nx
        ubar, c, c_x, ubar_x, D = self.ubar, self.c, self.c_x, self.ubar_x, self.D
        P = Q[:nx]
        U = Q[nx:2 * nx]
        s1, s2 = Q[-2], Q[-1]

        AqP = ubar * P + c * U
        AqU = c * P + ubar * U
        DP, DU = D @ P, D @ U
        A_DqP = ubar * DP + c * DU
        A_DqU = c * DP + ubar * DU
        D_AqP = D @ AqP
        D_AqU = D @ AqU
        AxqP = 0.5 * (ubar_x * P + c_x * U)
        AxqU = 0.5 * (c_x * P + ubar_x * U)
        # B0 q, the only place the two placements differ
        if self.inside:
            B0P = -ubar * (c_x / c) * P
            B0U = c_x * P
        else:
            B0P = c_x * U
            B0U = (ubar_x + ubar * c_x / c) * U

        P_t = -0.5 * (A_DqP + D_AqP) + AxqP - B0P
        U_t = -0.5 * (A_DqU + D_AqU) + AxqU - B0U

        # inlet: steer w+ towards the forcing, r+ = (1, 1)
        w_plus_0 = 0.5 * (P[0] + U[0])
        target_in = self.w_in_scale * f
        pen_in = self.sig_in * (target_in - w_plus_0)
        P_t[0] += self.hi0 * pen_in * 1.0
        U_t[0] += self.hi0 * pen_in * 1.0

        # outlet: steer w- towards 0 or towards R(s) w+, r- = (1, -1)
        w_plus_N = 0.5 * (P[-1] + U[-1])
        w_minus_N = 0.5 * (P[-1] - U[-1])

        if self.use_imp:
            target_out = -w_plus_N + self.n1 * s2 + self.n0 * s1
            s1_t = s2
            s2_t = -self.d0 * s1 - self.d1 * s2 + w_plus_N
        else:
            target_out = 0.0
            s1_t = 0.0
            s2_t = 0.0

        pen_out = self.sig_out * (target_out - w_minus_N)
        P_t[-1] += self.hiN * pen_out * 1.0
        U_t[-1] += self.hiN * pen_out * (-1.0)

        dQ = np.empty(self.nq)
        dQ[:nx] = P_t
        dQ[nx:2 * nx] = U_t
        dQ[-2] = s1_t
        dQ[-1] = s2_t
        return dQ

    def matrix(self) -> np.ndarray:
        """The dense A with rhs(Q, t) = A Q + forcing_vector() f(t), column by column
        from rhs_forced itself, so it cannot drift from the scheme."""
        A = np.empty((self.nq, self.nq))
        e = np.zeros(self.nq)
        for j in range(self.nq):
            e[j] = 1.0
            A[:, j] = self.rhs_forced(e, 0.0)
            e[j] = 0.0
        return A

    def forcing_vector(self) -> np.ndarray:
        return self.rhs_forced(np.zeros(self.nq), 1.0)

    def sym_scale(self) -> np.ndarray:
        """s with Q = s * [p, u, s1, s2]: the physical-to-symmetrised map."""
        g = self.cfg.gamma
        ones = np.ones(self.nx)
        if self.inside:
            sp, su = self.c / np.sqrt(g), np.sqrt(g) * ones
        else:
            sp, su = ones / np.sqrt(g), np.sqrt(g) / self.c
        return np.concatenate([sp, su, [1.0, 1.0]])


def build_operator(cfg: MachConfig,
                   forcing_fn: Optional[Callable] = None) -> LEEOperator:
    x, dx = np.linspace(0.0, cfg.L, cfg.nx, retstep=True)
    H, HI, D_dense = sbp42(cfg.nx, dx)
    # D is banded; sparse keeps the fine-grid convergence runs affordable
    from scipy.sparse import csr_matrix
    D = csr_matrix(D_dense)

    c = cfg.build_c(x)
    if np.any(c <= 0.0):
        raise ValueError("c(x) must be positive on the grid; min c = %g"
                         % float(np.min(c)))
    ubar = mean_velocity(x, c, cfg.mach, cfg.mach_mode, mach_b=cfg.mach_b)

    if np.any(np.abs(ubar) >= c):
        raise ValueError("Supersonic mean flow: the characteristic structure "
                         "changes and this boundary treatment no longer applies.")

    # same D for the coefficient derivatives, so uniform ubar really gives
    # ubar_x = 0 and the discrete energy identity closes
    c_x = D @ c
    ubar_x = D @ ubar

    if forcing_fn is None:
        from acoustic_solver.src.forcing_plotting import broadband_forcing
        t_gen, s_gen = broadband_forcing(cfg.T, he_cut=cfg.he_cut,
                                         amplitude=cfg.amplitude, seed=cfg.seed)
        forcing_fn = ForcingInterpolator(t_gen, s_gen)

    return LEEOperator(cfg=cfg, x=x, dx=float(dx), H=H, D=D, c=c, ubar=ubar,
                       c_x=c_x, ubar_x=ubar_x, forcing_fn=forcing_fn)


def rk4_step(op: LEEOperator, Q: np.ndarray, t: float, dt: float) -> np.ndarray:
    """One RK4 step of dQ/dt = op.rhs(Q, t), symmetrised variables."""
    k1 = op.rhs(Q, t)
    k2 = op.rhs(Q + 0.5 * dt * k1, t + 0.5 * dt)
    k3 = op.rhs(Q + 0.5 * dt * k2, t + 0.5 * dt)
    k4 = op.rhs(Q + dt * k3, t + dt)
    return Q + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)


# --- solver ---------------------------------------------------------------

def solve_mach(cfg: MachConfig,
               forcing_fn: Optional[Callable] = None,
               p0: Optional[np.ndarray] = None,
               u0: Optional[np.ndarray] = None,
               verbose: bool = True,
               save_rows: Optional[np.ndarray] = None) -> MachResult:
    """Integrate the LEE. p0/u0 give a pulse for the unforced decay test.

    save_rows keeps only those grid points in the saved field, which is what
    makes a 2e6-sample run fit in memory. x is reduced to match.
    """

    op = build_operator(cfg, forcing_fn)
    x, dx, H, c, ubar = op.x, op.dx, op.H, op.c, op.ubar
    forcing_fn = op.forcing_fn
    gamma = cfg.gamma
    inside = op.inside

    dt = op.dt_cfl()
    n_steps = int(round(cfg.T / dt))
    dt = cfg.T / n_steps

    nq = op.nq                               # [P, U, s1, s2]
    Q = np.zeros(nq)
    if p0 is not None:
        Q[:cfg.nx] = (c * np.asarray(p0) / np.sqrt(gamma)) if inside \
            else (np.asarray(p0) / np.sqrt(gamma))
    if u0 is not None:
        Q[cfg.nx:2 * cfg.nx] = (np.sqrt(gamma) * np.asarray(u0)) if inside \
            else (np.sqrt(gamma) * np.asarray(u0) / c)

    stride = max(1, int(round(cfg.save_dt / dt)))
    n_save = n_steps // stride + 1
    rows = np.arange(cfg.nx) if save_rows is None else np.asarray(save_rows, int)
    if rows.min() < 0 or rows.max() >= cfg.nx:
        raise ValueError("save_rows %r falls outside a grid of %d points"
                         % (rows, cfg.nx))
    P_f = np.zeros((rows.size, n_save))
    U_f = np.zeros((rows.size, n_save))
    t_save = np.zeros(n_save)
    f_save = np.zeros(n_save)

    mon_stride = max(1, n_steps // 400)
    energy_t, energy_time = [], []

    if verbose:
        print(f"[solver] nx={cfg.nx} dx={dx:.4f} dt={dt:.3e} steps={n_steps} "
              f"c={cfg.c_profile} M={cfg.mach} ({cfg.mach_mode}) "
              f"outlet={cfg.outlet}")

    k = 0
    for step in range(n_steps + 1):
        t = step * dt

        if step % stride == 0 and k < n_save:
            P_f[:, k] = Q[:cfg.nx][rows]
            U_f[:, k] = Q[cfg.nx:2 * cfg.nx][rows]
            t_save[k] = t
            f_save[k] = forcing_fn(t)
            k += 1

        if step % mon_stride == 0:
            P, U = Q[:cfg.nx], Q[cfg.nx:2 * cfg.nx]
            E = 0.5 * float(P @ H @ P + U @ H @ U)
            energy_t.append(E)
            energy_time.append(t)
            if not np.isfinite(E):
                raise FloatingPointError(f"Energy non-finite at t={t:.3f}.")

        if step == n_steps:
            break

        Q = rk4_step(op, Q, t, dt)

    P_f, U_f = P_f[:, :k], U_f[:, :k]
    t_save, f_save = t_save[:k], f_save[:k]

    c_rows = c[rows]
    if inside:
        p_f = np.sqrt(gamma) * P_f / c_rows[:, None]
        u_f = U_f / np.sqrt(gamma)
    else:
        p_f = np.sqrt(gamma) * P_f
        u_f = (c_rows[:, None] / np.sqrt(gamma)) * U_f

    if verbose:
        print(f"[solver] done. final energy = {energy_t[-1]:.6e}")

    return MachResult(x=x[rows], t=t_save, p=p_f, u=u_f, c=c, ubar=ubar,
                      forcing=f_save,
                      energy_t=np.array(energy_t),
                      energy_time=np.array(energy_time),
                      config=cfg.as_dict())


def waves_mach(p, u, c, gamma: float = 1.4):
    """f/g for variable c, same convention as pu_to_fg."""
    c = np.asarray(c)
    if c.ndim == 1 and np.asarray(p).ndim == 2:
        c = c[:, None]
    f = 0.5 * ((c / gamma) * p + u)
    g = 0.5 * ((c / gamma) * p - u)
    return f, g
