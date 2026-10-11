"""Forward runs only: Victor's forecast model against our solver, a=1.2, b=-0.4, M=0, t<=3."""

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

from src.baekf_bridge import mic_indices, mic_positions
from src.baekf_driver import victor_on_path, build_discretisation, build_A_from_state_ab

victor_on_path()

from run_baekf_plugin import A_TRUE, B_TRUE, Z, victor_forcing

T_STOP, DT, DIMX, GAMMA = 3.0, 1e-5, 51, 1.4
OUT = ROOT / "useless" / "results" / "tuesday" / "forward"


def victor_forecast(drive, t_grid, mic_idx):
    """The filter's own map: RK4 on LEE.time_derivative, A from build_A_from_state_ab."""
    from src.models_physical import LEE
    disc = build_discretisation(DIMX, L=1.0, Rin=0.0, gamma=GAMMA)
    x_ext = np.concatenate([np.zeros(2 * DIMX + 1), [A_TRUE, B_TRUE]])
    A = build_A_from_state_ab(x_ext, disc, DIMX, Z["z_1p"], Z["z_2p"], Z["z_1u"], Z["z_2u"])
    params = dict(A=A, dimX=DIMX, dt=DT, t_grid=t_grid, mic_idx=mic_idx, forcing=drive)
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


def metrics(pv, pm):
    return dict(amp_ratio=(np.max(np.abs(pv), axis=0) / np.max(np.abs(pm), axis=0)).tolist(),
                rel_rms=(np.sqrt(np.mean((pv - pm) ** 2, axis=0))
                         / np.sqrt(np.mean(pm ** 2, axis=0))).tolist(),
                corr=[float(np.corrcoef(pv[:, q], pm[:, q])[0, 1]) for q in range(pm.shape[1])])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = int(round(T_STOP / DT)) + 1
    d = np.load(ROOT / "useless/results/tuesday/phase2/truth_M0.00.npz", mmap_mode="r")
    assert float(d["mach"]) == 0.0
    t = np.array(d["t"][:n])
    p_mine = np.array(d["y_true"][:n])
    mic_idx = np.array(d["mic_idx"])

    forcing = victor_forcing(t, str(ROOT / "data" / "wave_forcing600_1.csv"))
    p_victor = victor_forecast(forcing, t, mic_idx)
    # the drive the earlier head-to-head found his inlet actually expects
    c0 = A_TRUE
    p_victor_dsdt = victor_forecast(2.0 * (GAMMA / c0) * np.gradient(forcing, t), t, mic_idx)

    rep = dict(t_stop=T_STOP, dt=DT, mach=0.0, a=A_TRUE, b=B_TRUE,
               mic_x=mic_positions(mic_idx, DIMX).tolist(),
               max_abs_mine=np.max(np.abs(p_mine), axis=0).tolist(),
               max_abs_victor=np.max(np.abs(p_victor), axis=0).tolist(),
               victor_as_coded=metrics(p_victor, p_mine),
               victor_dsdt_drive=metrics(p_victor_dsdt, p_mine))
    (OUT / "forward_compare.json").write_text(json.dumps(rep, indent=2))

    show = [0, 5, 9]
    fig, ax = plt.subplots(len(show), 1, figsize=(9, 7.5), sharex=True)
    for axi, q in zip(ax, show):
        axi.plot(t, p_mine[:, q], "k-", lw=1.0, label="my solver")
        axi.plot(t, p_victor[:, q], "C3-", lw=1.0, label="Victor forecast, forcing as coded")
        axi.plot(t, p_victor_dsdt[:, q], "C0--", lw=0.9, label="Victor forecast, 2(γ/c0) ds/dt drive")
        axi.set_ylabel("p at x = %.2f" % rep["mic_x"][q])
    ax[0].legend(fontsize=8, loc="upper left")
    ax[-1].set_xlabel("t")
    ax[0].set_title("Forward runs, a = 1.2, b = -0.4, M = 0, same forcing file")
    fig.tight_layout()
    fig.savefig(OUT / "forward_compare.png", dpi=150)

    np.set_printoptions(precision=3, linewidth=140, suppress=True)
    print("mic x        ", np.array(rep["mic_x"]))
    print("max|p| mine  ", np.array(rep["max_abs_mine"]))
    print("max|p| victor", np.array(rep["max_abs_victor"]))
    for k in ("victor_as_coded", "victor_dsdt_drive"):
        print("==", k)
        for m in ("amp_ratio", "rel_rms", "corr"):
            print("   %-9s" % m, np.array(rep[k][m]))


if __name__ == "__main__":
    main()
