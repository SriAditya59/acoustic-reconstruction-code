"""Overlay a(t), b(t) of several run_ekf.py runs and tabulate their final values.

    python parameter_ekf/runs/compare_ekf_runs.py results/parameter_ekf/sweep_mach/M0.0 results/parameter_ekf/sweep_mach/M0.1 \
        --labels "M=0,M=0.1" --out results/parameter_ekf/sweep_mach/mach_sweep --title "Mach sweep"

Writes <out>.png, <out>.md (the table) and <out>.json.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parameter_ekf.src.ekf import mse_c


def mse_of(rep, row):
    """MSE_c of a table row on the run's filter grid. Reports from before
    run_ekf.py logged it are recomputed from their (a, b) on the same grid
    (nx nodes on [0, 1]; run_ekf.py never changes L)."""
    if "mse_c" in row:
        return row["mse_c"]
    x = np.linspace(0.0, 1.0, int(rep["filter"]["nx"]))
    return mse_c(row["a"], row["b"], rep["truth"]["a"], rep["truth"]["b"], x)


def load(run):
    run = Path(run)
    rep = json.loads((run / "report.json").read_text())
    return rep, np.load(run / "ab_history.npz")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("runs", nargs="+")
    p.add_argument("--labels", required=True, help="comma-separated, one per run")
    p.add_argument("--out", required=True)
    p.add_argument("--title", default="")
    p.add_argument("--colors", default=None, help="comma-separated, one per run")
    p.add_argument("--styles", default=None, help="comma-separated line styles, one per run")
    p.add_argument("--times", default=None,
                   help="also tabulate every run at these times, from report.json 'table'")
    args = p.parse_args()
    labels = args.labels.split(",")
    colors = (args.colors.split(",") if args.colors
              else ["C%d" % i for i in range(len(labels))])
    styles = args.styles.split(",") if args.styles else ["-"] * len(labels)
    if len(labels) != len(args.runs):
        raise ValueError("%d labels for %d runs" % (len(labels), len(args.runs)))

    rows, fig_data = [], []
    for run, lab in zip(args.runs, labels):
        rep, h = load(ROOT / run)
        fin = rep["final"]
        a_true, b_true = rep["truth"]["a"], rep["truth"]["b"]
        rows.append(dict(label=lab, t=fin["t"], a=fin["a"], b=fin["b"],
                         a_err_pct=fin["a_err_pct"], b_err_pct=fin["b_err_pct"],
                         mse_c=mse_of(rep, fin), rms_c=float(np.sqrt(mse_of(rep, fin))),
                         sigma_a=fin["sd_a"], sigma_b=fin["sd_b"],
                         innov_rms=rep["innov_rms_last_unit"],
                         sigma_obs=rep["filter"]["sigma_obs"],
                         mic_x=rep["filter"]["mic_x"], mach=rep["truth"]["mach"],
                         loop_s=rep["seconds"]["loop"]))
        fig_data.append((lab, h))
        if args.times:
            want = [float(v) for v in args.times.split(",")]
            have = {round(r["t"], 6): r for r in rep["table"]}
            missing = [tq for tq in want if round(tq, 6) not in have]
            if missing:
                raise ValueError("%s has no table rows at t = %r" % (run, missing))
            rows[-1]["at"] = [have[round(tq, 6)] for tq in want]

    md = ["| case | a(%g) | b(%g) | a err %% | b err %% | MSE_c | RMS_c | sigma_a | sigma_b | innov RMS (last unit) | noise sigma |"
          % (rows[0]["t"], rows[0]["t"]),
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| %s | %.5f | %.5f | %+.3f | %+.3f | %.3e | %.3e | %.2e | %.2e | %.3e | %.3e |"
                  % (r["label"], r["a"], r["b"], r["a_err_pct"], r["b_err_pct"],
                     r["mse_c"], r["rms_c"],
                     r["sigma_a"], r["sigma_b"], r["innov_rms"], r["sigma_obs"]))
    if args.times:
        md += ["", "| case | t | a | sigma_a | a err % | a err/sigma | b | sigma_b | b err % | b err/sigma | innov RMS (window) | noise sigma |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            for x in r["at"]:
                md.append("| %s | %g | %.5f | %.1e | %+.3f | %+.1f | %.5f | %.1e | %+.3f | %+.1f | %.3e | %.3e |"
                          % (r["label"], x["t"], x["a"], x["sd_a"], x["a_err_pct"],
                             x["a_err_sigma"], x["b"], x["sd_b"], x["b_err_pct"],
                             x["b_err_sigma"], x["innov_rms_window"], r["sigma_obs"]))
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    Path(str(out) + ".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    Path(str(out) + ".json").write_text(json.dumps(rows, indent=2))
    print("\n".join(md))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(7.5, 6), sharex=True)
    for i, (lab, h) in enumerate(fig_data):
        ax[0].plot(h["t"], h["a"], lw=0.9, color=colors[i], ls=styles[i], label=lab)
        ax[1].plot(h["t"], h["b"], lw=0.9, color=colors[i], ls=styles[i], label=lab)
    ax[0].axhline(a_true, color="k", ls="--", lw=0.9, label="truth %g" % a_true)
    ax[1].axhline(b_true, color="k", ls="--", lw=0.9, label="truth %g" % b_true)
    # wide enough for the truth and every run once past the initial transient
    for axi, key, true, pad in ((ax[0], "a", a_true, 0.25), (ax[1], "b", b_true, 0.4)):
        late = np.concatenate([h[key][h["t"] >= 2.0] for _, h in fig_data])
        axi.set_ylim(min(true, late.min()) - pad, max(true, late.max()) + pad)
    ax[0].set_ylabel("a")
    ax[1].set_ylabel("b")
    ax[1].set_xlabel("t")
    ax[0].legend(fontsize=8, ncol=3, loc="upper right")
    ax[0].set_title(args.title, fontsize=9)

    # inset: the last 80 % of the run, where the differences live
    t_end = float(fig_data[0][1]["t"][-1])
    for axi, key, true in ((ax[0], "a", a_true), (ax[1], "b", b_true)):
        ins = axi.inset_axes([0.45, 0.08, 0.5, 0.42])
        for i, (lab, h) in enumerate(fig_data):
            m = h["t"] >= 0.2 * t_end
            ins.plot(h["t"][m], h[key][m], lw=0.8, color=colors[i], ls=styles[i])
        ins.axhline(true, color="k", ls="--", lw=0.8)
        ins.tick_params(labelsize=6)
        ins.ticklabel_format(axis="y", useOffset=False)
        ins.set_title("t ≥ %g, zoomed" % (0.2 * t_end), fontsize=7)
    fig.tight_layout()
    fig.savefig(Path(str(out) + ".png"), dpi=140)


if __name__ == "__main__":
    main()
