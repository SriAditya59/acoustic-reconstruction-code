# comparisons_codes_all/: does this code reproduce published predecessor work?

The index a referee reads first. One row per claim. Published values and their page
citations are in `references/README.md` (section "Reference values"); the same numbers as
LaTeX macros are in `report/generated/numbers.tex`. Every result folder has a
`PROVENANCE.json` (git SHA, command, time, versions). This file was `validation/README.md`
(then `archive/old_validation/README.md`); rows unchanged, paths current, the §6.3
his-conditions rows added from `baekf_vs_victor/README.md`.

[J] = Yao et al., SSRN 5847090. [V] = Barrero, master's thesis, TUM 2026.

Verdicts: **reproduced** (agrees within the stated tolerance), **better** / **worse**
(this repo's number is better / worse on the same quantity), **unreproducible** (the
reference cannot be re-run from what exists), **not reproduced** (re-run here, disagrees,
cause not established), **NOT MEASURED**.

## The five comparisons

Code here, results in `results_all/<same name>/`, write-up in each folder's `README.md`.

| folder | compares | headline |
|---|---|---|
| `solver_vs_junting/` | our solver against Junting's SBP-SAT scheme | collapse to her case at round-off (1.35·10⁻¹⁵); reflection 1.29 %; forcing **synthetic-equivalent** (her record was never handed over) |
| `solver_vs_victor/` | our solver against Victor's FD6 + Euler scheme | reflection 1.62 %; head-to-head correlation 0.977; his operator unstable (+0.19327) |
| `ekf_vs_victor/` | our EKF on his §6.3 EKF conditions | 9.0·10⁻³ from our prior, 3.44 from his (his 6.029·10⁻⁴) |
| `baekf_vs_victor/` | our BaEKF on his §6.3 BaEKF conditions, his forcing and prior; his code on our data | **does not beat** his 5.677·10⁻⁴; defence ledger D1–D9 |
| `mmm_cross_check/` | the Multi-Microphone Method on four ducts | 21 % and 51.5 % are both right, on different ducts |

His thesis against his code: `references/README.md`, section "Victor's thesis prose vs the
code that produced it" (his §6.3 "MSE_c" is a parameter MSE; his two filters used different
covariances, data and mics).

## Solver

| claim | our value | reference value | source of reference | our file | verdict |
|---|---|---|---|---|---|
| collapses to Junting's case (c = 1, M = 0) | rel. RMS p 1.35·10⁻¹⁵ (anechoic), 1.49·10⁻¹⁵ (orifice), same time grid | exact (same SBP(4,2)-SAT-RK4 scheme) | `solver_vs_junting/junting_reference.py` | `results_all/solver_vs_junting/collapse/collapse.json` | reproduced (round-off) |
| … and against the analytical travelling wave | rel. RMS 2.29·10⁻³ | 0 (exact solution) | analytic | `results_all/new_solver/self_verification/v3_verification_report.json` `A_collapse` | reproduced (discretisation error) |
| collapses to Victor's case (M = 0) | mean flow exactly 0 at M = 0; head-to-head with his scheme, T = 20, corrected forcing: correlation 0.977 | his FD6 + Euler solution | `solver_vs_victor/victor_reference.py`, [V] §6.1 | `results_all/new_solver/self_verification/v3_verification_report.json`; `results_all/solver_vs_victor/victor_case/victor_comparison_report.json` `C_headtohead` | reproduced (his equations; his scheme differs, so not to round-off) |
| convergence order | 3.06 (Junting case, nx 51 → 401); 3.05 / 3.10 with uniform / varying mean flow | ≈ 3 by design (SBP(4,2)) | design order | `results_all/solver_vs_junting/junting_case/junting_comparison_report.json`; `results_all/new_solver/self_verification/v3_verification_report.json` | reproduced |
| outlet reflection vs analytic orifice model, Junting's case | 1.29 % mean relative complex error, coherence 0.997 | [J] eq. (28) model | [J] Table 1, p. 17 | `results_all/solver_vs_junting/junting_case/junting_comparison_report.json` `reflection_vs_model` | reproduced |
| outlet reflection vs analytic orifice model, Victor's case | 1.62 %, coherence 0.996 | [J] eq. (28) model, his c(x) and forcing | [V] §6.3.1 | `results_all/solver_vs_victor/victor_case/victor_comparison_report.json` `B_reflection` | reproduced |
| anechoic outlet residual reflection | mean \|R\| 3.3·10⁻¹⁷ (c = 1); 1.1·10⁻⁴ (c(x), M = 0.2) | 0 | — | `results_all/solver_vs_junting/junting_case/…` `R_anechoic`; `results_all/new_solver/self_verification/main_new_case/main_new_case_report.json` | reproduced |
| Victor's scheme is unstable on its own | max growth +0.19327 (22 of 103 modes), SAT inlet +0.19336, ×47.7 at t = 20 | +0.19327 / +0.19336 | WHY_VICTOR_BAEKF_FAILS.pdf §6 | `results_all/solver_vs_victor/scheme_stability/stability.json` | reproduced; this solver −0.260 (M = 0), −0.285 (M = 0.15), no unstable mode |
| solver vs his scheme at M = 0.15 | — | — | — | — | **NOT MEASURED** (`solver_vs_victor/README.md`, last row) |

## Filter: Victor's §6.3 on his conditions, his forcing, his prior

His published §6.3 values are a parameter MSE, ½[(a − 1.2)² + (b + 0.4)²], not an MSE over
c(x). Medians over six noise seeds where seeded. Full tables: `baekf_vs_victor/README.md`.

| claim | our value (his metric) | reference value | source of reference | our file | verdict |
|---|---|---|---|---|---|
| EKF at t = 20, his EKF conditions | 9.0·10⁻³ (our prior); 3.44 (his prior); 0.40 (his prior and EKF covariances) | 6.029·10⁻⁴ | [V] §6.3.3, p. 71 | `results_all/ekf_vs_victor/` | **worse** (14.9× at best) |
| BaEKF at t = 20, his BaEKF conditions, his prior | our covariances, with or without ESN: 1 of 6 diverge, the rest end at b ≈ +1.8 … +3.2, his metric 1.96–6.53; his covariances + ESN: 11 of 12 diverge | 5.677·10⁻⁴ | [V] §6.3.3, p. 71 | `results_all/baekf_vs_victor/his_conditions/` | **worse** |
| BaEKF from our prior (1, 0), his BaEKF conditions | 1.37·10⁻² (ESN his record), 2.60·10⁻² (ESN broadband) | 5.677·10⁻⁴ | [V] §6.3.3 | same | **worse** (24×, 46×) |
| best of ours on his conditions: bias off | 9.5·10⁻³ (our prior), 1.04·10⁻² (his prior and BaEKF covariances) | 5.677·10⁻⁴ | [V] §6.3.3 | same | **worse** (17×, 18×) |
| the gap is explained by his narrowband record (He ≤ 0.64) | bandwidth sweep, bias off, prior (1, 0): MSE(a,b) 8.5·10⁻³ at He_cut 0.3, 9.6·10⁻³ at 0.64, 5.4·10⁻² at 2.33; σ_b 5–7·10⁻⁴ throughout; from (4, −2) all seeds diverge below 2.33 | 5.677·10⁻⁴ | our hypothesis, stated before the sweep | `results_all/new_baekf/bandwidth_sweep/` | **not supported**: MSE rises with bandwidth; the error is bias (63–432 σ_b), not missing information |
| his code on our solver's data | ends at a = −0.017, b = +0.032 (2.4 h run) | — | WHY_VICTOR_BAEKF_FAILS.pdf §2 | `results_all/baekf_vs_victor/victor_code_diagnostic/baekf_plugin/full_run_report.json` | (a, b) not identifiable as posed in his filter |

## Filter: Victor's §6.3 under his prose settings, our broadband forcing (earlier, superseded)

The runs in `results_all/baekf_vs_victor/prose_settings/` use his thesis *prose* settings and
prior (1, 0), which are not what his code ran; kept as filed. Full tables:
`baekf_vs_victor/README.md`, section "Earlier comparison".

| claim | our value (his metric) | reference value | source of reference | our file | verdict |
|---|---|---|---|---|---|
| EKF at t = 20, no bias model, Q = 0 | 6.39·10⁻² | 6.029·10⁻⁴ | [V] §6.3.3, p. 71; metric: his `comparison` cell 16 | `results_all/baekf_vs_victor/prose_settings/summary.json` run A | **worse** (106×) |
| prose Q_c alone reproduces his EKF (run B) | diverges, c(x) < 0 at t = 1.21 | 6.029·10⁻⁴ | [V] §6.3.3 | run B, `diverged.json` | **not reproduced**; his EKF code used Q = 2.5·10⁻¹¹/step, not the prose value |
| prose covariance set (P₀, R, Qx, Q_c) | 5.1·10⁻³; 4.9–5.9·10⁻³ over 6 seeds | 6.029·10⁻⁴ | [V] §6.3.3 | runs H + seeds | **worse** (8.5×); neither of his filters used these values |
| bias-off with state noise 0.5/unit time (his BaEKF's Q) | 4.97·10⁻⁴; 4.8–5.4·10⁻⁴ over 6 seeds | 5.677·10⁻⁴ | [V] §6.3.3 | runs G + seeds | **better** (0.88×), at σ_a = 0.10 |
| BaEKF (ESN), Q = 0 | 1.12·10⁻³; 0.87–1.46·10⁻³ over 6 seeds (ESN live) | 5.677·10⁻⁴ | [V] §6.3.3 | run C + seeds | **worse** (1.98×). The earlier verdict "better" compared MSE over c(x) against his parameter MSE and is withdrawn |
| his EKF/BaEKF gap is due to the bias dynamics | update is the EKF term for term when b ≡ J ≡ 0, Q_b and γ included; but his two runs differed in Q, P₀, R, noise, mics and forecast forcing | "solely attributable to … the learned bias dynamics" | [V] §6.3.2, p. 66 | `baekf_vs_victor/README.md`; `references/README.md`, prose vs code #2–#6 | not supported: the bias term is inert, other differences are not |
| his §6.3 runs themselves | field data absent, `output/` folders empty; scalar results and a/b logs recovered from notebook outputs | — | — | `references/victor_extracted/` | **unreproducible** (fields); scalars recovered |

## Bias model and MMM

| claim | our value | reference value | source of reference | our file | verdict |
|---|---|---|---|---|---|
| ESN predicts the bias at x = 0.12 (Fig. 6.23) | teacher-forced, held-out duct: NMSE 0.130 / 0.113 / 0.108 / 0.283, corr 0.95 / 0.97 / 0.98 / 0.86 (M = 0.1 / 0.15 / 0.2 / 0.3) | "accurately predicts the bias over time" (qualitative) | [V] §6.2, p. 59 | `results_all/baekf_vs_victor/openloop_fig623/openloop.json`; `baekf_vs_victor/README.md`, section "Open-loop bias check" | reproduced (open loop); his in-filter bias is ≡ 0, ours live in every run (`new_baekf/src/bias_esn.py::assert_bias_live`) |
| MMM 10-mic R error, Junting's duct | 21.0 % (full field 1.29 %) | 21 % | v1–v3 READMEs | `results_all/mmm_cross_check/mmm_cross_check/mmm_cross_check.json` case J | reproduced |
| MMM R error, Victor's duct, 10 / 5 / 3 mics | 51.5 / 48.1 / 48.1 % (full field 1.62 %) | 51.5 / 48.1 / 48.1 % | the 2026-09-22 note (`archive/TUESDAY_22-09.md`, in git at 4999fee; its output `results_all/baekf_vs_victor/victor_code_diagnostic/tuesday/phase2/mmm_benchmark.json`) | same, case V | reproduced; with the row above, the 21 % vs 48–51 % "contradiction" is two ducts |
| MMM field accuracy η, Junting's case | p 90.2 / 89.9 %, u 87.8 / 77.3 % (no noise / 10 dB) | p 88.07 / 15.18 %, u 17.44 / 15.84 % | [J] Table 2, p. 38 | same, case J | **not reproduced** (p without noise agrees within 2.1 points; the rest is far higher here; cause untested, see `mmm_cross_check/README.md`) |
| MSE_c / a, b error of MMM | not defined (MMM takes c as a given constant) | — | — | `mmm_cross_check/README.md` | — |
| Junting's EKF and PINN field accuracies | the EKF here does not log fields at every step; PINN out of scope | EKF 97.39–91.84 %, PINN 93.61–49.27 % | [J] Table 2 | — | **NOT MEASURED** |
| Victor §6.1 non-convective EKF, MSE_c = 7.376·10⁻⁸ | closest analogue: Stage 1, same grid, t = 20, MSE_c = 4.48·10⁻⁸ (impedance not estimated, T = 20 not 50) | 7.376·10⁻⁸ | [V] §6.1.3, p. 46 | `results_all/new_ekf/stage1_baseline/t20` | NOT MEASURED (not the same case) |

## Drivers

| results folder | driver (this folder unless stated) |
|---|---|
| `results_all/solver_vs_junting/junting_case` | `solver_vs_junting/compare_junting_reference.py` (via `new_solver/runs/run_all.py`) |
| `results_all/solver_vs_junting/collapse` | `solver_vs_junting/solver_collapse.py` |
| `results_all/solver_vs_victor/victor_case` | `solver_vs_victor/compare_victor_reference.py`; `field_plots/` from `compare_field_plots.py` |
| `results_all/solver_vs_victor/scheme_stability` | `solver_vs_victor/victor_scheme_stability.py` |
| `results_all/new_solver/self_verification` | `new_solver/runs/run_v3_verification.py`; `main_new_case/` from `run_main_new_case.py` |
| `results_all/ekf_vs_victor` | `ekf_vs_victor/run_his_conditions.py` |
| `results_all/baekf_vs_victor/his_conditions`, `level2`, `figures` | `baekf_vs_victor/run_his_conditions.py`, `his_conditions_summary.py`, `level2_trajectories.py`, `level3_figures.py` |
| `results_all/baekf_vs_victor/prose_settings` | `new_ekf/runs/run_ekf.py` / `new_baekf/runs/run_baekf.py` per run (commands in each `PROVENANCE.json`, under their old paths), `baekf_vs_victor/victor63_summary.py` |
| `results_all/baekf_vs_victor/openloop_fig623` | `baekf_vs_victor/bias_openloop_check.py` |
| `results_all/baekf_vs_victor/victor_code_diagnostic` | the pre-reorg scripts in `archive/scripts/` (see `baekf_vs_victor/README.md`) |
| `results_all/mmm_cross_check/mmm_cross_check` | `mmm_cross_check/mmm_cross_check.py` |
| `results_all/new_solver/run_all_logs` | `new_solver/runs/run_all.py` logs and its own `PROVENANCE.json` |
