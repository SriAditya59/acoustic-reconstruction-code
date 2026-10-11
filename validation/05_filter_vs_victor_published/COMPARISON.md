# Filter-level comparison against Victor's §6.3 (EKF vs BaEKF under mean-flow mismatch)

Reference values and page citations: `validation/REFERENCE_VALUES.md` ([V] p. 71 (82)).
Every number below is from `summary.json` / `summary.md` in this folder (written by
`scripts/validation/victor63_summary.py` from each run's `report.json` or `diverged.json`);
each run directory has its `PROVENANCE.json`.

**Run B verdict: no.** Victor's Q_c (0.5 per unit time) on this filter does not reproduce his
MSE_c = 6.029·10⁻⁴. It diverges: c(x) < 0 at t = 1.209. With *all* of his covariances
(run H: his P₀, R, Qx and Q_c together) the filter does land near his number:
MSE_c(20) = 8.8·10⁻⁴ for seed 0 and 6.8–8.8·10⁻⁴ over six noise seeds, 1.13–1.47× his value.
The ingredient that matters is his *state* process noise Qx (run G), not Q_c.

## Setup common to all runs

Truth: this repo's solver, c(x) = 1.2 − 0.4x, M = 0.15, impedance outlet (Junting's z), 51
nodes, T = 20, broadband forcing (seed 2026). Filter: M = 0 (`--mach-filter 0`), 51 nodes,
prior (a, b) = (1.0, 0.0), mics = Victor's eq. (6.10) set (`--convention thesis`), noise
σ = 0.02·max|y| = 3.302·10⁻³ (seed 0), assimilation every 0.00889 (the requested 0.01
rounded to whole truth samples). MSE_c is the mean over the filter's 51 nodes on [0, 1] at
t = 20; `mse_c_mics` (over the 10 mics) is in each report and differs by < 6 %.

## Results

| run | setting | a(20) | b(20) | MSE_c(20) | RMS_c(20) | MSE_c / Victor EKF | innov RMS / σ | loop s |
|---|---|---|---|---|---|---|---|---|
| A | bias off, Q = 0, P₀ ours (0, 0.25, 0.25) | 1.43775 | −0.66697 | 1.705e-02 | 1.306e-01 | 28.28 | 6.72 | 125 |
| B | bias off, his Q_c = 0.5/unit time | diverged: c(x) < 0 at t = 1.209 (a = 1.298, b = −1.332) | | — | — | — | — | — |
| C | ESN M = 0.15, Q = 0 | 1.23153 | −0.43542 | **2.996e-04** | 1.731e-02 | **0.50** | 2.59 | 69 |
| D | ESN M = 0.15, his Q_c | diverged: c(x) < 0 at t = 1.111 (a = −0.207, b = 0.609) | | — | — | — | — | — |
| E | bias off, his P₀ = 0.5 (state and a, b) | diverged: c(x) < 0 at t = 0.053 (a = 0.253, b = −0.284) | | — | — | — | — | — |
| E2 | bias off, P₀ = 0.5 on a, b only | 1.43771 | −0.66688 | 1.704e-02 | 1.306e-01 | 28.27 | 6.72 | 79 |
| F | A + his R = 5·10⁻⁴ absolute | 1.43775 | −0.66537 | 1.714e-02 | 1.309e-01 | 28.43 | 6.73 | 111 |
| G | A + his state noise Qx = 0.5/unit time | 1.23116 | −0.40485 | 8.275e-04 | 2.877e-02 | 1.37 | 2.36 | 69 |
| H | his P₀, R, Qx, Q_c together | 1.23676 | −0.49448 | 8.835e-04 | 2.972e-02 | 1.47 | 2.24 | 68 |
| **Victor EKF** | **published, not reproduced here** | | | **6.029e-04** | 2.455e-02 | 1.00 | | |
| **Victor BaEKF** | **published, not reproduced here** | | | **5.677e-04** | 2.383e-02 | 0.94 | | |

Noise-seed spread (seed 0 is the row above; seeds 1–5 in `seeds/`):

| config | seeds | MSE_c(20) per seed 0..5 | median | min | max | max/min |
|---|---|---|---|---|---|---|
| C | 6, none diverged | 3.00e-04, 3.09e-04, 4.03e-04, 2.43e-04, 3.44e-04, 3.65e-04 | 3.26e-04 | 2.43e-04 | 4.03e-04 | 1.7 |
| G | 6, none diverged | 8.27e-04, 8.26e-04, 8.71e-04, 8.78e-04, 8.93e-04, 8.46e-04 | 8.58e-04 | 8.26e-04 | 8.93e-04 | 1.1 |
| H | 6, none diverged | 8.83e-04, 8.10e-04, 7.20e-04, 7.19e-04, 7.00e-04, 6.81e-04 | 7.20e-04 | 6.81e-04 | 8.83e-04 | 1.3 |

What the runs separate:

- **A vs G: his state noise is what brings MSE_c to his level.** Adding Qx = 0.5/unit time,
  and nothing else, takes MSE_c from 1.7·10⁻² to 8.3·10⁻⁴ (20× lower). The innovation drops
  from 6.7σ to 2.4σ. The state correction now absorbs most of the missing convection, so
  (a, b) no longer have to.
- **B, D, E: his other settings make this filter diverge.** Q_c = 0.5/unit time on (a, b)
  without state noise lets the mean-flow misfit drive the parameters through c = 0 within
  1.2 time units, with or without the ESN. P₀ = 0.5 on the state sends a to 0.25 at the
  first large innovations (t ≈ 0.04). E2 shows that the parameter part of his P₀ is
  harmless (= A); the state part is not.
- **F: his absolute R changes nothing.** MSE_c moves by 0.5 %.
- **H: his full covariance set is stable here and lands within 1.1–1.5× of his number.**
  The price is the one the project notes records for his filter: σ_a = 0.60 at t = 20 (vs
  1.2·10⁻⁴ in C), and MSE_c(t) wanders (1.6·10⁻³ at t = 5, 2.0·10⁻³ at t = 10,
  8.8·10⁻⁴ at t = 20). The filter itself reports (a, b) as essentially undetermined. A
  low final MSE_c here is a sample from a random walk, not a converged identification.
- **C: the bias-aware filter without state noise beats both published numbers.**
  MSE_c = 3.0·10⁻⁴ (median over 6 seeds 3.3·10⁻⁴, all below 4.1·10⁻⁴) with σ_a = 1.2·10⁻⁴.
  The ESN was live: max|b_f| = 0.159, max|J| = 1.47 (`assert_bias_live` passed). This is
  the honest like-for-like with his BaEKF: our 0.50× his EKF value, against his 0.94×.

## Hypothesis test: did the Q ablation predict his result?

The ablation (`results/ablation_Q/ablation.md`, the project notes §"Stage results") found that Q on
(a, b) governs this filter's behaviour, and that his 0.5/unit time already costs +4.8 % in a
at M = 0 (run C2 there: MSE_c = 9.75·10⁻⁴). Run B tests whether that Q alone reproduces his
§6.3 number under mismatch. **It does not: B diverges.** The ablation alone did not predict
his result. Runs G and H show what does: his Q only works because his Qx lets the state
soak up the mismatch. Candidate causes for the remaining 1.1–1.5× gap between H and his
value, none tested here:

- time integration: his Δt = 10⁻⁵ explicit Euler with a correction every step (2·10⁶ updates)
  vs RK4 at the CFL step with an update every 0.00889 (2250 updates); Qx enters per step in
  his, per unit time here;
- spatial scheme: his sixth-order FD (unstable on its own, max Re λ = +0.193, the project notes) vs
  SBP(4,2)-SAT;
- noise: his σ = 0.02 absolute ([V] §6.2.2, p. 51 (62)) vs 0.02·max|y| = 3.3·10⁻³ here, and
  a different realisation;
- forcing: his recorded signal vs this repo's broadband forcing (seed 2026);
- his augmented state carries ξ and the bias; impedance fixed in both.

## The EKF and BaEKF updates are identical when the bias is dead

His update (`externals/victor_baekf/EKF_adaptive_bias_aware_VdP.py:212-231`) is

    y = z − (H x + b)
    S = R + (I + J) H P Hᵀ (I + J)ᵀ + k·RiT·J H P Hᵀ Jᵀ,   RiT = R T⁻¹ (I if R = T)
    K = P Hᵀ S⁻¹,   x⁺ = x + K [ (I + J) y − k·RiT·Jᵀ b ]

With b ≡ 0 and J ≡ 0, which is the audited state of his ESN in every run (the project notes
§"Verified findings"; WHY_VICTOR_BAEKF_FAILS.pdf §1), every term carrying J or b vanishes:
S = R + H P Hᵀ, K = P Hᵀ S⁻¹, x⁺ = x + K (z − H x). That is the EKF update, term for term.
The bias covariance T (his Q_b) and the penalty k (his γ = 1.0) enter only through `RiT`,
and every `RiT` term carries J or b, so they drop out too. His §6.3.3 lists P, R, Qx, Q_c
as identical for both filters. **Under the audited code path his two §6.3 runs are therefore
the same filter.** The 5.8 % difference between 6.029·10⁻⁴ and 5.677·10⁻⁴ cannot come from
the bias dynamics. He attributes it to them in §6.3.2: *"This ensures that differences observed
between EKF and BaEKF performance are solely attributable to the inclusion of the learned
bias dynamics."*

What could produce it: a different noise realisation or code state between his two runs
(not recoverable: the 40 `num_*.npz` truth files are absent from the handover). The
size is plausible from noise alone: run H, i.e. his covariance set on this filter, varies by
max/min = 1.3 across six noise seeds, five times his 5.8 % gap. **A single-seed 5.8 %
difference in MSE_c is not resolvable in this setting.**

## The unfavourable direction, stated plainly

Our default filter (run A: no bias model, no state noise) is **28× worse** than his
published EKF on his case: MSE_c 1.7·10⁻² against 6.0·10⁻⁴. The mechanism is the design
choice of this thesis. His per-step full-state correction absorbs the mean-flow mismatch into
p, u, which keeps c(x) near truth by not asking (a, b) to explain the data (run G
reproduces this). Removing that correction is what makes (a, b) identifiable at all
(the project notes: his closed loop fits the mics equally well for a = 0.17 to 1.27, and the
identical twin ends at a = 0.032), and it exposes model error as parameter bias. The
bias-aware filter (run C) is the fix, and with it the comparison favours this repo.

Caveats on his side of the table:

- His §6.3 runs are **unreproducible**: the truth files (`num_*.npz`, 40 of them) are not in
  the handover, so the 6.029·10⁻⁴ / 5.677·10⁻⁴ rest on his printed numbers alone.
- His code, executed here, does not show the convergence his §6 figures show: the identical
  twin ends at a = 0.032 at t = 20 (the project notes §"Verified findings";
  `archive/results/tuesday/twin_t20/`).

## Differences between his setup and this one

| | Victor §6.3 | here |
|---|---|---|
| truth solver | his LEE, sixth-order central FD + explicit Euler | SBP(4,2)-SAT + RK4, energy-stable |
| truth Δt | 10⁻⁵ | RK4 at the CFL step of the truth grid |
| filter model | his non-convective LEE, same scheme | this solver at M = 0 |
| filter time step | 10⁻⁵ explicit Euler | RK4, CFL step of the current c(x) |
| assimilation | every step (2·10⁶ updates over T = 20) | every 0.00889 (2250 updates) |
| state | [P, U, ξ, a, b] (+ bias in BaEKF), 105 entries; impedance fixed | [p, u, s₁, s₂, a, b], 106 entries; impedance fixed |
| state variables | P, U (his scaling) | physical p, u |
| P₀ | 0.5 on everything | 0 on the state, 0.25 on a, b (A, C, F, G); his in E, H |
| R | 5·10⁻⁴ absolute | (0.02·max\|y\|)² = 1.09·10⁻⁵ (A–E, G); his in F, H |
| Qx (state) | 5·10⁻⁶ per step = 0.5 per unit time | 0 (A–F); his in G, H |
| Q_c (a, b) | 5·10⁻⁶ per step = 0.5 per unit time | 0 (A, C, E, F, G); his in B, D, H |
| measurement noise | σ = 0.02 absolute | σ = 0.02·max\|y\| = 3.302·10⁻³, seed 0 (1–5 in seeds/) |
| mics | eq. (6.10) | eq. (6.10) (`--convention thesis`) |
| forcing | his recorded broadband signal | broadband, seed 2026 |
| bias model | ESN, 50 units, L = 10 auxiliary ensemble; in-filter output ≡ 0 | ESN, 200 units, 20 training ducts at M = 0.15 on these mics, closed-loop selected; live |
| MSE_c | "at the final iteration", grid not stated | 51 filter nodes on [0, 1] at t = 20 (mics: `mse_c_mics`) |
