# predecessor_benchmarks/: comparison with the earlier work

This folder checks the new solver against the two earlier studies, at the solver level, one
claim per row. The published values and where they appear are listed in `references/README.md`
("Reference values"). Every number of ours is in `results/results.json` under the key given (the
path its file had when it was collected).

[Y] = Yao et al., SSRN 5847090. [B] = Barrero, master's thesis, TUM 2026.

Verdicts: **reproduced** (agrees within the stated tolerance), **not reproduced** (rerun here,
disagrees, cause not established), **not measured**.

Barrero's work is used at the solver level only. A filter-level comparison with his code was
dropped and is not part of the thesis (root `README.md`, "Not pursued").

## The three comparisons

| folder | compares | main result |
|---|---|---|
| `solver_vs_junting/` | this solver against the SBP-SAT scheme of [Y] | identical to round-off in their case (1.35·10⁻¹⁵; 2.7·10⁻¹⁵ to t = 200, figures 20, 21); outlet reflection 1.29 %; the forcing is a **synthetic equivalent**, because the original record was not available |
| `solver_vs_victor/` | this solver against the FD6 + Euler scheme of [B] | outlet reflection 1.62 %; correlation 0.977 with his solution to t = 20; his operator is unstable (+0.19327) and by t = 50 his max\|p\| is 6.7 times ours |
| `mmm_cross_check/` | the multi-microphone method on four ducts | the two reflection errors in circulation, 21 % and 51.5 %, are both correct, for different ducts |

## Solver

| claim | our value | reference value | source of reference | our numbers | verdict |
|---|---|---|---|---|---|
| agreement with the analytical travelling wave | rel. RMS 2.29·10⁻³ | 0 (exact solution) | analytic | `results.json` (`acoustic_solver/self_verification/v3_verification_report.json`) `A_collapse` | reproduced (discretisation error) |
| reduces to the equations of [B] at M = 0 | mean flow exactly 0 at M = 0; head-to-head with his scheme, T = 20, corrected forcing: correlation 0.977 | his FD6 + Euler solution | `solver_vs_victor/victor_reference.py`, [B] §6.1 | `results.json` (`acoustic_solver/self_verification/v3_verification_report.json`); `results.json` (`solver_vs_victor/victor_case/victor_comparison_report.json`) `C_headtohead` | reproduced (same equations; the schemes differ, so not to round-off) |
| convergence order | 3.06 (case of [Y], nx 51 → 401); 3.05 / 3.10 with uniform / varying mean flow | ≈ 3 by design (SBP(4,2)) | design order | `results.json` (`solver_vs_junting/junting_case/junting_comparison_report.json`); `results.json` (`acoustic_solver/self_verification/v3_verification_report.json`) | reproduced |
| outlet reflection against the analytical orifice model, case of [Y] | 1.29 % mean relative complex error, coherence 0.997 | [Y] eq. (28) model | [Y] Table 1, p. 17 | `results.json` (`solver_vs_junting/junting_case/junting_comparison_report.json`) `reflection_vs_model` | reproduced |
| outlet reflection against the analytical orifice model, case of [B] | 1.62 %, coherence 0.996 | [Y] eq. (28) model, his c(x) and forcing | [B] §6.3.1 | `results.json` (`solver_vs_victor/victor_case/victor_comparison_report.json`) `B_reflection` | reproduced |
| residual reflection of the anechoic outlet | mean \|R\| 3.3·10⁻¹⁷ (c = 1); 1.1·10⁻⁴ (c(x), M = 0.2) | 0 | — | `results.json` (`solver_vs_junting/junting_case/…`) `R_anechoic`; `results.json` (`acoustic_solver/self_verification/main_new_case/main_new_case_report.json`) | reproduced |
| the scheme of [B] is unstable on its own | max growth +0.19327 (22 of 103 modes), SAT inlet +0.19336, ×47.7 at t = 20 | +0.19327 / +0.19336 | our eigenvalue analysis of his operator (`solver_vs_victor/victor_scheme_stability.py`) | `results.json` (`solver_vs_victor/scheme_stability/stability.json`) | reproduced; this solver −0.260 (M = 0), −0.285 (M = 0.15), no unstable mode |
| this solver against the scheme of [B] at M = 0.15 | — | — | — | — | **not measured** (`solver_vs_victor/README.md`, last row) |
| figures 20, 21: scheme of [Y] against ours to t = 200, their case | rel. RMS p 2.73·10⁻¹⁵, u 2.62·10⁻¹⁵ | exact (same scheme) | `solver_vs_junting/junting_reference.py` | `results.json` `deliverables/solver/junting_t200` | reproduced (round-off) |
| figures 22, 23 (t ≤ 20): scheme of [B] against ours to t = 50, his case | field correlation 0.978 for t ≤ 20, 0.57 over 40–45, 0.32 over 45–50; his max\|p\| 14.3 against our 2.13 over 45–50 | his FD6 + Euler solution | `solver_vs_victor/victor_reference.py` | `results.json` `deliverables/solver/victor_t50` | his scheme diverges after t ≈ 40 |

## MMM

| claim | our value | reference value | source of reference | our numbers | verdict |
|---|---|---|---|---|---|
| MMM reflection error with 10 mics, duct of [Y] | 21.0 % (full field 1.29 %) | 21 % | earlier versions of this code | `results.json` (`mmm_cross_check/mmm_cross_check/mmm_cross_check.json`) case J | reproduced |
| MMM reflection error, duct of [B], 10 / 5 / 3 mics | 51.5 / 48.1 / 48.1 % (full field 1.62 %) | 51.5 / 48.1 / 48.1 % | an earlier benchmark run in this project | same, case V | reproduced; together with the row above, the apparent conflict between 21 % and 48–51 % is two different ducts |
| MMM field accuracy η, case of [Y] | p 90.2 / 89.9 %, u 87.8 / 77.3 % (no noise / 10 dB) | p 88.07 / 15.18 %, u 17.44 / 15.84 % | [Y] Table 2, p. 38 | same, case J | **not reproduced** (p without noise agrees within 2.1 points; everything else is much higher here; cause not tested, see `mmm_cross_check/README.md`) |
| MSE_c and a, b error of MMM | not defined (MMM takes c as a given constant) | — | — | `mmm_cross_check/README.md` | — |
| EKF and PINN field accuracies of [Y] | the EKF can store fields (`run_ekf.py --log-fields`), but it was not run on their case; PINN is out of scope | EKF 97.39–91.84 %, PINN 93.61–49.27 % | [Y] Table 2 | — | **not measured** |

## Scripts

Each script writes a run folder under `results/<area>/` (working output, not kept in git); the
numbers of every run made for the thesis are in `results.json`.

| results.json key | written by |
|---|---|
| `solver_vs_junting/junting_case` | `solver_vs_junting/compare_junting_reference.py` (via `acoustic_solver/runs/run_all.py`) |
| `solver_vs_junting/collapse` | `solver_vs_junting/solver_collapse.py` |
| `solver_vs_victor/victor_case` | `solver_vs_victor/compare_victor_reference.py`; `field_plots/` from `compare_field_plots.py` |
| `solver_vs_victor/scheme_stability` | `solver_vs_victor/victor_scheme_stability.py` (operator in `victor_operator.py`) |
| `acoustic_solver/self_verification` | `acoustic_solver/runs/run_v3_verification.py`; `main_new_case/` from `run_main_new_case.py` |
| `mmm_cross_check/mmm_cross_check` | `mmm_cross_check/mmm_cross_check.py` |
| `deliverables/solver/junting_t200`, `victor_t50` | `env/tools/export_figures.py` |
