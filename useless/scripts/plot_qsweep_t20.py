"""a(t), b(t) for the long-horizon Q runs against the default."""

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
SW = ROOT / "useless/results/tuesday/qsweep_t20"
RUNS = [("default Q", ROOT / "useless/results/baekf_plugin"),
        ("Q x0.1", SW / "Q0.1"),
        ("Q x0.01", SW / "Q0.01"),
        ("Q_base x0.01", SW / "Qbase0.01")]
TIMES = (1.0, 3.0, 5.0, 10.0, 20.0)


def main():
    fig, ax = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    rows = {}
    for label, d in RUNS:
        f = d / "ab_history.npz"
        if not f.exists():
            print("missing", f)
            continue
        h = np.load(f)
        t, a, b = h["t"], h["a"], h["b"]
        ax[0].plot(t, a, lw=0.8, label=label)
        ax[1].plot(t, b, lw=0.8, label=label)
        at = lambda x, tt: float(x[min(np.searchsorted(t, tt), t.size - 1)])
        m = t >= t[-1] - 1.0
        rows[label] = dict(a={str(tt): at(a, tt) for tt in TIMES},
                           b={str(tt): at(b, tt) for tt in TIMES},
                           a_last_unit=[float(a[m].min()), float(a[m].max())],
                           b_last_unit=[float(b[m].min()), float(b[m].max())],
                           t_end=float(t[-1]))
    ax[0].axhline(1.2, color="k", ls=":", lw=1.0)
    ax[1].axhline(-0.4, color="k", ls=":", lw=1.0)
    ax[0].set_ylabel("a")
    ax[1].set_ylabel("b")
    ax[1].set_xlabel("t")
    ax[0].legend(fontsize=8)
    ax[0].set_title("Long-horizon Q runs, my M = 0 truth (dotted: truth 1.2, -0.4)")
    fig.tight_layout()
    fig.savefig(SW / "qsweep_t20_ab.png", dpi=150)
    (SW / "qsweep_t20.json").write_text(json.dumps(rows, indent=2))
    print("%-14s %s" % ("run", "  ".join("a(%g)" % tt for tt in TIMES)))
    for k, r in rows.items():
        print("%-14s %s | b: %s" % (k,
              "  ".join("%7.4f" % r["a"][str(tt)] for tt in TIMES),
              "  ".join("%7.4f" % r["b"][str(tt)] for tt in TIMES)))


if __name__ == "__main__":
    sys.exit(main())
