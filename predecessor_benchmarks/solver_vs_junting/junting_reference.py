"""Reference solver of Yao et al.: constant c, no mean flow, SBP-SAT + RK4.

    p_t = -gamma u_x
    u_t = -(c^2/gamma) p_x

Boundaries are SAT, not overwritten rows: overwriting a boundary node breaks
the SBP structure and the stability proof with it. The penalty touches only
the incoming characteristic, which is also what the physics wants.

    inlet  x=0: incoming is f, set f(0,t) = s(t). g untouched, so R_in = 0.
    outlet x=L: incoming is g.
                anechoic  -> g = 0
                impedance -> g = R(s) f, the orifice model

The impedance outlet is a reflection filter, not an ODE on the boundary
pressure. An earlier version imposed Z(s) as a 2nd-order ODE for p at the last
node, which prescribes the full state instead of the incoming characteristic
and fights the SAT for that node until the energy runs away. Here

    R(s) = (Z-1)/(Z+1) = -1 + (2 z1u s + 2 z2u)/(s^2 + (z1p+z1u) s + z2p+z2u)

driven by f(L,t):
    x1' = x2
    x2' = -d0 x1 - d1 x2 + f,   d1 = z1p+z1u, d0 = z2p+z2u
    g   = -f + n1 x2 + n0 x1,   n1 = 2 z1u,   n0 = 2 z2u
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict

import numpy as np

from acoustic_solver.src.core_tools import sbp42
from acoustic_solver.src.forcing_plotting import ForcingInterpolator


@dataclass
class SolverConfig:
    L: float = 1.0
    nx: int = 51            # as in Yao et al.
    gamma: float = 1.4
    c: float = 1.0

    T: float = 200.0        # as in Yao et al.
    cfl: float = 0.2
    save_dt: float = 0.005

    outlet: str = "anechoic"   # anechoic | impedance
    z1p: float = 3.464         # orifice fit, Table 1
    z2p: float = 32.78
    z1u: float = 7.588
    z2u: float = -0.5931

    he_cut: float = 2.33
    amplitude: float = 0.1
    seed: int = 2026

    mic_x: tuple = (0.02, 0.12, 0.22, 0.32, 0.42,
                    0.52, 0.62, 0.72, 0.82, 0.92)

    def as_dict(self):
        return asdict(self)


@dataclass
class SolverResult:
    x: np.ndarray
    t: np.ndarray
    p: np.ndarray            # (nx, nt)
    u: np.ndarray
    forcing: np.ndarray
    energy_t: np.ndarray
    energy_time: np.ndarray
    config: dict = field(default_factory=dict)

    @property
    def dt_save(self):
        return self.t[1] - self.t[0]

    def mic_indices(self, mic_x):
        return np.array([int(np.argmin(np.abs(self.x - xm))) for xm in mic_x])


def solve(cfg: SolverConfig, forcing_fn=None, p0=None, u0=None,
          verbose: bool = True) -> SolverResult:
    """Integrate forward. p0/u0 allow the unforced pulse test on this solver."""

    x, dx = np.linspace(0.0, cfg.L, cfg.nx, retstep=True)
    H, HI, D = sbp42(cfg.nx, dx)
    gamma, c = cfg.gamma, cfg.c

    dt = cfg.cfl * dx / c
    n_steps = int(round(cfg.T / dt))
    dt = cfg.T / n_steps                      # land exactly on T

    if forcing_fn is None:
        from acoustic_solver.src.forcing_plotting import broadband_forcing
        t_gen, s_gen = broadband_forcing(cfg.T, he_cut=cfg.he_cut,
                                         amplitude=cfg.amplitude, seed=cfg.seed)
        forcing_fn = ForcingInterpolator(t_gen, s_gen)

    sigma_in = c                              # >= incoming wave speed
    sigma_out = c
    hi0, hiN = HI[0, 0], HI[-1, -1]

    d1 = cfg.z1p + cfg.z1u
    d0 = cfg.z2p + cfg.z2u
    n1 = 2.0 * cfg.z1u
    n0 = 2.0 * cfg.z2u
    use_imp = (cfg.outlet == "impedance")
    if cfg.outlet not in ("anechoic", "impedance"):
        raise ValueError("outlet must be 'anechoic' or 'impedance'")

    nq = 2 * cfg.nx + 2                       # [p, u, x1, x2]
    Q = np.zeros(nq)
    if p0 is not None:
        Q[:cfg.nx] = np.asarray(p0, dtype=float)
    if u0 is not None:
        Q[cfg.nx:2 * cfg.nx] = np.asarray(u0, dtype=float)

    def rhs(Q, t):
        p = Q[:cfg.nx]
        u = Q[cfg.nx:2 * cfg.nx]
        x1, x2 = Q[-2], Q[-1]

        p_t = -gamma * (D @ u)
        u_t = -(c ** 2 / gamma) * (D @ p)

        # inlet: force f(0) = s(t). Unit change of f gives (p,u) = (gamma/c, 1)
        f0 = 0.5 * ((c / gamma) * p[0] + u[0])
        pen_in = -sigma_in * (f0 - forcing_fn(t))
        p_t[0] += hi0 * pen_in * (gamma / c)
        u_t[0] += hi0 * pen_in * 1.0

        # outlet: steer g(L). Unit change of g gives (p,u) = (gamma/c, -1)
        fN = 0.5 * ((c / gamma) * p[-1] + u[-1])
        gN = 0.5 * ((c / gamma) * p[-1] - u[-1])

        if use_imp:
            g_target = -fN + n1 * x2 + n0 * x1
            x1_t = x2
            x2_t = -d0 * x1 - d1 * x2 + fN
        else:
            g_target = 0.0
            x1_t = 0.0
            x2_t = 0.0

        pen_out = -sigma_out * (gN - g_target)
        p_t[-1] += hiN * pen_out * (gamma / c)
        u_t[-1] += hiN * pen_out * (-1.0)

        dQ = np.empty(nq)
        dQ[:cfg.nx] = p_t
        dQ[cfg.nx:2 * cfg.nx] = u_t
        dQ[-2] = x1_t
        dQ[-1] = x2_t
        return dQ

    stride = max(1, int(round(cfg.save_dt / dt)))
    n_save = n_steps // stride + 1
    p_field = np.zeros((cfg.nx, n_save))
    u_field = np.zeros((cfg.nx, n_save))
    t_save = np.zeros(n_save)
    f_save = np.zeros(n_save)

    n_mon = 200
    mon_stride = max(1, n_steps // n_mon)
    energy_t, energy_time = [], []

    if verbose:
        print(f"[solver] nx={cfg.nx}  dx={dx:.4f}  dt={dt:.3e}  "
              f"steps={n_steps}  outlet={cfg.outlet}")

    k = 0
    for step in range(n_steps + 1):
        t = step * dt

        if step % stride == 0 and k < n_save:
            p_field[:, k] = Q[:cfg.nx]
            u_field[:, k] = Q[cfg.nx:2 * cfg.nx]
            t_save[k] = t
            f_save[k] = forcing_fn(t)
            k += 1

        if step % mon_stride == 0:
            p, u = Q[:cfg.nx], Q[cfg.nx:2 * cfg.nx]
            E = 0.5 * (p @ H @ p * (c / gamma) ** 2 + u @ H @ u)
            energy_t.append(E)
            energy_time.append(t)
            if not np.isfinite(E):
                raise FloatingPointError(
                    f"Energy became non-finite at t={t:.3f}. "
                    "The scheme has gone unstable -- check CFL and outlet model.")

        if step == n_steps:
            break

        k1 = rhs(Q, t)
        k2 = rhs(Q + 0.5 * dt * k1, t + 0.5 * dt)
        k3 = rhs(Q + 0.5 * dt * k2, t + 0.5 * dt)
        k4 = rhs(Q + dt * k3, t + dt)
        Q = Q + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

    p_field = p_field[:, :k]
    u_field = u_field[:, :k]
    t_save = t_save[:k]
    f_save = f_save[:k]

    if verbose:
        print(f"[solver] done. final energy = {energy_t[-1]:.4e}")

    return SolverResult(x=x, t=t_save, p=p_field, u=u_field,
                        forcing=f_save,
                        energy_t=np.array(energy_t),
                        energy_time=np.array(energy_time),
                        config=cfg.as_dict())
