# validation/: does this code reproduce published predecessor work?

The index a referee reads first. One row per claim. Published values and their page
citations are in `REFERENCE_VALUES.md`; the same numbers as LaTeX macros are in
`report/generated/numbers.tex`. Every folder has a `PROVENANCE.json` (git SHA, command,
time, versions). `01-03` were regenerated on this branch by `run_all.py` at `58c0800` and
match the pre-reorg reports to better than 10⁻⁹ relative, key by key.

[J] = Yao et al., SSRN 5847090. [V] = Barrero, master's thesis, TUM 2026.

Verdicts: **reproduced** (agrees within the stated tolerance), **better** / **worse**
(this repo's number is better / worse on the same quantity), **unreproducible** (the
reference cannot be re-run from what exists), **not reproduced** (re-run here, disagrees,
cause not established), **NOT MEASURED**.

## Solver

| claim | our value | reference value | source of reference | our file | verdict |
|---|---|---|---|---|---|
| collapses to Junting's case (c = 1, M = 0) | rel. RMS p 1.35·10⁻¹⁵ (anechoic), 1.49·10⁻¹⁵ (orifice), same time grid | exact (same SBP(4,2)-SAT-RK4 scheme) | `src/junting_reference.py` | `03_solver_self_verification/collapse/collapse.json` | reproduced (round-off) |
| … and against the analytical travelling wave | rel. RMS 2.29·10⁻³ | 0 (exact solution) | analytic | `03_solver_self_verification/v3_verification_report.json` `A_collapse` | reproduced (discretisation error) |
| collapses to Victor's case (M = 0) | mean flow exactly 0 at M = 0; head-to-head with his scheme, T = 20, corrected forcing: correlation 0.977 | his FD6 + Euler solution | `src/victor_reference.py`, [V] §6.1 | `03_.../v3_verification_report.json`; `02_solver_vs_victor/victor_comparison_report.json` `C_headtohead` | reproduced (his equations; his scheme differs, so not to round-off) |
| convergence order | 3.06 (Junting case, nx 51 → 401); 3.05 / 3.10 with uniform / varying mean flow | ≈ 3 by design (SBP(4,2)) | design order | `01_solver_vs_junting/junting_comparison_report.json`; `03_.../v3_verification_report.json` | reproduced |
| outlet reflection vs analytic orifice model, Junting's case | 1.29 % mean relative complex error, coherence 0.997 | [J] eq. (28) model | [J] Table 1, p. 17 | `01_.../junting_comparison_report.json` `reflection_vs_model` | reproduced |
| outlet reflection vs analytic orifice model, Victor's case | 1.62 %, coherence 0.996 | [J] eq. (28) model, his c(x) and forcing | [V] §6.3.1 | `02_.../victor_comparison_report.json` `B_reflection` | reproduced |
| anechoic outlet residual reflection | mean \|R\| 3.3·10⁻¹⁷ (c = 1); 1.1·10⁻⁴ (c(x), M = 0.2) | 0 | — | `01_...` `R_anechoic`; `03_.../main_new_case/main_new_case_report.json` | reproduced |
| Victor's scheme is unstable on its own | max growth +0.19327 (22 of 103 modes), SAT inlet +0.19336, ×47.7 at t = 20 | +0.19327 / +0.19336 | WHY_VICTOR_BAEKF_FAILS.pdf §6 | `04_victor_scheme_stability/stability.json` | reproduced; this solver −0.260 (M = 0), −0.285 (M = 0.15), no unstable mode |

## Filter: Victor's §6.3 mismatch case on this filter

**Corrected 2026-10-12.** His published §6.3 values are a parameter MSE,
½[(a − 1.2)² + (b + 0.4)²], not an MSE over c(x) (`../references/victor_extracted/PROSE_VS_CODE_DIFF.md`
#1). The runs in `05` use his thesis *prose* settings and prior (1, 0), which are not what his
code ran; they are kept as filed and superseded by the per-filter comparison of the
restructure. Full tables: `05_filter_vs_victor_published/COMPARISON.md`.

| claim | our value (his metric) | reference value | source of reference | our file | verdict |
|---|---|---|---|---|---|
| EKF at t = 20, no bias model, Q = 0 | 6.39·10⁻² | 6.029·10⁻⁴ | [V] §6.3.3, p. 71; metric: his `comparison` cell 16 | `05_.../summary.json` run A | **worse** (106×) |
| prose Q_c alone reproduces his EKF (run B) | diverges, c(x) < 0 at t = 1.21 | 6.029·10⁻⁴ | [V] §6.3.3 | run B, `diverged.json` | **not reproduced**; his EKF code used Q = 2.5·10⁻¹¹/step, not the prose value |
| prose covariance set (P₀, R, Qx, Q_c) | 5.1·10⁻³; 4.9–5.9·10⁻³ over 6 seeds | 6.029·10⁻⁴ | [V] §6.3.3 | runs H + seeds | **worse** (8.5×); neither of his filters used these values |
| bias-off with state noise 0.5/unit time (his BaEKF's Q) | 4.97·10⁻⁴; 4.8–5.4·10⁻⁴ over 6 seeds | 5.677·10⁻⁴ | [V] §6.3.3 | runs G + seeds | **better** (0.88×), at σ_a = 0.10 |
| BaEKF (ESN), Q = 0 | 1.12·10⁻³; 0.87–1.46·10⁻³ over 6 seeds (ESN live) | 5.677·10⁻⁴ | [V] §6.3.3 | run C + seeds | **worse** (1.98×). The earlier verdict "better" compared MSE over c(x) against his parameter MSE and is withdrawn |
| his EKF/BaEKF gap is due to the bias dynamics | update is the EKF term for term when b ≡ J ≡ 0, Q_b and γ included; but his two runs differed in Q, P₀, R, noise, mics and forecast forcing | "solely attributable to … the learned bias dynamics" | [V] §6.3.2, p. 66 | `05_.../COMPARISON.md`; PROSE_VS_CODE_DIFF #2–#6 | not supported: the bias term is inert, other differences are not |
| his §6.3 runs themselves | field data absent, `output/` folders empty; scalar results and a/b logs recovered from notebook outputs | — | — | `../references/victor_extracted/` | **unreproducible** (fields); scalars recovered |

## Bias model and MMM

| claim | our value | reference value | source of reference | our file | verdict |
|---|---|---|---|---|---|
| ESN predicts the bias at x = 0.12 (Fig. 6.23) | teacher-forced, held-out duct: NMSE 0.130 / 0.113 / 0.108 / 0.283, corr 0.95 / 0.97 / 0.98 / 0.86 (M = 0.1 / 0.15 / 0.2 / 0.3) | "accurately predicts the bias over time" (qualitative) | [V] §6.2, p. 59 | `06_bias_openloop_fig623/openloop.json`, `FINDING.md` | reproduced (open loop); his in-filter bias is ≡ 0, ours live in every run (`src/bias_esn.py::assert_bias_live`) |
| MMM 10-mic R error, Junting's duct | 21.0 % (full field 1.29 %) | 21 % | v1–v3 READMEs | `07_mmm_cross_check/mmm_cross_check.json` case J | reproduced |
| MMM R error, Victor's duct, 10 / 5 / 3 mics | 51.5 / 48.1 / 48.1 % (full field 1.62 %) | 51.5 / 48.1 / 48.1 % | `archive/TUESDAY_22-09.md` Phase 2 | `07_...` case V | reproduced; with the row above, the 21 % vs 48–51 % "contradiction" is two ducts |
| MMM field accuracy η, Junting's case | p 90.2 / 89.9 %, u 87.8 / 77.3 % (no noise / 10 dB) | p 88.07 / 15.18 %, u 17.44 / 15.84 % | [J] Table 2, p. 38 | `07_...` case J | **not reproduced** (p without noise agrees within 2.1 points; the rest is far higher here; cause untested, see `07_.../FINDING.md`) |
| MSE_c / a, b error of MMM | not defined (MMM takes c as a given constant) | — | — | `07_.../FINDING.md` | — |
| Junting's EKF and PINN field accuracies | the EKF here does not log fields at every step; PINN out of scope | EKF 97.39–91.84 %, PINN 93.61–49.27 % | [J] Table 2 | — | **NOT MEASURED** |
| Victor §6.1 non-convective EKF, MSE_c = 7.376·10⁻⁸ | closest analogue: Stage 1, same grid, t = 20, MSE_c = 4.48·10⁻⁸ (impedance not estimated, T = 20 not 50) | 7.376·10⁻⁸ | [V] §6.1.3, p. 46 | `results/stage1_baseline/t20` | NOT MEASURED (not the same case) |

## Drivers

| folder | driver |
|---|---|
| `01_solver_vs_junting` | `scripts/validation/compare_junting_reference.py` (via `run_all.py`) |
| `02_solver_vs_victor` | `compare_victor_reference.py`; `field_plots/` from `compare_field_plots.py` |
| `03_solver_self_verification` | `run_v3_verification.py`; `main_new_case/` from `run_main_new_case.py`; `collapse/` from `solver_collapse.py` |
| `04_victor_scheme_stability` | `victor_scheme_stability.py` |
| `05_filter_vs_victor_published` | `scripts/production/run_ekf.py` per run (commands in each `PROVENANCE.json`), `victor63_summary.py` |
| `06_bias_openloop_fig623` | `bias_openloop_check.py` |
| `07_mmm_cross_check` | `mmm_cross_check.py` |
| `logs/` | `run_all.py` logs and its own `PROVENANCE.json` |
