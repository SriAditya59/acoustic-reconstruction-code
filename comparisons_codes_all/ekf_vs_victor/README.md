# Our EKF against Victor's §6.3 EKF, on his EKF conditions

Code: `run_his_conditions.py` (this folder). Results: `results_all/ekf_vs_victor/`
(`EKF_ours_prior/`, `EKF_his_prior/`, `EKF_his_cov/`, `logs/`, and the shared truth
`truth_M0.15_T20_victor.npz`, untracked). Every run has `PROVENANCE.json` with
`forcing_key: victor_wave600` and its prior. The analysis, his BaEKF conditions, the
trajectories and the defence ledger are in `../baekf_vs_victor/README.md`; this file only
states what is specific to his EKF.

His §6.3 EKF, from his code (`references/victor_extracted/victor_settings_extracted.json`):
truth M = 0.15, filter M = 0, T = 20, Nₓ = 51, forcing `victor_wave600`, mics eq. 6.10
(0.02 … 0.98), no noise, P 0.25, R 2.5·10⁻³, Q 2.5·10⁻¹¹ per step (2.5·10⁻⁶ per unit time),
prior (4, −2), forecast unforced (B = 0, u = 0). Ours on those conditions: truth from our
solver, assimilation every 0.01 (his: every step), forecast forced.

Metric: his, ½[(a − 1.2)² + (b + 0.4)²] at t = 20 (`MSE(a,b)`).

| run | a | b | MSE(a,b) | / his EKF 6.029·10⁻⁴ | MSE over c(x) |
|---|---|---|---|---|---|
| `EKF_ours_prior`: prior (1, 0), Q = 0 | 1.31839 | −0.46305 | 8.996·10⁻³ | 14.9 | 7.891·10⁻³ |
| `EKF_his_prior`: his prior, our P₀ | 1.38902 | +2.21654 | 3.441 | 5707 | 2.835 |
| `EKF_his_cov`: his prior, his EKF covariances | 2.08418 | −0.53498 | 0.400 | 664 | 0.669 |
| his EKF, his log (t = 19; t = 20 not printed) | 1.244031 | −0.424662 | 1.274·10⁻³ | 2.1 | 1.058·10⁻³ |
| **his EKF, published (t = 20)** | — | — | **6.029·10⁻⁴** | 1.0 | not published |

Values copied from `results_all/baekf_vs_victor/his_conditions/summary.json` (key `ekf`) and
`results_all/baekf_vs_victor/level2/level2.json`; the thesis takes them from
`report/generated/numbers.tex` (`\MSEabHisCondEKF…Ours`).

Verdict: ours is worse on every configuration (14.9× from our prior). No defence is
quantified (defence ledger row 1, **D9**). Candidates, untested: D5 (his 2·10⁶ updates
against our 2000) and D2 (his truth is his FD6 + Euler scheme, ours ours; no M = 0.15
solver comparison exists, `../solver_vs_victor/README.md`, last row).

To re-run: `python comparisons_codes_all/ekf_vs_victor/run_his_conditions.py` (three runs,
51–74 s each by their PROVENANCE.json).
