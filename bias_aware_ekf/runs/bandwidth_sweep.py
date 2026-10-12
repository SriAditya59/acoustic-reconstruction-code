"""Bandwidth sweep: is b identifiable on Victor's §6.3 conditions, as a function of the forcing's band?

    python bias_aware_ekf/runs/bandwidth_sweep.py run --prior 1_0 --bias off     # 6 cuts x 3 seeds
    python bias_aware_ekf/runs/bandwidth_sweep.py run --prior 4_-2 --bias off
    python bias_aware_ekf/runs/bandwidth_sweep.py summary                        # summary.json, figure

One forcing generator, the low-pass cut-off He_cut as the only variable: the registry family
bw_he<cut>_s2026_r0.2 (references/README.md, "Bandwidth-sweep family"), every record scaled
to the rms of bb_s2026_r0.2, so the He 2.33 member is our broadband record itself. Everything
else is the §6.3 BaEKF data configuration of predecessor_benchmarks/baekf_vs_victor/
run_his_conditions.py: truth M = 0.15 from our solver, filter M = 0, T = 20, Nx = 51, his mic set
(--convention baekf, 0.02 ... 1.00), noise 0.02 max|y| (global), our covariances (P0 0 / 0.25 /
0.25, Q = 0, R = noise variance). Noise seeds 0, 1, 2. One truth per cut, shared by all runs.

Writes results/bias_aware_ekf/bandwidth_sweep/He<cut>_prior<p>_<bias>/seed<k>/ (run_ekf.py
output) and, from `summary`, summary.json, fig_bandwidth_identifiability.pdf and the tables of
README.md there (between its BEGIN/END marker lines; the rest of the README is hand-written).
"""

import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.forcing_registry import SWEEP_HE, key_bandlimited
from env.tools.provenance import git_state, write_provenance

OUT = "results/bias_aware_ekf/bandwidth_sweep"
SEEDS = (0, 1, 2)
PRIORS = {"1_0": (1.0, 0.0), "4_-2": (4.0, -2.0)}
COMMON = ["--mach", "0.15", "--mach-filter", "0", "--t-stop", "20", "--truth-nx", "51",
          "--nx", "51", "--convention", "baekf", "--outlet", "impedance",
          "--a-true", "1.2", "--b-true", "-0.4", "--assim-dt", "0.01",
          "--forcing", "bandlimited", "--std-obs", "0.02",
          "--report-times", "1,2,5,10,15,20",
          "--p0-state", "0", "--p0-a", "0.25", "--p0-b", "0.25", "--q-param", "0"]
VICTOR_HE = 0.64            # 99 % of the power of his record lies below this
# Victor's published §6.3 BaEKF parameter MSE (references/reference_values.json)
REF = ROOT / "references" / "reference_values.json"
HIS_COND = ROOT / "results" / "baekf_vs_victor" / "his_conditions" / "summary.json"


def esn_path(cut):
    return "%s/esn/He%g/esn_M0.15.npz" % (OUT, cut)


def run_dir(cut, prior, bias, seed):
    return "%s/He%g_prior%s_%s/seed%d" % (OUT, cut, prior, bias, seed)


def command(cut, prior, bias, seed):
    a0, b0 = PRIORS[prior]
    driver = "bias_aware_ekf/runs/run_baekf.py" if bias == "on" else "parameter_ekf/runs/run_ekf.py"
    cmd = ([sys.executable, driver] + COMMON
           + ["--he-cut", "%g" % cut, "--truth-path", "%s/truth_He%g_M0.15_T20.npz" % (OUT, cut),
              "--a0", "%g" % a0, "--b0", "%g" % b0, "--noise-seed", str(seed),
              "--outdir", run_dir(cut, prior, bias, seed)])
    if bias == "on":
        cmd += ["--bias-esn", esn_path(cut)]
    return cmd


def done(d):
    return (ROOT / d / "report.json").exists() or (ROOT / d / "diverged.json").exists()


def one(job):
    cut, prior, bias, seed = job
    d = run_dir(cut, prior, bias, seed)
    (ROOT / d).mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with open(ROOT / d / "run.log", "w") as log:
        rc = subprocess.run(command(*job), cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    print("He %-4g prior %-4s bias %-3s seed %d  exit %d  %.0f s"
          % (cut, prior, bias, seed, rc, time.time() - t0), flush=True)
    return rc


def run(args):
    if args.bias == "on":
        missing = [c for c in SWEEP_HE if not (ROOT / esn_path(c)).exists()]
        if missing:
            sys.exit("no ESN for He_cut %s (expected at %s)" % (missing, esn_path("<cut>")))
    jobs = [(c, args.prior, args.bias, s) for c in SWEEP_HE for s in SEEDS
            if not done(run_dir(c, args.prior, args.bias, s))]
    # the first run of a cut writes its truth; the others wait for it
    first = [j for j in jobs if not (ROOT / OUT / ("truth_He%g_M0.15_T20.npz" % j[0])).exists()]
    first = list({j[0]: j for j in reversed(first)}.values())
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(one, first))
        list(ex.map(one, [j for j in jobs if j not in first]))


def load_run(d):
    p = ROOT / d
    if (p / "diverged.json").exists():
        dv = json.loads((p / "diverged.json").read_text())
        return dict(diverged=True, t_failed=dv["t_failed_forecast_to"], a=dv["a"], b=dv["b"])
    rep = json.loads((p / "report.json").read_text())
    f = rep["final"]
    return dict(diverged=False, a=f["a"], b=f["b"], mse_ab=f["mse_ab"], mse_c=f["mse_c"],
                sd_a=f["sd_a"], sd_b=f["sd_b"], b_err_sigma=f["b_err_sigma"],
                innov_over_sigma=rep["innov_rms_last_unit"] / rep["filter"]["sigma_obs"],
                forcing_key=rep["forcing_key"], sigma_obs=rep["filter"]["sigma_obs"])


def stat(v):
    v = np.asarray(v, dtype=float)
    return dict(median=float(np.median(v)), min=float(v.min()), max=float(v.max()))


def summary(args):
    git0, t0 = git_state(), time.time()
    reg = json.loads((ROOT / "references" / "forcing" / "forcing_registry.json").read_text())
    fam = reg["bw_he<cut>_s2026_r0.2"]["at_horizon_T20"]
    out = dict(published_BaEKF_mse_ab=json.loads(REF.read_text(encoding="utf-8"))["victor"]
               ["MSEab_BaEKF_6_3"]["value"],
               victor_he_99=VICTOR_HE, seeds=list(SEEDS), groups={}, not_measured=[])
    for prior in PRIORS:
        for bias in ("off", "on"):
            for cut in SWEEP_HE:
                runs = {s: run_dir(cut, prior, bias, s) for s in SEEDS}
                if not all(done(d) for d in runs.values()):
                    out["not_measured"].append(dict(he_cut=cut, prior=prior, bias=bias,
                                                    command=" ".join(command(cut, prior, bias, 0)[1:])
                                                    .replace(" --noise-seed 0", " --noise-seed <k>")
                                                    .replace("/seed0", "/seed<k>")))
                    continue
                rs = {s: load_run(d) for s, d in runs.items()}
                ok = [r for r in rs.values() if not r["diverged"]]
                st = fam["he_cut=%g" % cut]
                g = dict(he_cut=cut, prior=prior, bias=bias, forcing_key=key_bandlimited(cut, 2026, 0.2),
                         record=dict(rms=st["rms"], crest=st["crest"], welch_he_99=st["welch"]["he_99"],
                                     welch_he_90=st["welch"]["he_90"]),
                         per_seed=rs, n_diverged=len(rs) - len(ok))
                for k in ("mse_ab", "mse_c", "sd_a", "sd_b", "a", "b", "b_err_sigma", "innov_over_sigma"):
                    if ok:
                        g[k] = stat([r[k] for r in ok])
                out["groups"]["He%g_prior%s_%s" % (cut, prior, bias)] = g
    if HIS_COND.exists():
        hc = json.loads(HIS_COND.read_text())["baekf"]
        out["his_record_same_config"] = {k: dict(mse_ab_median=hc[k]["mse_ab"]["median"],
                                                 n_diverged=hc[k]["n_diverged"],
                                                 source="results/baekf_vs_victor/his_conditions/summary.json")
                                         for k in ("off_ours_prior", "off") if k in hc}
    (ROOT / OUT / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    figure(out)
    readme = ROOT / OUT / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        i, j = text.index(BEGIN), text.index(END)
        readme.write_text(text[:i + len(BEGIN)] + "\n" + tables(out, fam) + text[j:],
                          encoding="utf-8", newline="")
    write_provenance(ROOT / OUT, sys.argv, t_start=t0, git=git0,
                     extra=dict(kind="group directory: the bandwidth sweep; each run directory has "
                                     "its own PROVENANCE.json",
                                forcing_key="bw_he<cut>_s2026_r0.2 (per run in its report)"))
    for k, g in out["groups"].items():
        print("%-26s diverged %d  mse_ab %s  sd_b %s" % (
            k, g["n_diverged"],
            "%.3e [%.3e, %.3e]" % tuple(g["mse_ab"][q] for q in ("median", "min", "max")) if "mse_ab" in g else "-",
            "%.3e" % g["sd_b"]["median"] if "sd_b" in g else "-"))
    print("not measured: %d groups" % len(out["not_measured"]))


BEGIN = "<!-- tables BEGIN: generated by bias_aware_ekf/runs/bandwidth_sweep.py summary -->"
END = "<!-- tables END -->"


def tables(out, fam):
    pub = out["published_BaEKF_mse_ab"]
    md = ["### The records (T = 20; `references/README.md`, Bandwidth-sweep family)", "",
          "| He_cut | key | rms | crest factor | He 90 % (Welch) | He 99 % (Welch) |",
          "|---|---|---|---|---|---|"]
    for c in SWEEP_HE:
        st = fam["he_cut=%g" % c]
        md.append("| %g | `%s` | %.5g | %.2f | %.1f | %.1f |" % (
            c, st["key"], st["rms"], st["crest"], st["welch"]["he_90"], st["welch"]["he_99"]))
    for prior in PRIORS:
        for bias in ("off", "on"):
            rows = [(c, out["groups"].get("He%g_prior%s_%s" % (c, prior, bias))) for c in SWEEP_HE]
            if not any(g for _, g in rows):
                continue
            md += ["", "### Prior (%s), bias %s (medians over seeds %s; [min, max])"
                   % (prior.replace("_", ", "), bias, ", ".join(map(str, SEEDS))), "",
                   "| He_cut | diverged | MSE(a,b) | / 5.677·10⁻⁴ | σ_b | σ_a | a | b | (b − b_true) / σ_b | innovation / σ |",
                   "|---|---|---|---|---|---|---|---|---|---|"]
            for c, g in rows:
                if g is None:
                    md.append("| %g | NOT MEASURED | | | | | | | | |" % c)
                elif "mse_ab" not in g:
                    md.append("| %g | %d of %d | — | — | — | — | — | — | — | — |" % (c, g["n_diverged"], len(SEEDS)))
                else:
                    m = g["mse_ab"]
                    md.append("| %g | %d of %d | %.3e [%.3e, %.3e] | %.1f | %.2e | %.2e | %.4f | %.4f | %.0f | %.2f |" % (
                        c, g["n_diverged"], len(SEEDS), m["median"], m["min"], m["max"], m["median"] / pub,
                        g["sd_b"]["median"], g["sd_a"]["median"], g["a"]["median"], g["b"]["median"],
                        g["b_err_sigma"]["median"], g["innov_over_sigma"]["median"]))
    div = [(k, s, r) for k, g in out["groups"].items() for s, r in g["per_seed"].items() if r["diverged"]]
    if div:
        md += ["", "Diverged runs (c(x) < 0 after an analysis; `diverged.json`):", "",
               "| run | seed | forecast to t | a | b |", "|---|---|---|---|---|"]
        md += ["| `%s` | %s | %.3f | %.3f | %.3f |" % (k, s, r["t_failed"], r["a"], r["b"]) for k, s, r in div]
    if "his_record_same_config" in out:
        h = out["his_record_same_config"]
        md += ["", "Same configuration on Victor's record (`victor_wave600`, six seeds, "
               "`results/baekf_vs_victor/his_conditions/summary.json`): prior (1, 0) MSE(a,b) "
               "median %.3e (%d diverged); prior (4, −2) %.3e (%d of 6 diverged)."
               % (h["off_ours_prior"]["mse_ab_median"], h["off_ours_prior"]["n_diverged"],
                  h["off"]["mse_ab_median"], h["off"]["n_diverged"])]
    if out["not_measured"]:
        md += ["", "NOT MEASURED, with the command that would measure each (k = 0, 1, 2):", ""]
        md += ["- He_cut %g, prior (%s), bias %s: `python %s`" % (
            n["he_cut"], n["prior"].replace("_", ", "), n["bias"], n["command"].replace("\\", "/"))
            for n in out["not_measured"]]
    return "\n".join(md) + "\n"


def figure(out):
    from env.tools.export_figures import style
    fig = draw(style(), out)
    fig.savefig(ROOT / OUT / "fig_bandwidth_identifiability.pdf")
    fig.savefig(ROOT / OUT / "fig_bandwidth_identifiability.png", dpi=150)


def draw(plt, out):
    """The figure from summary.json's content; env/tools/export_figures.py draws it for the thesis."""
    from env.tools.export_figures import INK, INK2, SERIES, STYLES, TEXTWIDTH
    from matplotlib.ticker import NullFormatter, NullLocator
    fig, ax = plt.subplots(1, 2, figsize=(TEXTWIDTH, 2.9), gridspec_kw=dict(wspace=0.38))
    series = [(p, b) for p in PRIORS for b in ("off", "on")]
    for i, (prior, bias) in enumerate(series):
        gs = [out["groups"].get("He%g_prior%s_%s" % (c, prior, bias)) for c in SWEEP_HE]
        pts = [(c, g) for c, g in zip(SWEEP_HE, gs) if g is not None and "mse_ab" in g]
        lab = "prior (%s), bias %s" % (prior.replace("_", ", "), bias)
        if not any(g is not None for g in gs):
            continue
        x = np.array([c for c, _ in pts])
        for axi, k in ((ax[0], "mse_ab"), (ax[1], "sd_b")):
            med = np.array([g[k]["median"] for _, g in pts])
            lo = np.array([g[k]["min"] for _, g in pts])
            hi = np.array([g[k]["max"] for _, g in pts])
            axi.errorbar(x, med, yerr=[med - lo, hi - med], color=SERIES[i], ls=STYLES[i],
                         marker="o", ms=3.5, capsize=2, lw=1.0, label=lab)
        # cut-offs where every seed diverged have no value: a row of crosses above both panels
        lost = [c for c, g in zip(SWEEP_HE, gs) if g is not None and "mse_ab" not in g]
        for axi in ax:
            axi.plot(lost, [1.04 + 0.05 * i] * len(lost), ls="none", marker="x", ms=5,
                     color=SERIES[i], transform=axi.get_xaxis_transform(), clip_on=False,
                     label=("%s: all seeds diverged" % lab) if lost and axi is ax[0] else None)
    pub = out["published_BaEKF_mse_ab"]
    ax[0].axhline(pub, color=INK, ls="--", lw=0.8, label="Victor's BaEKF, published")
    hrc = out.get("his_record_same_config", {}).get("off_ours_prior")
    if hrc:
        ax[0].plot([VICTOR_HE], [hrc["mse_ab_median"]], marker="s", ms=5, mfc="none", color=INK2,
                   ls="none", label="his record, bias off, prior (1, 0)")
    for axi in ax:
        axi.axvline(VICTOR_HE, color=INK2, ls=":", lw=0.8)
        axi.set_yscale("log")
        axi.set_xscale("log")
        axi.set_xlabel(r"forcing cut-off $He_{cut}$")
        axi.xaxis.set_minor_locator(NullLocator())
        axi.xaxis.set_minor_formatter(NullFormatter())
        axi.set_xticks(SWEEP_HE)
        axi.set_xticklabels(["%g\n(his)" % c if c == VICTOR_HE else "%g\n(ours)" % c if c == 2.33
                             else "%g" % c for c in SWEEP_HE])
    ax[0].set_ylabel(r"$\frac{1}{2}[(a-1.2)^2 + (b+0.4)^2]$ at $t = 20$")
    ax[1].set_ylabel(r"$\sigma_b$ at $t = 20$")
    # sigma_b spans about one decade: label 1, 2, 5 x 10^n so values can be read off
    from matplotlib.ticker import FixedLocator, FuncFormatter
    lo, hi = ax[1].get_ylim()
    ticks = [m * 10.0 ** e for e in range(int(np.floor(np.log10(lo))), int(np.ceil(np.log10(hi))) + 1)
             for m in (1, 2, 5) if lo <= m * 10.0 ** e <= hi]
    ax[1].yaxis.set_major_locator(FixedLocator(ticks))
    ax[1].yaxis.set_major_formatter(FuncFormatter(
        lambda v, _: r"$%d\times10^{%d}$" % (round(v / 10 ** np.floor(np.log10(v))), np.floor(np.log10(v)))))
    ax[1].yaxis.set_minor_formatter(NullFormatter())
    ax[0].legend(loc="upper center", bbox_to_anchor=(1.15, -0.24), ncol=2, fontsize=7)
    return fig


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    r.add_argument("--prior", choices=list(PRIORS), required=True)
    r.add_argument("--bias", choices=("off", "on"), required=True)
    r.add_argument("--workers", type=int, default=9)
    sub.add_parser("summary")
    args = ap.parse_args()
    run(args) if args.what == "run" else summary(args)


if __name__ == "__main__":
    main()
