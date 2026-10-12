# Forcing registry

Every forcing record used or referred to in this repo. Machine-readable twin:
`forcing_registry.json` (written with this file by `references/code/forcing_registry.py`).
A run records the key it used (`forcing_key` in its report JSON and PROVENANCE.json).
**No run may use a forcing that is not in this table.**

| key | kind | file / generator | SHA-256 | n | dt | t-span | max\|f\| | rms | band (He, PSD > 5 % of peak) | He for 99 % power | belongs to |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `victor_wave600` | file | references/forcing/wave_forcing600_1.csv | `aa760cf77672…` | 20000 | 0.0343 | 0.0343–686 | 1.229 | 0.3109 | 0.10–0.63 | 0.64 | Victor 6.2 BaEKF and 6.3 EKF + BaEKF (his code: references/victor_extracted); solver_new/comparisons/vs_victor (victor_case, field_plots Victor panel); ekf/comparisons/vs_mmm case V; Phase 4 runs on his conditions (baekf_sbp_sat/comparisons/vs_victor_baekf, ekf/comparisons/vs_victor_ekf) |
| `bb_s2026_r5` | generated (T=20) | `broadband_forcing`, seed 2026, ramp 5 | `061f631fa727…` | 2002 | 0.01 | 0–20.01 | 0.06693 | 0.02331 | 0.32–2.60 | 2.65 | solver_new/comparisons/vs_junting (junting_case, collapse): LABELLED synthetic-equivalent of Junting's record; solver_new/results/self_verification (v3, main_new_case); solver_new/comparisons/vs_victor/results/victor_case/field_plots (Junting and new-case panels); ekf/comparisons/vs_mmm case J (synthetic-equivalent) |
| `bb_s2026_r5` | generated (T=200) | `broadband_forcing`, seed 2026, ramp 5 | `ed91e2440cb6…` | 20002 | 0.01 | 0–200 | 0.0875 | 0.02448 | 0.10–2.66 | 2.59 | solver_new/comparisons/vs_junting (junting_case, collapse): LABELLED synthetic-equivalent of Junting's record; solver_new/results/self_verification (v3, main_new_case); solver_new/comparisons/vs_victor/results/victor_case/field_plots (Junting and new-case panels); ekf/comparisons/vs_mmm case J (synthetic-equivalent) |
| `bb_s2026_r0.2` | generated (T=20) | `broadband_forcing`, seed 2026, ramp 0.2 | `242a4213b875…` | 2002 | 0.01 | 0–20.01 | 0.06711 | 0.02607 | 0.32–2.60 | 2.65 | ekf/results/* (Stage 1, sweeps, ablation, Stage 2A); baekf_sbp_sat/results/bias_stage2b_esn/*; baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings/*; ekf/comparisons/vs_mmm cases S1, V63 |
| `bb_s2026_r0.2` | generated (T=100) | `broadband_forcing`, seed 2026, ramp 0.2 | `3536c6e3cc19…` | 10002 | 0.01 | 0–100 | 0.08821 | 0.02528 | 0.10–2.60 | 2.61 | ekf/results/* (Stage 1, sweeps, ablation, Stage 2A); baekf_sbp_sat/results/bias_stage2b_esn/*; baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings/*; ekf/comparisons/vs_mmm cases S1, V63 |
| `bb_s2026_r0.2` | generated (T=200) | `broadband_forcing`, seed 2026, ramp 0.2 | `30f22e87d183…` | 20002 | 0.01 | 0–200 | 0.0875 | 0.0247 | 0.10–2.63 | 2.59 | ekf/results/* (Stage 1, sweeps, ablation, Stage 2A); baekf_sbp_sat/results/bias_stage2b_esn/*; baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings/*; ekf/comparisons/vs_mmm cases S1, V63 |

Not usable as a record:

| key | status | detail |
|---|---|---|
| `bb_s101-216_r0.2` | generated family | as bb_s2026_r0.2 with seed = the training duct's seed (101-105, 201-216), T = 20; baekf_sbp_sat/results/bias_esn_training/data (ESN training and validation ducts) |
| `junting_forcing_intense1` | **NOT AVAILABLE** | Junting's original solver loads '.\data\forcing_intense1.csv' and normalises it to max|f| = 1 (Mayneed/.../reference/junting_original_SBPSAT.py:101-103). The file was never handed over; a search of C:\Projects and C:\Users\DELL found no copy. every Junting comparison here uses bb_s2026_r5 and is synthetic-equivalent: same class (low-pass white noise, He <= 2.33), not her realisation; amplitude 0.1 vs her max|f| = 1 (a linear problem, so relative metrics are unaffected) |
| `victor_6_1_unconfirmed` | **NOT CONFIRMED** | Victor's 6.1 EKF reads ../output/num_impedance/num_broadband/c_variable/50/1/; the notebook that wrote it is not in his drop, so its forcing cannot be read from code. Prose: 'broadband, non-periodic', Fig. 6.3. Most likely victor_wave600 (every other truth of his loads it), but this is not established. |

## Did Victor use one forcing across 6.1 / 6.2 / 6.3?

6.2 and 6.3: **yes, one record**, `victor_wave600`. Every truth and BaEKF notebook of his loads
`wave_forcing600 1.csv` (`references/victor_extracted/victor_settings_extracted.json`), whose
SHA-256 equals `references/forcing/wave_forcing600_1.csv`. His EKF notebooks load no forcing:
their filter forecast is unforced, and their truth comes from the 6.3 truth notebook.
6.1: **not established from code** (`victor_6_1_unconfirmed`).

Junting: her record (`forcing_intense1.csv`) was never handed over. All Junting comparisons
use `bb_s2026_r5` and are **synthetic-equivalent**, in this repo and in the thesis.
