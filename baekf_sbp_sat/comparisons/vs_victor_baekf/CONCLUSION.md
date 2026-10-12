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

Data: `results/his_conditions/summary.{json,md}` (BaEKF conditions, 6 noise seeds per
configuration), `ekf/comparisons/vs_victor_ekf/results/` (EKF conditions, noise-free, one
run each), `results/level2/level2.json`, `results/figures/`. Every run has `PROVENANCE.json`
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
(`baekf_sbp_sat/results/bias_esn_training/n20_M0.15_baekfmics_{bb,victor}`). Held-out duct,
closed loop: innovation 1.68σ (broadband) and 1.96σ (his record) against 5.50σ / 3.52σ
bias-off. Teacher-forced NMSE 0.029 / 0.186. Their hyperparameters were selected from the
validation prior (1, 0): from his prior (4, −2) every candidate, and the bias-off filter,
diverged on the held-out duct (first attempt, `esn_bb.log` in the session record).

## Level 2: trajectories from his prior (`results/level2/`)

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

`FIGURE_MAP.md` lists all 81 figures his notebooks stored. For §6.3: Figs. 6.28, 6.36,
6.37, 6.38 have our panel (`results/figures/fig_6_*_ours.png`). Figs. 6.29–6.35 (pressure and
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
  (`references/victor_extracted/PROSE_VS_CODE_DIFF.md` #2–#4).
- §6.3, p. 71 (82): his MSE_c is described as the MSE of the reconstructed profile c(x); the code
  computes the parameter MSE (PROSE_VS_CODE_DIFF #1).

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

| his claim | his value | §/p. | our comparable value | our file | match? | defence |
|---|---|---|---|---|---|---|
| §6.3 EKF parameter MSE at t = 20 | 6.029·10⁻⁴ | §6.3.3 p. 71 | 9.0·10⁻³ (our prior); 0.40 with his EKF cov. and prior | `ekf/comparisons/vs_victor_ekf/results/` | ours worse | **D9**: no defence quantified. Candidates, untested: D5 (his 2·10⁶ updates vs our 2000), D2 (his truth is his own FD6 + Euler scheme, ours ours; no M = 0.15 solver comparison exists) |
| §6.3 BaEKF parameter MSE at t = 20 | 5.677·10⁻⁴ | §6.3.3 p. 71 | 1.04·10⁻² (his BaEKF cov. and prior, bias off); ESN from his prior fails, from ours 1.37·10⁻² | `results/his_conditions/` | ours worse | **D9**: no defence quantified (same candidates; his ESN contributed nothing, so his value is a plain-EKF value) |
| EKF/BaEKF gap 5.8 % is due to the bias dynamics | 5.8 % | §6.3.2 p. 66 | his bias ≡ 0; his runs differ in Q, P₀, R, noise, mics; our seed spread ≥ 1.14× | this file; PROSE_VS_CODE_DIFF | not comparable | **D1**: noise-realisation spread ≥ 1.14× vs a 5.8 % gap (the forcing part of D1 is closed: same record) |
| a, b converge quickly and stay close (§6.3) | qualitative | §6.3.3 p. 71 | his own log: within 5 % only from t ≈ 18.4 | `references/victor_extracted/victor_ab_trajectory.csv` | not comparable | — (his text vs his own data) |
| BaEKF converges faster than EKF | qualitative | §6.3.3 p. 71 | his logs: BaEKF a above EKF a until t ≈ 5 | same | not comparable | — (his text vs his own data) |
| §6.3 field MSEs (MSE_p 8.744·10⁻⁵ / 1.445·10⁻⁵, MSE_u 0.2773 / 0.1366, inlet/outlet) | as listed | §6.3.3 pp. 68–70 | — | — | NOT MEASURED | needs a field log in `run_ekf.py` |
| both filters reproduce the main features of p | qualitative | §6.3.3 p. 67 | — | — | NOT MEASURED | field log |
| §6.1 MSE_c over c(x) | 7.376·10⁻⁸ | §6.1.3 p. 46 | Stage 1, t = 20: 4.48·10⁻⁸ | `ekf/results/stage1_baseline/t20` | not comparable | D3 (he estimates six unknowns incl. impedance, we two) and a horizon difference (his T = 50, ours 20) |
| ESN predicts the bias accurately (Fig. 6.23) | qualitative | §6.2 p. 59 | teacher-forced corr 0.86–0.98 | `results/openloop_fig623/` | agrees (open loop) | — |
| his §6.3 runs as published | — | — | field data absent; scalars and a/b recovered from notebook outputs | `references/victor_extracted/` | his unreproducible (fields) | D6 |

D9 rows: **2**, the two headline values. Each needs a run (D5: assimilate every truth sample
on his conditions; D2: an M = 0.15 head-to-head of the solvers,
`solver_new/comparisons/vs_victor/COMPARISON.md`) or a sentence in §Limitations.

## His code on our data

Not re-run in this pass: the one execution of his complete pipeline on our solver's data took
8,554 s of filter loop (2.4 h, 2,000,001 steps), beyond the 60-minute box. That execution,
under his §6.3 BaEKF conditions (our truth at M = 0.15, his forcing, baekf mics, prior (4, −2)),
ended at a = −0.017, b = +0.032 with max|b_f| = max|J| = 0
(`archive/results/baekf_plugin/full_run_report.json`, WHY_VICTOR_BAEKF_FAILS.pdf §2).
His extracted outputs carry all three comparison levels here.

## What this changes for the thesis

- The headline "our BaEKF beats his" is withdrawn twice over: on his metric (2×, prose settings
  and our forcing), and on his conditions (17–46×).
- On his narrowband record (He ≤ 0.64) every filter of ours does worse than on the broadband
  forcing of `prose_settings` (G: 4.97·10⁻⁴ there, 1.04·10⁻² here with his covariances). The
  forcing's bandwidth sets how much the data say about (a, b).
- From a prior 2.8σ away (P₀ σ = 0.5 vs |b₀ − b| = 1.6), our Q = 0 filter is not robust: it
  locks onto b ≈ +2. A far-prior guard (inflate P₀, or Q > 0 for an initial window) is the
  missing piece; it is in the optional list (restructure prompt §5, item 5).
