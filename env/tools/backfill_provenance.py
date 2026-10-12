"""PROVENANCE.json for result directories made before provenance existed.

    python env/tools/backfill_provenance.py           # write the missing ones
    python env/tools/backfill_provenance.py --check   # list dirs still without one; exit 1 if any

Never overwrites an existing PROVENANCE.json. What it writes is honest about
what is known:
- run directories (chunks/config.json + report.json): command UNKNOWN; an
  *equivalent* run_ekf.py command reconstructed from config.json and the
  truth block of report.json, with the flags those files do not store listed;
  the stored config verbatim; the commit whose message first reported the
  directory's numbers, where there is one.
- ESN training directories (esn_M*.json): command UNKNOWN; the stored training
  configuration.
- group directories (holding run directories or summaries): an index of what
  is below, with the producer where it is known.
Directories skipped: chunks/, figures/, candidates_*/, data/, logs/, seeds/logs/.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP = ("chunks", "figures", "data", "logs")
# every case folder of results/ (archive/ is never written to)
def tops():
    return [p.relative_to(ROOT).as_posix() for p in sorted(ROOT.glob("results/*"))
            if p.is_dir()]

# commit whose message first reported a directory's numbers (git log, pre-reorg names)
FIRST_REPORTED = {
    "results/parameter_ekf/stage1_baseline": ("e3bb865", "Stage 1 EKF on our own solver"),
    "results/parameter_ekf/sweep_mach": ("fea5cd1", "Stage 2A ... also, from the Stage 1 sweeps"),
    "results/parameter_ekf/sweep_mics": ("fea5cd1", "Stage 2A ... also, from the Stage 1 sweeps"),
    "results/parameter_ekf/stage1_long_t200": ("fea5cd1", "Stage 2A ... also, from the Stage 1 sweeps (t = 200)"),
    "results/parameter_ekf/bias_stage2a_mismatch": ("fea5cd1", "Stage 2A: deliberate mean-flow mismatch"),
    "results/bias_aware_ekf/bias_esn_training/n4": ("2ff98d4", "Stage 2B: ESN bias model"),
    "results/bias_aware_ekf/bias_stage2b_esn/n4": ("2ff98d4", "Stage 2B: ESN bias model"),
    "results/bias_aware_ekf/bias_esn_training/n12": ("cc8bd29", "Stage 2B with 20 training ducts (4 / 12 / 20 NMSE)"),
    "results/bias_aware_ekf/bias_esn_training/n20": ("cc8bd29", "Stage 2B with 20 training ducts"),
    "results/bias_aware_ekf/bias_stage2b_esn/n20": ("cc8bd29", "Stage 2B with 20 training ducts"),
    "results/parameter_ekf/ablation_Q": ("7ed7b4c", "ablation: interval vs Q"),
    # under a reported prefix but never mentioned in a commit message
    "results/parameter_ekf/sweep_mach/check_M0.3_samegrid": None,
}
NOT_STORED = ["--forcing-seed (default 2026)", "--t-ramp (default 0.2)"]


def first_reported(rel):
    best = None
    for k, v in FIRST_REPORTED.items():
        if rel == k or rel.startswith(k + "/"):
            if best is None or len(k) > len(best[0]):
                best = (k, v)
    if best is None or best[1] is None:
        return None
    return dict(commit=best[1][0], subject=best[1][1])


def equivalent_command(rel, cfg, rep):
    t = rep["truth"]
    args = ["python", "bias_aware_ekf/runs/run_baekf.py" if cfg.get("bias_esn") else "parameter_ekf/runs/run_ekf.py",
            "--t-stop", "%g" % rep["final"]["t"],
            "--a-true", "%g" % t["a"], "--b-true", "%g" % t["b"],
            "--mach", "%g" % t["mach"], "--truth-nx", "%d" % t["nx"],
            "--outlet", t["outlet"], "--truth-path", cfg["truth_path"]]
    for key, flag in (("nx", "--nx"), ("mach_filter", "--mach-filter"),
                      ("assim_dt", "--assim-dt"), ("dt", "--dt"), ("a0", "--a0"),
                      ("b0", "--b0"), ("p0_state", "--p0-state"), ("p0_a", "--p0-a"),
                      ("p0_b", "--p0-b"), ("q_state", "--q-state"), ("q_param", "--q-param"),
                      ("std_obs", "--std-obs"), ("r_scale", "--r-scale"),
                      ("noise_seed", "--noise-seed"), ("noise_scaling", "--noise-scaling"),
                      ("n_mic", "--n-mic"), ("convention", "--convention"),
                      ("chunk_t", "--chunk-t"), ("eps_fd", "--eps-fd"),
                      ("mic_x", "--mic-x"), ("bias_esn", "--bias-esn")):
        v = cfg.get(key)
        if v is not None:
            args += [flag, "%g" % v if isinstance(v, float) else str(v)]
    if cfg.get("noise") is False:
        args.append("--no-noise")
    args += ["--report-times", ",".join("%g" % r["t"] for r in rep["table"]),
             "--outdir", rel]
    return " ".join(args)


def record(d):
    rel = d.relative_to(ROOT).as_posix()
    base = dict(git_sha="UNKNOWN", git_dirty=None,
                command="UNKNOWN — pre-provenance run",
                written_by="backfill_provenance.py (now env/tools/)",
                first_reported_in=first_reported(rel))
    cfgf, repf = d / "chunks" / "config.json", d / "report.json"
    if cfgf.exists() and repf.exists():
        cfg, rep = json.loads(cfgf.read_text()), json.loads(repf.read_text())
        base.update(kind="run_ekf run",
                    equivalent_command=equivalent_command(rel, cfg, rep),
                    equivalent_command_caveat="reconstructed from chunks/config.json and "
                    "report.json, not recorded at run time; flags those files do not "
                    "store were assumed at their defaults: " + ", ".join(NOT_STORED),
                    config=cfg, truth=rep["truth"],
                    wall_seconds=sum(rep.get("seconds", {}).values()) or None)
        return base
    esn = sorted(d.glob("esn_M*.json"))
    if esn:
        cfgs = {}
        for f in esn:
            j = json.loads(f.read_text())
            cfgs[f.name] = dict(config=j.get("config"), best=j.get("best"),
                                n_train=len(j.get("train_cases", [])),
                                train_cases=j.get("train_cases"),
                                val_cases=j.get("val_cases"),
                                mic_x=j.get("mic_x", "not stored: baekf-51 set "
                                            "(train_bias_esn.py MICS at the time)"))
        base.update(kind="train_bias_esn.py output",
                    command_hint="bias_aware_ekf/runs/train_bias_esn.py (n_units, "
                    "n_train and selection recorded per file below)",
                    esn=cfgs)
        return base
    children = sorted(p.name for p in d.iterdir()
                      if p.is_dir() and p.name not in SKIP and not p.name.startswith("candidates_"))
    files = sorted(p.name for p in d.iterdir() if p.is_file())
    group = dict(kind="group directory", children=children, files=files,
                 written_by="backfill_provenance.py (now env/tools/)",
                 note="an index; each child directory has its own PROVENANCE.json.")
    # the note is about summary files written before provenance existed; a group holding
    # only run directories has none
    summaries = [f for f in files if not f.startswith("PROVENANCE")]
    if summaries and rel.startswith(("results/parameter_ekf", "results/bias_aware_ekf")):
        group.update(first_reported_in=first_reported(rel),
                     summaries="*.md / *.json / *.png here were written by "
                     "parameter_ekf/runs/compare_ekf_runs.py or by hand before "
                     "provenance existed; their command is UNKNOWN.")
    return group


def dirs(roots=None):
    for top in roots or tops():
        base = ROOT / top
        if not base.exists():
            continue
        for d in [base] + sorted(p for p in base.rglob("*") if p.is_dir()):
            parts = d.relative_to(ROOT).parts
            if any(p in SKIP or p.startswith("candidates_") for p in parts):
                continue
            yield d


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--top", default=None, help="only this results tree, e.g. results/parameter_ekf")
    args = ap.parse_args()
    missing = [d for d in dirs([args.top] if args.top else None)
               if not (d / "PROVENANCE.json").exists()]
    if args.check:
        for d in missing:
            print("no PROVENANCE.json:", d.relative_to(ROOT).as_posix())
        print("%d directories without PROVENANCE.json" % len(missing))
        sys.exit(1 if missing else 0)
    for d in missing:
        rec = record(d)
        (d / "PROVENANCE.json").write_text(json.dumps(rec, indent=2))
        print("%-55s %s" % (d.relative_to(ROOT).as_posix(), rec["kind"]))


if __name__ == "__main__":
    main()
