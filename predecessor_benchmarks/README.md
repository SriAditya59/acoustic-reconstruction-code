# predecessor_benchmarks/: does this code reproduce published predecessor work?

The index a referee reads first, at the solver level. One row per claim. Published values and
their page citations are in `references/README.md` (section "Reference values"); every number
of ours is in `results/results.json` under the key given (the path its file had when it was
harvested) and, where the thesis quotes it, a macro in `report/generated/numbers.tex`.

[J] = Yao et al., SSRN 5847090. [V] = Barrero, master's thesis, TUM 2026.

Verdicts: **reproduced** (agrees within the stated tolerance), **not reproduced** (re-run here,
disagrees, cause not established), **NOT MEASURED**.

Victor's work enters only at the solver level. The filter-level comparison with his handed-over
code was closed on 2026-10-12 and is not part of the thesis (the project notes, "Not pursued").

## The three comparisons

Code here, write-up in each folder's `README.md`.

| folder | compares | headline |
|---|---|---|
| `solver_vs_junting/` | our solver against Junting's SBP-SAT scheme | collapse to her case at round-off (1.35·10⁻¹⁵; 2.7·10⁻¹⁵ to t = 200, figures 20, 21); reflection 1.29 %; forcing **synthetic-equivalent** (her record was never handed over) |
| `solver_vs_victor/` | our solver against Victor's FD6 + Euler scheme | reflection 1.62 %; head-to-head correlation 0.977 to t = 20; his operator unstable (+0.19327), his solution 6.7× ours in max\|p\| by t = 50 |
| `mmm_cross_check/` | the Multi-Microphone Method on four ducts | 21 % and 51.5 % are both right, on different ducts |

## Solver

| claim | our value | reference value | source of reference | our numbers | verdict |
|---|---|---|---|---|---|
| … and against the analytical travelling wave | rel. RMS 2.29·10⁻³ | 0 (exact solution) | analytic | `results.json` (`acoustic_solver/self_verification/v3_verification_report.json`) `A_collapse` | reproduced (discretisation error) |
| collapses to Victor's case (M = 0) | mean flow exactly 0 at M = 0; head-to-head with his scheme, T = 20, corrected forcing: correlation 0.977 | his FD6 + Euler solution | `solver_vs_victor/victor_reference.py`, [V] §6.1 | `results.json` (`acoustic_solver/self_verification/v3_verification_report.json`); `results.json` (`solver_vs_victor/victor_case/victor_comparison_report.json`) `C_headtohead` | reproduced (his equations; his scheme differs, so not to round-off) |
| convergence order | 3.06 (Junting case, nx 51 → 401); 3.05 / 3.10 with uniform / varying mean flow | ≈ 3 by design (SBP(4,2)) | design order | `results.json` (`solver_vs_junting/junting_case/junting_comparison_report.json`); `results.json` (`acoustic_solver/self_verification/v3_verification_report.json`) | reproduced |
| outlet reflection vs analytic orifice model, Junting's case | 1.29 % mean relative complex error, coherence 0.997 | [J] eq. (28) model | [J] Table 1, p. 17 | `results.json` (`solver_vs_junting/junting_case/junting_comparison_report.json`) `reflection_vs_model` | reproduced |
| outlet reflection vs analytic orifice model, Victor's case | 1.62 %, coherence 0.996 | [J] eq. (28) model, his c(x) and forcing | [V] §6.3.1 | `results.json` (`solver_vs_victor/victor_case/victor_comparison_report.json`) `B_reflection` | reproduced |
| anechoic outlet residual reflection | mean \|R\| 3.3·10⁻¹⁷ (c = 1); 1.1·10⁻⁴ (c(x), M = 0.2) | 0 | — | `results.json` (`solver_vs_junting/junting_case/…`) `R_anechoic`; `results.json` (`acoustic_solver/self_verification/main_new_case/main_new_case_report.json`) | reproduced |
| Victor's scheme is unstable on its own | max growth +0.19327 (22 of 103 modes), SAT inlet +0.19336, ×47.7 at t = 20 | +0.19327 / +0.19336 | our eigenvalue analysis of his operator (`solver_vs_victor/victor_scheme_stability.py`) | `results.json` (`solver_vs_victor/scheme_stability/stability.json`) | reproduced; this solver −0.260 (M = 0), −0.285 (M = 0.15), no unstable mode |
| solver vs his scheme at M = 0.15 | — | — | — | — | **NOT MEASURED** (`solver_vs_victor/README.md`, last row) |
| figures 20, 21: Junting's solver vs ours to t = 200, her case | rel. RMS p 2.73·10⁻¹⁵, u 2.62·10⁻¹⁵ | exact (same scheme) | `solver_vs_junting/junting_reference.py` | `results.json` `deliverables/solver/junting_t200` | reproduced (round-off) |
| figures 22, 23 (t ≤ 20): Victor's scheme vs ours to t = 50, his case | field correlation 0.978 for t ≤ 20, 0.57 over 40–45, 0.32 over 45–50; his max\|p\| 14.3 vs our 2.13 over 45–50 | his FD6 + Euler solution | `solver_vs_victor/victor_reference.py` | `results.json` `deliverables/solver/victor_t50` | his scheme diverges after t ≈ 40 |

## MMM

| claim | our value | reference value | source of reference | our numbers | verdict |
|---|---|---|---|---|---|
| MMM 10-mic R error, Junting's duct | 21.0 % (full field 1.29 %) | 21 % | v1–v3 READMEs | `results.json` (`mmm_cross_check/mmm_cross_check/mmm_cross_check.json`) case J | reproduced |
| MMM R error, Victor's duct, 10 / 5 / 3 mics | 51.5 / 48.1 / 48.1 % (full field 1.62 %) | 51.5 / 48.1 / 48.1 % | the 2026-09-22 note (`TUESDAY_22-09.md`, in git at 4999fee) | same, case V | reproduced; with the row above, the 21 % vs 48–51 % "contradiction" is two ducts |
| MMM field accuracy η, Junting's case | p 90.2 / 89.9 %, u 87.8 / 77.3 % (no noise / 10 dB) | p 88.07 / 15.18 %, u 17.44 / 15.84 % | [J] Table 2, p. 38 | same, case J | **not reproduced** (p without noise agrees within 2.1 points; the rest is far higher here; cause untested, see `mmm_cross_check/README.md`) |
| MSE_c / a, b error of MMM | not defined (MMM takes c as a given constant) | — | — | `mmm_cross_check/README.md` | — |
| Junting's EKF and PINN field accuracies | the EKF logs fields since 2026-10-12 (`run_ekf.py --log-fields`), but no run on her case was made; PINN out of scope | EKF 97.39–91.84 %, PINN 93.61–49.27 % | [J] Table 2 | — | **NOT MEASURED** |

## Drivers

Each driver writes a per-run folder under `results/<area>/` (scratch, git-ignored); the numbers
of every run made before 2026-10-13 are in `results.json`.

| results.json key | written by |
|---|---|
| `solver_vs_junting/junting_case` | `solver_vs_junting/compare_junting_reference.py` (via `acoustic_solver/runs/run_all.py`) |
| `solver_vs_junting/collapse` | `solver_vs_junting/solver_collapse.py` |
| `solver_vs_victor/victor_case` | `solver_vs_victor/compare_victor_reference.py`; `field_plots/` from `compare_field_plots.py` |
| `solver_vs_victor/scheme_stability` | `solver_vs_victor/victor_scheme_stability.py` (operator in `victor_operator.py`) |
| `acoustic_solver/self_verification` | `acoustic_solver/runs/run_v3_verification.py`; `main_new_case/` from `run_main_new_case.py` |
| `mmm_cross_check/mmm_cross_check` | `mmm_cross_check/mmm_cross_check.py` |
| `deliverables/solver/junting_t200`, `victor_t50` | `env/tools/export_figures.py` |
