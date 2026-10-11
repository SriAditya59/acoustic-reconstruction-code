"""Open-loop sensitivity of the microphones to (a, b), and the growth rate of his operator."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "useless" / "scripts"))

from src.baekf_driver import (victor_on_path, build_discretisation,
                              build_A_from_state_ab, sat_inlet)

victor_on_path()

from run_baekf_plugin import A_TRUE, B_TRUE, Z, victor_forcing

DT, DIMX, GAMMA = 1e-5, 51, 1.4


def forward(a, b, forcing, t_grid, mic_idx):
    from src.models_physical import LEE
    disc = build_discretisation(DIMX, L=1.0, Rin=0.0, gamma=GAMMA)
    x = np.concatenate([np.zeros(2 * DIMX + 1), [a, b]])
    A = build_A_from_state_ab(x, disc, DIMX, Z["z_1p"], Z["z_2p"], Z["z_1u"], Z["z_2u"])
    A, B = sat_inlet(A, x, disc, DIMX)
    params = dict(A=A, B=B, dimX=DIMX, dt=DT, t_grid=t_grid, mic_idx=mic_idx, forcing=forcing)
    f = LEE.time_derivative
    psi = np.zeros(2 * DIMX + 1)
    Y = np.zeros((t_grid.size, mic_idx.size))
    for k, t in enumerate(t_grid):
        Y[k] = psi[mic_idx]
        k1 = f(t, psi, **params)
        k2 = f(t + 0.5 * DT, psi + 0.5 * DT * k1, **params)
        k3 = f(t + 0.5 * DT, psi + 0.5 * DT * k2, **params)
        k4 = f(t + DT, psi + DT * k3, **params)
        psi = psi + (DT / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
    return Y


def growth_rates():
    """dpsi/dt = b - A psi, so the growth rate of mode i is Re(-lambda_i(A))."""
    disc = build_discretisation(DIMX, L=1.0, Rin=0.0, gamma=GAMMA)
    out = {}
    x = np.concatenate([np.zeros(2 * DIMX + 1), [A_TRUE, B_TRUE]])
    for tag, A in (("victor_inlet", build_A_from_state_ab(x, disc, DIMX, Z["z_1p"], Z["z_2p"], Z["z_1u"], Z["z_2u"])),
                   ("sat_inlet", sat_inlet(build_A_from_state_ab(x, disc, DIMX, Z["z_1p"], Z["z_2p"], Z["z_1u"], Z["z_2u"]), x, disc, DIMX)[0])):
        lam = np.linalg.eigvals(A)
        g = float(np.max(-lam.real))
        out[tag] = dict(max_growth_rate=g,
                        e_fold_time=(float(1.0 / g) if g > 0 else None),
                        amplification_at_t20=float(np.exp(g * 20.0)),
                        amplification_at_t40=float(np.exp(g * 40.0)),
                        n_unstable_modes=int(np.sum(-lam.real > 1e-12)))
    return out


def main():
    d = np.load(ROOT / "useless/results/tuesday/twin/truth_twin.npz", mmap_mode="r")
    n = 300001                                   # t <= 3
    t = np.array(d["t"][:n])
    y_truth = np.array(d["y_true"][:n])
    mic_idx = np.array(d["mic_idx"])
    forcing = victor_forcing(t, str(ROOT / "data" / "wave_forcing600_1.csv"))

    cases = {"a=1.2, b=-0.4 (truth)": (A_TRUE, B_TRUE),
             "a=0.032, b=-0.090 (filter's t=20 answer)": (0.0318, -0.0904),
             "a=0, b=0": (0.0, 0.0)}
    open_loop = {}
    for label, (a, b) in cases.items():
        y = forward(a, b, forcing, t, mic_idx)
        open_loop[label] = dict(mic_mse=float(np.mean((y - y_truth) ** 2)),
                                max_abs=float(np.max(np.abs(y))))
    rep = dict(open_loop_vs_twin_truth=open_loop, growth=growth_rates())
    (ROOT / "useless/results/tuesday/identifiability_and_stability.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
