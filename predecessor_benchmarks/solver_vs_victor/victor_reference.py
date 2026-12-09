"""Barrero's scheme, re-implemented."""

from __future__ import annotations

import numpy as np


def build_victor_D(nx: int, dx: float) -> np.ndarray:
    """FD6 interior, 1st-order one-sided at the walls.

    Those two-point boundary rows break summation-by-parts, so no discrete
    energy estimate exists for this operator.
    """
    C1 = np.array([-1.0, 1.0])
    C2 = np.array([-1 / 2, 0.0, 1 / 2])
    C4 = np.array([1 / 12, -2 / 3, 0.0, 2 / 3, -1 / 12])
    C6 = np.array([-1 / 60, 3 / 20, -3 / 4, 0.0, 3 / 4, -3 / 20, 1 / 60])

    D = np.zeros((nx, nx))
    D[0, 0:2] = C1
    D[1, 0:3] = C2
    D[2, 0:5] = C4
    D[3, 0:7] = C6
    for i in range(4, nx - 3):
        D[i, i - 3:i + 4] = C6
    D[-3, -5:] = C4
    D[-2, -3:] = C2
    D[-1, -2:] = C1
    return D / dx


def solve_victor(nx: int = 51, L: float = 1.0, T: float = 1.0,
                 dt: float = 1e-6, gamma: float = 1.4,
                 c_a: float = 1.2, c_b: float = -0.4,
                 forcing_fn=None,
                 z1p: float = 3.464, z2p: float = 32.78,
                 z1u: float = 7.588, z2u: float = -0.5931,
                 c2_placement: str = "inside",     # his code; his thesis writes it outside
                 integrator: str = "euler",
                 save_dt: float = 0.002,
                 verbose: bool = True):
    """Defaults reproduce his script."""

    x, dx = np.linspace(0.0, L, nx, retstep=True)
    c = c_a + c_b * x
    D = build_victor_D(nx, dx)

    Rin = 0.0
    VarZin = ((-Rin) + 1) / ((-Rin) - 1)          # = -1 for Rin = 0

    A = np.zeros((2 * nx + 1, 2 * nx + 1))

    if c2_placement == "outside":
        A[nx:2 * nx, 0:nx] = (1.0 / gamma) * (c[:, None] ** 2) * D
    else:
        A[nx:2 * nx, 0:nx] = (1.0 / gamma) * np.tile(c, (nx, 1)) ** 2 * D

    A[0:nx, nx:2 * nx] = gamma * D

    # he wipes both boundary rows before writing the BCs; see docstring
    A[0, :] = 0.0
    A[nx - 1, :] = 0.0

    A[0, 0:2] = c[0:2] * VarZin * np.array([-1.0, 1.0]) / dx

    A[nx - 1, -1] = -1.0
    A[-1, nx - 2] = z1u * c[-2] ** 2 * (-1.0) / dx
    A[-1, nx - 1] = z1u * c[-1] ** 2 * (1.0) / dx + z2p
    A[-1, 2 * nx - 1] = -gamma * z2u
    A[-1, -1] = z1p

    n_steps = int(round(T / dt))
    stride = max(1, int(round(save_dt / dt)))
    n_save = n_steps // stride + 1

    Q = np.zeros(2 * nx + 1)
    b = np.zeros(2 * nx + 1)
    p_f = np.zeros((nx, n_save))
    u_f = np.zeros((nx, n_save))
    t_save = np.zeros(n_save)
    energy_t, energy_time = [], []

    def rhs(Q, t):
        b[0] = forcing_fn(t) if forcing_fn is not None else 0.0
        return b - A @ Q

    mon = max(1, n_steps // 400)
    k = 0
    for step in range(n_steps + 1):
        t = step * dt
        if step % stride == 0 and k < n_save:
            p_f[:, k] = Q[:nx]
            u_f[:, k] = Q[nx:2 * nx]
            t_save[k] = t
            k += 1
        if step % mon == 0:
            p, u = Q[:nx], Q[nx:2 * nx]
            # same norm as the new solver, so the two are comparable
            E = 0.5 * (np.sum(p ** 2 / gamma) + np.sum(gamma * u ** 2 / c ** 2)) * dx
            energy_t.append(E)
            energy_time.append(t)
        if step == n_steps:
            break

        if integrator == "euler":
            Q = Q + dt * rhs(Q, t)
        elif integrator == "rk4":
            k1 = rhs(Q, t)
            k2 = rhs(Q + 0.5 * dt * k1, t + 0.5 * dt)
            k3 = rhs(Q + 0.5 * dt * k2, t + 0.5 * dt)
            k4 = rhs(Q + dt * k3, t + dt)
            Q = Q + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        else:
            raise ValueError("integrator must be 'euler' or 'rk4'")

        if not np.isfinite(Q).all():
            if verbose:
                print(f"[victor] BLEW UP at t = {t:.4f} (step {step})")
            return dict(x=x, t=t_save[:k], p=p_f[:, :k], u=u_f[:, :k], c=c,
                        energy_t=np.array(energy_t),
                        energy_time=np.array(energy_time), blew_up=True,
                        blowup_time=t)

    return dict(x=x, t=t_save[:k], p=p_f[:, :k], u=u_f[:, :k], c=c,
                energy_t=np.array(energy_t),
                energy_time=np.array(energy_time), blew_up=False,
                blowup_time=None)


def c2_placement_comparison(nx: int = 51, gamma: float = 1.4,
                            c_a: float = 1.2, c_b: float = -0.4):
    """The two placements on a uniform p field.

        density_based  (inside, his code):     du/dt = -(1/gamma) d(c^2 p)/dx
        pressure_based (outside, thesis Eq. 2.4): du/dt = -(c^2/gamma) dp/dx

    They differ by -(1/gamma) (c^2)_x p, which vanishes at constant c.
    in the density-based form a uniform p is not a uniform rho'.
    """
    x, dx = np.linspace(0.0, 1.0, nx, retstep=True)
    c = c_a + c_b * x
    D = build_victor_D(nx, dx)
    p = np.ones(nx)

    density_based = (1.0 / gamma) * (np.tile(c, (nx, 1)) ** 2 * D) @ p
    pressure_based = (1.0 / gamma) * (c ** 2) * (D @ p)

    return {
        "max_abs_dudt_density_based": float(np.max(np.abs(density_based))),
        "max_abs_dudt_pressure_based": float(np.max(np.abs(pressure_based))),
        "max_abs_difference": float(np.max(np.abs(density_based - pressure_based))),
    }
