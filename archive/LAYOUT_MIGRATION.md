# Layout migrations

Nothing was deleted in either move. Every old path, its new path, and how it moved
(`git mv` for tracked files, which carries any untracked/ignored content of a directory;
plain `mv` for untracked material). Resume keys in `chunks/config.json` were rewritten by
`common/tools/migrate_configs.py`, which applies both moves in order.

## Move 2: four work areas (2026-10-12, restructure prompt phase 2)

| old path | new path | how |
|---|---|---|
| `requirements-baekf.txt` | `env/requirements-baekf.txt` | git mv |
| `src/core_tools.py` | `common/src/core_tools.py` | git mv |
| `src/forcing_plotting.py` | `common/src/forcing_plotting.py` | git mv |
| `src/baekf_bridge.py` | `common/src/baekf_bridge.py` | git mv |
| `src/baekf_driver.py` | `common/src/baekf_driver.py` | git mv |
| `scripts/reporting/provenance.py` | `common/src/provenance.py` | git mv |
| `scripts/reporting/backfill_provenance.py` | `common/tools/backfill_provenance.py` | git mv |
| `scripts/reporting/migrate_configs.py` | `common/tools/migrate_configs.py` | git mv |
| `src/acoustic_solver_variable_c_mach.py` | `solver_new/src/acoustic_solver_variable_c_mach.py` | git mv |
| `scripts/validation/run_v3_verification.py` | `solver_new/runs/run_v3_verification.py` | git mv |
| `scripts/validation/run_main_new_case.py` | `solver_new/runs/run_main_new_case.py` | git mv |
| `scripts/validation/run_all.py` | `solver_new/runs/run_all.py` | git mv |
| `validation/03_solver_self_verification` | `solver_new/results/self_verification` | git mv |
| `validation/logs` | `solver_new/results/run_all_logs` | git mv |
| `src/junting_reference.py` | `solver_new/comparisons/vs_junting/code/junting_reference.py` | git mv |
| `scripts/validation/compare_junting_reference.py` | `solver_new/comparisons/vs_junting/code/compare_junting_reference.py` | git mv |
| `scripts/validation/solver_collapse.py` | `solver_new/comparisons/vs_junting/code/solver_collapse.py` | git mv |
| `validation/01_solver_vs_junting` | `solver_new/comparisons/vs_junting/results/junting_case` | git mv |
| `solver_new/results/self_verification/collapse` | `solver_new/comparisons/vs_junting/results/collapse` | git mv |
| `src/victor_reference.py` | `solver_new/comparisons/vs_victor/code/victor_reference.py` | git mv |
| `scripts/validation/compare_victor_reference.py` | `solver_new/comparisons/vs_victor/code/compare_victor_reference.py` | git mv |
| `scripts/validation/compare_field_plots.py` | `solver_new/comparisons/vs_victor/code/compare_field_plots.py` | git mv |
| `scripts/validation/victor_scheme_stability.py` | `solver_new/comparisons/vs_victor/code/victor_scheme_stability.py` | git mv |
| `validation/02_solver_vs_victor` | `solver_new/comparisons/vs_victor/results/victor_case` | git mv |
| `validation/04_victor_scheme_stability` | `solver_new/comparisons/vs_victor/results/scheme_stability` | git mv |
| `src/ekf.py` | `ekf/src/ekf.py` | git mv |
| `scripts/production/run_ekf.py` | `ekf/runs/run_ekf.py` | git mv |
| `scripts/production/compare_ekf_runs.py` | `ekf/runs/compare_ekf_runs.py` | git mv |
| `results/stage1_baseline` | `ekf/results/stage1_baseline` | git mv |
| `results/stage1_long_t200` | `ekf/results/stage1_long_t200` | git mv |
| `results/sweep_mach` | `ekf/results/sweep_mach` | git mv |
| `results/sweep_mics` | `ekf/results/sweep_mics` | git mv |
| `results/ablation_Q` | `ekf/results/ablation_Q` | git mv |
| `results/bias_stage2a_mismatch` | `ekf/results/bias_stage2a_mismatch` | git mv |
| `src/mmm.py` | `ekf/comparisons/vs_mmm/code/mmm.py` | git mv |
| `scripts/validation/mmm_cross_check.py` | `ekf/comparisons/vs_mmm/code/mmm_cross_check.py` | git mv |
| `validation/07_mmm_cross_check` | `ekf/comparisons/vs_mmm/results/mmm_cross_check` | git mv |
| `src/bias_esn.py` | `baekf_sbp_sat/src/bias_esn.py` | git mv |
| `scripts/production/train_bias_esn.py` | `baekf_sbp_sat/runs/train_bias_esn.py` | git mv |
| `results/bias_esn_training` | `baekf_sbp_sat/results/bias_esn_training` | git mv |
| `results/bias_stage2b_esn` | `baekf_sbp_sat/results/bias_stage2b_esn` | git mv |
| `scripts/validation/bias_openloop_check.py` | `baekf_sbp_sat/comparisons/vs_victor_baekf/code/bias_openloop_check.py` | git mv |
| `scripts/validation/victor63_summary.py` | `baekf_sbp_sat/comparisons/vs_victor_baekf/code/victor63_summary.py` | git mv |
| `validation/06_bias_openloop_fig623` | `baekf_sbp_sat/comparisons/vs_victor_baekf/results/openloop_fig623` | git mv |
| `validation/05_filter_vs_victor_published` | `baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings` | git mv |
| `WHY_VICTOR_BAEKF_FAILS.pdf` | `references/pdfs/WHY_VICTOR_BAEKF_FAILS.pdf` | git mv |
| `Master_Thesis_Barrero.pdf` | `references/pdfs/Master_Thesis_Barrero.pdf` | mv |
| `ssrn-5847090.pdf` | `references/pdfs/ssrn-5847090.pdf` | mv |
| `Final Code_victor orginal` | `references/victor_original` | mv |
| `data/wave_forcing600_1.csv` | `references/forcing/wave_forcing600_1.csv` | git mv |
| `validation/REFERENCE_VALUES.md` | `references/REFERENCE_VALUES.md` | git mv |
| `validation/reference_values.json` | `references/reference_values.json` | git mv |
| `scripts/reporting/export_figures.py` | `report/tools/export_figures.py` | git mv |
| `scripts/reporting/export_numbers.py` | `report/tools/export_numbers.py` | git mv |
| `src/__init__.py` | `archive/old_src/__init__.py` | git mv |
| `validation/README.md` | `archive/old_validation/README.md` | git mv |
| `results/README.md` | `archive/old_results/README.md` | git mv |
| `externals/victor_baekf` | `archive/externals_victor_baekf` | mv |
| `scripts/reporting/migrate_configs.py` (move-1 version) | `archive/old_scripts/migrate_configs_move1.py` verbatim; rewritten as `common/tools/migrate_configs.py` | git records delete + add: the rewrite left too little for rename detection |
| `validation/PROVENANCE.json` | `archive/old_validation/PROVENANCE.json` | git mv |
| `results/PROVENANCE.json` | `archive/old_results/PROVENANCE.json` | git mv |

Removed afterwards with `rmdir` because they were empty: `src/`, `scripts/` (and its three
subfolders), `validation/`, `results/`, `data/`, `externals/`.
`__pycache__` folders found in the old trees were moved to `archive/pycache_*` (ignored).

`externals/victor_baekf/` was a byte-identical subset of `references/victor_original/BaEKF/`
(all 13 files compared, `references/README.md`), so it is archived, not kept twice.

Code changes that came with the move: imports rewritten to `common.src.*`,
`solver_new.src.*`, `ekf.src.*`, `baekf_sbp_sat.src.*`, `*.comparisons.*.code.*`; every
driver's `ROOT` depth and output folder; `common/src/baekf_driver.py::victor_on_path` now
only prepends his tree (no package of ours is a top-level `src` any more); a root
`conftest.py` puts the repo root on `sys.path` for pytest.

## Move 1: first reorg (commit 58c0800)

Old names under `results/` (copied from `archive/old_results/README.md`):
`ekf_stage1{,_t20,b}` → `stage1_baseline/{t5,t20,gridmismatch}`, `long_t200` →
`stage1_long_t200`, `ablation` → `ablation_Q`, `bias_esn{,_n12,_n20,_n400}` →
`bias_esn_training/{n4,n12,n20,n4_units400}` (shared cache `bias_esn/data` →
`bias_esn_training/data`), `stage2a` → `bias_stage2a_mismatch`, `stage2b{,_n20}` →
`bias_stage2b_esn/{n4,n20}`, `check_M0.3_samegrid` → `sweep_mach/`; `results/logs` →
`archive/logs_pre_reorg`; `useless/` → `archive/`; `scripts/*.py` →
`scripts/{validation,production,reporting}/`.

## Chained: where a pre-reorg result is now

| before move 1 | after move 1 | now |
|---|---|---|
| `results/ekf_stage1` | `results/stage1_baseline/t5` | `ekf/results/stage1_baseline/t5` |
| `results/ekf_stage1_t20` | `results/stage1_baseline/t20` | `ekf/results/stage1_baseline/t20` |
| `results/ekf_stage1b` | `results/stage1_baseline/gridmismatch` | `ekf/results/stage1_baseline/gridmismatch` |
| `results/long_t200` | `results/stage1_long_t200` | `ekf/results/stage1_long_t200` |
| `results/sweep_mach`, `sweep_mics` | same | `ekf/results/sweep_mach`, `ekf/results/sweep_mics` |
| `results/check_M0.3_samegrid` | `results/sweep_mach/check_M0.3_samegrid` | `ekf/results/sweep_mach/check_M0.3_samegrid` |
| `results/ablation` | `results/ablation_Q` | `ekf/results/ablation_Q` |
| `results/stage2a` | `results/bias_stage2a_mismatch` | `ekf/results/bias_stage2a_mismatch` |
| `results/bias_esn{,_n12,_n20,_n400}` | `results/bias_esn_training/...` | `baekf_sbp_sat/results/bias_esn_training/...` |
| `results/stage2b{,_n20}` | `results/bias_stage2b_esn/{n4,n20}` | `baekf_sbp_sat/results/bias_stage2b_esn/{n4,n20}` |
| `useless/results/*_report.json` (pre-reorg solver validation) | `archive/results/` | regenerated in `solver_new/{results,comparisons/*/results}`, identical to 1e-9 |
