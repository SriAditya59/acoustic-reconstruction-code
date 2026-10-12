# Our filter against Victor's §6.3 on his forcing, his conditions, his prior

**Does our BaEKF beat 5.677·10⁻⁴ on his forcing, his conditions, his prior (4, −2)? No.**
From his prior every bias-aware configuration either diverges or locks onto a wrong solution.
With our covariances, 1 of 6 seeds diverges and the other 5 end with b ≈ +1.8 … +3.2 and
the innovation near 25σ; his metric is 1.96–6.53. With his BaEKF covariances, 11 of 12 runs
diverge. From our own prior (1, 0) on his conditions the bias-aware filter converges, but its
parameter MSE is 1.37·10⁻² (ESN trained on his record) and 2.60·10⁻² (broadband ESN), medians
over six seeds: **24× and 46× his value**. The best of this repo on his conditions is the
bias-*off* filter, at 9.5·10⁻³ (our prior) and 1.04·10⁻² (his prior and his BaEKF
covariances): **17× and 18× his value**.

Metric throughout: his, ½[(a − 1.2)² + (b + 0.4)²] at t = 20 (`MSE(a,b)`; his
`comparison/plot_comparison.ipynb` cell 16). The MSE over c(x) is given beside it, because
the two rank runs differently: the bias model improves c(x) and worsens b.

Data: `results_all/baekf_vs_victor/his_conditions/summary.{json,md}` (BaEKF conditions, 6 noise seeds per
configuration), `results_all/ekf_vs_victor/` (EKF conditions, noise-free, one
run each), `results_all/baekf_vs_victor/level2/level2.json`, `results_all/baekf_vs_victor/figures/`. Every run has `PROVENANCE.json`
with `forcing_key: victor_wave600` and its prior.

## His conditions, per filter (from his code, `references/victor_extracted/victor_settings_extracted.json`)

| | his §6.3 EKF | his §6.3 BaEKF | both |
|---|---|---|---|
| mics | eq. 6.10, 0.02 … 0.98 | 0.02 … 1.00 (`linspace(1, 50, 10)`) | — |
| noise | none | 0.02·max\|y\| (global) | — |
| covariances | P 0.25, R 2.5·10⁻³, Q 2.5·10⁻¹¹ per step | P₀ 5·10⁻³ / 0.04 / 0.01, Q 5·10⁻⁶ per step, R 0.04, T 4·10⁻⁴, k 1 | — |
| | | | truth M = 0.15, filter M = 0, T = 20, Nₓ = 51, forcing `victor_wave600`, prior (4, −2) |

Ours on those conditions: truth from our solver (the point of the comparison), assimilation
every 0.01 (his: every step), our forecast forced (his EKF's is not).

## Level 1: scalars, his metric at t = 20

His EKF conditions (one deterministic run each, noise-free):

| run | a | b | MSE(a,b) | / his EKF 6.029·10⁻⁴ | MSE over c(x) |
|---|---|---|---|---|---|
| ours, prior (1, 0), Q = 0 | 1.31839 | −0.46305 | 8.996·10⁻³ | 14.9 | 7.891·10⁻³ |
| ours, his prior, our P₀ | 1.38902 | +2.21654 | 3.441 | 5707 | 2.835 |
| ours, his prior, his EKF covariances | 2.08418 | −0.53498 | 0.400 | 664 | 0.669 |
| his EKF, his log (t = 19; t = 20 not printed) | 1.244031 | −0.424662 | 1.274·10⁻³ | 2.1 | 1.058·10⁻³ |
| **his EKF, published (t = 20)** | — | — | **6.029·10⁻⁴** | 1.0 | not published |

His BaEKF conditions (medians over six noise seeds; ranges in `summary.md`):

| configuration | diverged | MSE(a,b) median [min, max] | / his BaEKF 5.677·10⁻⁴ | MSE over c(x) | a | b |
|---|---|---|---|---|---|---|
| bias off, prior (1, 0) | 0 / 6 | 9.55·10⁻³ [9.24·10⁻³, 1.29·10⁻²] | 16.8 | 8.30·10⁻³ | 1.321 | −0.465 |
| ESN broadband, prior (1, 0) | 0 / 6 | 2.60·10⁻² [1.09·10⁻², 1.83·10⁻¹] | 45.7 | 4.59·10⁻³ | 1.321 | −0.597 |
| ESN his record, prior (1, 0) | 0 / 6 | 1.37·10⁻² [8.07·10⁻³, 2.59·10⁻²] | 24.2 | 3.34·10⁻³ | 1.307 | −0.526 |
| bias off, his prior | 1 / 6 | 4.34 [2.29, 5.58] | 7638 | 3.60 | 1.421 | +2.537 |
| ESN broadband, his prior | 1 / 6 | 4.89 [3.50, 6.53] | 8615 | 3.14 | 1.209 | +2.727 |
| ESN his record, his prior | 1 / 6 | 2.44 [1.96, 3.86] | 4295 | 2.53 | 1.513 | +1.778 |
| his BaEKF covariances, bias off, his prior | 0 / 6 | 1.04·10⁻² [9.85·10⁻³, 1.34·10⁻²] | 18.3 | 1.67·10⁻³ | 1.259 | −0.531 |
| his BaEKF covariances + ESN broadband | 5 / 6 | (one survivor: a = 45.7) | — | — | — | — |
| his BaEKF covariances + ESN his record | 6 / 6 | — | — | — | — | — |
| his BaEKF, his log (t = 20) | — | 5.599·10⁻⁴ | 0.99 | 6.238·10⁻⁴ | 1.1690 | −0.3874 |
| **his BaEKF, published (t = 20)** | — | **5.677·10⁻⁴** | 1.0 | not published | — | — |

The ESNs are 20-duct models for these mics at M = 0.15
(`results_all/new_baekf/bias_esn_training/n20_M0.15_baekfmics_{bb,victor}`). Held-out duct,
closed loop: innovation 1.68σ (broadband) and 1.96σ (his record) against 5.50σ / 3.52σ
bias-off. Teacher-forced NMSE 0.029 / 0.186. Their hyperparameters were selected from the
validation prior (1, 0): from his prior (4, −2) every candidate, and the bias-off filter,
diverged on the held-out duct (first attempt, `esn_bb.log` in the session record).

## Level 2: trajectories from his prior (`results_all/baekf_vs_victor/level2/`)

| trajectory | a reaches 1.2 at | overshoot past a = 1.2 | b reaches −0.4 at | overshoot past b = −0.4 | a(end) | b(end) |
|---|---|---|---|---|---|---|
| his BaEKF (log) | t = 12.05 | 0.120 | t = 13.0 | 0.087 | 1.1690 | −0.3874 |
| his EKF (log, per unit) | not by t = 19 | — | t = 16.0 | 0.006 | 1.2440 (t = 19) | −0.4247 |
| ours, his EKF cond., our P₀ | never | — | t = 0.11 | 3.58 | 1.389 | +2.217 |
| ours, his EKF cond., his EKF cov. | never | — | t = 2.53 | 0.156 | 2.084 | −0.535 |
| ours, his BaEKF cond., bias off (seed 1) | never | — | t = 0.13 | 4.53 | 1.436 | +2.931 |
| ours, his BaEKF cond., ESN his record (seed 1) | never | — | t = 0.13 | 4.14 | 1.518 | +2.295 |
| ours, his BaEKF cov., bias off (seed 1) | t = 5.20 | 0.184 | t = 3.86 | 0.118 | 1.266 | −0.528 |
| ours, his BaEKF cov. + ESN (seed 1) | diverged, t = 1.08 | | | | | |

Seed 0 diverges at t = 0.053 in every his-prior configuration of ours, before the ESN's
washout ends, so seed 1 is drawn. The mechanism is visible in `level2_trajectories.png`.
With Q = 0 and P₀ σ = 0.5 on (a, b), our filter corrects (a, b) at the first analyses
(t ≈ 0.01–0.13). From 2.8σ away, b jumps through truth to about +3, σ_b collapses, and the
filter stays there with the innovation near 25σ. His filters update every 10⁻⁵ with
per-step Q and move gradually. Given his BaEKF covariances, ours does too, and tracks his
BaEKF's shape: it reaches truth sooner (t ≈ 5 against 12) and ends 18× above his value on
his metric.

## Level 3: figure for figure

The section "Figure map" below lists all 81 figures his notebooks stored. For §6.3: Figs. 6.28, 6.36,
6.37, 6.38 have our panel (`results_all/baekf_vs_victor/figures/fig_6_*_ours.png`). Figs. 6.29–6.35 (pressure and
velocity fields, errors, inlet/outlet) are **NOT MEASURED**: `run_ekf.py` does not log the
state at every step.

## His notebooks against his thesis text

Stated as differences between two documents; no conclusion about the author is drawn.

- §6.3, p. 71 (82): *"Both parameters a and b converge quickly and remain close to their true
  values throughout the simulation."* His BaEKF log has a = 2.93 (+44 %) at t = 5. It first
  reaches 1.2 at t = 12.05 and is within 5 % of truth in a and b only from t ≈ 18.4.
  His EKF log has a = 1.7996 at t = 3 and a + 3.7 %, b − 6.2 % at t = 19.
- §6.3, same page: *"the BaEKF provides a faster convergence than the EKF"*. In his own
  logs the BaEKF's a stays above the EKF's until t ≈ 5. With b ≡ J ≡ 0 (below), any
  difference between the two comes from their other settings.
- §6.2, p. 61 (72): *"both coefficients converge rapidly and remain close to their true values
  throughout the simulation"*. His §6.2 log ends at a = 1.2949 (+7.9 %), z₂ₚ = 7.28 against 32.78.
- §6.1, p. 45 (56): *"both a and b converge rapidly and remain tightly aligned with their true
  values throughout the simulation"*. His §6.1 log has a within 5 % from t = 4, b from t = 14
  (of 50), starting from (7, −3).
- §6.3.2, p. 66 (77): *"Both filters use the same covariance matrices"* and the differences are
  *"solely attributable to the inclusion of the learned bias dynamics"*. His EKF and BaEKF
  notebooks differ in Q (2.5·10⁻¹¹ vs 5·10⁻⁶ per step), P₀, R, noise and mic set
  (`references/README.md`, prose vs code, #2–#4).
- §6.3, p. 71 (82): his MSE_c is described as the MSE of the reconstructed profile c(x); the code
  computes the parameter MSE (prose vs code (`references/README.md`) #1).

## The bias term cannot explain his 5.8 % gap (unchanged)

His update (`references/victor_original/BaEKF/EKF_adaptive_bias_aware_VdP.py:212-231`):
y = z − (H x + b); S = R + (I + J) H P Hᵀ (I + J)ᵀ + k·RiT·J H P Hᵀ Jᵀ; K = P Hᵀ S⁻¹;
x⁺ = x + K [(I + J) y − k·RiT·Jᵀ b], with RiT = R T⁻¹. With b ≡ 0 and J ≡ 0 (his ESN in every
audited run; his log prints `wash_len=1`), every term with J or b vanishes, including T (Q_b)
and k (γ): S = R + H P Hᵀ, K = P Hᵀ S⁻¹, x⁺ = x + K (z − H x), the EKF update term for term.
The 5.8 % between 6.029·10⁻⁴ and 5.677·10⁻⁴ therefore cannot come from the bias term. It can
come from the other differences between his two runs listed above, or from the noise
realisation. Our six-seed spread on his metric is 1.14–1.67× (`prose_settings`) and 1.36×
(his BaEKF covariances, his conditions), at least 20 times his gap.

## Defence ledger (D1–D9, closed list of BAEKF_CONTRIBUTION_PROMPT.md Phase 2B)

The defence codes (closed list, copied from `BAEKF_CONTRIBUTION_PROMPT.md` Phase 2B, now in
`archive/prompts/`); every row that does not agree carries exactly one:

- **D1 forcing realisation**: a different random draw of the same process; quantified by our
  own six-seed spread. A gap inside that spread is not a disagreement.
- **D2 numerics**: his FD6 + explicit Euler at Δt = 10⁻⁵ against our SBP(4,2)-SAT + RK4
  (his operator max growth +0.19327, 22 of 103 modes unstable; ours −0.260).
- **D3 unknown count**: he estimates six (a, b, z₁ₚ, z₂ₚ, z₁ᵤ, z₂ᵤ), we two with the impedance known.
- **D4 covariance parameterisation**: his absolute P, R, Q per step against our per unit time;
  the conversion is shown wherever it is used.
- **D5 assimilation frequency**: he analyses every step (2,000,000 updates over t = 20), we
  every `assim_dt` (2,000); factor 1000.
- **D6 taken on trust**: his run is unreproducible (field outputs absent), so the published
  value cannot be checked.
- **D7 metric definition**: e.g. the MSE_c grid convention; both `mse_c` and `mse_c_mics` reported.
- **D8 genuine improvement**: ours is better, with the mechanism stated.
- **D9 unexplained**: no defence found.

| his claim | his value | §/p. | our comparable value | our file | match? | defence |
|---|---|---|---|---|---|---|
| §6.3 EKF parameter MSE at t = 20 | 6.029·10⁻⁴ | §6.3.3 p. 71 | 9.0·10⁻³ (our prior); 0.40 with his EKF cov. and prior | `results_all/ekf_vs_victor/` | ours worse | **D9**: no defence quantified. Candidates, untested: D5 (his 2·10⁶ updates vs our 2000), D2 (his truth is his own FD6 + Euler scheme, ours ours; no M = 0.15 solver comparison exists) |
| §6.3 BaEKF parameter MSE at t = 20 | 5.677·10⁻⁴ | §6.3.3 p. 71 | 1.04·10⁻² (his BaEKF cov. and prior, bias off); ESN from his prior fails, from ours 1.37·10⁻² | `results_all/baekf_vs_victor/his_conditions/` | ours worse | **D9**: no defence quantified (same candidates; his ESN contributed nothing, so his value is a plain-EKF value) |
| EKF/BaEKF gap 5.8 % is due to the bias dynamics | 5.8 % | §6.3.2 p. 66 | his bias ≡ 0; his runs differ in Q, P₀, R, noise, mics; our seed spread ≥ 1.14× | this file; `references/README.md`, prose vs code | not comparable | **D1**: noise-realisation spread ≥ 1.14× vs a 5.8 % gap (the forcing part of D1 is closed: same record) |
| a, b converge quickly and stay close (§6.3) | qualitative | §6.3.3 p. 71 | his own log: within 5 % only from t ≈ 18.4 | `references/victor_extracted/victor_ab_trajectory.csv` | not comparable | — (his text vs his own data) |
| BaEKF converges faster than EKF | qualitative | §6.3.3 p. 71 | his logs: BaEKF a above EKF a until t ≈ 5 | same | not comparable | — (his text vs his own data) |
| §6.3 field MSEs (MSE_p 8.744·10⁻⁵ / 1.445·10⁻⁵, MSE_u 0.2773 / 0.1366, inlet/outlet) | as listed | §6.3.3 pp. 68–70 | — | — | NOT MEASURED | needs a field log in `run_ekf.py` |
| both filters reproduce the main features of p | qualitative | §6.3.3 p. 67 | — | — | NOT MEASURED | field log |
| §6.1 MSE_c over c(x) | 7.376·10⁻⁸ | §6.1.3 p. 46 | Stage 1, t = 20: 4.48·10⁻⁸ | `results_all/new_ekf/stage1_baseline/t20` | not comparable | D3 (he estimates six unknowns incl. impedance, we two) and a horizon difference (his T = 50, ours 20) |
| ESN predicts the bias accurately (Fig. 6.23) | qualitative | §6.2 p. 59 | teacher-forced corr 0.86–0.98 | `results_all/baekf_vs_victor/openloop_fig623/` | agrees (open loop) | — |
| his §6.3 runs as published | — | — | field data absent; scalars and a/b recovered from notebook outputs | `references/victor_extracted/` | his unreproducible (fields) | D6 |

D9 rows: **2**, the two headline values. Each needs a run (D5: assimilate every truth sample
on his conditions; D2: an M = 0.15 head-to-head of the solvers,
`comparisons_codes_all/solver_vs_victor/README.md`) or a sentence in §Limitations.

## His code on our data

Not re-run in this pass: the one execution of his complete pipeline on our solver's data took
8,554 s of filter loop (2.4 h, 2,000,001 steps), beyond the 60-minute box. That execution,
under his §6.3 BaEKF conditions (our truth at M = 0.15, his forcing, baekf mics, prior (4, −2)),
ended at a = −0.017, b = +0.032 with max|b_f| = max|J| = 0
(`results_all/baekf_vs_victor/victor_code_diagnostic/baekf_plugin/full_run_report.json`, rescued from
`archive/results/baekf_plugin/` on 2026-10-12; WHY_VICTOR_BAEKF_FAILS.pdf §2).
His extracted outputs carry all three comparison levels here.

## What this changes for the thesis

- The headline "our BaEKF beats his" is withdrawn twice over: on his metric (2×, prose settings
  and our forcing), and on his conditions (17–46×).
- On his narrowband record (He ≤ 0.64) every filter of ours does worse than on the broadband
  forcing of `prose_settings` (G: 4.97·10⁻⁴ there, 1.04·10⁻² here with his covariances). The
  forcing's bandwidth sets how much the data say about (a, b).
  **Contradicted 2026-10-12 by the bandwidth sweep** (`results_all/new_baekf/bandwidth_sweep/`):
  with bandwidth as the only variable on his conditions (bias off, Q = 0, prior (1, 0)) the
  parameter MSE rises with bandwidth (8.5·10⁻³ at He_cut 0.3 to 5.4·10⁻² at 2.33) and σ_b does
  not fall. The G-against-hiscov comparison above changed the covariances as well as the
  forcing; the bandwidth alone does not explain the gap.
- From a prior 2.8σ away (P₀ σ = 0.5 vs |b₀ − b| = 1.6), our Q = 0 filter is not robust: it
  locks onto b ≈ +2. A far-prior guard (inflate P₀, or Q > 0 for an initial window) is the
  missing piece; it is in the optional list (restructure prompt §5, item 5).

## Code and results

Code: this folder. `run_his_conditions.py` (the runs on his conditions; bias-aware configs go
through `new_baekf/runs/run_baekf.py`), `his_conditions_summary.py`, `level2_trajectories.py`,
`level3_figures.py`, `bias_openloop_check.py`, `victor63_summary.py` (the earlier prose-settings
table). Results: `results_all/baekf_vs_victor/` (`his_conditions/`, `level2/`, `figures/`, `openloop_fig623/`,
`prose_settings/`, `victor_code_diagnostic/`). Merged into this README on 2026-10-12, under the
headings below and unchanged except for heading levels and current paths: `CONCLUSION.md`
(everything above), `FIGURE_MAP.md`, `results/openloop_fig623/FINDING.md`,
`results/prose_settings/COMPARISON.md` (originals: `archive/merged_into_readmes/`).

## His code on our data: the 2026-09 diagnostic behind WHY_VICTOR_BAEKF_FAILS.pdf

`results_all/baekf_vs_victor/victor_code_diagnostic/` holds the run reports the PDF cites under
`useless/results/…` (later `archive/results/…`): `baekf_plugin/` (his complete pipeline on our
truth, the 2.4 h run above), `baekf_control/`, `baekf_smoke/`, `baekf_forcing_{A,B}/`,
`baekf_rsweep/` (R sweep) and `tuesday/` (EKF M = 0 / SAT / twin runs, P-Q sweeps, the
identifiability check and the Phase-2 MMM benchmark). Only reports, logs and figures were
moved; raw truths and chunks (about 2.3 GB, never in git) stay in `archive/results/`. The
scripts that produced them are `archive/scripts/*.py` (git history from 58c0800); they import
the pre-reorg `src.*` package and do not run against this layout. `PROVENANCE.json` there says
so; commands are UNKNOWN except where a `*.log` or `launch.sh` beside a report records them.

## Figure map: every figure Victor's notebooks stored, and ours

His PNGs: `references/victor_extracted/<notebook>/fig_cell<NN>_<k>.png`, at the resolution his
notebooks stored. Thesis numbers come from matching each cell's titles to the captions of
[V] §6.3 (pp. 65–73); where no caption matches, the column says "—". Our panels:
`results_all/baekf_vs_victor/figures/` (`level3_figures.py`) and `results_all/baekf_vs_victor/level2/` (`level2_trajectories.py`).

**Field figures are NOT MEASURED.** His field panels need the filter's full state at every
step. `new_ekf/runs/run_ekf.py` logs (a, b), their variances, innovation and residual RMS, and the
state only at chunk ends. To measure: log `x` every k-th analysis in `run_ekf.py` (the
`log` dict in the chunk loop), re-run `run_his_conditions.py hiscov_esn_victor`, then
plot as his `comparison/plot_comparison.py` cells 9–14 do.

### §6.3 comparison notebook (`comparison_plot_comparison`, 16 figures): the thesis's Figs. 6.28–6.38

| his PNG | quantity | thesis | our panel | what differs |
|---|---|---|---|---|
| `fig_cell07_0` | forcing at the inlet, t ∈ [0, 20] | Fig. 6.28 | `results_all/baekf_vs_victor/figures/fig_6_28_ours.png` | same record (`victor_wave600`); ours holds f(0.0343) on [0, 0.0343) as his `np.interp` does |
| `fig_cell09_0` | p(x, t): numerical, EKF, BaEKF | Fig. 6.29 | **NOT MEASURED** | field log needed |
| `fig_cell09_1`, `_2` | squared error of p, EKF and BaEKF | Fig. 6.31 | **NOT MEASURED** | field log needed |
| `fig_cell10_0` | u(x, t): numerical, EKF, BaEKF | Fig. 6.30 | **NOT MEASURED** | field log needed |
| `fig_cell10_1`, `_2` | squared error of u | Fig. 6.32 | **NOT MEASURED** | field log needed |
| `fig_cell11_0` | spatially averaged MSE of p, u vs t | Fig. 6.33 | **NOT MEASURED** | ours logs only the mic residual (`resid_rms`), a different quantity |
| `fig_cell12_0` | p, u and squared error at the inlet | Fig. 6.34 | **NOT MEASURED** | field log needed |
| `fig_cell13_0` | p, u and squared error at the outlet | Fig. 6.35 | **NOT MEASURED** | field log needed |
| `fig_cell14_0..2` | p, u spatial profiles at t_mid | — | **NOT MEASURED** | field log needed |
| `fig_cell15_0` | a(t), b(t), EKF and BaEKF | Fig. 6.36 | `results_all/baekf_vs_victor/figures/fig_6_36_ours.png`; all runs: `results_all/baekf_vs_victor/level2/level2_trajectories.png` | his EKF curve is one point per unit (his plot takes every 100th of a 1000-step history); ours every analysis (0.01) |
| `fig_cell15_1` | final c(x): true, EKF, BaEKF | Fig. 6.37 | `results_all/baekf_vs_victor/figures/fig_6_37_ours.png` | his EKF final is t = 19 here (t = 20 only in the missing history file) |
| `fig_cell16_0` | MSE(a,b) = ½[(a−1.2)² + (b+0.4)²] vs t | Fig. 6.38 ("speed of sound mean squared error") | `results_all/baekf_vs_victor/figures/fig_6_38_ours.png` | the caption names it an MSE of c; the code is the parameter MSE, which ours plots |

### §6.3 BaEKF notebook (`BaEKF_ab_acoustic_forcing_c_param_convective_test`, 5)

| his PNG | quantity | thesis | our panel | what differs |
|---|---|---|---|---|
| `fig_cell01_0` | forcing | (as Fig. 6.28) | `fig_6_28_ours.png` | same record |
| `fig_cell02_0` | truth at the 10 mics (50-panel grid) | — | none | our truth is our solver's; not plotted per mic |
| `fig_cell02_1` | truth p(x, t), convective | — | none | our truth p(x, t) is in `results_all/baekf_vs_victor/his_conditions/truth_M0.15_T20_victor.npz` (51 nodes); not plotted |
| `fig_cell03_0`, `_1` | ESN training diagnostics (no titles) | — | ours: `results_all/new_baekf/bias_esn_training/n20_M0.15_baekfmics_*/esn_M0.15.json` (numbers, no figure) | his trains on the test realisation; ours on 20 other ducts |

### §6.3 EKF notebook (`EKF_acoustic_forcing_c_param_copy`, 12)

| his PNG | quantity | thesis | our panel | what differs |
|---|---|---|---|---|
| `fig_cell02_0` | c(x) truth | — | (in `fig_6_37_ours.png`) | — |
| `fig_cell11_0..3` | p and u fields, numerical vs KF, last unit | — | **NOT MEASURED** | field log needed |
| `fig_cell12_0..2` | p, u at x_i = 12 and profile at t_i, with squared errors | — | **NOT MEASURED** | field log needed |
| `fig_cell13_0`, `_1` | a and b at the start of each unit | — | `fig_6_36_ours.png` (per analysis) | his is per unit |
| `fig_cell15_0`, `_1` | f and g at the outlet | — | none | not computed for the filter here |

### His figure notebook (`BaEKF_plots`, 17) and the §6.1 / §6.2 notebooks

| notebook | his PNGs | quantity | our panel |
|---|---|---|---|
| `BaEKF_plots` | `fig_cell01_0` | forcing | `fig_6_28_ours.png` |
| `BaEKF_plots` | `fig_cell02_0`, `fig_cell05_0..1` | truth and bias per mic (no titles) | none |
| `BaEKF_plots` | `fig_cell06_0..2`, `fig_cell07_0..2`, `fig_cell08_0..1` | p, u fields, errors, BaEKF vs "wrong" (non-convective) model, inlet/outlet | **NOT MEASURED** (field log) |
| `BaEKF_plots` | `fig_cell09_0..1` | impedance and a, b vs t | a, b: `fig_6_36_ours.png`; impedances not estimated in §6.3 |
| `BaEKF_plots` | `fig_cell10_0..1` | final c(x); MSE over c(x) vs t | `fig_6_37_ours.png`; MSE over c(x): `report.json` `mse_c` per table time, no figure |
| `BaEKF_plots` | `fig_cell12_0` | model residual RMS along the trajectory | ours: `ab_history.npz` `resid_rms` (mic residual), no figure |
| `EKF_acoustic_forcing_impedance_c_param` (§6.1, 16) | all | §6.1: fields, mic traces, z₁ₚ…z₂ᵤ, a, b, f/g | none: §6.1 (M = 0, impedance estimated, T = 50, Δt = 10⁻⁶) is not re-run on this filter |
| `BaEKF_ab_acoustic_forcing_impedance_c_param_convective` (§6.2, 5) | all | §6.2: forcing, truth, ESN training | none: §6.2 (impedance estimated, T = 25) is not re-run on this filter |
| `numsol_get_exact_impedance_copy4` (10) | all | his truth: forcing and df/dt, c(x), p(x, t), p at x = 0.6, f/g | none (our truth is our solver's; `comparisons_codes_all/solver_vs_victor` compares the solvers) |

Count: 16 + 5 + 12 + 17 + 16 + 5 + 10 = 81 figures, all listed.

## Open-loop bias check (Fig. 6.23) (was `Open-loop bias check: what Victor's Fig. 6.23 can and cannot show`)

Question. [V] Fig. 6.23 (p. 59 (70)) shows ESN-predicted bias tracking the true bias at the
second microphone, x = 0.12, with the text *"the ESN bias model accurately predicts the bias
over time"*. The audit found that his in-filter ESN output is identically zero in every run
(the project notes §"Verified findings"; WHY_VICTOR_BAEKF_FAILS.pdf §1). Two readings:

- **(a)** Fig. 6.23 is an offline, teacher-forced evaluation after training. The ESN is fine;
  its output never reaches the filter.
- **(b)** The closed-loop path worked in his original code and broke in the handed-over version.

### Measurement

`comparisons_codes_all/baekf_vs_victor/bias_openloop_check.py` → `results_all/baekf_vs_victor/openloop_fig623/openloop.json`, `figures/fig623_M*.png` there.
For each trained ESN of this repo (20 training ducts), drive the reservoir from rest with the
recorded model forecast of the held-out validation duct (a, b) = (1.15, −0.5), seed 105,
which no ESN was trained on. Compare the readout with the target over the steps after the
washout. NMSE = mean((b_f − target)²) / mean(target²). "vs bias" uses the clean target
y_true − y_model. "vs noisy" uses y_obs − y_model, the quantity training fits; its
all-channel value reproduces the `teacher_forced_val_nmse` recorded at training to < 10⁻⁹ in
all four cases (`reproduces_recorded: true`). The closed-loop columns are the same ESN inside
the filter: `results_all/new_baekf/bias_stage2b_esn/n20/on_M*/report.json` (M = 0.1, 0.2, 0.3; truth 201
nodes, t = 100) and `results_all/baekf_vs_victor/prose_settings/C_biason_Q0/report.json`
(M = 0.15, Victor's case, t = 20).

| M | open loop: NMSE at x = 0.12 vs bias | corr at x = 0.12 | NMSE all mics vs bias | NMSE all mics vs noisy (recorded at training) | closed loop: max\|b_f\| | max\|J\| | b_f RMS, last unit |
|---|---|---|---|---|---|---|---|
| 0.1 | 0.130 | 0.950 | 0.014 | 0.0372 (0.0372) | 0.154 | 1.31 | 0.0211 |
| 0.15 | 0.113 | 0.969 | 0.020 | 0.0295 (0.0295) | 0.159 | 1.47 | 0.0355 |
| 0.2 | 0.108 | 0.983 | 0.010 | 0.0192 (0.0192) | 0.240 | 1.67 | 0.0336 |
| 0.3 | 0.283 | 0.856 | 0.028 | 0.0336 (0.0336) | 0.232 | 2.37 | 0.0341 |

Victor's in-filter ESN, for comparison: max|b_f| = 0, max|J| = 0 in every audited run
(`results_all/baekf_vs_victor/victor_code_diagnostic/*/full_run_report.json`, rescued from `archive/results/`;
WHY_VICTOR_BAEKF_FAILS.pdf §1).

At x = 0.12 the open-loop prediction follows the bias in phase (correlation 0.86–0.98). It
under-predicts the peak amplitudes (`figures/fig623_M0.15.png`), which is why the
single-channel NMSE (0.11–0.28) is higher than the all-channel one (0.010–0.028).

### Verdict: reading (a) is supported

1. **A Fig. 6.23-type figure needs only the offline path.** A teacher-forced ESN of this kind
   tracks the bias at x = 0.12 on a duct it never saw. Such a figure therefore says nothing
   about whether the bias ever reached the filter.
2. **In the handed-over code, the path from the ESN into the filter returns zero.** Three
   code-path defects, with file and line (WHY_VICTOR_BAEKF_FAILS.pdf §1):
   - warm-up: `time_integrate` raises `IndexError` (`references/victor_original/BaEKF/src/bias.py:181-223`,
     failing at `src/utils.py:311`), so the reservoir is never initialised;
   - Jacobian: `state_derivative` raises a broadcast `ValueError`
     (`src/bias.py:175-179` → `src/ML_models/EchoStateNetwork.py:314`), and the notebook
     substitutes zeros;
   - read-out: `get_current_bias` returns `hist[-1][bias_idx]`, which the ESN subclass never
     writes (`src/bias.py:57-59`, `:109-110`, override `:170-173`).
   Both exceptions are caught by bare `except` clauses in the notebook and replaced by zeros.
3. **The warm-up failure follows from the notebook's own configuration.** It is triggered by
   `t_obs[0] == t[0]`, which holds in his own notebook as well (WHY_VICTOR_BAEKF_FAILS.pdf §1).
   So the defect is not an artefact of running his code on this repo's data.
4. **This repo's closed loop is live in every bias-on run** (table, last three columns), and
   `new_baekf/src/bias_esn.py::assert_bias_live` makes a dead bias a hard error rather than a result
   (`new_baekf/tests/test_bias_esn.py::test_dead_bias_raises`).

What this does **not** establish: reading (b) cannot be excluded from the handover alone. The
code state that produced Fig. 6.23 is not available, and his ESN (50 units, L = 10
non-convective realisations) is not the one evaluated here. What the evidence supports is
narrower: the figure is reproducible by an offline evaluation, and the in-filter path in the
delivered code cannot have produced a non-zero bias. His §6.2 sentence *"The bias is estimated
according to the model bias obtained from the ESN training"* is consistent with an offline
figure. The defect is in the code path; the attribution in §6.3.2 (see the section "Earlier comparison: prose settings, our broadband forcing" below) inherits it.

## Earlier comparison: prose settings, our broadband forcing (was `Filter-level comparison against Victor's §6.3 (EKF vs BaEKF under mean-flow mismatch)`)

### Correction, 2026-10-12: the first version of this file compared the wrong metric

His §6.3 numbers 6.029·10⁻⁴ (EKF) and 5.677·10⁻⁴ (BaEKF) are **not** an MSE over c(x), as
his prose says. The code that printed them computes `0.5·((a − 1.2)² + (b + 0.4)²)`, the
MSE of the two parameters (`references/victor_extracted/comparison_plot_comparison/cells/cell_16.py`;
`references/README.md`, prose vs code, #1). The first version (commit cb6cdc4)
set our MSE over c(x) against his parameter MSE and concluded that our bias-aware run C
"beats both published numbers" (0.50× his EKF). **On his metric run C is 1.98× his BaEKF,
worse, not better.** That conclusion is withdrawn. The tables below give both metrics; only
`MSE(a,b)` may be compared with his values.

His code also shows (prose vs code (`references/README.md`) #2–#6) that his prose covariances (P 0.5,
R 5·10⁻⁴, Q 5·10⁻⁶) were not what either of his filters ran with, that his EKF was
noise-free and unforced in its forecast, that his BaEKF observed a different mic set, and
that both started from (a, b) = (4, −2). The runs here use the prose values and the prior
(1, 0), so **none of them is "his conditions"**. They stay as filed, labelled "prose", and are
superseded by the per-filter comparison in the restructure (Phase 4, the top of this file).

Numbers: `results_all/baekf_vs_victor/prose_settings/summary.json` / `summary.md` (`comparisons_codes_all/baekf_vs_victor/victor63_summary.py`); each run
directory has `PROVENANCE.json`.

### Setup common to all runs

Truth: this repo's solver, c(x) = 1.2 − 0.4x, M = 0.15, impedance outlet (Junting's z), 51
nodes, T = 20, broadband forcing (seed 2026; **not** his forcing record). Filter: M = 0,
51 nodes, prior (a, b) = (1.0, 0.0), mics = eq. (6.10), noise σ = 0.02·max|y| = 3.302·10⁻³
(seed 0), assimilation every 0.00889.

### Results at t = 20

| run | setting | a(20) | b(20) | MSE(a,b), his metric | / his BaEKF | MSE over c(x) | innov RMS / σ |
|---|---|---|---|---|---|---|---|
| A | bias off, Q = 0, P₀ ours | 1.43775 | −0.66697 | 6.390e-02 | 112.56 | 1.705e-02 | 6.72 |
| B | bias off, Q_c = 0.5/unit time (prose) | diverged: c(x) < 0 at t = 1.209 (a = 1.298, b = −1.332) | | — | — | — | — |
| C | ESN M = 0.15, Q = 0 | 1.23153 | −0.43542 | 1.124e-03 | 1.98 | 2.996e-04 | 2.59 |
| D | ESN M = 0.15, Q_c = 0.5/unit time | diverged: c(x) < 0 at t = 1.111 (a = −0.207, b = 0.609) | | — | — | — | — |
| E | bias off, P₀ = 0.5 (prose) on state and a, b | diverged: c(x) < 0 at t = 0.053 (a = 0.253, b = −0.284) | | — | — | — | — |
| E2 | bias off, P₀ = 0.5 on a, b only | 1.43771 | −0.66688 | 6.386e-02 | 112.50 | 1.704e-02 | 6.72 |
| F | A + R = 5·10⁻⁴ absolute (prose) | 1.43775 | −0.66537 | 6.347e-02 | 111.81 | 1.714e-02 | 6.73 |
| G | A + state noise Qx = 0.5/unit time | 1.23116 | −0.40485 | **4.971e-04** | **0.88** | 8.275e-04 | 2.36 |
| H | prose P₀, R, Qx, Q_c together | 1.23676 | −0.49448 | 5.139e-03 | 9.05 | 8.835e-04 | 2.24 |
| Victor EKF | published, not reproduced here | | | 6.029e-04 | 1.06 | not published | |
| Victor BaEKF | published, not reproduced here | | | 5.677e-04 | 1.00 | not published | |

Noise-seed spread (seed 0 above, 1–5 in `seeds/`):

| config | metric | per seed 0..5 | median | min | max | max/min |
|---|---|---|---|---|---|---|
| C | MSE(a,b) | 1.12e-03, 1.11e-03, 8.75e-04, 1.19e-03, 1.42e-03, 1.46e-03 | 1.157e-03 | 8.746e-04 | 1.459e-03 | 1.67 |
| G | MSE(a,b) | 4.97e-04, 4.83e-04, 5.28e-04, 4.77e-04, 5.41e-04, 4.76e-04 | 4.902e-04 | 4.758e-04 | 5.405e-04 | 1.14 |
| H | MSE(a,b) | 5.14e-03, 5.89e-03, 5.26e-03, 4.88e-03, 4.95e-03, 4.86e-03 | 5.047e-03 | 4.860e-03 | 5.889e-03 | 1.21 |
| C | over c(x) | 3.00e-04, 3.09e-04, 4.03e-04, 2.43e-04, 3.44e-04, 3.65e-04 | 3.261e-04 | 2.426e-04 | 4.030e-04 | 1.66 |
| G | over c(x) | 8.27e-04, 8.26e-04, 8.71e-04, 8.78e-04, 8.93e-04, 8.46e-04 | 8.584e-04 | 8.264e-04 | 8.933e-04 | 1.08 |
| H | over c(x) | 8.83e-04, 8.10e-04, 7.20e-04, 7.19e-04, 7.00e-04, 6.81e-04 | 7.195e-04 | 6.812e-04 | 8.835e-04 | 1.30 |

### What the runs show, on his metric

- **The two metrics rank the runs differently.** The parameter MSE weighs an error in b as
  much as an error in a; the MSE over c(x) lets a and b errors cancel along the duct
  (c(x) errors of +0.032 at x = 0 and −0.004 at x = 1 for run C). Run C has a small c(x)
  error but b off by −8.9 %, so it ranks first of the converged runs on c(x) and second,
  behind G, on (a, b).
- **G is the only configuration below both his published values** (median 4.90·10⁻⁴ over
  six seeds, all ≤ 5.41·10⁻⁴). G is the bias-off filter with state noise 0.5 per unit time,
  which is the Q his BaEKF code used.
- **C, the ESN bias model with Q = 0, is 1.5–2.6× his BaEKF value** (seeds 8.7·10⁻⁴ to
  1.46·10⁻³).
- **His prose covariance set (H) is 9× his value**; his prose Q_c alone (B, D) and his prose
  P₀ (E) diverge. None of these is what his code ran.
- **A single-seed difference of 5.8 % is not resolvable on either metric:** the
  smallest seed spread here is 1.14×.

### The bias term cannot explain his EKF/BaEKF gap; other differences can

His BaEKF update (`EKF_adaptive_bias_aware_VdP.py:212-231`) is

    y = z − (H x + b)
    S = R + (I + J) H P Hᵀ (I + J)ᵀ + k·RiT·J H P Hᵀ Jᵀ,   RiT = R T⁻¹ (I if R = T)
    K = P Hᵀ S⁻¹,   x⁺ = x + K [ (I + J) y − k·RiT·Jᵀ b ]

With b ≡ 0 and J ≡ 0 (the audited state of his ESN in every run; the project notes §"Verified
findings"; WHY_VICTOR_BAEKF_FAILS.pdf §1; his own log prints `wash_len=1`), every term with J
or b vanishes, including the bias covariance T (his Q_b) and the penalty k (his γ):
S = R + H P Hᵀ, K = P Hᵀ S⁻¹, x⁺ = x + K (z − H x). That is the EKF update, term for term.
**So the 5.8 % gap cannot originate in the bias term.** His §6.3.2 attributes it there: *"This
ensures that differences observed between EKF and BaEKF performance are solely attributable
to the inclusion of the learned bias dynamics."*

The first version of this file went on to call his two runs "the same filter". His code
shows they were not. Besides the dead bias, they differed in (prose vs code (`references/README.md`) #2–#6):
Q (2.5·10⁻¹¹ vs 5·10⁻⁶ per step), P₀, R (2.5·10⁻³ vs 0.04), the data (noise-free vs
0.02·max|y| noise), the mic set (ending at 0.98 vs 1.00), and the forecast (unforced vs
forced). Any of these can produce a 5.8 % difference. The published BaEKF value also does
not equal the last state of the BaEKF log that survives (5.599·10⁻⁴ vs 5.677·10⁻⁴, a gap
larger than the log's rounding), so it came from another execution.

### The unfavourable direction, stated plainly

On his metric, this repo's default filter (A) is 113× his BaEKF value and its bias-aware
filter (C) is 2× it, under prose settings and prior (1, 0) that are not his conditions.
The filter that beats his number here (G) is the one with the per-step state noise this
thesis removes for identifiability. Its σ_a at t = 20 is 0.10, against 1.2·10⁻⁴ for C.
Whether the bias-aware filter beats 5.677·10⁻⁴ on his conditions, his forcing and his prior
is the question of Phase 4; it is not answered here.

His side: his §6.3 truth files are absent, and every `output/` folder in his drop is empty.
His *scalar results and a/b trajectories* are recoverable from the notebook outputs
(`references/victor_extracted/victor_ab_trajectory.csv`); his field data is not.

### Differences between his setup and this one

| | Victor §6.3, from his code | here |
|---|---|---|
| truth solver | FD6 + explicit Euler, Δt 1.00001·10⁻⁵ | SBP(4,2)-SAT + RK4, CFL step |
| forcing | `wave_forcing600 1.csv` (sha256 b42a7f… = `references/forcing/wave_forcing600_1.csv`) | broadband generator, seed 2026 |
| filter forecast | EKF: F x, **no forcing**; BaEKF: forced RK4 | forced RK4 |
| assimilation | every step (2·10⁶ updates) | every 0.00889 (2250 updates) |
| state | [P, U, ξ, a, b], 105; impedance fixed | [p, u, s₁, s₂, a, b], 106; impedance fixed |
| prior (a, b) | **(4, −2)** both filters | (1, 0) |
| P₀ | EKF 0.25 all; BaEKF 5·10⁻³ state, 0.04 / 0.01 on a / b | 0 state, 0.25 on a, b (A, C, F, G); prose 0.5 in E, H |
| R | EKF 2.5·10⁻³; BaEKF 0.04 (T = 4·10⁻⁴, k = 1) | (0.02·max\|y\|)² = 1.09·10⁻⁵; prose 5·10⁻⁴ in F, H |
| Q state | EKF 2.5·10⁻¹¹/step (2.5·10⁻⁶/unit t); BaEKF 5·10⁻⁶/step (0.5/unit t) | 0 (A–F); 0.5 in G, H |
| Q (a, b) | as Q state | 0 (A, C, E, F, G); 0.5 in B, D, H |
| noise | EKF none; BaEKF 0.02·max\|y\| | 0.02·max\|y\|, seed 0 (1–5 in seeds/) |
| mics | EKF eq. (6.10); BaEKF ends at x = 1.00 | eq. (6.10) |
| bias model | ESN 50 units; in-filter output ≡ 0 | ESN 200 units, 20 training ducts, live |
| published metric | 0.5((a−1.2)² + (b+0.4)²) at the final step | both, at t = 20 |
