# results/: every result, and which code wrote it

Nothing writes results anywhere else: not into `new_*/`, not into `predecessor_benchmarks/`.
Every result directory has a `PROVENANCE.json` (git SHA, dirty flag, command, time, versions;
for filter runs also `forcing_key` and `prior`); one without it is not citable
(`env/tools/backfill_provenance.py --check`). Commands recorded before 2026-10-12 name the
paths of their day; `archive/README.md` maps every old path to this layout, and
`env/tools/migrate_configs.py` applies the same map to `chunks/config.json`.

In git: `*.json`, `*.md`, `*.log`, `*.csv` (and the bandwidth-sweep figure PDF). Not in git:
truths, `ab_history.npz`, `chunks/` and PNG figures (regenerable, `.gitignore`).
The `*.md` files below are tables written by the producing scripts, not findings: findings
are in `predecessor_benchmarks/*/README.md` and in the project notes.

| folder | what | written by | read in |
|---|---|---|---|
| `acoustic_solver/self_verification/` | v3 verification (collapse to the analytic wave, mean-flow convergence 3.05 / 3.10, profiles); `main_new_case/` | `acoustic_solver/runs/run_v3_verification.py`, `run_main_new_case.py` | `acoustic_solver/README.md` |
| `acoustic_solver/run_all_logs/` | logs of the last full solver suite | `acoustic_solver/runs/run_all.py` | — |
| `parameter_ekf/stage1_baseline/` | Stage 1: `t5`, `t20` (MSE_c 4.48·10⁻⁸), `gridmismatch` (201 → 51) | `parameter_ekf/runs/run_ekf.py` | `parameter_ekf/README.md` |
| `parameter_ekf/stage1_long_t200/` | Stage 1 to t = 200 | `run_ekf.py` | `parameter_ekf/README.md` |
| `parameter_ekf/sweep_mach/`, `sweep_mics/` | Mach and mic-count sweeps (`mach_sweep.md`, `mic_sweep.md`) | `run_ekf.py`, `parameter_ekf/runs/compare_ekf_runs.py` | `parameter_ekf/README.md` |
| `parameter_ekf/ablation_Q/` | Q on (a, b) against assimilation interval (`ablation.md`) | `run_ekf.py` | `parameter_ekf/README.md` |
| `parameter_ekf/bias_stage2a_mismatch/` | Stage 2A: truth with mean flow, filter M = 0 (`stage2a.md`) | `run_ekf.py` | `parameter_ekf/README.md` |
| `bias_aware_ekf/bias_esn_training/` | ESNs: `n4`, `n12`, `n20`, `n4_units400`, `n20_M0.15`, `n20_M0.15_baekfmics_{bb,victor}`; `data/` training ducts | `bias_aware_ekf/runs/train_bias_esn.py` | `bias_aware_ekf/README.md` |
| `bias_aware_ekf/bias_stage2b_esn/` | Stage 2B: `n4`, `n20`, bias off / on at M = 0.1, 0.2, 0.3 (`stage2b*_tables.md`) | `run_ekf.py --bias-esn` at the time; now `bias_aware_ekf/runs/run_baekf.py` | `bias_aware_ekf/README.md` |
| `bias_aware_ekf/bandwidth_sweep/` | identifiability of (a, b) against the forcing's bandwidth on Victor's §6.3 conditions: six cut-offs × two priors × bias off / on × three seeds; per-cut ESNs in `esn/`; `summary.json`, `fig_bandwidth_identifiability.pdf` | `bias_aware_ekf/runs/bandwidth_sweep.py` | its own `README.md` |
| `solver_vs_junting/` | `junting_case/` (reflection 1.29 %, order 3.06), `collapse/` (1.35·10⁻¹⁵ / 1.49·10⁻¹⁵) | `predecessor_benchmarks/solver_vs_junting/` | `predecessor_benchmarks/solver_vs_junting/README.md` |
| `solver_vs_victor/` | `victor_case/` (reflection 1.62 %, head-to-head 0.977, `field_plots/`), `scheme_stability/` (+0.19327 vs −0.260) | `predecessor_benchmarks/solver_vs_victor/` | `predecessor_benchmarks/solver_vs_victor/README.md` |
| `ekf_vs_victor/` | our EKF on his §6.3 EKF conditions; `truth_M0.15_T20_victor.npz` | `predecessor_benchmarks/ekf_vs_victor/run_his_conditions.py` | `predecessor_benchmarks/ekf_vs_victor/README.md` |
| `baekf_vs_victor/` | `his_conditions/` (9 configurations × 6 seeds, `summary.{json,md}`), `level2/`, `figures/`, `openloop_fig623/`, `prose_settings/` (earlier, superseded), `victor_code_diagnostic/` (rescued from archive) | `predecessor_benchmarks/baekf_vs_victor/` | `predecessor_benchmarks/baekf_vs_victor/README.md` |
| `mmm_cross_check/mmm_cross_check/` | MMM on four ducts, `mmm_cross_check.json` | `predecessor_benchmarks/mmm_cross_check/mmm_cross_check.py` | `predecessor_benchmarks/mmm_cross_check/README.md` |

The thesis reads numbers only through `env/tools/export_numbers.py` (`report/generated/numbers.tex`)
and figures only through `env/tools/export_figures.py` (`report/media/`), both from here.
