"""Name the forcing registry key (and, for filter runs, the prior) in every result.

    python env/tools/tag_forcing.py           # tag, print each
    python env/tools/tag_forcing.py --check   # list untagged results; exit 1 if any

run_ekf.py records forcing_key and prior itself from the registry change on. For runs made
before that, the key is *verified*: each run's truth file stores the forcing samples it was
made with, and these are compared bit for bit with every registry record at that horizon.
A run whose samples match no record is reported, not guessed. Solver drivers store no
samples; their key comes from their forcing call in the code (named in `forcing_key_how`).
Writes forcing_key into report.json (top level) and forcing_key, prior into PROVENANCE.json.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from new_solver.src.forcing_registry import record

CANDIDATES = ("bb_s2026_r0.2", "bb_s2026_r5", "victor_wave600")
# driver reports: (report file, key, how it was established)
DRIVERS = [
    ("results_all/solver_vs_junting/junting_case/junting_comparison_report.json",
     "bb_s2026_r5", "compare_junting_reference.py: broadband_forcing(cfg.T, seed=cfg.seed = 2026), "
     "default ramp 5; SYNTHETIC-EQUIVALENT of Junting's record (junting_forcing_intense1 unavailable)"),
    ("results_all/solver_vs_junting/collapse/collapse.json",
     "bb_s2026_r5", "solver_collapse.py: broadband_forcing(T, amplitude=0.1, seed=2026); synthetic-equivalent"),
    ("results_all/solver_vs_victor/victor_case/victor_comparison_report.json",
     "victor_wave600", "compare_victor_reference.py: load_victor_forcing (CSV, no fallback)"),
    ("results_all/solver_vs_victor/victor_case/field_plots/field_comparison_report.json",
     {"junting_panel": "bb_s2026_r5", "victor_panels": "victor_wave600", "new_case_panel": "bb_s2026_r5"},
     "compare_field_plots.py: broadband_forcing (Junting, new case), load_victor_forcing (Victor)"),
    ("results_all/solver_vs_victor/scheme_stability/stability.json",
     "none", "victor_scheme_stability.py: eigenvalues of the operators, no forcing"),
    ("results_all/new_solver/self_verification/v3_verification_report.json",
     "bb_s2026_r5", "run_v3_verification.py: broadband_forcing(T + 5, amplitude=0.1, seed=2026)"),
    ("results_all/new_solver/self_verification/main_new_case/main_new_case_report.json",
     "bb_s2026_r5", "run_main_new_case.py: broadband_forcing(T, amplitude=0.1, seed=2026)"),
    ("results_all/mmm_cross_check/mmm_cross_check/mmm_cross_check.json",
     {"J": "bb_s2026_r5 (synthetic-equivalent)", "V": "victor_wave600", "S1": "bb_s2026_r0.2",
      "V63": "bb_s2026_r0.2", "S1_T20": "bb_s2026_r0.2", "V63_T20": "bb_s2026_r0.2"},
     "mmm_cross_check.py: case_junting broadband_forcing seed 2026; case V his CSV; S1/V63 "
     "E.default_forcing; *_T20 the EKF truth files"),
    ("results_all/baekf_vs_victor/prose_settings/summary.json",
     "bb_s2026_r0.2", "every run in the folder; each run's own key is verified in its report.json"),
]


def runs():
    for res in sorted(ROOT.glob("results_all/*")):
        for cfg in sorted(res.glob("**/chunks/config.json")):
            yield cfg.parent.parent


def verify_key(truth_path):
    d = np.load(ROOT / truth_path)
    if "forcing_key" in d.files:
        return str(d["forcing_key"]), "stored in the truth file"
    t, s = d["forcing_t"], d["forcing_s"]
    for key in CANDIDATES:
        T = float(t[-1]) - (0.01 if key.startswith("bb") else 0.0)
        for TT in (T, round(float(t[-1]) - 0.02, 6), round(float(t[-1]) - 0.01, 6)):
            tr, sr = record(key, TT)
            if tr.shape == t.shape and np.array_equal(tr, t) and np.array_equal(sr, s):
                return key, "verified: truth forcing samples equal the registry record bit for bit"
    return None, "no registry record matches the truth's forcing samples"


def update_json(path, fields):
    d = json.loads(path.read_text(encoding="utf-8"))
    changed = any(d.get(k) != v for k, v in fields.items())
    d.update(fields)
    if changed:
        path.write_text(json.dumps(d, indent=2), encoding="utf-8")
    return changed


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    bad = []
    for run in runs():
        rep_f, prov_f = run / "report.json", run / "PROVENANCE.json"
        cfg = json.loads((run / "chunks" / "config.json").read_text())
        if not rep_f.exists():               # diverged runs have no report
            rep = {}
        else:
            rep = json.loads(rep_f.read_text(encoding="utf-8"))
        prior = rep.get("prior") or dict(a0=cfg["a0"], b0=cfg["b0"])
        if args.check:
            if (rep_f.exists() and "forcing_key" not in rep) or \
                    "forcing_key" not in json.loads(prov_f.read_text(encoding="utf-8")):
                bad.append(run.relative_to(ROOT).as_posix())
            continue
        # always from the truth file, never from an earlier tag
        key, how = verify_key(cfg["truth_path"])
        if key is None:
            bad.append(run.relative_to(ROOT).as_posix())
            print("UNMATCHED", run.relative_to(ROOT).as_posix(), how)
            continue
        fields = dict(forcing_key=key, forcing_key_how=how)
        c1 = rep_f.exists() and update_json(rep_f, fields)
        c2 = update_json(prov_f, dict(fields, prior=prior))
        if c1 or c2:
            print("%-70s %s" % (run.relative_to(ROOT).as_posix(), key))
    for rel, key, how in DRIVERS:
        p = ROOT / rel
        if args.check:
            if "forcing_key" not in json.loads(p.read_text(encoding="utf-8")):
                bad.append(rel)
            continue
        if update_json(p, dict(forcing_key=key, forcing_key_how=how)):
            print("%-70s %s" % (rel, key))
        prov = p.parent / "PROVENANCE.json"
        if prov.exists():
            update_json(prov, dict(forcing_key=key))
    # ESN training: each duct its own seed; the open-loop check reads the held-out duct
    esn_key = "bb_s<duct seed>_r0.2 per duct (family bb_s101-216_r0.2; validation duct bb_s105_r0.2)"
    for p in sorted((ROOT / "results_all" / "new_baekf" / "bias_esn_training").glob("*/esn_M*.json")):
        if args.check:
            if "forcing_key" not in json.loads(p.read_text(encoding="utf-8")):
                bad.append(p.relative_to(ROOT).as_posix())
            continue
        if update_json(p, dict(forcing_key=esn_key, forcing_key_how="train_bias_esn.py: "
                               "E.default_forcing(t_train, seed=duct seed)")):
            print("%-70s %s" % (p.relative_to(ROOT).as_posix(), "bb_s101-216_r0.2"))
        update_json(p.parent / "PROVENANCE.json", dict(forcing_key=esn_key))
    # the bandwidth sweep's ESNs: each duct its own seed, low-passed at the sweep's cut-off
    for p in sorted((ROOT / "results_all" / "new_baekf" / "bandwidth_sweep" / "esn").glob("He*/esn_M*.json")):
        cut = p.parent.name[2:]
        key = ("bw_he%s_s<duct seed>_r0.2 per duct (family bw_he%s_s101-216_r0.2; validation duct "
               "bw_he%s_s105_r0.2)" % (cut, cut, cut))
        if args.check:
            if "forcing_key" not in json.loads(p.read_text(encoding="utf-8")):
                bad.append(p.relative_to(ROOT).as_posix())
            continue
        if update_json(p, dict(forcing_key=key, forcing_key_how="train_bias_esn.py --forcing "
                               "bandlimited --he-cut %s: record(key_bandlimited(cut, duct seed, 0.2))" % cut)):
            print("%-70s %s" % (p.relative_to(ROOT).as_posix(), "bw_he%s_s101-216_r0.2" % cut))
        update_json(p.parent / "PROVENANCE.json", dict(forcing_key=key))
    ol = ROOT / "results_all" / "baekf_vs_victor" / "openloop_fig623"
    recs = json.loads((ol / "openloop.json").read_text(encoding="utf-8"))
    if args.check:
        if any("forcing_key" not in r for r in recs):
            bad.append((ol / "openloop.json").relative_to(ROOT).as_posix())
    elif any(r.get("forcing_key") != "bb_s105_r0.2" for r in recs):
        # written only when it changes: a rewrite moves the mtime and marks its figure stale
        for r in recs:
            r["forcing_key"] = "bb_s105_r0.2"
        (ol / "openloop.json").write_text(json.dumps(recs, indent=2), encoding="utf-8")
        update_json(ol / "PROVENANCE.json", dict(forcing_key="bb_s105_r0.2 (held-out validation duct)"))
    if args.check:
        for b in bad:
            print("untagged:", b)
        print("%d untagged" % len(bad))
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
