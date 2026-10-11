"""a(t), b(t) on the M = 0 truth against the M = 0.15 default run, t <= 3."""

import json
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
RUNS = [("truth M = 0.15 (default)", ROOT / "useless/results/baekf_rsweep/R_default"),
        ("truth M = 0", ROOT / "useless/results/tuesday/ekf_M0")]


def at(t, x, tt):
    return float(x[min(np.searchsorted(t, tt), t.size - 1)])


def main(runs=RUNS, name="ekf_M0_vs_M015", title="BaEKF on our truth, t <= 3"):
    fig, ax = plt.subplots(2, 1, figsize=(8, 6.5), sharex=True)
    rows = {}
    for (label, d), ls in zip(runs, ("--", "-")):
        h = np.load(d / "ab_history.npz")
        t, a, b = h["t"], h["a"], h["b"]
        ax[0].plot(t, a, ls, lw=1.1, label=label)
        ax[1].plot(t, b, ls, lw=1.1, label=label)
        m = t >= 2.5
        rep_path = d / "report.json" if (d / "report.json").exists() else d / "full_run_report.json"
        rep = json.loads(rep_path.read_text())
        rows[label] = dict(
            a={str(tt): at(t, a, tt) for tt in (0.5, 1.0, 2.0, 2.5, 3.0)},
            b={str(tt): at(t, b, tt) for tt in (0.5, 1.0, 2.0, 2.5, 3.0)},
            a_min=float(a.min()), b_max=float(b.max()),
            a_t_cross_truth=(float(t[np.argmax(a <= 1.2)]) if (a <= 1.2).any() else None),
            b_t_cross_truth=(float(t[np.argmax(b >= -0.4)]) if (b >= -0.4).any() else None),
            dadt_end=float(np.polyfit(t[m], a[m], 1)[0]),
            dbdt_end=float(np.polyfit(t[m], b[m], 1)[0]),
            max_abs_bias=rep["max_abs_bias"], max_abs_J=rep["max_abs_J"],
            R0_median=float(np.median(rep["R0_diag"])), samples=int(t.size))

    ax[0].axhline(1.2, color="k", ls=":", lw=1.0)
    ax[1].axhline(-0.4, color="k", ls=":", lw=1.0)
    ax[0].set_ylabel("a")
    ax[1].set_ylabel("b")
    ax[1].set_xlabel("t")
    ax[0].legend(fontsize=9)
    ax[0].set_title(title + " (dotted: truth a = 1.2, b = -0.4)")
    fig.tight_layout()
    fig.savefig(ROOT / "useless/results/tuesday" / (name + ".png"), dpi=150)
    (ROOT / "useless/results/tuesday" / (name + ".json")).write_text(json.dumps(rows, indent=2))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
