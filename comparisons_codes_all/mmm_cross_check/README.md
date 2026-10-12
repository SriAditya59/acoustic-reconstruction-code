# MMM cross-check: 21 % or 48–51 %?

Code: this folder (`mmm.py`, the decomposition; `mmm_cross_check.py`, the driver;
`test_mmm.py`). Results: `results_all/mmm_cross_check/mmm_cross_check/`. Moved here from
`ekf/comparisons/vs_mmm/results/mmm_cross_check/FINDING.md` (moved, not copied).

Numbers from `mmm_cross_check.json` (driver `comparisons_codes_all/mmm_cross_check/mmm_cross_check.py`, which
runs `comparisons_codes_all/mmm_cross_check/mmm.py` itself; `PROVENANCE.json`, `run.log`). Figure: `report/media/fig_mmm.pdf`.

## Verdict: both numbers are right, on different ducts; there was no contradiction

The two numbers were never "on the same data":

| number | where it was recorded | duct | MMM's constant c | reproduced here |
|---|---|---|---|---|
| **21 %** | v1–v3 READMEs ("Junting's configuration"), from section D of v3's `compare_junting_reference.py` | Junting's: c = 1, M = 0, T = 200, broadband forcing, mics 0.02 … 0.92 | c = 1, **exact** | **21.0 %** (case J) |
| **51.5 % / 48.1 %** | the 2026-09-22 note `TUESDAY_22-09.md` Phase 2 (now `archive/`; in git at 4999fee), from `phase2_mmm_benchmark.py`; its output is kept at `results_all/baekf_vs_victor/victor_code_diagnostic/tuesday/phase2/mmm_benchmark.json` | Victor's: c = 1.2 − 0.4x, M = 0, his forcing record, T = 200, baekf mics | c = mean c = 1.0, **wrong everywhere but x = 0.5** | **51.5 / 48.1 / 48.1 %** for 10 / 5 / 3 mics (case V) |

Same metric in both: mean|R_MMM − R_model| / mean|R_model| over the excited band, R_model =
the orifice model (Yao & Silva eq. 28). The full-field anchor (R measured from f, g at the
outlet node, same record, same band) reproduces the verified values: 1.29 % (J) and 1.62 %
(V); see the project notes §"Verified findings". The archived note's open issue 2, "the 21 % was not
reproduced", is closed: v3's `results/` never held `junting_comparison_report.json`, and this
repo's `compare_junting_reference.py` no longer runs the MMM section.

Both numbers may be cited, each with its duct. The 21 % is MMM where its plane-wave,
constant-c model is exact. The 51.5 % is MMM on a c(x) duct, where that model is wrong.

## All cases

10 mics unless stated. Field accuracy η = 1 − RMSE/RMS_ref ([J] Table 2's metric) over the
last 12.5 % of the record (t = 175–200), all 51 nodes; "10 dB" adds white noise at SNR
10 dB per mic (seed 0).

| case | record | R err MMM | R err MMM, 10 dB | R err full field | η_p | η_u | η_p, 10 dB | η_u, 10 dB |
|---|---|---|---|---|---|---|---|---|
| J: Junting's duct | T = 200 | 21.0 % | 21.9 % | 1.29 % | 90.2 % | 87.8 % | 89.9 % | 77.3 % |
| V: Victor's duct, M = 0 | T = 200 | 51.5 % (5 mics 48.1, 3 mics 48.1) | 53.9 % | 1.62 % | 92.7 % | 48.7 % | 92.4 % | 48.2 % |
| S1: Stage-1 EKF config. | T = 200 | 68.9 % | 71.1 % | 1.54 % | 77.2 % | 49.7 % | 77.0 % | 48.2 % |
| V63: Victor 6.3 config., M = 0.15 | T = 200 | 89.5 % | 89.2 % | 1.88 % | 63.8 % | 39.4 % | 63.6 % | 42.7 % |
| S1_T20: the EKF's own truth file | T = 20 | 120.5 % | 116.9 % | 35.9 % | — | — | — | — |
| V63_T20: the 6.3 truth file | T = 20 | 104.6 % | 105.7 % | 37.0 % | — | — | — | — |

- **The T = 20 records the EKF uses cannot be scored spectrally.** The steady window
  (t ≥ 15) leaves 2–3 frequencies in the band for the full-field estimate, whose own error is
  36–37 % and coherence 0.66–0.77. Any R or MMM number on them is noise. That is why S1 and V63
  were rerun at T = 200 with the same c(x), Mach, mics and forcing generator (seed 2026). η on
  the T = 20 files is in the JSON but not tabulated, for the same reason.
- **MMM degrades with model error, not with sensor count:** 21 % (exact c) → 51.5 % (c(x)) →
  68.9 % (c(x), broadband forcing) → 89.5 % (c(x) and M = 0.15). 5 or 3 mics are no worse
  than 10 (case V).

## MSE_c, RMS_c, a and b errors: not defined for MMM

MMM takes c as a given constant (here the duct mean) and returns R_out and a two-wave field.
It estimates no c(x), so there is no MSE_c, RMS_c or (a, b) error to report. These are
**not applicable**, not unmeasured. The EKF numbers on the same configurations, for
reference: Stage 1 t = 20 MSE_c = 4.48·10⁻⁸ (`results_all/new_ekf/stage1_baseline/t20`); §6.3
1.7·10⁻² (no bias model) and 3.0·10⁻⁴ (ESN), `results_all/baekf_vs_victor/prose_settings/`.

## Structural caveat: the comparison favours the EKF

MMM assumes a **constant** c and no mean flow. The EKF is given the correct **model class**
c(x) = a + b x (and, in Stage 1, the correct Mach number). On any duct with c(x), MMM is
scored against a physics it cannot represent, while the EKF only has to find two numbers in
a family that contains the truth. MMM's error here mostly measures that difference in prior
knowledge. A fair statement in the thesis is "MMM with the constant-c assumption it is used
with in practice", not "MMM as a method".

## Against Junting's published MMM accuracies: not reproduced

[J] Table 2 (p. 38), MMM: η_p 88.07 % / 15.18 % and η_u 17.44 % / 15.84 % (no noise / 10 dB).
Here, case J: η_p 90.2 % / 89.9 % and η_u 87.8 % / 77.3 %. Pressure without noise agrees
within 2.1 points. **Velocity, and everything with noise, does not reproduce: ours is far
better.** The difference is not explained here. Candidate causes, none tested:

- this decomposition keeps He ≤ 3 only (`he_max` default), discarding the out-of-band noise
  a full-band reconstruction would carry; at 10 dB SNR that alone can decide η;
- noise definition: SNR per mic on the pressure here; [J] does not state per-mic or global;
- window and transient: decomposition from t = 9 here; [J]'s procedure for MMM time-domain
  reconstruction is not given in enough detail to copy;
- [J]'s own text calls MMM's noisy reconstruction "dominated by noise", consistent with a
  full-band reconstruction.

Until one of these is tested, quote [J]'s MMM accuracies as published, and this repo's as
this repo's, without claiming agreement.

## A defect found and fixed on the way

`comparisons_codes_all/mmm_cross_check/mmm.py::mmm_reconstruct_fields` rebuilt the field with exp(−iωt). numpy's rfft inverts
with exp(+iωt), so the result was the true field reversed in time (η_p = −0.35 in a smoke run).
No caller existed, so no recorded number was affected; `mmm_reflection`, behind every R
error above, never used it. Fixed with the user's approval (commit b4a855e), with a test that
fails before the fix (`comparisons_codes_all/mmm_cross_check/test_mmm.py`).
