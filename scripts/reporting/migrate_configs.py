"""One-shot: rewrite the path keys of every chunks/config.json after the reorg.

    python scripts/reporting/migrate_configs.py            # rewrite, print each change
    python scripts/reporting/migrate_configs.py --dry-run  # print only

run_ekf.py compares the stored config.json against the current settings on
resume and raises on any difference. Before the reorg it stored truth_path as
an absolute path (or a cwd-relative one with backslashes) and bias_esn under
the old directory names, so every moved run would refuse to resume. This
rewrites truth_path and bias_esn to the new, repo-root-relative form.
Idempotent: a second run changes nothing.
"""

import argparse
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[2]

# results/<old> -> results/<new>, matched on the first directory below results/
MOVED = {
    "ekf_stage1": "stage1_baseline/t5",
    "ekf_stage1_t20": "stage1_baseline/t20",
    "ekf_stage1b": "stage1_baseline/gridmismatch",
    "long_t200": "stage1_long_t200",
    "ablation": "ablation_Q",
    "bias_esn": "bias_esn_training/n4",
    "bias_esn_n12": "bias_esn_training/n12",
    "bias_esn_n20": "bias_esn_training/n20",
    "bias_esn_n400": "bias_esn_training/n4_units400",
    "stage2a": "bias_stage2a_mismatch",
    "stage2b": "bias_stage2b_esn/n4",
    "stage2b_n20": "bias_stage2b_esn/n20",
    "check_M0.3_samegrid": "sweep_mach/check_M0.3_samegrid",
}
PATH_KEYS = ("truth_path", "bias_esn")


def new_path(old):
    if old is None:
        return None
    p = PureWindowsPath(old) if ("\\" in old or ":" in old) else Path(old)
    parts = list(p.parts)
    # absolute: keep what follows the repo's own directory name
    if p.is_absolute():
        if ROOT.name not in parts:
            return old
        parts = parts[parts.index(ROOT.name) + 1:]
    if len(parts) >= 2 and parts[0] == "results" and parts[1] in MOVED:
        if parts[1] == "bias_esn" and len(parts) > 2 and parts[2] == "data":
            parts = ["results", "bias_esn_training", "data"] + parts[3:]
        else:
            parts = ["results"] + MOVED[parts[1]].split("/") + parts[2:]
    return "/".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    n_files = n_changed = 0
    for top in ("results", "validation"):
        for f in sorted((ROOT / top).glob("**/chunks/config.json")):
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
                        print("  WARNING %s: %s = %s does not exist"
                              % (f.relative_to(ROOT).as_posix(), k, v))
            if changes:
                n_changed += 1
                print(f.relative_to(ROOT).as_posix())
                for k, (a, b) in changes.items():
                    print("  %s: %s\n  %s  -> %s" % (k, a, " " * len(k), b))
                if not args.dry_run:
                    f.write_text(json.dumps(cfg, indent=2))
    print("%d config.json files, %d %s" % (n_files, n_changed,
                                          "would change" if args.dry_run else "changed"))


if __name__ == "__main__":
    main()
