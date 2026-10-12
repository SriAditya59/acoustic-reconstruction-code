# Victor's thesis prose vs the code that produced it

Prose: `Master_Thesis_Barrero.pdf` (md5 `1a781d91…`), cited as *printed page (PDF page)*, as in
`validation/REFERENCE_VALUES.md`. Code: the notebooks his own `READ ME.txt` files name as
"used in the simulation", plus the two that carry §6.1 and §6.2 (identified by T_total, Δt
and what they estimate). Extracted to `references/victor_extracted/<notebook>/`. Settings in
`victor_settings_extracted.json`. Where the two disagree, **the code is what produced his
figures and numbers**. Each row is stated as a difference between two documents, not as a
judgement.

## Disagreements that invalidate comparisons already filed

| # | quantity | prose | code | consequence |
|---|---|---|---|---|
| **1** | what "MSE_c" in §6.3 is | MSE of the reconstructed profiles c(x) "at the final iteration", p. 71 (82) | `MSE_last(a,b) = 0.5·((a−1.2)² + (b+0.4)²)`, printed 5.677e-4 (BaEKF) / 6.029e-4 (EKF): `comparison/plot_comparison.ipynb` cell 16 | **`validation/05` compared our MSE over c(x) with his MSE over (a, b).** Different quantities. On his metric our run C gives 1.12e-3 (2× his BaEKF), not 3.0e-4 (0.5×). The verdict "better" is withdrawn until recomputed. |
| **2** | §6.3 covariances "the same for both filters" | P = 5·10⁻¹, R = 5·10⁻⁴, Qx = Q_c = Q_b = 5·10⁻⁶, γ = 1, p. 66 (77) | EKF: σ values squared → P = 0.25, R = 2.5e-3, Qx = Q_c = **2.5e-11 per step**. BaEKF: P0_state 5e-3, P0_a 0.04, P0_b 0.01, Q = **5e-6 per step**, R = 100·(0.02)² = **0.04**, T = 4e-4, k = 1 | His two filters did **not** use the same covariances; Q differs by 2·10⁵. `validation/05` runs B, D, E, F, G, H used the prose values and the "0.5 per unit time" conversion; that conversion is right for his BaEKF and **wrong for his EKF** (2.5e-6 per unit time). |
| **3** | §6.3 measurement noise | "the same … noise model" as §6.2, σ = 0.02, p. 65 (76) | EKF: **noise-free** (`z = P_num[...]`, `add_noise` commented, cell 08). BaEKF: noisy, σ = 0.02·max\|Y\| (relative), rng(0) | His EKF and BaEKF saw different data. Our runs add 0.02·max\|y\| noise to both. |
| **4** | §6.3 mic set | eq. (6.10) x = 0.02 … 0.98 for both | EKF: eq. (6.10). BaEKF: `linspace(1, dimX−1, 10)` → 0.02, …, 0.56, …, 0.88, **1.00** (the outlet node) | His EKF and BaEKF observed different points. Our §6.3 runs used eq. (6.10) for both. |
| **5** | §6.3 prior | not stated | **(a₀, b₀) = (4, −2)** in both (EKF cell 06; BaEKF cell 05; logs open at 4.0000 / −2.0000) | All `validation/05` runs used (1.0, 0.0). |
| **6** | EKF forecast model | forcing "enters the left boundary through the forcing vector", eq. (3.6), p. 38–39 | EKF forecast `x = F x + B u` with `B = 0`, `u = 0` (`EKF/EKF_adaptive_test.py:124, 157, 195`): **no inlet forcing in the filter's model**, §6.1 and §6.3 | His EKF sees the forcing only through the measurements. The BaEKF forecast is forced (`LEE.time_derivative`). |
| **7** | §6.1 covariances | P = 5·10⁻², R = 5·10⁻⁷, Qx = Qzi = 2·10⁻⁷, Q_c = 2·10⁻⁸, p. 40 (51) | the same numbers are **σ**, squared in code: P = 2.5e-3, R = 2.5e-13, Qx = Qz = 4e-14, Q_c = 4e-16 per step (Δt = 1e-6) | Prose prints standard deviations as variances. |
| **8** | §6.2 measurement noise | "noise is added … Gaussian additive" (p. 51 (62)) and "Since the measurements are noise-free … R = 4·10⁻⁶" (p. 53 (64)) | noisy, σ = 0.02·max\|Y\|; R = 0.04 | Prose contradicts itself; code is noisy. |
| **9** | §6.2 / §6.3 BaEKF R | R = 4·10⁻⁶ (§6.2), 5·10⁻⁴ (§6.3) | 0.04 in both (`R0 = Cdd·100`, Cdd = 4e-4) | 10⁴× and 80× off. |
| **10** | §6.2 mic set | "the same ten microphone locations" as §6.1, eq. (6.10) | baekf set ending at x = 1.00 | as #4 |

## Agreements (checked, nothing to change)

| quantity | prose | code |
|---|---|---|
| truth c(x), M | 1.2 − 0.4x, M = 0.15 (§6.2, §6.3) | `a = 1.2`, `b = −0.4`, `M = 0.15` (numsol copy 4 cell 04; BaEKF cell 01) |
| §6.3 horizon, step | T = 20, Δt = 10⁻⁵ | T_total = 20, 100 000 steps per unit (Δt = 1.00001e-5) / dt_t = 1e-5 |
| §6.2 horizon | T = 25 | t_stop = 25 |
| §6.1 horizon, step | T = 50, Δt = 10⁻⁶ | T_total = 50, 1 000 000 steps per unit |
| outlet impedance | Junting's z | same four values |
| forcing record | "broadband, non-periodic", Fig. 6.3 / 6.14 / 6.28 | `wave_forcing600 1.csv`, sha256 `b42a7f…` = `data/wave_forcing600_1.csv`, in every truth and BaEKF notebook |
| §6.1 MSE_c definition | MSE of c(x) at the final iteration | mean over x of (c_est − c_true)², `EKF/plots copy.ipynb` cell 12 |
| §6.1 field MSEs | MSE_p 3.776968e-6, MSE_u 1.09504e-3 (eqs. 6.6, 6.7) | printed 3.776967787e-6, 1.095044194e-3 |
| §6.3 field MSEs | MSE_p 8.744e-5 / 1.445e-5, MSE_u 2.773e-1 / 1.366e-1 | printed identically (comparison cell 11) |
| §6.3 inlet / outlet MSE_p | 1.494e-5 / 3.121e-4, 7.165e-7 / 7.091e-5 | printed identically (cells 12, 13) |
| §6.3 headline values | 5.677e-4, 6.029e-4 | printed identically, under the parameter-MSE definition (#1) |
| ESN | 50 units, L = 10 | N_units 50, L = 10 |

## His results, as printed in the notebooks

Computed from `victor_ab_trajectory.csv` (last printed row of each log) with
`src/ekf.py::mse_c` for the c(x) column:

| run | t | a | b | his MSE (a, b) | MSE over c(x), 51 nodes | source |
|---|---|---|---|---|---|---|
| §6.1 EKF | 49 (start of last unit) | 1.200276 | −0.401285 | 8.636e-7 | 2.775e-7 | trajectory csv |
| §6.2 BaEKF | 25 | 1.2949 | −0.4120 | 4.575e-3 | 7.916e-3 | trajectory csv |
| §6.3 EKF | 19 (start of last unit; t = 20 not printed) | 1.244031 | −0.424662 | 1.274e-3 | 1.058e-3 | trajectory csv |
| §6.3 BaEKF | 20 | 1.1690 | −0.3874 | 5.599e-4 (a, b printed to 4 decimals) | 6.238e-4 | trajectory csv |
| §6.3 BaEKF, published | 20 | — | — | **5.677e-4** | — | comparison cell 16 |
| §6.3 EKF, published | 20 | — | — | **6.029e-4** | — | comparison cell 16 |
| §6.1 EKF, published (thesis) | 50 | — | — | — | **7.376e-8** | [V] p. 46 (57) |

The §6.3 BaEKF log's last line gives 5.599e-4 on his metric; the published value is
5.677e-4. Four-decimal rounding of a and b moves the metric by at most
|Δa|·5e-5 + |Δb|·5e-5 ≈ 2.2e-6; the gap is 7.8e-6. **So the published BaEKF value and this
log's final state are not the same state**: the comparison notebook read a different
execution (its `only_a_b_test` folder) than the one whose log survives.

§6.3 thesis text, p. 72 (83): *"The coefficients a and b converge toward their true values in
all cases"*. The printed trajectories end at a = 1.169 (BaEKF, −2.6 %) and a = 1.244 at
t = 19 (EKF, +3.7 %); §6.2 ends at a = 1.2949 (+7.9 %) with z₂ₚ = 7.28 against 32.78.

## Still unknown from the drop

- §6.1 truth: `../output/num_impedance/num_broadband/c_variable/50/1/` and the notebook that
  wrote it are not in the drop, so its forcing cannot be confirmed from code. The prose says
  "broadband, non-periodic", Fig. 6.3.
- §6.3 EKF a(20), b(20): only in `kf_hist_imp_stride1000.npz`, absent.
- Every `output/` folder in the drop is empty (`a_b`, `a_b_1`, `a_b_2`, `a_b_3`, `only_a_b`,
  `only_a_b_test`).
