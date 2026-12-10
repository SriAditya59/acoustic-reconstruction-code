"""Barrero's convective scheme (mean flow M), re-implemented.

Source: his BaEKF/models_LEE.py (SHA-256 e4ffa839... in references/victor_original.sha256),
class LEEConvectiveTruth: _build_D2X, _build_A and step. Cell 1 of his notebooks
BaEKF/ab_acoustic_forcing_c_param_convective_test.ipynb (and its copies
ab_acoustic_forcing_c_param_convective copy.ipynb, ab_acoustic_forcing_c_param_convective_test
copy.ipynb, ab_acoustic_forcing_impedance_c_param_convective.ipynb) builds the M = 0.15 truth of
his thesis with it: L = 1, dimX = 51, gamma = 1.4, c = 1.2 - 0.4x, Rin = Rout = 0, the orifice
of Yao et al., dt = 1e-5 on t_total = linspace(0, T, round(T/dt) + 1), forcing
np.interp(t_total, record t, record f), and records the state before each step.

What his code does, reproduced here unchanged:

- D: sixth-order central differences in the interior, fourth and second order next to the walls,
  first-order one-sided rows at the walls (victor_reference.build_victor_D, the same stencil);
- state Q = [p, u, chi]; dQ/dt = b - A Q, b[0] = forcing;
- p rows: M D p + gamma D u; u rows: M D u + D (c^2 p) / gamma, with c^2 multiplying the
  columns of D (D2X * c[None, :]**2 / gamma), the same placement as his M = 0 scheme;
- the mean flow is the constant velocity M (no c in front of it, no mean-flow terms at the
  boundary rows);
- rows 0 and dimX - 1 are wiped, then row 0 becomes c[0:2] VarZin [-1, 1]/dx (VarZin = -1 for
  Rin = 0), row dimX - 1 becomes -1 at chi (dp_N/dt = chi), and the chi row couples
  z_1u c^2 Dp at the outlet, z_2p p_N, -gamma z_2u u_N and z_1p chi;
- explicit Euler, Q_{k+1} = Q_k + dt (b_k - A Q_k).

Nothing is changed or corrected. In particular the inlet takes b[0] as he passes it; the
comparison script decides what to drive it with.
"""

from __future__ import annotations

import numpy as np

from predecessor_benchmarks.solver_vs_victor.victor_reference import build_victor_D


def build_victor_convective_A(nx: int = 51, L: float = 1.0, gamma: float = 1.4,
                              mach: float = 0.15, c_a: float = 1.2, c_b: float = -0.4,
                              z1p: float = 3.464, z2p: float = 32.78,
                              z1u: float = 7.588, z2u: float = -0.5931,
                              Rin: float = 0.0):
    """His A (dQ/dt = b - A Q) and the grid: (A, x, dx, c)."""
    x, dx = np.linspace(0.0, L, nx, retstep=True)
    c = c_a + c_b * x
    D = build_victor_D(nx, dx)

    A = np.zeros((2 * nx + 1, 2 * nx + 1))
    A[nx:2 * nx, 0:nx] = D * (c[None, :] ** 2 / gamma)
    A[0:nx, 0:nx] = mach * D
    A[0:nx, nx:2 * nx] = gamma * D
    A[nx:2 * nx, nx:2 * nx] = mach * D

    A[0, :] = 0.0
    A[nx - 1, :] = 0.0

    VarZin = ((-Rin) + 1) / ((-Rin) - 1)
    C1 = np.array([-1.0, 1.0])
    A[0, 0:2] = c[0:2] * VarZin * (C1 / dx)
    A[nx - 1, -1] = -1.0
    A[-1, nx - 2] = z1u * c[-2] ** 2 * (C1[0] / dx)
    A[-1, nx - 1] = z1u * c[-1] ** 2 * (C1[1] / dx) + z2p
    A[-1, 2 * nx - 1] = -gamma * z2u
    A[-1, -1] = z1p
    return A, x, dx, c


def solve_victor_convective(nx: int = 51, L: float = 1.0, T: float = 1.0,
                            dt: float = 1e-5, gamma: float = 1.4, mach: float = 0.15,
                            c_a: float = 1.2, c_b: float = -0.4,
                            forcing_fn=None, forcing=None,
                            z1p: float = 3.464, z2p: float = 32.78,
                            z1u: float = 7.588, z2u: float = -0.5931,
                            save_dt: float = 0.002, verbose: bool = True):
    """His time stepping. forcing: the sampled array b[0] = forcing[k] on his time grid
    (length round(T/dt) + 1), as his notebook builds it; or forcing_fn(t_k) instead.
    Saves the state before step k every save_dt, as his notebook records it."""
    A, x, dx, c = build_victor_convective_A(nx, L, gamma, mach, c_a, c_b, z1p, z2p, z1u, z2u)
    n_t = int(np.round(T / dt)) + 1
    t_grid, dt_eff = np.linspace(0.0, T, n_t, retstep=True)
    if forcing is None:
        forcing = (np.zeros(n_t) if forcing_fn is None
                   else np.asarray(forcing_fn(t_grid), float))
    if forcing.shape[0] != n_t:
        raise ValueError("forcing has %d samples, the time grid %d" % (forcing.shape[0], n_t))

    stride = max(1, int(round(save_dt / dt_eff)))
    n_save = (n_t - 1) // stride + 1
    Q = np.zeros(2 * nx + 1)
    b = np.zeros(2 * nx + 1)
    p_f, u_f, t_save = np.zeros((nx, n_save)), np.zeros((nx, n_save)), np.zeros(n_save)
    energy_t, energy_time = [], []
    mon = max(1, (n_t - 1) // 400)
    j = 0
    for k in range(n_t):
        if k % stride == 0 and j < n_save:
            p_f[:, j], u_f[:, j], t_save[j] = Q[:nx], Q[nx:2 * nx], t_grid[k]
            j += 1
        if k % mon == 0:
            p, u = Q[:nx], Q[nx:2 * nx]
            # the norm of victor_reference.py, so the two schemes compare
            energy_t.append(0.5 * (np.sum(p ** 2 / gamma) + np.sum(gamma * u ** 2 / c ** 2)) * dx)
            energy_time.append(t_grid[k])
        if k == n_t - 1:
            break
        b[0] = forcing[k]
        Q = Q + dt_eff * (b - A @ Q)
        if not np.isfinite(Q).all():
            if verbose:
                print("[victor convective] blew up at t = %.4f (step %d)" % (t_grid[k], k))
            return dict(x=x, t=t_save[:j], p=p_f[:, :j], u=u_f[:, :j], c=c, A=A, dt=dt_eff,
                        energy_t=np.array(energy_t), energy_time=np.array(energy_time),
                        blew_up=True, blowup_time=float(t_grid[k]))
    return dict(x=x, t=t_save[:j], p=p_f[:, :j], u=u_f[:, :j], c=c, A=A, dt=dt_eff,
                energy_t=np.array(energy_t), energy_time=np.array(energy_time),
                blew_up=False, blowup_time=None)
