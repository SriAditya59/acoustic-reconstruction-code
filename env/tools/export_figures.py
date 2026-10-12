"""Every thesis figure, regenerated into report/media/ from the areas' results/ and comparisons/ only.

    python env/tools/export_figures.py           # write all figures
    python env/tools/export_figures.py --check   # fail if any is missing or older than its data

One style for all: vector PDF, 9 pt text, thin lines, the reference categorical
palette in fixed order (dataviz skill, references/palette.md, light mode: it is
a printed document), line style as a second encoding, a legend on every axis
with more than one series, truth and published references in neutral ink.
A figure whose source data is absent raises; nothing is drawn from memory.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parameter_ekf.src.ekf import mse_c

MEDIA = ROOT / "report" / "media"
# reference palette, light, slots 1-8 in fixed order
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
STYLES = ["-", "--", "-.", ":"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
TEXTWIDTH = 6.3   # inches


def style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "font.family": "serif",
        "mathtext.fontset": "cm", "lines.linewidth": 1.1, "axes.linewidth": 0.6,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
        "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "pdf.fonttype": 42, "savefig.bbox": "tight"})
    return plt


def need(*paths):
    out = []
    for p in paths:
        f = ROOT / p
        if not f.exists():
            raise FileNotFoundError("figure source missing: %s" % p)
        out.append(f)
    return out


def hist(run):
    return np.load(ROOT / run / "ab_history.npz")


def mse_t(run, x=None):
    """MSE_c(t) from a run's (a, b) history, on its filter grid (L = 1)."""
    h = hist(run)
    rep = json.loads((ROOT / run / "report.json").read_text())
    x = np.linspace(0.0, 1.0, int(rep["filter"]["nx"])) if x is None else x
    da = h["a"] - rep["truth"]["a"]
    db = h["b"] - rep["truth"]["b"]
    # mean over nodes of (da + db x)^2, vectorised over time
    m = da ** 2 + 2 * da * db * x.mean() + db ** 2 * np.mean(x ** 2)
    assert np.isclose(m[-1], mse_c(h["a"][-1], h["b"][-1], rep["truth"]["a"],
                                   rep["truth"]["b"], x))
    return h["t"], m


# --- figures: each returns (sources, draw) --------------------------------

def fig_stage1_ab():
    run = "results/parameter_ekf/stage1_baseline/t20"
    def draw(plt):
        h = hist(run)
        fig, ax = plt.subplots(2, 1, figsize=(TEXTWIDTH, 3.4), sharex=True)
        for axi, k, true in ((ax[0], "a", 1.2), (ax[1], "b", -0.4)):
            sd = np.sqrt(h["var_" + k])
            axi.fill_between(h["t"], h[k] - 2 * sd, h[k] + 2 * sd, color=SERIES[0],
                             alpha=0.2, lw=0, label=r"$\pm 2\sigma$")
            axi.plot(h["t"], h[k], color=SERIES[0], label="EKF estimate")
            axi.axhline(true, color=INK, ls="--", lw=0.8, label="truth")
            axi.set_ylabel(k)
            axi.set_ylim(true - 0.15, true + 0.15)
        ax[0].legend(ncol=3, loc="lower right")
        ax[1].set_xlabel("t")
        return fig
    return [run + "/ab_history.npz"], draw


def fig_mach_sweep():
    runs = ["results/parameter_ekf/sweep_mach/M0.%d" % i for i in range(4)]
    def draw(plt):
        fig, ax = plt.subplots(2, 1, figsize=(TEXTWIDTH, 3.4), sharex=True)
        for i, r in enumerate(runs):
            h = hist(r)
            for axi, k in ((ax[0], "a"), (ax[1], "b")):
                axi.plot(h["t"], h[k], color=SERIES[i], ls=STYLES[i], label="M = 0.%d" % i)
        for axi, k, true in ((ax[0], "a", 1.2), (ax[1], "b", -0.4)):
            axi.axhline(true, color=INK, ls="--", lw=0.8)
            axi.set_ylabel(k)
            axi.set_ylim(true - 0.05, true + 0.05)
        ax[0].legend(ncol=4, loc="upper right")
        ax[1].set_xlabel("t")
        return fig
    return [r + "/ab_history.npz" for r in runs], draw


def fig_ablation_q():
    groups = (("assimilate every 0.01", ("A", "C", "C2")),
              ("assimilate every truth sample", ("B", "D", "D2")))
    labels = ("Q = 0", "Q = 5e-6 / unit time", "Q = 0.5 / unit time (Victor)")
    def draw(plt):
        fig, ax = plt.subplots(1, 2, figsize=(TEXTWIDTH, 2.6), sharey=True)
        for axi, (title, runs) in zip(ax, groups):
            for i, r in enumerate(runs):
                h = hist("results/parameter_ekf/ablation_Q/" + r)
                axi.plot(h["t"], 100 * (h["a"] - 1.2) / 1.2, color=SERIES[i], ls=STYLES[i],
                         label=labels[i])
            axi.axhline(0, color=INK, lw=0.6)
            axi.set_title(title)
            axi.set_xlabel("t")
            axi.set_ylim(-20, 20)
        ax[0].set_ylabel("a error [%]")
        ax[0].legend(loc="lower right")
        return fig
    return ["results/parameter_ekf/ablation_Q/%s/ab_history.npz" % r for r in ("A", "B", "C", "C2", "D", "D2")], draw


def fig_stage2b():
    base = "results/bias_aware_ekf/bias_stage2b_esn/n20"
    machs = ("0.1", "0.2", "0.3")
    def draw(plt):
        fig, ax = plt.subplots(2, 3, figsize=(TEXTWIDTH, 3.6), sharex=True, sharey="row")
        for j, m in enumerate(machs):
            for i, (mode, lab) in enumerate((("off", "bias model off"), ("on", "ESN bias model"))):
                h = hist("%s/%s_M%s" % (base, mode, m))
                ax[0, j].plot(h["t"], 100 * (h["a"] - 1.2) / 1.2, color=SERIES[i], ls=STYLES[i], label=lab)
                ax[1, j].plot(h["t"], 100 * (h["b"] + 0.4) / 0.4, color=SERIES[i], ls=STYLES[i], label=lab)
            for k in (0, 1):
                ax[k, j].axhline(0, color=INK, lw=0.6)
            ax[0, j].set_title("truth M = %s" % m)
            ax[0, j].set_ylim(-20, 40)
            ax[1, j].set_ylim(-100, 60)
            ax[1, j].set_xlabel("t")
        ax[0, 0].set_ylabel("a error [%]")
        ax[1, 0].set_ylabel("b error [%]")
        ax[0, 0].legend(loc="upper left")
        fig.suptitle("filter M = 0 throughout", fontsize=8, color=INK2, y=1.0)
        return fig
    return ["%s/%s_M%s/ab_history.npz" % (base, mo, m) for m in machs for mo in ("off", "on")], draw


V = "results/baekf_vs_victor/prose_settings"


def fig_victor_comparison():
    runs = (("A_biasoff_Q0_P0ours", "A: Q = 0, no bias model"),
            ("G_biasoff_Q0_Qxvictor", "G: + Victor's state noise"),
            ("H_biasoff_allvictor", "H: covariances from his thesis prose"),
            ("C_biason_Q0", "C: ESN bias model, Q = 0"))
    def draw(plt):
        pub = json.loads((ROOT / V / "summary.json").read_text())["published"]
        fig, ax = plt.subplots(figsize=(TEXTWIDTH, 3.0))
        # his metric, 0.5((a - 1.2)^2 + (b + 0.4)^2), the one his published values are in
        for i, (r, lab) in enumerate(runs):
            h = hist("%s/%s" % (V, r))
            m = 0.5 * ((h["a"] - 1.2) ** 2 + (h["b"] + 0.4) ** 2)
            ax.semilogy(h["t"], m, color=SERIES[i], ls=STYLES[i], label=lab)
        ax.axhline(pub["MSEab_EKF"], color=INK2, ls=(0, (6, 3)), lw=0.8,
                   label="Victor EKF, published (t = 20)")
        ax.axhline(pub["MSEab_BaEKF"], color=INK2, ls=(0, (2, 2)), lw=0.8,
                   label="Victor BaEKF, published (t = 20)")
        ax.set_xlim(0, 20)
        ax.set_ylim(1e-5, 1e-1)
        ax.set_xlabel("t")
        ax.set_ylabel(r"$\frac{1}{2}[(a-a_t)^2 + (b-b_t)^2]$")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
        return fig
    srcs = ["%s/%s/ab_history.npz" % (V, r) for r, _ in runs] + [V + "/summary.json"]
    return srcs, draw


def fig_victor_seeds():
    def draw(plt):
        s = json.loads((ROOT / V / "summary.json").read_text())
        fig, ax = plt.subplots(figsize=(TEXTWIDTH, 2.4))
        order = (("C", "C: ESN, Q = 0", 3), ("G", "G: + state noise", 1), ("H", "H: prose covariances", 2))
        for i, (k, lab, slot) in enumerate(order):
            v = np.array(s["seeds"][k]["mse_ab"]["values"])
            ax.plot(v, np.full(v.size, i), "o", ms=5, color=SERIES[slot], mec="white", mew=0.8)
        for k, ls, lab in (("MSEab_EKF", (0, (6, 3)), "Victor EKF (published)"),
                           ("MSEab_BaEKF", (0, (2, 2)), "Victor BaEKF (published)")):
            ax.axvline(s["published"][k], color=INK2, ls=ls, lw=0.8, label=lab)
        ax.set_yticks(range(3), [o[1] for o in order])
        ax.set_ylim(-0.6, 2.6)
        ax.set_xscale("log")
        ax.legend(loc="lower right")
        ax.set_xlabel(r"$\frac{1}{2}[(a-a_t)^2 + (b-b_t)^2]$ at t = 20 (Victor's metric), six noise seeds each")
        return fig
    return [V + "/summary.json"], draw


def fig_bias_openloop():
    D = "results/baekf_vs_victor/openloop_fig623"
    machs = ("0.1", "0.15", "0.2", "0.3")
    def draw(plt):
        rec = {"%g" % r["mach"]: r for r in json.loads((ROOT / D / "openloop.json").read_text())}
        fig, ax = plt.subplots(4, 1, figsize=(TEXTWIDTH, 6.0), sharex=True)
        for axi, m in zip(ax, machs):
            d = np.load(ROOT / D / ("openloop_M%s.npz" % m))
            axi.plot(d["t"], d["target_bias"], color=INK, lw=0.8, label="true bias")
            axi.plot(d["t"], d["pred"], color=SERIES[1], ls="--", lw=0.9, label="ESN, teacher-forced")
            axi.set_ylabel("M = %s" % m)
            axi.text(0.995, 0.92, "NMSE %.3f, corr %.3f" % (rec[m]["nmse_fig_vs_bias"],
                     rec[m]["corr_fig_vs_bias"]), transform=axi.transAxes, ha="right",
                     va="top", fontsize=7, color=INK2)
        ax[0].legend(loc="lower right", ncol=2)
        ax[-1].set_xlabel("t   (bias at the mic at x = 0.12, held-out duct)")
        return fig
    return [D + "/openloop.json"] + [D + "/openloop_M%s.npz" % m for m in machs], draw


def fig_bandwidth_identifiability():
    src = "results/bias_aware_ekf/bandwidth_sweep/summary.json"
    def draw(plt):
        from bias_aware_ekf.runs.bandwidth_sweep import draw as sweep_draw
        return sweep_draw(plt, json.loads((ROOT / src).read_text(encoding="utf-8")))
    return [src], draw


def fig_mmm():
    D = "results/mmm_cross_check/mmm_cross_check/mmm_cross_check.json"
    def draw(plt):
        cases = json.loads((ROOT / D).read_text())["cases"]
        names = {"J": "Junting's duct\n(c = 1)", "V": "Victor's duct\n(his forcing)",
                 "S1": "Stage-1 config.", "V63": "Victor 6.3 config.\n(M = 0.15)"}
        cases = [c for c in cases if c["case"] in names]
        fig, ax = plt.subplots(figsize=(TEXTWIDTH, 2.4))
        y = np.arange(len(cases))
        mmm = [100 * c["mmm"]["10"]["R_err"] for c in cases]
        full = [100 * c["R_err_full_field"] for c in cases]
        ax.barh(y + 0.2, mmm, height=0.36, color=SERIES[0], label="MMM, 10 mics")
        ax.barh(y - 0.2, full, height=0.36, color=SERIES[2], label="full field at the outlet")
        for yi, v in zip(y, mmm):
            ax.text(v + 1, yi + 0.2, "%.1f %%" % v, va="center", fontsize=7, color=INK)
        ax.set_yticks(y, [names[c["case"]] for c in cases])
        ax.set_xlabel(r"relative complex error of $R_{out}$ vs the orifice model [%]")
        ax.set_xlim(0, 105)
        ax.legend(loc="upper right")
        ax.invert_yaxis()
        return fig
    return [D], draw


def fig_victor_level2():
    """His a(t), b(t) from his notebook logs against ours on his conditions, his prior."""
    import csv
    csvp = "references/victor_extracted/victor_ab_trajectory.csv"
    BA = "results/baekf_vs_victor/his_conditions"
    runs = (("results/ekf_vs_victor/EKF_his_cov", "ours: his EKF conditions and covariances"),
            (BA + "/hiscov_off/seed1", "ours: his BaEKF conditions and covariances, bias off"),
            (BA + "/esn_victor/seed1", "ours: his BaEKF conditions, our covariances, ESN"))
    def draw(plt):
        rows = list(csv.DictReader(open(ROOT / csvp)))
        fig, ax = plt.subplots(2, 1, figsize=(TEXTWIDTH, 4.0), sharex=True)
        for src, ls, lab in (("BaEKF_ab_acoustic_forcing_c_param_convective_test", "-", "Victor BaEKF (his log)"),
                             ("EKF_acoustic_forcing_c_param_copy", "--", "Victor EKF (his log)")):
            r = [x for x in rows if x["source"] == src]
            t = np.array([float(x["t"]) for x in r])
            for k, axi in (("a", ax[0]), ("b", ax[1])):
                axi.plot(t, [float(x[k]) for x in r], color=INK, ls=ls, lw=1.2, label=lab)
        for i, (run, lab) in enumerate(runs):
            h = hist(run)
            prior = json.loads((ROOT / run / "report.json").read_text())["prior"]
            t = np.concatenate([[0.0], h["t"]])
            ax[0].plot(t, np.concatenate([[prior["a0"]], h["a"]]), color=SERIES[i], lw=0.9, label=lab)
            ax[1].plot(t, np.concatenate([[prior["b0"]], h["b"]]), color=SERIES[i], lw=0.9)
        for axi, v, k in ((ax[0], 1.2, "a"), (ax[1], -0.4, "b")):
            axi.axhline(v, color=INK2, ls=":", lw=0.8)
            axi.set_ylabel(k)
        ax[1].set_xlabel("t")
        ax[0].legend(loc="upper center", bbox_to_anchor=(0.5, -1.55), ncol=2, fontsize=7)
        return fig
    return [csvp] + [r + "/ab_history.npz" for r, _ in runs], draw


FIGURES = {
    "fig_victor_level2": fig_victor_level2,
    "fig_stage1_ab": fig_stage1_ab,
    "fig_mach_sweep": fig_mach_sweep,
    "fig_ablation_q": fig_ablation_q,
    "fig_stage2b": fig_stage2b,
    "fig_victor_comparison": fig_victor_comparison,
    "fig_victor_seeds": fig_victor_seeds,
    "fig_bias_openloop": fig_bias_openloop,
    "fig_mmm": fig_mmm,
    "fig_bandwidth_identifiability": fig_bandwidth_identifiability,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--only", default=None, help="comma-separated figure names")
    args = ap.parse_args()
    names = args.only.split(",") if args.only else list(FIGURES)
    if args.check:
        bad = []
        for n in names:
            srcs, _ = FIGURES[n]()
            out = MEDIA / (n + ".pdf")
            files = need(*srcs)
            if not out.exists():
                bad.append("%s: missing" % out.name)
            elif max(f.stat().st_mtime for f in files) > out.stat().st_mtime:
                bad.append("%s: older than its data" % out.name)
        for b in bad:
            print("STALE", b)
        print("%d figures, %d missing or stale" % (len(names), len(bad)))
        sys.exit(1 if bad else 0)
    plt = style()
    MEDIA.mkdir(parents=True, exist_ok=True)
    for n in names:
        srcs, draw = FIGURES[n]()
        need(*srcs)
        fig = draw(plt)
        fig.savefig(MEDIA / (n + ".pdf"))
        plt.close(fig)
        print("wrote report/media/%s.pdf" % n)


if __name__ == "__main__":
    main()
