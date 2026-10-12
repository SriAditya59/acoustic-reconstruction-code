# results/: every number, the figures, the generated data and the trained models

Five items and nothing else. Per-run folders that drivers write under `results/<area>/` are
scratch (git-ignored) until a number is moved into `results.json`.

| item | what | written by |
|---|---|---|
| `results.json` | every number of the project (below) | `env/tools/harvest_results.py` (once), `env/tools/export_figures.py` (`deliverables`) |
| `figures/` | F1–F8, PDF + PNG | `env/tools/export_figures.py` |
| `data/generated_data.xlsx` | X1: the M = 0.15, t = 20 truth of F7/F8 as mic tables | `env/tools/export_figures.py` |
| `models/` | the 22 trained ESNs (`.npz`, each storing `n_in`, `mic_x`, Mach, forcing) | `bias_aware_ekf/runs/train_bias_esn.py` |
| `README.md` | this map | by hand |

## results.json

| key | content |
|---|---|
| `about`, `provenance` | git SHA, UTC, Python / numpy versions of the harvest; where each run's provenance sits |
| `published` | Junting's published values, verbatim from `references/reference_values.json` |
| `forcing` | every forcing key the filter runs used, and the full registry (sha256 of file-backed records) |
| `solver` | the solver numbers the thesis quotes (collapse, order, reflection, residuals, growth rates) and, under `files`, every solver report verbatim |
| `filters/<run>` | one entry per filter run: `summary` (a, b, errors, mse_ab, mse_c, mse_c_mics, σ_a, σ_b, innovation/σ, max\|b_f\|, mics, prior, seed, updates, wall time, command) and `files` (report, diverged, PROVENANCE, chunk config, verbatim) |
| `studies/<name>` | stage1, sweep_mach, sweep_mics, ablation_Q, stage2a, stage2b, bandwidth_sweep (all 24 configurations), openloop, mmm_cross_check: their run ids and summary files |
| `models/<id>` | each trained ESN: file, `n_in`, `mic_x`, Mach, forcing, hyperparameters, training summary and provenance |
| `deliverables` | F1–F8 and X1: solver-case numbers, the 18 filter runs (per seed and medians), captions |
| `headline` | the handful of numbers the thesis leads with |
| `index` | every harvested file's path at harvest time → its JSON pointer here |

Run keys are paths relative to `results/` at harvest time (2026-10-12, after the rename); each
command is quoted verbatim from its PROVENANCE.json and may name older folders. Not harvested:
the filter-level comparisons with Victor's code (the project notes, "Not pursued").

`report/generated/numbers.tex` is generated from this file alone (`env/tools/export_numbers.py`).

## Figures

| file | caption |
|---|---|
| `figures/F1_junting_vs_ours_t200.pdf` | Junting's solver (SBP-SAT + RK4, c = 1) and ours collapsed to her case: c = 1, M = 0, orifice outlet, 51 nodes, t = 200; p (top) and u (bottom) at x = 0.52, whole run (left) and the last two time units (right). Her forcing record was never handed over, so both solvers get the same synthetic-equivalent signal (registry key bb_s2026_r5): same input to both, a valid solver-vs-solver comparison, not her original record. |
| `figures/F2_victor_vs_ours_t20_t50.pdf` | Victor's scheme (FD6 + explicit Euler, dt = 1e-5, his inlet drive) and ours (SBP-SAT + RK4) on his duct: c = 1.2 - 0.4x, M = 0, orifice outlet, his forcing record (victor_wave600); p (top) and u (bottom) at x = 0.52. Left: to t = 20, where both are stable and overlay. His u carries a slowly varying offset at the probe. Right: to t = 50 on a symmetric-log axis. His semi-discrete operator has a most unstable mode growing at Re(lambda) = +0.19327 (22 of 103 modes unstable; ours: -0.260). |
| `figures/F3_ours_anechoic_M0.pdf` | This solver to t = 200, anechoic outlet, M = 0, c = 1.2 - 0.4x, 51 nodes, forcing bb_s2026_r0.2; p (top) and u (bottom) at x = 0.52, whole run (left), last five time units (right). |
| `figures/F4_ours_anechoic_M015.pdf` | As F3 with mean flow M = 0.15 (anechoic outlet). |
| `figures/F5_ours_impedance_M0.pdf` | As F3 with the orifice impedance outlet, M = 0. |
| `figures/F6_ours_impedance_M015.pdf` | As F3 with the orifice impedance outlet and mean flow M = 0.15. |
| `figures/F7_ekf_vs_truth.pdf` | Plain EKF against the truth (M = 0.15, t = 20, orifice outlet, noise 2 % of max\|p\|), filter at the truth's Mach (matched) and at M = 0 (mismatched), 10 mics (solid) and 5 mics (dashed); noise seed 0 shown, numbers are medians over three seeds. (a) a(t), (b) b(t), truth dashed, bands +-2 sigma; (c) c(x) = a + bx at t = 20; (d) p(x) and u(x) at t = 20, filter analysis against the truth field. |
| `figures/F8_baekf_vs_truth.pdf` | Bias-aware EKF (ESN bias model) against the truth, filter at M = 0 on M = 0.15 data (mismatched), 10 mics (solid) and 5 mics (dashed); panels and conventions as in F7. Each ESN was trained on 20 other ducts with the run's own mic layout. |

## Models

| file | n_in | mic_x | M | forcing |
|---|---|---|---|---|
| `models/esn_bandwidth_He0.3_M0.15.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | bandlimited |
| `models/esn_bandwidth_He0.5_M0.15.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | bandlimited |
| `models/esn_bandwidth_He0.64_M0.15.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | bandlimited |
| `models/esn_bandwidth_He1.5_M0.15.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | bandlimited |
| `models/esn_bandwidth_He1_M0.15.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | bandlimited |
| `models/esn_bandwidth_He2.33_M0.15.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | bandlimited |
| `models/esn_n12_M0.1.npz` | 10 | not stored (legacy 10-mic set) | 0.1 | broadband |
| `models/esn_n12_M0.2.npz` | 10 | not stored (legacy 10-mic set) | 0.2 | broadband |
| `models/esn_n12_M0.3.npz` | 10 | not stored (legacy 10-mic set) | 0.3 | broadband |
| `models/esn_n20_M0.1.npz` | 10 | not stored (legacy 10-mic set) | 0.1 | broadband |
| `models/esn_n20_M0.15.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.54, 0.66, 0.76, 0.86, 0.98 | 0.15 | broadband |
| `models/esn_n20_M0.15_5mics_bb.npz` | 5 | 0.02, 0.22, 0.44, 0.78, 1 | 0.15 | broadband |
| `models/esn_n20_M0.15_baekfmics_bb.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | broadband |
| `models/esn_n20_M0.15_baekfmics_victor.npz` | 10 | 0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1 | 0.15 | victor_wave600 |
| `models/esn_n20_M0.2.npz` | 10 | not stored (legacy 10-mic set) | 0.2 | broadband |
| `models/esn_n20_M0.3.npz` | 10 | not stored (legacy 10-mic set) | 0.3 | broadband |
| `models/esn_n4_M0.1.npz` | 10 | not stored (legacy 10-mic set) | 0.1 | broadband |
| `models/esn_n4_M0.2.npz` | 10 | not stored (legacy 10-mic set) | 0.2 | broadband |
| `models/esn_n4_M0.3.npz` | 10 | not stored (legacy 10-mic set) | 0.3 | broadband |
| `models/esn_n4_units400_M0.1.npz` | 10 | not stored (legacy 10-mic set) | 0.1 | broadband |
| `models/esn_n4_units400_M0.2.npz` | 10 | not stored (legacy 10-mic set) | 0.2 | broadband |
| `models/esn_n4_units400_M0.3.npz` | 10 | not stored (legacy 10-mic set) | 0.3 | broadband |

## Frozen tables

**Known loss.** These tables were generated from the per-run JSON files of the old result tree,
which were pruned on 2026-10-13. They are frozen here as static text, verbatim; the numbers
behind them are in `results.json` at the key given with each, but the scripts that wrote the
tables would now find no per-run folders to read. The bandwidth-sweep tables are regenerated
from `results.json` by `bias_aware_ekf/runs/bandwidth_sweep.py`'s table function, without
the column that divided by Victor's published value.

### Stage 2A: truth with mean flow, filter at M = 0 (t = 100, truth 201 nodes, filter 51)

From `parameter_ekf/bias_stage2a_mismatch/stage2a.md` (numbers: `studies/stage2a`).

| case | a(100) | b(100) | a err % | b err % | sigma_a | sigma_b | innov RMS (last unit) | noise sigma |
|---|---|---|---|---|---|---|---|---|
| M=0.1 filter M=0 | 1.34335 | -0.55267 | +11.945 | -38.167 | 1.86e-04 | 3.03e-04 | 1.115e-02 | 4.116e-03 |
| M=0.2 filter M=0 | 1.49637 | -0.66559 | +24.697 | -66.398 | 2.18e-04 | 3.49e-04 | 1.679e-02 | 3.993e-03 |
| M=0.3 filter M=0 | 1.57783 | -0.62297 | +31.486 | -55.742 | 2.71e-04 | 4.40e-04 | 1.963e-02 | 3.890e-03 |
| M=0.1 matched | 1.19982 | -0.39943 | -0.015 | +0.142 | 1.88e-04 | 3.09e-04 | 3.972e-03 | 4.116e-03 |
| M=0.2 matched | 1.19945 | -0.39865 | -0.046 | +0.338 | 1.99e-04 | 3.17e-04 | 3.845e-03 | 3.993e-03 |
| M=0.3 matched | 1.19918 | -0.39779 | -0.068 | +0.552 | 2.04e-04 | 3.10e-04 | 3.752e-03 | 3.890e-03 |

| case | t | a | sigma_a | a err % | a err/sigma | b | sigma_b | b err % | b err/sigma | innov RMS (window) | noise sigma |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M=0.1 filter M=0 | 5 | 1.35891 | 8.0e-04 | +13.242 | +198.3 | -0.56866 | 1.3e-03 | -42.166 | -127.6 | 2.178e-02 | 4.116e-03 |
| M=0.1 filter M=0 | 20 | 1.35164 | 4.2e-04 | +12.637 | +360.2 | -0.56364 | 6.9e-04 | -40.911 | -238.2 | 1.646e-02 | 4.116e-03 |
| M=0.1 filter M=0 | 50 | 1.34482 | 2.7e-04 | +12.069 | +531.1 | -0.55453 | 4.4e-04 | -38.634 | -348.1 | 1.251e-02 | 4.116e-03 |
| M=0.1 filter M=0 | 100 | 1.34335 | 1.9e-04 | +11.945 | +771.3 | -0.55267 | 3.0e-04 | -38.167 | -504.4 | 1.136e-02 | 4.116e-03 |
| M=0.2 filter M=0 | 5 | 1.50812 | 9.2e-04 | +25.677 | +336.3 | -0.67157 | 1.5e-03 | -67.892 | -181.9 | 3.344e-02 | 3.993e-03 |
| M=0.2 filter M=0 | 20 | 1.50272 | 4.9e-04 | +25.227 | +615.3 | -0.66871 | 7.9e-04 | -67.178 | -340.1 | 2.674e-02 | 3.993e-03 |
| M=0.2 filter M=0 | 50 | 1.49791 | 3.2e-04 | +24.826 | +926.7 | -0.66570 | 5.1e-04 | -66.425 | -516.5 | 2.286e-02 | 3.993e-03 |
| M=0.2 filter M=0 | 100 | 1.49637 | 2.2e-04 | +24.697 | +1357.3 | -0.66559 | 3.5e-04 | -66.398 | -760.4 | 1.701e-02 | 3.993e-03 |
| M=0.3 filter M=0 | 5 | 1.59815 | 1.0e-03 | +33.179 | +384.7 | -0.66051 | 1.7e-03 | -65.128 | -153.9 | 2.875e-02 | 3.890e-03 |
| M=0.3 filter M=0 | 20 | 1.58294 | 5.9e-04 | +31.912 | +650.7 | -0.63279 | 9.6e-04 | -58.197 | -243.3 | 2.706e-02 | 3.890e-03 |
| M=0.3 filter M=0 | 50 | 1.58224 | 3.9e-04 | +31.854 | +970.8 | -0.63030 | 6.4e-04 | -57.575 | -360.2 | 2.286e-02 | 3.890e-03 |
| M=0.3 filter M=0 | 100 | 1.57783 | 2.7e-04 | +31.486 | +1394.4 | -0.62297 | 4.4e-04 | -55.742 | -506.5 | 1.978e-02 | 3.890e-03 |
| M=0.1 matched | 5 | 1.20011 | 7.8e-04 | +0.009 | +0.1 | -0.39978 | 1.3e-03 | +0.056 | +0.2 | 4.044e-03 | 4.116e-03 |
| M=0.1 matched | 20 | 1.20002 | 4.2e-04 | +0.001 | +0.0 | -0.39969 | 6.9e-04 | +0.078 | +0.5 | 4.123e-03 | 4.116e-03 |
| M=0.1 matched | 50 | 1.19972 | 2.7e-04 | -0.023 | -1.0 | -0.39931 | 4.5e-04 | +0.173 | +1.5 | 4.111e-03 | 4.116e-03 |
| M=0.1 matched | 100 | 1.19982 | 1.9e-04 | -0.015 | -0.9 | -0.39943 | 3.1e-04 | +0.142 | +1.8 | 4.103e-03 | 4.116e-03 |
| M=0.2 matched | 5 | 1.19977 | 8.4e-04 | -0.019 | -0.3 | -0.39859 | 1.3e-03 | +0.352 | +1.1 | 3.926e-03 | 3.993e-03 |
| M=0.2 matched | 20 | 1.19945 | 4.5e-04 | -0.046 | -1.2 | -0.39845 | 7.1e-04 | +0.388 | +2.2 | 4.011e-03 | 3.993e-03 |
| M=0.2 matched | 50 | 1.19929 | 2.9e-04 | -0.059 | -2.5 | -0.39836 | 4.6e-04 | +0.411 | +3.6 | 3.984e-03 | 3.993e-03 |
| M=0.2 matched | 100 | 1.19945 | 2.0e-04 | -0.046 | -2.8 | -0.39865 | 3.2e-04 | +0.338 | +4.3 | 3.973e-03 | 3.993e-03 |
| M=0.3 matched | 5 | 1.19926 | 8.7e-04 | -0.062 | -0.9 | -0.39715 | 1.3e-03 | +0.711 | +2.1 | 3.860e-03 | 3.890e-03 |
| M=0.3 matched | 20 | 1.19931 | 4.6e-04 | -0.058 | -1.5 | -0.39773 | 7.0e-04 | +0.567 | +3.2 | 3.917e-03 | 3.890e-03 |
| M=0.3 matched | 50 | 1.19921 | 3.0e-04 | -0.066 | -2.6 | -0.39779 | 4.5e-04 | +0.553 | +4.9 | 3.901e-03 | 3.890e-03 |
| M=0.3 matched | 100 | 1.19918 | 2.0e-04 | -0.068 | -4.0 | -0.39779 | 3.1e-04 | +0.552 | +7.1 | 3.878e-03 | 3.890e-03 |

### Mach sweep, matched filter, t = 20

From `parameter_ekf/sweep_mach/mach_sweep.md` (numbers: `studies/sweep_mach`).

| case | a(20) | b(20) | a err % | b err % | sigma_a | sigma_b | innov RMS (last unit) | noise sigma |
|---|---|---|---|---|---|---|---|---|
| M=0 | 1.20039 | -0.40026 | +0.032 | -0.065 | 3.08e-04 | 5.23e-04 | 3.498e-03 | 3.589e-03 |
| M=0.1 | 1.19999 | -0.39961 | -0.001 | +0.098 | 3.37e-04 | 5.57e-04 | 3.375e-03 | 3.455e-03 |
| M=0.2 | 1.19947 | -0.39847 | -0.044 | +0.383 | 3.59e-04 | 5.72e-04 | 3.289e-03 | 3.353e-03 |
| M=0.3 | 1.19932 | -0.39775 | -0.057 | +0.562 | 3.70e-04 | 5.63e-04 | 3.215e-03 | 3.271e-03 |

### Mic-count sweep, matched filter, M = 0, t = 20

From `parameter_ekf/sweep_mics/mic_sweep.md` (numbers: `studies/sweep_mics`).

| case | a(20) | b(20) | a err % | b err % | sigma_a | sigma_b | innov RMS (last unit) | noise sigma |
|---|---|---|---|---|---|---|---|---|
| 10 mics | 1.20039 | -0.40026 | +0.032 | -0.065 | 3.08e-04 | 5.23e-04 | 3.498e-03 | 3.589e-03 |
| 5 mics | 1.20054 | -0.40039 | +0.045 | -0.097 | 4.52e-04 | 7.65e-04 | 3.209e-03 | 3.589e-03 |
| 3 mics | 1.20000 | -0.39969 | +0.000 | +0.078 | 5.74e-04 | 9.59e-04 | 3.399e-03 | 3.589e-03 |

### Ablation: Q on (a, b) against the assimilation interval, t = 20

From `parameter_ekf/ablation_Q/ablation.md` (numbers: `studies/ablation_Q`).

| run | a(20) | b(20) | err_a % | err_b % | innov RMS / sigma | wall time | stable |
|---|---|---|---|---|---|---|---|
| A  0.01 / Q=0 (baseline) | 1.20032 | -0.40071 | +0.027 | -0.177 | 1.00 | 26 s | Y |
| B  every step / Q=0 | 1.20011 | -0.40027 | +0.009 | -0.067 | 1.00 | 50 s | Y |
| C  0.01 / Q=5e-6 | 1.20124 | -0.40151 | +0.103 | -0.376 | 1.00 | 25 s | Y |
| D  every step / Q=5e-6 | 1.19927 | -0.39914 | -0.060 | +0.215 | 1.00 | 49 s | Y |
| C2 0.01 / Q=0.5 (Victor Q) | 1.25708 | -0.46464 | +4.757 | -16.161 | 1.13 | 25 s | N |
| D2 every step / Q=0.5 (Victor-like) | 1.34972 | -0.49555 | +12.477 | -23.887 | 1.05 | 49 s | N |

A updates 2000 interval 0.01000 sd_a 3.08e-04 sd_b 5.22e-04 a range last unit [1.2003, 1.2004] b range [-0.4008, -0.4007]
B updates 6000 interval 0.00333 sd_a 1.78e-04 sd_b 3.01e-04 a range last unit [1.2001, 1.2002] b range [-0.4004, -0.4003]
C updates 2000 interval 0.01000 sd_a 1.87e-03 sd_b 2.39e-03 a range last unit [1.1999, 1.2022] b range [-0.4041, -0.4008]
D updates 6000 interval 0.00333 sd_a 1.61e-03 sd_b 1.95e-03 a range last unit [1.1988, 1.2007] b range [-0.4003, -0.3984]
C2 updates 2000 interval 0.01000 sd_a 1.31e-01 sd_b 1.33e-01 a range last unit [1.1265, 1.4059] b range [-0.5707, -0.3152]
D2 updates 6000 interval 0.00333 sd_a 1.10e-01 sd_b 1.10e-01 a range last unit [1.1078, 1.3516] b range [-0.5263, -0.2319]

### Stage 2B: ESN bias model, 4 and 20 training ducts, t = 100

From `bias_aware_ekf/bias_stage2b_esn/n20/stage2b_n20_tables.md` (numbers: `studies/stage2b`).

| truth M | filter | a(100) | a err % | a err/σ | b(100) | b err % | b err/σ | innov / noise σ | max|b_f| | max|J| |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | bias off | 1.3433 | +11.95 | +771 | -0.5527 | -38.17 | -504 | 2.76 | – | – |
| 0.1 | ESN on, 4 ducts | 1.2293 | +2.44 | +653 | -0.4404 | -10.10 | -539 | 1.15 | 0.143 | 4.25 |
| 0.1 | ESN on, 20 ducts | 1.2085 | +0.71 | +110 | -0.4160 | -4.01 | -125 | 1.12 | 0.154 | 1.31 |
| 0.1 | matched control | 1.1998 | -0.01 | -1 | -0.3994 | +0.14 | +2 | 1.00 | – | – |
| 0.2 | bias off | 1.4964 | +24.70 | +1357 | -0.6656 | -66.40 | -760 | 4.26 | – | – |
| 0.2 | ESN on, 4 ducts | 1.2924 | +7.70 | +1066 | -0.5367 | -34.19 | -960 | 2.00 | 0.251 | 1.04 |
| 0.2 | ESN on, 20 ducts | 1.2373 | +3.11 | +470 | -0.4268 | -6.70 | -199 | 1.98 | 0.240 | 1.67 |
| 0.2 | matched control | 1.1995 | -0.05 | -3 | -0.3986 | +0.34 | +4 | 1.00 | – | – |
| 0.3 | bias off | 1.5778 | +31.49 | +1394 | -0.6230 | -55.74 | -506 | 5.09 | – | – |
| 0.3 | ESN on, 4 ducts | 1.3556 | +12.96 | +1429 | -0.5978 | -49.45 | -1108 | 3.72 | 0.308 | 1.11 |
| 0.3 | ESN on, 20 ducts | 1.2198 | +1.65 | +320 | -0.2988 | +25.30 | +891 | 4.20 | 0.232 | 2.37 |
| 0.3 | matched control | 1.1992 | -0.07 | -4 | -0.3978 | +0.55 | +7 | 1.00 | – | – |

| truth M | a gap closed: 4 → 20 ducts | b gap closed: 4 → 20 ducts | innov ratio: off → on (4) → on (20) → control |
|---|---|---|---|
| 0.1 | 79% → 94% | 73% → 89% | 2.76 → 1.15 → 1.12 → 1.00 |
| 0.2 | 69% → 87% | 48% → 89% | 4.26 → 2.00 → 1.98 → 1.00 |
| 0.3 | 59% → 95% | 11% → 144% | 5.09 → 3.72 → 4.20 → 1.00 |

0.1 t=5 a=1.2233 b=-0.4356 q=1.27; t=20 a=1.2157 b=-0.4265 q=1.37; t=50 a=1.2115 b=-0.4203 q=1.09; t=100 a=1.2085 b=-0.4160 q=1.12;
0.2 t=5 a=1.2355 b=-0.4039 q=4.34; t=20 a=1.2388 b=-0.4194 q=3.34; t=50 a=1.2374 b=-0.4222 q=2.22; t=100 a=1.2373 b=-0.4268 q=1.98;
0.3 t=5 a=1.2028 b=-0.2436 q=8.58; t=20 a=1.2093 b=-0.2654 q=6.20; t=50 a=1.2142 b=-0.2802 q=4.68; t=100 a=1.2198 b=-0.2988 q=4.20;

### Stage 2B, 4 training ducts only

From `bias_aware_ekf/bias_stage2b_esn/n4/stage2b_tables.md` (numbers: `studies/stage2b`).

| truth M | filter | a(100) | a err % | a err/σ | b(100) | b err % | b err/σ | innov RMS / noise σ | max|b_f| | max|J| |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | M=0, bias off | 1.3433 | +11.95 | +771 | -0.5527 | -38.17 | -504 | 2.76 | – | – |
| 0.1 | M=0, ESN bias on | 1.2293 | +2.44 | +653 | -0.4404 | -10.10 | -539 | 1.15 | 0.143 | 4.25 |
| 0.1 | matched control | 1.1998 | -0.01 | -1 | -0.3994 | +0.14 | +2 | 1.00 | – | – |
| 0.2 | M=0, bias off | 1.4964 | +24.70 | +1357 | -0.6656 | -66.40 | -760 | 4.26 | – | – |
| 0.2 | M=0, ESN bias on | 1.2924 | +7.70 | +1066 | -0.5367 | -34.19 | -960 | 2.00 | 0.251 | 1.04 |
| 0.2 | matched control | 1.1995 | -0.05 | -3 | -0.3986 | +0.34 | +4 | 1.00 | – | – |
| 0.3 | M=0, bias off | 1.5778 | +31.49 | +1394 | -0.6230 | -55.74 | -506 | 5.09 | – | – |
| 0.3 | M=0, ESN bias on | 1.3556 | +12.96 | +1429 | -0.5978 | -49.45 | -1108 | 3.72 | 0.308 | 1.11 |
| 0.3 | matched control | 1.1992 | -0.07 | -4 | -0.3978 | +0.55 | +7 | 1.00 | – | – |

| truth M | a: off → on → control | b: off → on → control | gap closed a | gap closed b | innov ratio off → on → control |
|---|---|---|---|---|---|
| 0.1 | 1.3433 → 1.2293 → 1.1998 | -0.5527 → -0.4404 → -0.3994 | 79% | 73% | 2.76 → 1.15 → 1.00 |
| 0.2 | 1.4964 → 1.2924 → 1.1995 | -0.6656 → -0.5367 → -0.3986 | 69% | 48% | 4.26 → 2.00 → 1.00 |
| 0.3 | 1.5778 → 1.3556 → 1.1992 | -0.6230 → -0.5978 → -0.3978 | 59% | 11% | 5.09 → 3.72 → 1.00 |

0.1 [(5.0, 1.2356, -0.4421, 1.91), (20.0, 1.2331, -0.4427, 1.6), (50.0, 1.2311, -0.4415, 1.25), (100.0, 1.2293, -0.4404, 1.15)] {'esn': 'results/bias_esn/esn_M0.1.npz', 'n_wash': 50, 'steps': 10000, 'max_abs_bf': 0.14287620950384453, 'max_abs_J': 4.250106329237209, 'bf_rms_last_unit': 0.020234433866602414}
0.2 [(5.0, 1.2844, -0.5036, 4.05), (20.0, 1.2912, -0.5247, 3.16), (50.0, 1.2928, -0.5331, 2.0), (100.0, 1.2924, -0.5367, 2.0)] {'esn': 'results/bias_esn/esn_M0.2.npz', 'n_wash': 50, 'steps': 10000, 'max_abs_bf': 0.25075265195798413, 'max_abs_J': 1.0437206459076003, 'bf_rms_last_unit': 0.0351379888600859}
0.3 [(5.0, 1.3034, -0.4682, 7.8), (20.0, 1.3291, -0.5294, 6.11), (50.0, 1.3453, -0.5701, 4.01), (100.0, 1.3556, -0.5978, 3.72)] {'esn': 'results/bias_esn/esn_M0.3.npz', 'n_wash': 50, 'steps': 10000, 'max_abs_bf': 0.30799691653745653, 'max_abs_J': 1.1066851159966886, 'bf_rms_last_unit': 0.043982963478124734}

### ESN selection on the held-out duct, 4 / 12 / 20 training ducts

From `bias_aware_ekf/bias_esn_training/n20/val_vs_ducts.md` (numbers: `models/esn_n20_*`).

| M | ducts | ρ | σ_in | tikh | teacher-forced val NMSE | closed-loop val innov/noise (bias off → on) | val a err % (off → on) | val b err % (off → on) | diverged |
|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 4 | 0.9 | 0.001 | 1e-06 | 0.0572 | 4.20 → 1.61 | +13.9 → +4.1 | -30.9 → -12.2 | 6/72 |
| 0.1 | 12 | 0.99 | 0.0001 | 1e-06 | 0.0492 | 4.20 → 1.51 | +13.9 → +3.3 | -30.9 → -10.8 | 6/72 |
| 0.1 | 20 | 0.99 | 0.0001 | 1e-06 | 0.0372 | 4.20 → 1.30 | +13.9 → +1.8 | -30.9 → -6.9 | 5/72 |
| 0.2 | 4 | 0.9 | 0.01 | 0.01 | 0.0526 | 6.10 → 3.42 | +21.9 → +9.9 | -26.6 → -32.3 | 4/72 |
| 0.2 | 12 | 0.99 | 0.01 | 0.01 | 0.0289 | 6.10 → 1.98 | +21.9 → +6.5 | -26.6 → -25.2 | 3/72 |
| 0.2 | 20 | 0.99 | 0.01 | 0.01 | 0.0192 | 6.10 → 1.76 | +21.9 → +5.0 | -26.6 → -19.4 | 2/72 |
| 0.3 | 4 | 0.99 | 0.01 | 0.01 | 0.0783 | 6.40 → 3.89 | +30.8 → +15.1 | -28.5 → -62.2 | 7/72 |
| 0.3 | 12 | 0.99 | 0.001 | 0.0001 | 0.0438 | 6.40 → 3.08 | +30.8 → +10.9 | -28.5 → -48.8 | 6/72 |
| 0.3 | 20 | 0.9 | 0.0001 | 1e-06 | 0.0336 | 6.40 → 2.93 | +30.8 → +7.9 | -28.5 → -32.1 | 6/72 |

### Bandwidth sweep (24 configurations, 3 seeds each)

Numbers: `studies/bandwidth_sweep`.

#### The records (T = 20; `references/README.md`, Bandwidth-sweep family)

| He_cut | key | rms | crest factor | He 90 % (Welch) | He 99 % (Welch) |
|---|---|---|---|---|---|
| 0.3 | `bw_he0.3_s2026_r0.2` | 0.026074 | 3.95 | 0.3 | 0.4 |
| 0.5 | `bw_he0.5_s2026_r0.2` | 0.026074 | 3.44 | 0.5 | 0.7 |
| 0.64 | `bw_he0.64_s2026_r0.2` | 0.026074 | 2.59 | 0.6 | 0.7 |
| 1 | `bw_he1_s2026_r0.2` | 0.026074 | 2.51 | 0.9 | 1.2 |
| 1.5 | `bw_he1.5_s2026_r0.2` | 0.026074 | 3.01 | 1.3 | 1.8 |
| 2.33 | `bw_he2.33_s2026_r0.2` | 0.026074 | 2.57 | 2.1 | 2.7 |

#### Prior (1, 0), bias off (medians over seeds 0, 1, 2; [min, max])

| He_cut | diverged | MSE(a,b) | σ_b | σ_a | a | b | (b − b_true) / σ_b | innovation / σ |
|---|---|---|---|---|---|---|---|---|
| 0.3 | 0 of 3 | 8.488e-03 [6.774e-03, 1.009e-02] | 5.84e-04 | 3.00e-04 | 1.3250 | -0.4368 | -63 | 2.17 |
| 0.5 | 0 of 3 | 8.462e-03 [7.489e-03, 1.021e-02] | 5.63e-04 | 3.10e-04 | 1.3249 | -0.4363 | -65 | 2.95 |
| 0.64 | 0 of 3 | 9.641e-03 [9.319e-03, 1.126e-02] | 5.09e-04 | 2.91e-04 | 1.3296 | -0.4499 | -98 | 3.89 |
| 1 | 0 of 3 | 2.102e-02 [2.064e-02, 2.305e-02] | 6.41e-04 | 3.95e-04 | 1.3687 | -0.5165 | -182 | 3.60 |
| 1.5 | 0 of 3 | 3.162e-02 [3.140e-02, 3.257e-02] | 6.56e-04 | 4.04e-04 | 1.3930 | -0.5612 | -246 | 4.15 |
| 2.33 | 0 of 3 | 5.449e-02 [5.352e-02, 5.471e-02] | 5.46e-04 | 3.38e-04 | 1.4313 | -0.6356 | -432 | 6.89 |

#### Prior (1, 0), bias on (medians over seeds 0, 1, 2; [min, max])

| He_cut | diverged | MSE(a,b) | σ_b | σ_a | a | b | (b − b_true) / σ_b | innovation / σ |
|---|---|---|---|---|---|---|---|---|
| 0.3 | 0 of 3 | 5.620e-03 [4.365e-03, 7.698e-03] | 3.50e-04 | 2.25e-04 | 1.2354 | -0.4999 | -286 | 1.09 |
| 0.5 | 0 of 3 | 8.259e-03 [6.171e-03, 1.123e-02] | 2.68e-04 | 1.75e-04 | 1.2443 | -0.5207 | -450 | 1.45 |
| 0.64 | 0 of 3 | 1.174e-02 [9.211e-03, 1.610e-02] | 2.06e-04 | 1.35e-04 | 1.2452 | -0.5464 | -711 | 2.32 |
| 1 | 0 of 3 | 5.344e-03 [4.439e-03, 8.587e-03] | 2.49e-04 | 1.57e-04 | 1.2412 | -0.4948 | -380 | 1.37 |
| 1.5 | 0 of 3 | 3.092e-03 [2.747e-03, 3.100e-03] | 2.60e-04 | 1.59e-04 | 1.2402 | -0.4669 | -258 | 1.50 |
| 2.33 | 0 of 3 | 2.365e-03 [2.003e-03, 2.478e-03] | 2.16e-04 | 1.29e-04 | 1.2430 | -0.4536 | -248 | 2.90 |

#### Prior (4, -2), bias off (medians over seeds 0, 1, 2; [min, max])

| He_cut | diverged | MSE(a,b) | σ_b | σ_a | a | b | (b − b_true) / σ_b | innovation / σ |
|---|---|---|---|---|---|---|---|---|
| 0.3 | 3 of 3 | — | — | — | — | — | — | — |
| 0.5 | 3 of 3 | — | — | — | — | — | — | — |
| 0.64 | 3 of 3 | — | — | — | — | — | — | — |
| 1 | 3 of 3 | — | — | — | — | — | — | — |
| 1.5 | 3 of 3 | — | — | — | — | — | — | — |
| 2.33 | 0 of 3 | 6.781e-01 [4.736e-02, 3.106e+00] | 1.26e-03 | 5.48e-04 | 1.1257 | 0.7622 | 815 | 12.12 |

#### Prior (4, -2), bias on (medians over seeds 0, 1, 2; [min, max])

| He_cut | diverged | MSE(a,b) | σ_b | σ_a | a | b | (b − b_true) / σ_b | innovation / σ |
|---|---|---|---|---|---|---|---|---|
| 0.3 | 3 of 3 | — | — | — | — | — | — | — |
| 0.5 | 3 of 3 | — | — | — | — | — | — | — |
| 0.64 | 3 of 3 | — | — | — | — | — | — | — |
| 1 | 3 of 3 | — | — | — | — | — | — | — |
| 1.5 | 3 of 3 | — | — | — | — | — | — | — |
| 2.33 | 0 of 3 | 1.743e+00 [3.837e-01, 6.458e+00] | 1.11e-03 | 3.73e-04 | 0.8743 | 1.4373 | 1713 | 12.49 |

Diverged runs (c(x) < 0 after an analysis; `diverged.json`):

| run | seed | forecast to t | a | b |
|---|---|---|---|---|
| `He0.3_prior4_-2_off` | 0 | 0.107 | 1.433 | -1.985 |
| `He0.3_prior4_-2_off` | 1 | 0.107 | 1.556 | -1.977 |
| `He0.3_prior4_-2_off` | 2 | 0.107 | 1.505 | -1.998 |
| `He0.5_prior4_-2_off` | 0 | 0.098 | 1.979 | -2.009 |
| `He0.5_prior4_-2_off` | 1 | 0.107 | 1.145 | -1.976 |
| `He0.5_prior4_-2_off` | 2 | 0.107 | 1.088 | -1.997 |
| `He0.64_prior4_-2_off` | 0 | 0.098 | 1.735 | -2.012 |
| `He0.64_prior4_-2_off` | 1 | 0.107 | 0.951 | -1.976 |
| `He0.64_prior4_-2_off` | 2 | 0.107 | 0.888 | -1.996 |
| `He1_prior4_-2_off` | 0 | 0.107 | 1.758 | -1.967 |
| `He1_prior4_-2_off` | 1 | 0.107 | 1.952 | -1.961 |
| `He1_prior4_-2_off` | 2 | 0.107 | 1.902 | -1.985 |
| `He1.5_prior4_-2_off` | 0 | 0.116 | 1.624 | -1.903 |
| `He1.5_prior4_-2_off` | 1 | 0.116 | 1.853 | -1.896 |
| `He1.5_prior4_-2_off` | 2 | 0.124 | 1.443 | -1.795 |
| `He0.3_prior4_-2_on` | 0 | 0.107 | 1.433 | -1.985 |
| `He0.3_prior4_-2_on` | 1 | 0.107 | 1.556 | -1.977 |
| `He0.3_prior4_-2_on` | 2 | 0.107 | 1.505 | -1.998 |
| `He0.5_prior4_-2_on` | 0 | 0.098 | 1.979 | -2.009 |
| `He0.5_prior4_-2_on` | 1 | 0.107 | 1.145 | -1.976 |
| `He0.5_prior4_-2_on` | 2 | 0.107 | 1.088 | -1.997 |
| `He0.64_prior4_-2_on` | 0 | 0.098 | 1.735 | -2.012 |
| `He0.64_prior4_-2_on` | 1 | 0.107 | 0.951 | -1.976 |
| `He0.64_prior4_-2_on` | 2 | 0.107 | 0.888 | -1.996 |
| `He1_prior4_-2_on` | 0 | 0.107 | 1.758 | -1.967 |
| `He1_prior4_-2_on` | 1 | 0.107 | 1.952 | -1.961 |
| `He1_prior4_-2_on` | 2 | 0.107 | 1.902 | -1.985 |
| `He1.5_prior4_-2_on` | 0 | 0.116 | 1.624 | -1.903 |
| `He1.5_prior4_-2_on` | 1 | 0.116 | 1.853 | -1.896 |
| `He1.5_prior4_-2_on` | 2 | 0.124 | 1.443 | -1.795 |
