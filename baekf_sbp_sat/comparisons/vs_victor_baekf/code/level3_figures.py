"""Level 3: our panel for each of Victor's section 6.3 figures, same quantity, axes, horizon.

    python baekf_sbp_sat/comparisons/vs_victor_baekf/code/level3_figures.py

Layout conventions follow his comparison/plot_comparison.py (read, not imported): two
stacked panels for a(t), b(t) with a dotted red truth line, figsize (8, 5); c(x) profiles
true / EKF / BaEKF; MSE(a,b) on a log axis. His figures are the PNGs his notebook stored
(references/victor_extracted/comparison_plot_comparison/). The field figures (6.29-6.35)
need the filter state at every step, which run_ekf.py does not log: NOT MEASURED.

Writes results/figures/{fig_6_28_ours.png, fig_6_36_ours.png, fig_6_37_ours.png,
fig_6_38_ours.png} and results/figures/PROVENANCE.json.
"""

import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

_T0 = time.time()
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from common.src.provenance import git_state, write_provenance
from common.src.forcing_registry import record

A_T, B_T = 1.2, -0.4
FIG = ROOT / "baekf_sbp_sat" / "comparisons" / "vs_victor_baekf" / "results" / "figures"
EKF_RUN = ROOT / "ekf/comparisons/vs_victor_ekf/results/EKF_his_cov"      # ours, his EKF conditions
BA = ROOT / "baekf_sbp_sat/comparisons/vs_victor_baekf/results/his_conditions"
BAEKF_RUN = BA / "esn_victor" / "seed1"   # ours, his BaEKF conditions and prior; seed 0 diverges at t = 0.053


def his(source):
    rows = [r for r in csv.DictReader(open(ROOT / "references/victor_extracted/victor_ab_trajectory.csv"))
            if r["source"] == source]
    return (np.array([float(r["t"]) for r in rows]), np.array([float(r["a"]) for r in rows]),
            np.array([float(r["b"]) for r in rows]))


def ours(run):
    h = np.load(run / "ab_history.npz")
    p = json.loads((run / "report.json").read_text())["prior"]
    return (np.concatenate([[0.0], h["t"]]), np.concatenate([[p["a0"]], h["a"]]),
            np.concatenate([[p["b0"]], h["b"]]))


def main():
    git0 = git_state()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(parents=True, exist_ok=True)
    he = his("BaEKF_ab_acoustic_forcing_c_param_convective_test")
    hk = his("EKF_acoustic_forcing_c_param_copy")
    oe, ob = ours(EKF_RUN), ours(BAEKF_RUN)

    # 6.28: the forcing over the 20 units, as our runs use it
    t, s = record("victor_wave600", 20.0)
    keep = t <= 20.0
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(t[keep], s[keep], lw=0.8)
    ax.set_title("Broadband forcing applied at the inlet (victor_wave600, ours)")
    ax.set_xlabel("t [-]"); ax.set_ylabel("f [-]"); ax.grid(True)
    fig.tight_layout(); fig.savefig(FIG / "fig_6_28_ours.png", dpi=140); plt.close(fig)

    # 6.36: a(t), b(t), EKF vs BaEKF, his and ours
    fig, axes = plt.subplots(2, 1, figsize=(8, 5), sharex=True, layout="constrained")
    for i, (key, true) in enumerate((("a", A_T), ("b", B_T))):
        axes[i].plot(hk[0], hk[1 + i], color="tab:blue", alpha=0.5, label="EKF (his log)")
        axes[i].plot(he[0], he[1 + i], color="tab:orange", alpha=0.5, label="BaEKF (his log)")
        axes[i].plot(oe[0], oe[1 + i], color="tab:blue", ls="--", label="EKF (ours, his EKF cond.)")
        axes[i].plot(ob[0], ob[1 + i], color="tab:orange", ls="--", label="BaEKF (ours, his BaEKF cond.)")
        axes[i].axhline(true, color="tab:red", ls=":", lw=1.2, label="true")
        axes[i].set_ylabel("$%s$" % key); axes[i].grid(True); axes[i].legend(fontsize=7)
        axes[i].set_title("Speed-of-sound coefficient $%s$ during filtering" % key)
    axes[1].set_xlabel("t [-]")
    fig.savefig(FIG / "fig_6_36_ours.png", dpi=140); plt.close(fig)

    # 6.37: final c(x) profiles
    x = np.linspace(0, 1, 51)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(x, A_T + B_T * x, lw=1.8, label="$c_{true}(x)$")
    ax.plot(x, hk[1][-1] + hk[2][-1] * x, ls="--", alpha=0.6, label="EKF, his log (t = 19)")
    ax.plot(x, he[1][-1] + he[2][-1] * x, ls="-.", alpha=0.6, label="BaEKF, his log (t = 20)")
    ax.plot(x, oe[1][-1] + oe[2][-1] * x, ls="--", label="EKF, ours (t = 20)")
    ax.plot(x, ob[1][-1] + ob[2][-1] * x, ls="-.", label="BaEKF, ours (t = 20)")
    ax.set_xlabel("x [-]"); ax.set_ylabel("c [-]"); ax.grid(alpha=0.3); ax.legend(fontsize=7)
    ax.set_title("Speed of sound: true vs EKF vs BaEKF (final profiles)")
    fig.tight_layout(); fig.savefig(FIG / "fig_6_37_ours.png", dpi=140); plt.close(fig)

    # 6.38: MSE(a, b) = 0.5((a - 1.2)^2 + (b + 0.4)^2) over time
    fig, ax = plt.subplots(figsize=(7, 4))
    for (t, a, b), lab, ls, col in ((hk, "EKF (his log)", "-", "tab:blue"),
                                    (he, "BaEKF (his log)", "-", "tab:orange"),
                                    (oe, "EKF (ours)", "--", "tab:blue"),
                                    (ob, "BaEKF (ours)", "--", "tab:orange")):
        ax.plot(t, 0.5 * ((a - A_T) ** 2 + (b - B_T) ** 2), ls=ls, color=col,
                alpha=0.6 if "his" in lab else 1.0, label=lab)
    for v, lab, ls in ((6.029e-4, "EKF published", (0, (6, 3))), (5.677e-4, "BaEKF published", (0, (2, 2)))):
        ax.axhline(v, color="0.3", ls=ls, lw=0.8, label=lab)
    ax.set_yscale("log"); ax.set_xlabel("t [-]"); ax.set_ylabel("MSE$(a,b)$")
    ax.set_title("MSE evolution of speed-of-sound parameters")
    ax.grid(True, which="both", alpha=0.3); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "fig_6_38_ours.png", dpi=140); plt.close(fig)
    write_provenance(FIG, sys.argv, t_start=_T0, git=git0,
                     extra=dict(forcing_key="victor_wave600", prior=dict(a0=4.0, b0=-2.0),
                                runs=[str(EKF_RUN.relative_to(ROOT)), str(BAEKF_RUN.relative_to(ROOT))]))
    print("wrote", sorted(p.name for p in FIG.glob("fig_6_*_ours.png")))


if __name__ == "__main__":
    main()
