# references/

**This folder is an input. Never delete it.** The thesis depends on everything here.

Read-only inputs. The machine-readable mirrors of the sections below are files:
`reference_values.json` and `forcing/forcing_registry.json`.

| path | what | in git |
|---|---|---|
| `pdfs/Master_Thesis_Barrero.pdf` | Victor's thesis, md5 `1a781d91…`, sha256 `ada53e07…` | no (third party) |
| `pdfs/ssrn-5847090.pdf` | Yao et al. preprint, md5 `3cc98396…`, sha256 `97da5f88…` | no (third party) |
| `victor_original/` | Victor's complete code drop, as received ("Final Code_victor orginal", renamed: the space and typo break shell commands). **Read-only.** SHA-256 of all 58 files: `victor_original.sha256` | no (third party) |
| `forcing/wave_forcing600_1.csv` | Victor's forcing record, sha256 `b42a7f…` | yes |
| `forcing/forcing_registry.json` | every forcing record and which results it belongs to (section "Forcing registry" below) | yes |
| `reference_values.json` | every published predecessor number, mirrored from the section "Reference values" below; `env/tools/harvest_results.py` checks each Junting `text` appears verbatim in this README and copies the values into `results/results.json` | yes |

`victor_original/` is unchanged since it arrived: its SHA-256 list, taken before the first
extraction on 2026-10-12, matched again after every later move. No code imports from it:
`predecessor_benchmarks/solver_vs_victor/` re-implements his scheme and his operator.

His notebooks load `../data_forcing/wave_forcing600 1.csv` (a space, not an underscore).
Every copy of that record on this machine has the same SHA-256 as
`forcing/wave_forcing600_1.csv`, including `Victor_finalcode/data_forcing/wave_forcing600 1.csv`
from the first handover.

## Reference values: published predecessor numbers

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

### Junting Yao et al. [J]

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

#### Published method results [J] — Table 2, p. 38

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

### Victor Barrero, master's thesis [V]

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
| measurement noise (prose; **code**: §6.3 EKF noise-free, BaEKF σ = 0.02·max\|y\|) | σ = 0.02 absolute: y_raw = y_true + ε, ε ~ N(0, σ²); §6.3 reuses "the same … noise model" | §6.2.2; §6.3.2 | 51 (62); 65 (76) |
| §6.2 covariances | R = 4·10⁻⁶; Qx = 5·10⁻⁶, Q_zi = 5·10⁻⁵, Q_c = 5·10⁻⁶; Q_b = 5·10⁻⁶ | §6.2 | 53 (64) |
| Fig. 6.23 caption | "Bias estimation of the second microphone at x = 0.12" | §6.2 | 59 (70) |
| §6.3 mismatch case | truth convective LEE at M = 0.15; both filters non-convective (M = 0) | §6.3, §6.3.3 | 64 (75), 66 (77) |
| §6.3 time | T_total = 20 (20 units of T = 1), Nt = 10⁵ per unit, Δt = 10⁻⁵ | §6.3.1 | 64 (75) |
| §6.3 grid | Nx = 51, Δx = 0.02, sixth-order central FD | §6.3.1 | 64 (75) |
| §6.3 outlet | impedance z fixed at Junting's values, not estimated | §6.3.1 | 65 (76) |
| §6.3 covariances (prose; **his code differs**, see below) | P = 5·10⁻¹, R = 5·10⁻⁴, Qx = 5·10⁻⁶, Q_c = 5·10⁻⁶, Q_b = 5·10⁻⁶, γ = 1.0 | §6.3.3 | 66 (77) |
| **§6.3 headline** | **MSE_c,BaEKF = 5.677·10⁻⁴, MSE_c,EKF = 6.029·10⁻⁴**, "at the final iteration" | §6.3.3 | 71 (82) |

The §6.1 Δt (10⁻⁶) differs from §6.2/§6.3 (10⁻⁵).

#### Quotations [V], verbatim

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

<!-- forcing registry BEGIN: generated by env/tools/build_forcing_registry.py -->
## Forcing registry

Every forcing record used or referred to in this repo. Machine-readable twin:
`forcing/forcing_registry.json` (written with this section by `env/tools/build_forcing_registry.py`).
A run records the key it used (`forcing_key` in its report JSON and PROVENANCE.json).
**No run may use a forcing that is not in this table.**

| key | kind | file / generator | SHA-256 | n | dt | t-span | max\|f\| | rms | band (He, PSD > 5 % of peak) | He for 99 % power | belongs to |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `victor_wave600` | file | references/forcing/wave_forcing600_1.csv | `aa760cf77672…` | 20000 | 0.0343 | 0.0343–686 | 1.229 | 0.3109 | 0.10–0.63 | 0.64 | Victor 6.2 BaEKF and 6.3 EKF + BaEKF (his notebooks); predecessor_benchmarks/solver_vs_victor (victor_case, field_plots Victor panel; figures 22, 23); predecessor_benchmarks/mmm_cross_check case V |
| `bb_s2026_r5` | generated (T=20) | `broadband_forcing`, seed 2026, ramp 5 | `061f631fa727…` | 2002 | 0.01 | 0–20.01 | 0.06693 | 0.02331 | 0.32–2.60 | 2.65 | predecessor_benchmarks/solver_vs_junting (junting_case, collapse): LABELLED synthetic-equivalent of Junting's record; results.json solver: self_verification (v3, main_new_case); results.json solver: solver_vs_victor/victor_case/field_plots (Junting and new-case panels); figures 20, 21 (results.json deliverables/solver/junting_t200); predecessor_benchmarks/mmm_cross_check case J (synthetic-equivalent) |
| `bb_s2026_r5` | generated (T=200) | `broadband_forcing`, seed 2026, ramp 5 | `ed91e2440cb6…` | 20002 | 0.01 | 0–200 | 0.0875 | 0.02448 | 0.10–2.66 | 2.59 | predecessor_benchmarks/solver_vs_junting (junting_case, collapse): LABELLED synthetic-equivalent of Junting's record; results.json solver: self_verification (v3, main_new_case); results.json solver: solver_vs_victor/victor_case/field_plots (Junting and new-case panels); figures 20, 21 (results.json deliverables/solver/junting_t200); predecessor_benchmarks/mmm_cross_check case J (synthetic-equivalent) |
| `bb_s2026_r0.2` | generated (T=20) | `broadband_forcing`, seed 2026, ramp 0.2 | `242a4213b875…` | 2002 | 0.01 | 0–20.01 | 0.06711 | 0.02607 | 0.32–2.60 | 2.65 | results.json filters/parameter_ekf/* (Stage 1, sweeps, ablation, Stage 2A); results.json filters/bias_aware_ekf/bias_stage2b_esn/*; figures 11, 12, 24-51 and X1 (results.json deliverables); predecessor_benchmarks/mmm_cross_check cases S1, V63 |
| `bb_s2026_r0.2` | generated (T=100) | `broadband_forcing`, seed 2026, ramp 0.2 | `3536c6e3cc19…` | 10002 | 0.01 | 0–100 | 0.08821 | 0.02528 | 0.10–2.60 | 2.61 | results.json filters/parameter_ekf/* (Stage 1, sweeps, ablation, Stage 2A); results.json filters/bias_aware_ekf/bias_stage2b_esn/*; figures 11, 12, 24-51 and X1 (results.json deliverables); predecessor_benchmarks/mmm_cross_check cases S1, V63 |
| `bb_s2026_r0.2` | generated (T=200) | `broadband_forcing`, seed 2026, ramp 0.2 | `30f22e87d183…` | 20002 | 0.01 | 0–200 | 0.0875 | 0.0247 | 0.10–2.63 | 2.59 | results.json filters/parameter_ekf/* (Stage 1, sweeps, ablation, Stage 2A); results.json filters/bias_aware_ekf/bias_stage2b_esn/*; figures 11, 12, 24-51 and X1 (results.json deliverables); predecessor_benchmarks/mmm_cross_check cases S1, V63 |

### Bandwidth-sweep family `bw_he<cut>_s2026_r0.2`

acoustic_solver/src/forcing_plotting.py::broadband_forcing(T, he_cut=<cut>, dt_gen=0.01, amplitude=0.1, order=4, t_ramp=0.2, seed=2026), then scaled so its rms on [0, T] equals that of bb_s2026_r0.2 on [0, T] (acoustic_solver/src/forcing_registry.py::record); at cut 2.33 it is bb_s2026_r0.2 bit for bit. Statistics at T = 20 (the only horizon used). He content from a Hann-windowed Welch PSD (ΔHe 0.1); the plain-FFT column of the table above is leakage-dominated on a 20 s record and is given only for continuity.

| key | SHA-256 | rms | max\|f\| | crest | He 90 % (Welch) | He 99 % (Welch) | He 99.9 % (Welch) | band (He, PSD > 5 % of peak) | He 99 % (plain FFT) |
|---|---|---|---|---|---|---|---|---|---|
| `bw_he0.3_s2026_r0.2` | `bcac8e030d0e…` | 0.026074 | 0.1031 | 3.95 | 0.3 | 0.4 | 0.5 | 0.32–0.65 | 2.65 |
| `bw_he0.5_s2026_r0.2` | `a38d10b65851…` | 0.026074 | 0.08956 | 3.44 | 0.5 | 0.7 | 0.7 | 0.32–0.65 | 2.20 |
| `bw_he0.64_s2026_r0.2` | `ae0512fd5b62…` | 0.026074 | 0.06757 | 2.59 | 0.6 | 0.7 | 0.9 | 0.32–0.97 | 1.95 |
| `bw_he1_s2026_r0.2` | `7884c7452f24…` | 0.026074 | 0.06553 | 2.51 | 0.9 | 1.2 | 1.4 | 0.32–1.30 | 1.40 |
| `bw_he1.5_s2026_r0.2` | `518ab82aaa66…` | 0.026074 | 0.0785 | 3.01 | 1.3 | 1.8 | 2.0 | 0.32–1.62 | 1.80 |
| `bw_he2.33_s2026_r0.2` | `242a4213b875…` | 0.026074 | 0.06711 | 2.57 | 2.1 | 2.7 | 3.1 | 0.32–2.60 | 2.65 |

Not usable as a record:

| key | status | detail |
|---|---|---|
| `bb_s101-216_r0.2` | generated family | as bb_s2026_r0.2 with seed = the training duct's seed (101-105, 201-216), T = 20; ESN training and validation ducts (results/models/) |
| `bw_he<cut>_s101-216_r0.2` | generated family | as bw_he<cut>_s2026_r0.2 with seed = the training duct's seed (101-105, 201-216), T = 20, each scaled to the rms of bb_s2026_r0.2; training ducts of the bandwidth sweep's ESNs (results/models/esn_bandwidth_He<cut>_M0.15.npz) |
| `junting_forcing_intense1` | **NOT AVAILABLE** | Junting's original solver loads '.\data\forcing_intense1.csv' and normalises it to max|f| = 1 (Mayneed/.../reference/junting_original_SBPSAT.py:101-103). The file was never handed over; a search of C:\Projects and C:\Users\DELL found no copy. every Junting comparison here uses bb_s2026_r5 and is synthetic-equivalent: same class (low-pass white noise, He <= 2.33), not her realisation; amplitude 0.1 vs her max|f| = 1 (a linear problem, so relative metrics are unaffected) |
| `victor_6_1_unconfirmed` | **NOT CONFIRMED** | Victor's 6.1 EKF reads ../output/num_impedance/num_broadband/c_variable/50/1/; the notebook that wrote it is not in his drop, so its forcing cannot be read from code. Prose: 'broadband, non-periodic', Fig. 6.3. Most likely victor_wave600 (every other truth of his loads it), but this is not established. |

### Did Victor use one forcing across 6.1 / 6.2 / 6.3?

6.2 and 6.3: **yes, one record**, `victor_wave600`. Every truth and BaEKF notebook of his loads
`wave_forcing600 1.csv`, whose
SHA-256 equals `references/forcing/wave_forcing600_1.csv`. His EKF notebooks load no forcing:
their filter forecast is unforced, and their truth comes from the 6.3 truth notebook.
6.1: **not established from code** (`victor_6_1_unconfirmed`).

Junting: her record (`forcing_intense1.csv`) was never handed over. All Junting comparisons
use `bb_s2026_r5` and are **synthetic-equivalent**, in this repo and in the thesis.
<!-- forcing registry END -->

