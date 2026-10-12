"""Rewrite the path keys of every chunks/config.json after a layout move.

    python common/tools/migrate_configs.py            # rewrite, print each change
    python common/tools/migrate_configs.py --dry-run  # print only

run_ekf.py compares the stored config.json against the current settings on
resume and raises on any difference, so every moved run needs its stored
truth_path and bias_esn rewritten. Two moves are applied in order, so a config
from before either still lands right:
  1. the first reorg (commit 58c0800): results/<old name> -> results/<new name>
  2. the four-area restructure: results/, validation/ -> <area>/results/,
     <area>/comparisons/<name>/results/
Idempotent: a second run changes nothing (no new path starts with an old one).
"""

import argparse
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[2]

# move 1: results/<old> -> results/<new> (first reorg)
MOVE1 = [
    ("results/bias_esn/data", "results/bias_esn_training/data"),
    ("results/ekf_stage1_t20", "results/stage1_baseline/t20"),
    ("results/ekf_stage1b", "results/stage1_baseline/gridmismatch"),
    ("results/ekf_stage1", "results/stage1_baseline/t5"),
    ("results/long_t200", "results/stage1_long_t200"),
    ("results/ablation", "results/ablation_Q"),
    ("results/bias_esn_n12", "results/bias_esn_training/n12"),
    ("results/bias_esn_n20", "results/bias_esn_training/n20"),
    ("results/bias_esn_n400", "results/bias_esn_training/n4_units400"),
    ("results/bias_esn", "results/bias_esn_training/n4"),
    ("results/stage2a", "results/bias_stage2a_mismatch"),
    ("results/stage2b_n20", "results/bias_stage2b_esn/n20"),
    ("results/stage2b", "results/bias_stage2b_esn/n4"),
    ("results/check_M0.3_samegrid", "results/sweep_mach/check_M0.3_samegrid"),
]
# move 2: the restructure into four areas
MOVE2 = [
    ("results/stage1_baseline", "ekf/results/stage1_baseline"),
    ("results/stage1_long_t200", "ekf/results/stage1_long_t200"),
    ("results/sweep_mach", "ekf/results/sweep_mach"),
    ("results/sweep_mics", "ekf/results/sweep_mics"),
    ("results/ablation_Q", "ekf/results/ablation_Q"),
    ("results/bias_stage2a_mismatch", "ekf/results/bias_stage2a_mismatch"),
    ("results/bias_esn_training", "baekf_sbp_sat/results/bias_esn_training"),
    ("results/bias_stage2b_esn", "baekf_sbp_sat/results/bias_stage2b_esn"),
    ("validation/05_filter_vs_victor_published",
     "baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings"),
]
PATH_KEYS = ("truth_path", "bias_esn")


def apply(moves, parts):
    for old, new in moves:
        o = old.split("/")
        if parts[:len(o)] == o:
            return new.split("/") + parts[len(o):]
    return parts


def new_path(old):
    if old is None:
        return None
    p = PureWindowsPath(old) if ("\\" in old or ":" in old) else Path(old)
    parts = list(p.parts)
    if p.is_absolute():
        if ROOT.name not in parts:
            return old
        parts = parts[parts.index(ROOT.name) + 1:]
    return "/".join(apply(MOVE2, apply(MOVE1, parts)))


def configs():
    for res in sorted(ROOT.glob("*/results")) + sorted(ROOT.glob("*/comparisons/*/results")):
        yield from sorted(res.glob("**/chunks/config.json"))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    n_files = n_changed = n_missing = 0
    for f in configs():
        n_files += 1
        cfg = json.loads(f.read_text())
        changes = {}
        for k in PATH_KEYS:
            if k in cfg and cfg[k] is not None:
                v = new_path(cfg[k])
                if v != cfg[k]:
                    changes[k] = (cfg[k], v)
                    cfg[k] = v
                if not (ROOT / v).exists():
                    n_missing += 1
                    print("  WARNING %s: %s = %s does not exist"
                          % (f.relative_to(ROOT).as_posix(), k, v))
        if changes:
            n_changed += 1
            print(f.relative_to(ROOT).as_posix())
            for k, (a, b) in changes.items():
                print("  %s: %s\n  %s  -> %s" % (k, a, " " * len(k), b))
            if not args.dry_run:
                f.write_text(json.dumps(cfg, indent=2))
    print("%d config.json files, %d %s, %d missing targets"
          % (n_files, n_changed, "would change" if args.dry_run else "changed", n_missing))


if __name__ == "__main__":
    main()
