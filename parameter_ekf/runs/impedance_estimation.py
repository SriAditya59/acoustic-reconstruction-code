"""Estimate the outlet impedance with the EKF: four cases, up to three prior offsets, three noise seeds.

    python parameter_ekf/runs/impedance_estimation.py            # run what is missing, then summarise
    python parameter_ekf/runs/impedance_estimation.py --workers 8

Every run is parameter_ekf/runs/run_ekf_impedance.py on the thesis case: truth M = 0.15,
c(x) = 1.2 - 0.4x, 51 nodes, orifice outlet, forcing bb_s2026_r0.2, the 10 baekf mics, t = 20,
observations every 0.01, noise 2 % of max|y|, Q = 0 (the parameters are constants), one BLAS
thread per run so a rerun is bit-identical.

    B  d1, d0, n1, n0; a, b fixed at the truth; filter M = 0.15   can the impedance be recovered?
    C  all six;                                 filter M = 0.15   does estimating c(x) too break it?
    D  all six;                                 filter M = 0      unknown flow and termination
    E  all six, ESN bias model;                 filter M = 0      does the bias model rescue D?

E runs only at the 20 % offset, with everything else as D there, through
bias_aware_ekf/runs/run_baekf.py (run_ekf.py with the ESN and these impedance priors): this
file names that driver on the command line and imports nothing from bias_aware_ekf. Its ESN,
results/models/esn_n20_M0.15_baekfmics_bb.npz, was trained on these 10 mics at M = 0.15; the
driver refuses one whose mic_x or Mach differ, and a bias that never contributed fails the run
(assert_bias_live), recorded here as "bias dead", never dropped.

Impedance priors 5, 20 and 50 % from the truth (run_ekf_impedance.py: sign alternating, variance
the square of the offset); a, b prior (1.0, 0.0), variance 0.25. Each run's spread sigma is set
against the Cramer-Rao bound of studies/impedance_sensitivity (4-parameter bound for B, 6 for C
and D). A run is "consistent" if it finished with every estimated |error| <= 3 sigma,
"biased" if it finished otherwise, "diverged" if c(x) or the outlet filter went unstable.

Writes run folders and, at the top of --outdir, impedance_estimation.json and PROVENANCE.json;
file them with
    python env/tools/harvest_results.py --add-study impedance_estimation results/parameter_ekf/impedance_estimation
"""

import argparse
import json
import os
import subprocess
import sys
import time
from argparse import Namespace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from env.tools.provenance import git_state, write_provenance

MICS = "0.02,0.12,0.22,0.34,0.44,0.56,0.66,0.78,0.88,1"
OFFSETS = (0.05, 0.2, 0.5)
ESN = "results/models/esn_n20_M0.15_baekfmics_bb.npz"
# case -> (estimated, filter Mach or None for the truth's, prior offsets, ESN or None)
CASES = {"B": ("d1,d0,n1,n0", None, OFFSETS, None),
         "C": ("a,b,d1,d0,n1,n0", None, OFFSETS, None),
         "D": ("a,b,d1,d0,n1,n0", "0", OFFSETS, None),
         "E": ("a,b,d1,d0,n1,n0", "0", (0.2,), ESN)}
JOBS = [(c, o, s) for c, v in CASES.items() for o in v[2] for s in (0, 1, 2)]
SEEDS = (0, 1, 2)
COMMON = ["--mach", "0.15", "--t-stop", "20", "--truth-nx", "51", "--forcing", "broadband",
          "--forcing-seed", "2026", "--t-ramp", "0.2", "--std-obs", "0.02", "--assim-dt", "0.01",
          "--a0", "1.0", "--b0", "0.0", "--p0-a", "0.25", "--p0-b", "0.25", "--q-param", "0",
          "--q-state", "0", "--mic-x", MICS, "--report-times", "5,10,20"]
SENSITIVITY = "parameter_ekf/impedance_sensitivity/impedance_sensitivity.json"
CONSISTENT_SIGMA = 3.0


def run_dir(outdir, case, off, seed):
    return outdir / ("%s_off%g" % (case, off)) / ("seed%d" % seed)


def command(outdir, case, off, seed):
    est, mach_filter, _, esn = CASES[case]
    driver = "bias_aware_ekf/runs/run_baekf.py" if esn else "parameter_ekf/runs/run_ekf_impedance.py"
    cmd = [sys.executable, driver, *COMMON, "--estimate", est,
           "--imp-offset", "%g" % off, "--noise-seed", str(seed),
           "--truth-path", str(outdir / "truth_M0.15_T20.npz"), "--outdir", str(run_dir(outdir, case, off, seed))]
    return cmd + (["--mach-filter", mach_filter] if mach_filter else []) + (["--bias-esn", esn] if esn else [])


def make_truth(outdir):
    """The truth every run shares, made once by run_ekf's own truth function."""
    from parameter_ekf.runs import run_ekf
    run_ekf.make_or_load_truth(Namespace(a_true=1.2, b_true=-0.4, mach=0.15, truth_nx=51,
                                         outlet="impedance", t_stop=20.0, forcing="broadband",
                                         forcing_seed=2026, t_ramp=0.2, he_cut=None, mic_x=None),
                               outdir / "truth_M0.15_T20.npz")


def launch(outdir, workers):
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    todo = [(c, o, s) for c, o, s in JOBS
            if not (run_dir(outdir, c, o, s) / "report.json").exists()
            and not (run_dir(outdir, c, o, s) / "diverged.json").exists()]
    running = []
    while todo or running:
        while todo and len(running) < workers:
            job = todo.pop(0)
            d = run_dir(outdir, *job)
            d.mkdir(parents=True, exist_ok=True)
            log = open(d / "run.log", "w")
            running.append((job, log, subprocess.Popen(command(outdir, *job), cwd=ROOT, env=env,
                                                       stdout=log, stderr=subprocess.STDOUT)))
            print("started", *job, flush=True)
        time.sleep(2)
        for item in list(running):
            job, log, proc = item
            if proc.poll() is not None:
                log.close()
                running.remove(item)
                print("finished", *job, "exit", proc.returncode, flush=True)


def one(d):
    """One run's record: finished or diverged, read from its own files."""
    if (d / "diverged.json").exists():
        dv = json.loads((d / "diverged.json").read_text())
        out = dict(status="diverged", message=dv["message"], t_failed=dv["t_failed_forecast_to"],
                   theta=dv.get("theta"), a=dv["a"], b=dv["b"])
        # assert_bias_live never runs on a run that failed first: read the bias it logged
        bf = np.concatenate([np.load(c)["bf_rms"] for c in sorted((d / "chunks").glob("ekf_chunk_*.npz"))]
                            + [np.asarray(dv["partial_chunk_log"]["bf_rms"], float)])
        if bf.any():
            out.update(bias_rms_max=float(bf.max()), bias_nonzero_analyses=int(np.count_nonzero(bf)),
                       analyses=int(bf.size))
        return out
    if not (d / "report.json").exists():
        raise RuntimeError("%s left neither report.json nor diverged.json:\n%s"
                           % (d, (d / "run.log").read_text(errors="replace")[-2000:]))
    rep = json.loads((d / "report.json").read_text())
    if "never contributed" in (d / "run.log").read_text(errors="replace"):
        # assert_bias_live raised after the report was written: the bias was dead
        return dict(status="bias dead", message="assert_bias_live: the bias model never contributed")
    imp = rep["impedance"]["final"]
    out = dict(status="finished", params=imp,
               innov_over_sigma=rep["innov_rms_last_unit"] / rep["filter"]["sigma_obs"],
               a=rep["final"]["a"], b=rep["final"]["b"], a_err_pct=rep["final"]["a_err_pct"],
               b_err_pct=rep["final"]["b_err_pct"], sd_a=rep["final"]["sd_a"], sd_b=rep["final"]["sd_b"],
               a_err_sigma=rep["final"]["a_err_sigma"], b_err_sigma=rep["final"]["b_err_sigma"])
    if rep.get("bias"):
        out["bias"] = dict(max_abs_bf=rep["bias"]["max_abs_bf"], max_abs_J=rep["bias"]["max_abs_J"],
                           esn=rep["bias"]["esn"], live=True)
    sig = [abs(v["err_sigma"]) for v in imp.values()]
    if "a" in rep["impedance"]["estimated"]:
        sig += [abs(out["a_err_sigma"]), abs(out["b_err_sigma"])]
    out["status"] = "consistent" if max(sig) <= CONSISTENT_SIGMA else "biased"
    return out


def stat(v):
    v = np.asarray(v, float)
    return dict(median=float(np.median(v)), min=float(v.min()), max=float(v.max()))


def summarise(outdir):
    sens = json.loads((ROOT / "results" / SENSITIVITY).read_text(encoding="utf-8"))
    bound = {"B": sens["crlb_4_impedance_only"], "C": sens["crlb_6"], "D": sens["crlb_6"], "E": sens["crlb_6"]}
    groups = {}
    for case in CASES:
        crlb = dict(zip(bound[case]["names"], bound[case]["crlb_abs"]))
        for off in CASES[case][2]:
            runs = {"seed%d" % s: one(run_dir(outdir, case, off, s)) for s in SEEDS}
            done = [r for r in runs.values() if r["status"] in ("consistent", "biased")]
            g = dict(case=case, estimate=CASES[case][0], mach_filter=0.0 if CASES[case][1] else 0.15,
                     bias_esn=CASES[case][3], offset=off, runs=runs, n_seeds=len(SEEDS),
                     n_consistent=sum(r["status"] == "consistent" for r in runs.values()),
                     n_biased=sum(r["status"] == "biased" for r in runs.values()),
                     n_diverged=sum(r["status"] == "diverged" for r in runs.values()),
                     n_bias_dead=sum(r["status"] == "bias dead" for r in runs.values()))
            if done:
                g["params"] = {}
                for k in done[0]["params"]:
                    sd = [r["params"][k]["sd"] for r in done]
                    g["params"][k] = dict(true=done[0]["params"][k]["true"],
                                          value=stat([r["params"][k]["value"] for r in done]),
                                          err_pct=stat([r["params"][k]["err_pct"] for r in done]),
                                          sd=stat(sd),
                                          err_sigma=stat([r["params"][k]["err_sigma"] for r in done]),
                                          crlb=crlb[k], sd_over_crlb=float(np.median(sd)) / crlb[k])
                g["innov_over_sigma"] = stat([r["innov_over_sigma"] for r in done])
                if "a" in CASES[case][0]:
                    for k in ("a", "b"):
                        g[k] = dict(value=stat([r[k] for r in done]),
                                    err_pct=stat([r["%s_err_pct" % k] for r in done]),
                                    sd=stat([r["sd_%s" % k] for r in done]),
                                    err_sigma=stat([r["%s_err_sigma" % k] for r in done]),
                                    crlb=crlb[k], sd_over_crlb=float(np.median([r["sd_%s" % k] for r in done])) / crlb[k])
            if done and CASES[case][3]:
                g["bias_max_abs_bf"] = stat([r["bias"]["max_abs_bf"] for r in done])
            groups["%s_off%g" % (case, off)] = g
    return dict(cases={k: dict(estimate=v[0], mach_filter=0.0 if v[1] else 0.15, offsets=list(v[2]),
                               bias_esn=v[3]) for k, v in CASES.items()},
                offsets=list(OFFSETS), seeds=list(SEEDS), consistent_if_err_within_sigma=CONSISTENT_SIGMA,
                crlb_source="results.json studies/impedance_sensitivity (%s)" % SENSITIVITY,
                groups=groups, d_vs_e=d_vs_e(groups, outdir))


def at_failure(outdir):
    """D and E side by side at E's last analysis before it diverged (when it did): E's state from
    diverged.json, D's from its own history at the same instant, per seed, then medians. None if
    either E finished or D diverged as well."""
    true = dict(a=1.2, b=-0.4)
    rows = {}
    for s in SEEDS:
        de = run_dir(outdir, "E", 0.2, s) / "diverged.json"
        if not de.exists() or not (run_dir(outdir, "D", 0.2, s) / "ab_history.npz").exists():
            return None
        dv = json.loads(de.read_text())
        t = dv["t_last_analysis"]
        true.update(dv["theta_true"])
        h = np.load(run_dir(outdir, "D", 0.2, s) / "ab_history.npz")
        i = int(np.argmin(np.abs(h["t"] - t)))
        rows[s] = dict(t=t, t_D=float(h["t"][i]),
                       E=dict(dv["theta"]),
                       D={k: float(h[k][i] if k in ("a", "b") else h["theta_" + k][i]) for k in dv["theta"]})
    out = dict(t_median=float(np.median([r["t"] for r in rows.values()])), per_seed=rows)
    for k in rows[SEEDS[0]]["E"]:
        out[k] = {w: dict(value=float(np.median([r[w][k] for r in rows.values()])),
                          err_pct=float(np.median([100 * (r[w][k] - true[k]) / abs(true[k]) for r in rows.values()])))
                  for w in ("D", "E")}
    return out


def d_vs_e(groups, outdir):
    """Case D against case E at the 20 % offset: median errors, without and with the bias model."""
    d, e = groups["D_off0.2"], groups["E_off0.2"]
    if "params" not in d or "params" not in e:
        return dict(note="D or E has no finished run at 20 %%: D %d diverged, E %d diverged, %d bias dead"
                         % (d["n_diverged"], e["n_diverged"], e["n_bias_dead"]),
                    at_E_failure=at_failure(outdir))
    out = {}
    for k in ("a", "b", "d1", "d0", "n1", "n0"):
        dk = d[k] if k in ("a", "b") else d["params"][k]
        ek = e[k] if k in ("a", "b") else e["params"][k]
        out[k] = dict(err_pct_D=dk["err_pct"]["median"], err_pct_E=ek["err_pct"]["median"],
                      abs_err_ratio_E_over_D=abs(ek["err_pct"]["median"]) / abs(dk["err_pct"]["median"]),
                      err_sigma_D=dk["err_sigma"]["median"], err_sigma_E=ek["err_sigma"]["median"])
    out["innov_over_sigma"] = dict(D=d["innov_over_sigma"]["median"], E=e["innov_over_sigma"]["median"])
    return out


def print_summary(res):
    for name, g in res["groups"].items():
        print("\n%s  (%s, filter M = %g, offset %g %%%s): %d consistent, %d biased, %d diverged, %d bias dead; "
              "innovation/sigma %s" % (name, g["estimate"], g["mach_filter"], 100 * g["offset"],
                                        ", ESN" if g["bias_esn"] else "",
                                        g["n_consistent"], g["n_biased"], g["n_diverged"], g["n_bias_dead"],
                                        "%.2f" % g["innov_over_sigma"]["median"] if "innov_over_sigma" in g else "-"))
        rows = list(g.get("params", {}).items()) + [(k, g[k]) for k in ("a", "b") if k in g]
        for k, p in rows:
            print("  %-2s value %9.4f  err %+8.3f %%  sd %.3e  err/sd %+8.2f  sd/CRLB %.2f"
                  % (k, p["value"]["median"], p["err_pct"]["median"], p["sd"]["median"],
                     p["err_sigma"]["median"], p["sd_over_crlb"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outdir", default="results/parameter_ekf/impedance_estimation")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    git0, t0 = git_state(), time.time()
    outdir = ROOT / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    make_truth(outdir)
    launch(outdir, args.workers)
    res = summarise(outdir)
    res["commands"] = {"%s_off%g_seed%d" % (c, o, s): " ".join(
        Path(x).name if i == 0 else x for i, x in enumerate(command(Path(args.outdir), c, o, s)))
        for c, o, s in JOBS}
    (outdir / "impedance_estimation.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    write_provenance(outdir, sys.argv, t_start=t0, git=git0, extra=dict(forcing_key="bb_s2026_r0.2"))
    print_summary(res)
    print("\nD vs E at 20 %:", json.dumps(res["d_vs_e"], indent=1))


if __name__ == "__main__":
    main()
