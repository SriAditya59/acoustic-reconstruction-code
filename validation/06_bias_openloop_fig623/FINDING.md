# Open-loop bias check: what Victor's Fig. 6.23 can and cannot show

Question. [V] Fig. 6.23 (p. 59 (70)) shows ESN-predicted bias tracking the true bias at the
second microphone, x = 0.12, with the text *"the ESN bias model accurately predicts the bias
over time"*. The audit found that his in-filter ESN output is identically zero in every run
(the project notes §"Verified findings"; WHY_VICTOR_BAEKF_FAILS.pdf §1). Two readings:

- **(a)** Fig. 6.23 is an offline, teacher-forced evaluation after training. The ESN is fine;
  its output never reaches the filter.
- **(b)** The closed-loop path worked in his original code and broke in the handed-over version.

## Measurement

`scripts/validation/bias_openloop_check.py` → `openloop.json`, `figures/fig623_M*.png`.
For each trained ESN of this repo (20 training ducts), drive the reservoir from rest with the
recorded model forecast of the held-out validation duct (a, b) = (1.15, −0.5), seed 105,
which no ESN was trained on. Compare the readout with the target over the steps after the
washout. NMSE = mean((b_f − target)²) / mean(target²). "vs bias" uses the clean target
y_true − y_model. "vs noisy" uses y_obs − y_model, the quantity training fits; its
all-channel value reproduces the `teacher_forced_val_nmse` recorded at training to < 10⁻⁹ in
all four cases (`reproduces_recorded: true`). The closed-loop columns are the same ESN inside
the filter: `results/bias_stage2b_esn/n20/on_M*/report.json` (M = 0.1, 0.2, 0.3; truth 201
nodes, t = 100) and `validation/05_filter_vs_victor_published/C_biason_Q0/report.json`
(M = 0.15, Victor's case, t = 20).

| M | open loop: NMSE at x = 0.12 vs bias | corr at x = 0.12 | NMSE all mics vs bias | NMSE all mics vs noisy (recorded at training) | closed loop: max\|b_f\| | max\|J\| | b_f RMS, last unit |
|---|---|---|---|---|---|---|---|
| 0.1 | 0.130 | 0.950 | 0.014 | 0.0372 (0.0372) | 0.154 | 1.31 | 0.0211 |
| 0.15 | 0.113 | 0.969 | 0.020 | 0.0295 (0.0295) | 0.159 | 1.47 | 0.0355 |
| 0.2 | 0.108 | 0.983 | 0.010 | 0.0192 (0.0192) | 0.240 | 1.67 | 0.0336 |
| 0.3 | 0.283 | 0.856 | 0.028 | 0.0336 (0.0336) | 0.232 | 2.37 | 0.0341 |

Victor's in-filter ESN, for comparison: max|b_f| = 0, max|J| = 0 in every audited run
(`archive/results/*/full_run_report.json`, WHY_VICTOR_BAEKF_FAILS.pdf §1).

At x = 0.12 the open-loop prediction follows the bias in phase (correlation 0.86–0.98). It
under-predicts the peak amplitudes (`figures/fig623_M0.15.png`), which is why the
single-channel NMSE (0.11–0.28) is higher than the all-channel one (0.010–0.028).

## Verdict: reading (a) is supported

1. **A Fig. 6.23-type figure needs only the offline path.** A teacher-forced ESN of this kind
   tracks the bias at x = 0.12 on a duct it never saw. Such a figure therefore says nothing
   about whether the bias ever reached the filter.
2. **In the handed-over code, the path from the ESN into the filter returns zero.** Three
   code-path defects, with file and line (WHY_VICTOR_BAEKF_FAILS.pdf §1):
   - warm-up: `time_integrate` raises `IndexError` (`externals/victor_baekf/src/bias.py:181-223`,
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
   `src/bias_esn.py::assert_bias_live` makes a dead bias a hard error rather than a result
   (`tests/test_bias_esn.py::test_dead_bias_raises`).

What this does **not** establish: reading (b) cannot be excluded from the handover alone. The
code state that produced Fig. 6.23 is not available, and his ESN (50 units, L = 10
non-convective realisations) is not the one evaluated here. What the evidence supports is
narrower: the figure is reproducible by an offline evaluation, and the in-filter path in the
delivered code cannot have produced a non-zero bias. His §6.2 sentence *"The bias is estimated
according to the model bias obtained from the ESN training"* is consistent with an offline
figure. The defect is in the code path; the attribution in §6.3.2 (see
`../05_filter_vs_victor_published/COMPARISON.md`) inherits it.
