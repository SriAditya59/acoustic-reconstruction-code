"""a(t) and b(t) for every run of the R sweep on one figure."""

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
SWEEP = ROOT / "useless" / "results" / "baekf_rsweep"
RUNS = ["R_x0.0909", "R_x0.909", "R_default", "R_x9.09", "R_x90.9", "R_x909"]


def main():
    fig, ax = plt.subplots(2, 1, figsize=(9, 7.5), sharex=True)
    colours = plt.cm.viridis(np.linspace(0.0, 0.9, len(RUNS)))
    rows = []
    for name, col in zip(RUNS, colours):
        path = SWEEP / name / "ab_history.npz"
        if not path.exists():
            print("missing", path)
            continue
        d = np.load(path)
        t, a, b = d["t"], d["a"], d["b"]
        ls = "--" if name == "R_default" else "-"
        ax[0].plot(t, a, color=col, lw=1.0, ls=ls, label=name)
        ax[1].plot(t, b, color=col, lw=1.0, ls=ls, label=name)
        rep = json.loads((SWEEP / name / "report.json").read_text())
        rows.append((name, np.median(d["R0_diag"]), t.size, a, b, t, rep))

    ax[0].axhline(1.2, color="k", ls=":", lw=1.0)
    ax[1].axhline(-0.4, color="k", ls=":", lw=1.0)
    ax[0].set_ylabel("a")
    ax[1].set_ylabel("b")
    ax[1].set_xlabel("t")
    ax[0].legend(fontsize=8, ncol=3)
    ax[0].set_title("R sweep on our data, t <= 3 (dotted: truth a = 1.2, b = -0.4)")
    fig.tight_layout()
    fig.savefig(SWEEP / "r_sweep_ab.png", dpi=150)

    print("%-10s %9s %8s | %s" % ("run", "R0 median", "samples",
                                  "a, b at t = 0.5 / 1 / 2 / 3"))
    for name, r0, n, a, b, t, rep in rows:
        cells = []
        for tt in (0.5, 1.0, 2.0, 3.0):
            i = min(np.searchsorted(t, tt), t.size - 1)
            cells.append("%.3f, %.3f" % (a[i], b[i]))
        print("%-10s %9.4g %8d | %s" % (name, r0, n, "  /  ".join(cells)))
        print("%-10s a min %.4f  b max %.4f  |a-1.2| min %.4f  |b+0.4| min %.4f  maxb %g maxJ %g"
              % ("", a.min(), b.max(), np.abs(a - 1.2).min(), np.abs(b + 0.4).min(),
                 rep["max_abs_bias"], rep["max_abs_J"]))


if __name__ == "__main__":
    sys.exit(main())
