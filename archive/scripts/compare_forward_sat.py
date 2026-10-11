"""Forward check: Victor's forecast with our SAT inlet against our solver, M=0, t<=3."""

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "useless" / "scripts"))

from src.baekf_driver import build_discretisation, build_A_from_state_ab, sat_inlet
from compare_forward_models import (T_STOP, DT, DIMX, GAMMA, OUT, metrics,
                                    victor_forecast)
from run_baekf_plugin import A_TRUE, B_TRUE, Z, victor_forcing
from src.baekf_bridge import mic_positions


def victor_forecast_sat(forcing, t_grid, mic_idx):
    from src.models_physical import LEE
    disc = build_discretisation(DIMX, L=1.0, Rin=0.0, gamma=GAMMA)
    x_ext = np.concatenate([np.zeros(2 * DIMX + 1), [A_TRUE, B_TRUE]])
    A = build_A_from_state_ab(x_ext, disc, DIMX, Z["z_1p"], Z["z_2p"], Z["z_1u"], Z["z_2u"])
    A, B = sat_inlet(A, x_ext, disc, DIMX)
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
        if not np.all(np.isfinite(psi)):
            raise FloatingPointError("SAT-inlet forecast went non-finite at t = %g" % t)
    return Y


def main():
    n = int(round(T_STOP / DT)) + 1
    d = np.load(ROOT / "useless/results/tuesday/phase2/truth_M0.00.npz", mmap_mode="r")
    t = np.array(d["t"][:n])
    p_mine = np.array(d["y_true"][:n])
    mic_idx = np.array(d["mic_idx"])
    forcing = victor_forcing(t, str(ROOT / "data" / "wave_forcing600_1.csv"))

    p_sat = victor_forecast_sat(forcing, t, mic_idx)
    p_asis = victor_forecast(forcing, t, mic_idx)

    rep = dict(mic_x=mic_positions(mic_idx, DIMX).tolist(),
               max_abs_mine=np.max(np.abs(p_mine), axis=0).tolist(),
               max_abs_sat=np.max(np.abs(p_sat), axis=0).tolist(),
               victor_sat_inlet=metrics(p_sat, p_mine),
               victor_as_coded=metrics(p_asis, p_mine))
    (OUT / "forward_sat.json").write_text(json.dumps(rep, indent=2))

    show = [0, 5, 9]
    fig, ax = plt.subplots(len(show), 1, figsize=(9, 7.5), sharex=True)
    for axi, q in zip(ax, show):
        axi.plot(t, p_mine[:, q], "k-", lw=1.1, label="my solver")
        axi.plot(t, p_sat[:, q], "C2--", lw=1.1, label="Victor forecast, SAT inlet override")
        axi.plot(t, p_asis[:, q], "C3-", lw=0.8, alpha=0.6, label="Victor forecast, as coded")
        axi.set_ylabel("p at x = %.2f" % rep["mic_x"][q])
    ax[0].legend(fontsize=8, loc="upper left")
    ax[-1].set_xlabel("t")
    ax[0].set_title("Forward runs, a = 1.2, b = -0.4, M = 0: SAT-inlet override vs my solver")
    fig.tight_layout()
    fig.savefig(OUT / "forward_sat.png", dpi=150)

    np.set_printoptions(precision=3, linewidth=140, suppress=True)
    print("mic x       ", np.array(rep["mic_x"]))
    print("max|p| mine ", np.array(rep["max_abs_mine"]))
    print("max|p| sat  ", np.array(rep["max_abs_sat"]))
    for m in ("amp_ratio", "rel_rms", "corr"):
        print("sat %-9s" % m, np.array(rep["victor_sat_inlet"][m]))


if __name__ == "__main__":
    main()
