"""Barrero's semi-discrete operator A, rebuilt from his notebook (it is not importable),
for the eigenvalue stability analysis in victor_scheme_stability.py."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Discretisation:
    x_s: np.ndarray
    dx: float
    D2X: np.ndarray
    ZM: np.ndarray
    VarZin: float
    Coeff_Ce_1: np.ndarray
    gamma: float = 1.4


def build_discretisation(dimX: int, L: float = 1.0, Rin: float = 0.0,
                         gamma: float = 1.4) -> Discretisation:
    """The notebook's centred 6th-order stencil, reproduced so we can rebuild A."""
    x, dx = np.linspace(0.0, L, dimX, retstep=True)
    c1 = np.array([[-1, 1]])
    c2 = np.array([[-1 / 2, 0, 1 / 2]])
    c4 = np.array([[1 / 12, -2 / 3, 0, 2 / 3, -1 / 12]])
    c6 = np.array([[-1 / 60, 3 / 20, -3 / 4, 0, 3 / 4, -3 / 20, 1 / 60]])

    D2X = np.zeros((dimX, dimX))
    D2X[0, 0:2] = c1 / dx
    D2X[1, 0:3] = c2 / dx
    D2X[2, 0:5] = c4 / dx
    D2X[3, 0:7] = c6 / dx
    for i in range(4, dimX - 3):
        D2X[i, i - 3:i + 4] = c6 / dx
    D2X[dimX - 3, dimX - 5:dimX] = c4 / dx
    D2X[dimX - 2, dimX - 3:dimX] = c2 / dx
    D2X[dimX - 1, dimX - 2:dimX] = c1 / dx

    return Discretisation(x_s=x, dx=float(dx), D2X=D2X,
                          ZM=np.zeros((dimX, dimX)),
                          VarZin=((-Rin) + 1) / ((-Rin) - 1),
                          Coeff_Ce_1=c1, gamma=gamma)


def build_A_from_state_ab(x_ext, disc: Discretisation, dimX: int,
                          z1p: float, z2p: float, z1u: float, z2u: float):
    """A with c(x) = a + b x taken from the state tail and impedances held fixed."""
    x_ext = np.asarray(x_ext, float).reshape(-1)
    a, b = x_ext[-2:]
    c = a + b * disc.x_s
    gamma, dx = disc.gamma, disc.dx

    A = np.zeros((2 * dimX + 1, 2 * dimX + 1))
    A[dimX:2 * dimX, 0:dimX] = (1 / gamma * np.tile(c, (dimX, 1)) ** 2) * disc.D2X
    A[0:dimX, 0:dimX] = disc.ZM
    A[0:dimX, dimX:2 * dimX] = gamma * disc.D2X
    A[dimX:2 * dimX, dimX:2 * dimX] = disc.ZM

    A[0, :] = 0.0
    A[dimX - 1, :] = 0.0
    A[0, 0:2] = c[0:2] * disc.VarZin * disc.Coeff_Ce_1 / dx
    A[dimX - 1, -1] = -1.0

    A[-1, dimX - 2] = z1u * c[-2] ** 2 * disc.Coeff_Ce_1[0, 0] / dx
    A[-1, dimX - 1] = z1u * c[-1] ** 2 * disc.Coeff_Ce_1[0, 1] / dx + z2p
    A[-1, 2 * dimX - 1] = -gamma * z2u
    A[-1, -1] = z1p
    return A


def sat_inlet(A, x_ext, disc: Discretisation, dimX: int):
    """Replace his inlet row with our SAT: F sets the incoming wave f(0,t), not dp0/dt.

    Same penalty as solve_mach at M = 0 (sigma = c0, weight 48/17 dx), moved to
    (p, u), so dpsi/dt = B F - A psi. Returns the new A and B.
    """
    x_ext = np.asarray(x_ext, float).reshape(-1)
    a, b = x_ext[-2:]
    c0 = a + b * disc.x_s[0]
    gamma = disc.gamma
    A = np.array(A, float, copy=True)
    A[0, :] = 0.0
    A[0, dimX:2 * dimX] = gamma * disc.D2X[0, :]       # interior p-equation at node 0
    ps = c0 * 48.0 / (17.0 * disc.dx)                 # sigma * hi0
    A[0, 0] += 0.5 * ps
    A[0, dimX] += 0.5 * ps * gamma / c0
    A[dimX, 0] += 0.5 * ps * c0 / gamma
    A[dimX, dimX] += 0.5 * ps
    B = np.zeros(2 * dimX + 1)
    B[0] = ps * gamma / c0
    B[dimX] = ps
    return A, B
