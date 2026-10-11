# Reference values: published predecessor numbers

Every published number this repo is checked against, each with its source.
Format: **value** | document | section / equation / table | page.

Verified on 2026-10-11 against the PDFs on this machine (outside the repo, not copied in):

- **[V]** Victor Barrero, master's thesis: `../Mayneed/files/Master_Thesis_Barrero.pdf`
  (md5 `1a781d913476e37ffee126dd850f7a93`; `../Mayneed/files/old/` holds an identical copy).
  Pages are given as *printed page (PDF page)*.
- **[J]** Junting Yao et al., preprint, SSRN 5847090: `../Mayneed/files/ssrn-5847090.pdf`
  (md5 `3cc98396375df57e17dc277727c53624`). Printed page = PDF page.

Every line below was checked against the PDF text (pdftotext), and eq. 6.9 also against
the rendered page, because pdftotext drops the ξ glyph. Nothing here is `[unverified-locally]`.
Where the task prompt's seeded value differs from the document, the document's value is
used and the difference is marked **PROMPT DIFFERS**.

## Junting Yao et al. [J]

| quantity | value | where | page |
|---|---|---|---|
| speed of sound (non-dim.) | c = 1 | Table 1 | 17 |
| heat capacity ratio | γ = 1.4 | Table 1 | 17 |
| Mach number | Ma = 0 | Table 1 | 17 |
| duct length | L = 1 | Table 1 | 17 |
| total time | T = 200 | Table 1 | 17 |
| inlet reflection | R_in = 0 | Table 1 | 17 |
| outlet impedance | z1p = 3.464, z2p = 32.78, z1u = 7.588, z2u = −0.5931 | Table 1 | 17 |
| physical speed of sound | c_ref = 343 m/s | §4.1 | 14, 15 |
| forcing band | He ∈ [0, 2.33] ↔ freq ∈ [0, 800] Hz | §4.1 | 15 |
| physical time | T = 200 ↔ "T̃ ≈ 0.583 s" | §4.1 | 16 |
| grid, time step | Nx = 51, Δx = 0.02; Δt = 1.25·10⁻⁵ (Nt = 400 000 per t_unit = 5) | §4.1 | 16 |
| scheme | sixth-order central FD + explicit Euler | §4.1 | 16, 17 |
| stiffness ratio | ≈ 118522 | §4.1, eq. (31) | 17 |
| mics | 10 at x = 0.02, 0.12, 0.22 … 0.92 (spacing 0.1; inlet and outlet excluded) | §4.1; App. E, eq. (E.2) | 18; 54 |
| noise | white Gaussian, SNR = 10 dB, spatially and temporally uncorrelated | §4.1 | 18 |

Length scale, two derivations (arithmetic on the values above, not printed in [J]):
from time, L = T̃·c_ref/T = 0.583 × 343 / 200 = 0.9998 m;
from the forcing band, L = He·c_ref/freq = 2.33 × 343 / 800 = 0.999 m. [J] never defines He;
this second derivation assumes He = f L / c. With He = 2π f L / c it would give 0.159 m,
which contradicts the first, so the two agree only under He = f L / c.
**PROMPT DIFFERS:** the prompt seeds "T = 200 ↔ 0.5835 s" and derives 1.001 m; [J] prints
"≈ 0.583 s". The conclusion L ≈ 1 m is unchanged.

### Published method results [J] — Table 2, p. 38

Metric: **accuracy η = 1 − RMSE / RMS_ref** of the reconstructed field, over t = 175–200
(Table 2 caption). These are field-reconstruction accuracies, not errors in a
reflection coefficient and not errors in c(x).

| field | EKF | PINN | MMM |
|---|---|---|---|
| p, no noise | 97.39 % | 93.61 % | 88.07 % |
| p, noise (10 dB) | 95.65 % | 83.58 % | 15.18 % |
| u, no noise | 97.92 % | 83.59 % | 17.44 % |
| u, noise (10 dB) | 91.84 % | 49.27 % | 15.84 % |

Reflection coefficient R_out (§4.4, pp. 38–42): reported only as figures, no number.
The text says MMM "performs well in this case, particularly in phase estimation" (p. 42).

Internal inconsistency in [J]: the conclusion (§5, p. 42) says the EKF maintains "over 96%
accuracy even in the presence of measurement noise"; Table 2 gives 91.84 % for u with noise.

## Victor Barrero, master's thesis [V]

| quantity | value | where | page |
|---|---|---|---|
| speed-of-sound profile | c(x) = a + b x, a = 1.2, b = −0.4 | §6.1, §6.2, §6.3.1 | 64 (75) for §6.3 |
| §6.1 non-convective EKF: grid, length | Nx = 51, L = 1 | §6.1 | 37 (48) |
| §6.1 time | T_total = 50 (50 units of T = 1), Nt = 10⁶ per unit, Δt = 10⁻⁶ | §6.1 | 37 (48) |
| §6.1 augmented state | x_aug = [P U ξ z1p z2p z1u z2u a b] | eq. (6.9) | 45 (56) |
| §6.1 result, MSE_c at final iteration | 7.376·10⁻⁸ | §6.1.3 | 46 (57) |
| mic set | x = {0.02, 0.12, 0.22, 0.34, 0.44, 0.54, 0.66, 0.76, 0.86, 0.98} | eq. (6.10) | 50 (61) |
| §6.2 convective BaEKF: time | T_total = 25, Nt = 10⁵ per unit, Δt = 10⁻⁵, M = 0.15 | §6.2 | 49–50 (60–61) |
| §6.2 ESN training data | auxiliary ensemble of L = 10 non-convective realizations | §6.2.2 | 51 (62) |
| §6.2 ESN size | N_units = 50 | §6.2.2 | 52 (63) |
| measurement noise | σ = 0.02 absolute: y_raw = y_true + ε, ε ~ N(0, σ²); §6.3 reuses "the same … noise model" | §6.2.2; §6.3.2 | 51 (62); 65 (76) |
| §6.2 covariances | R = 4·10⁻⁶; Qx = 5·10⁻⁶, Q_zi = 5·10⁻⁵, Q_c = 5·10⁻⁶; Q_b = 5·10⁻⁶ | §6.2 | 53 (64) |
| Fig. 6.23 caption | "Bias estimation of the second microphone at x = 0.12" | §6.2 | 59 (70) |
| §6.3 mismatch case | truth convective LEE at M = 0.15; both filters non-convective (M = 0) | §6.3, §6.3.3 | 64 (75), 66 (77) |
| §6.3 time | T_total = 20 (20 units of T = 1), Nt = 10⁵ per unit, Δt = 10⁻⁵ | §6.3.1 | 64 (75) |
| §6.3 grid | Nx = 51, Δx = 0.02, sixth-order central FD | §6.3.1 | 64 (75) |
| §6.3 outlet | impedance z fixed at Junting's values, not estimated | §6.3.1 | 65 (76) |
| §6.3 covariances | P = 5·10⁻¹, R = 5·10⁻⁴, Qx = 5·10⁻⁶, Q_c = 5·10⁻⁶, Q_b = 5·10⁻⁶, γ = 1.0 | §6.3.3 | 66 (77) |
| **§6.3 headline** | **MSE_c,BaEKF = 5.677·10⁻⁴, MSE_c,EKF = 6.029·10⁻⁴**, "at the final iteration" | §6.3.3 | 71 (82) |

Derived from the headline (arithmetic, not printed in [V]): RMS_c = √MSE_c = 0.02383 (BaEKF),
0.02455 (EKF); BaEKF lower by (6.029 − 5.677)/6.029 = 5.8 %.

The §6.1 Δt (10⁻⁶) differs from §6.2/§6.3 (10⁻⁵).

### Quotations [V], verbatim

- §6.3.2, p. 66 (77): *"This ensures that differences observed between EKF and BaEKF
  performance are solely attributable to the inclusion of the learned bias dynamics."*
- §6.2, p. 59 (70), on Fig. 6.23: *"the ESN bias model accurately predicts the bias over time"*.
- §6.2, p. 59 (70): *"The bias is estimated according to the model bias obtained from the
  ESN training."*
- §6.3.3, p. 72 (83): *"The coefficients a and b converge toward their true values in all cases"*.
- §7, p. 75 (86), limitations: *"Velocity-bias identifiability: The one-dimensional LEE do not
  constrain constant velocity offsets, leading to an identifiability gap in short assimilation
  windows. This structural ambiguity remains even under bias-aware formulations unless
  additional physical constraints are imposed."*
  **PROMPT DIFFERS:** the prompt quotes this as "do not constrain convective velocity bias …"
  and ends the sentence at "formulations." The thesis says *constant velocity offsets* and the
  sentence continues *"unless additional physical constraints are imposed."* Use the thesis text.

## Unit conversion: Victor's process noise vs `--q-param` / `--q-state`

[V] prints Q_c = 5·10⁻⁶ and Qx = 5·10⁻⁶ without a unit. His code adds Q once per prediction
step: `P = Φ P Φᵀ + Q` (`externals/victor_baekf/EKF_adaptive_bias_aware_VdP.py:206`), predict
runs every model step, `Q_state = (5e-6) * np.eye(n_base)` (notebook
`ab_acoustic_forcing_c_param_convective_test.ipynb`, cell 5), and the multi-step variant uses
`ekf.Q = Nt * Q` (cell 6), i.e. Q is per base step. In §6.3 a base step is Δt = 10⁻⁵.

A random walk with variance q per step of Δt has variance q/Δt per unit time:

    5·10⁻⁶ per step / 10⁻⁵ per step = 0.5 per unit time

`run_ekf.py --q-param` and `--q-state` are per unit time. **Victor's setting is
`--q-param 0.5` (and `--q-state 0.5`), not `5e-6`.** `5e-6` per unit time is 10⁵ times
smaller and indistinguishable from 0 (`results/ablation_Q/ablation.md`, runs C/D).

Victor's R = 5·10⁻⁴ is absolute (`--r-abs 5e-4`). On the §6.3 truth here
(σ_obs = 3.302·10⁻³) it equals `--r-scale` 45.9
(`05_filter_vs_victor_published/F_biasoff_Q0_Rvictor/report.json`, `r_scale_equivalent`).
