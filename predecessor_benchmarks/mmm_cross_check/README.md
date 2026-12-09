# MMM cross-check: 21 % or 48–51 %?

Code in this folder: `mmm.py` (the wave decomposition), `mmm_cross_check.py` (the run script) and
`test_mmm.py`. Numbers: `results/results.json`, key `studies/mmm_cross_check` (the script's
`mmm_cross_check.json`, stored verbatim with its provenance).

## Result: both numbers are correct, for different ducts

Two values for the reflection error of the multi-microphone method (MMM) had been recorded in
this project. They were never computed on the same data:

| number | duct | constant c used by MMM | reproduced here |
|---|---|---|---|
| **21 %** | Yao et al.: c = 1, M = 0, T = 200, broadband forcing, mics 0.02 … 0.92 | c = 1, **exact** | **21.0 %** (case J) |
| **51.5 % / 48.1 %** | Barrero: c = 1.2 − 0.4x, M = 0, his forcing record, T = 200, the bias-aware EKF's mics | c = mean c = 1.0, **wrong everywhere except at x = 0.5** | **51.5 / 48.1 / 48.1 %** for 10 / 5 / 3 mics (case V) |

Both use the same metric: mean|R_MMM − R_model| / mean|R_model| over the excited band, where
R_model is the orifice model (Yao et al., eq. 28). As a check, the reflection measured from the
full field (f and g at the outlet node, same record, same band) gives the known values, 1.29 % (J)
and 1.62 % (V).

Either number can be quoted, as long as its duct is named. The 21 % is MMM where its plane-wave,
constant-c model is exact; the 51.5 % is MMM on a duct with c(x), where that model is wrong.

## All cases

10 mics unless stated otherwise. The field accuracy η = 1 − RMSE/RMS_ref (the metric of Yao et
al., Table 2) is taken over the last 12.5 % of the record (t = 175–200) at all 51 nodes; "10 dB"
adds white noise at an SNR of 10 dB per mic (seed 0).

| case | record | R err MMM | R err MMM, 10 dB | R err full field | η_p | η_u | η_p, 10 dB | η_u, 10 dB |
|---|---|---|---|---|---|---|---|---|
| J: duct of Yao et al. | T = 200 | 21.0 % | 21.9 % | 1.29 % | 90.2 % | 87.8 % | 89.9 % | 77.3 % |
| V: Barrero's duct, M = 0 | T = 200 | 51.5 % (5 mics 48.1, 3 mics 48.1) | 53.9 % | 1.62 % | 92.7 % | 48.7 % | 92.4 % | 48.2 % |
| S1: setting of the exact-model EKF runs | T = 200 | 68.9 % | 71.1 % | 1.54 % | 77.2 % | 49.7 % | 77.0 % | 48.2 % |
| V63: Barrero's §6.3 setting, M = 0.15 | T = 200 | 89.5 % | 89.2 % | 1.88 % | 63.8 % | 39.4 % | 63.6 % | 42.7 % |
| S1_T20: the EKF's own truth file | T = 20 | 120.5 % | 116.9 % | 35.9 % | — | — | — | — |
| V63_T20: the §6.3 truth file | T = 20 | 104.6 % | 105.7 % | 37.0 % | — | — | — | — |

- **The T = 20 records used by the EKF are too short to be scored spectrally.** The steady window
  (t ≥ 15) leaves only 2–3 frequencies in the band for the full-field estimate, whose own error is
  36–37 % with a coherence of 0.66–0.77, so any reflection or MMM number on them is noise. For that
  reason S1 and V63 were rerun to T = 200 with the same c(x), Mach number, mics and forcing
  generator (seed 2026). η on the T = 20 files is in the JSON but not in this table, for the same
  reason.
- **MMM gets worse with model error, not with fewer sensors:** 21 % (exact c) → 51.5 % (c(x)) →
  68.9 % (c(x), broadband forcing) → 89.5 % (c(x) and M = 0.15). 5 or 3 mics are no worse than 10
  (case V).

## MSE_c, RMS_c, a and b errors are not defined for MMM

MMM takes c as a given constant (here the duct mean) and returns R_out and a two-wave field. It
does not estimate c(x), so there is no MSE_c, RMS_c or (a, b) error to report. These are
**not applicable**, rather than not measured. For comparison, the EKF on the same setting reaches
MSE_c = 4.48·10⁻⁸ at t = 20 (`results.json`, `filters/parameter_ekf/stage1_baseline/t20`).

## The comparison favours the EKF

MMM assumes a **constant** c and no mean flow. The EKF is given the correct **model class**,
c(x) = a + b x (and, in the exact-model runs, the correct Mach number). On any duct with c(x), MMM
is scored against physics it cannot represent, while the EKF only has to find two numbers in a
family that contains the truth. MMM's error here therefore mostly measures that difference in
prior knowledge. A fair statement is "MMM with the constant-c assumption it is normally used
with", not "MMM as a method".

## Field accuracies of Yao et al.: not reproduced

Yao et al., Table 2 (p. 38), MMM: η_p 88.07 % / 15.18 % and η_u 17.44 % / 15.84 % (no noise /
10 dB). Here, case J: η_p 90.2 % / 89.9 % and η_u 87.8 % / 77.3 %. The pressure without noise
agrees within 2.1 points. **The velocity, and everything with noise, does not agree: ours is much
better.** The reason was not found. Possible causes, none of them tested:

- this decomposition keeps only He ≤ 3 (`he_max` default) and so drops the out-of-band noise that
  a full-band reconstruction would carry; at 10 dB SNR that alone can decide η;
- the noise definition: here the SNR is per mic on the pressure; Yao et al. do not say whether
  theirs is per mic or global;
- window and transient: the decomposition starts at t = 9 here; their procedure for the MMM
  time-domain reconstruction is not described in enough detail to copy;
- their own text calls the noisy MMM reconstruction "dominated by noise", which fits a full-band
  reconstruction.

Until one of these is tested, the published MMM accuracies and the ones here should be quoted
separately, without claiming agreement.

## A bug found and fixed

`mmm.py::mmm_reconstruct_fields` rebuilt the field with exp(−iωt), while numpy's rfft inverts with
exp(+iωt), so the result was the true field reversed in time (η_p = −0.35 in a first test). Nothing
called this function, so no recorded number was affected; `mmm_reflection`, which gives every
reflection error above, never used it. It is fixed, and `test_mmm.py` has a test that fails
without the fix.
