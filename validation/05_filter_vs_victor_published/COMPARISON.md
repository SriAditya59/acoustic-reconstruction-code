# Filter-level comparison against Victor's §6.3 (EKF vs BaEKF under mean-flow mismatch)

## Correction, 2026-10-12: the first version of this file compared the wrong metric

His §6.3 numbers 6.029·10⁻⁴ (EKF) and 5.677·10⁻⁴ (BaEKF) are **not** an MSE over c(x), as
his prose says. The code that printed them computes `0.5·((a − 1.2)² + (b + 0.4)²)`, the
MSE of the two parameters (`references/victor_extracted/comparison_plot_comparison/cells/cell_16.py`;
`references/victor_extracted/PROSE_VS_CODE_DIFF.md` #1). The first version (commit cb6cdc4)
set our MSE over c(x) against his parameter MSE and concluded that our bias-aware run C
"beats both published numbers" (0.50× his EKF). **On his metric run C is 1.98× his BaEKF,
worse, not better.** That conclusion is withdrawn. The tables below give both metrics; only
`MSE(a,b)` may be compared with his values.

His code also shows (PROSE_VS_CODE_DIFF #2–#6) that his prose covariances (P 0.5,
R 5·10⁻⁴, Q 5·10⁻⁶) were not what either of his filters ran with, that his EKF was
noise-free and unforced in its forecast, that his BaEKF observed a different mic set, and
that both started from (a, b) = (4, −2). The runs here use the prose values and the prior
(1, 0), so **none of them is "his conditions"**. They stay as filed, labelled "prose", and are
superseded by the per-filter comparison in the restructure (Phase 4,
`baekf_sbp_sat/comparisons/vs_victor_baekf/`).

Numbers: `summary.json` / `summary.md` (`scripts/validation/victor63_summary.py`); each run
directory has `PROVENANCE.json`.

## Setup common to all runs

Truth: this repo's solver, c(x) = 1.2 − 0.4x, M = 0.15, impedance outlet (Junting's z), 51
nodes, T = 20, broadband forcing (seed 2026; **not** his forcing record). Filter: M = 0,
51 nodes, prior (a, b) = (1.0, 0.0), mics = eq. (6.10), noise σ = 0.02·max|y| = 3.302·10⁻³
(seed 0), assimilation every 0.00889.

## Results at t = 20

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

## What the runs show, on his metric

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

## The bias term cannot explain his EKF/BaEKF gap; other differences can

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
shows they were not. Besides the dead bias, they differed in (PROSE_VS_CODE_DIFF #2–#6):
Q (2.5·10⁻¹¹ vs 5·10⁻⁶ per step), P₀, R (2.5·10⁻³ vs 0.04), the data (noise-free vs
0.02·max|y| noise), the mic set (ending at 0.98 vs 1.00), and the forecast (unforced vs
forced). Any of these can produce a 5.8 % difference. The published BaEKF value also does
not equal the last state of the BaEKF log that survives (5.599·10⁻⁴ vs 5.677·10⁻⁴, a gap
larger than the log's rounding), so it came from another execution.

## The unfavourable direction, stated plainly

On his metric, this repo's default filter (A) is 113× his BaEKF value and its bias-aware
filter (C) is 2× it, under prose settings and prior (1, 0) that are not his conditions.
The filter that beats his number here (G) is the one with the per-step state noise this
thesis removes for identifiability. Its σ_a at t = 20 is 0.10, against 1.2·10⁻⁴ for C.
Whether the bias-aware filter beats 5.677·10⁻⁴ on his conditions, his forcing and his prior
is the question of Phase 4; it is not answered here.

His side: his §6.3 truth files are absent, and every `output/` folder in his drop is empty.
His *scalar results and a/b trajectories* are recoverable from the notebook outputs
(`references/victor_extracted/victor_ab_trajectory.csv`); his field data is not.

## Differences between his setup and this one

| | Victor §6.3, from his code | here |
|---|---|---|
| truth solver | FD6 + explicit Euler, Δt 1.00001·10⁻⁵ | SBP(4,2)-SAT + RK4, CFL step |
| forcing | `wave_forcing600 1.csv` (sha256 b42a7f… = `data/wave_forcing600_1.csv`) | broadband generator, seed 2026 |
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
