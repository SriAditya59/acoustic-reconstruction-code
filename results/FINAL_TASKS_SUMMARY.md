# Final code tasks before the report: summary

Seven tasks on `main`, starting from `9a948fe`. Every run below was made with
`OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1` from the repository root, and every
new number is written by a committed script to a JSON file with a `PROVENANCE.json` next to it.
"Report" means the submitted `Report_final.pdf`; where the task list quoted a different value,
that value is given as well.

## 1. Mismatched filter with known a and b

Script: `parameter_ekf/runs/known_ab_mismatch.py`

    python parameter_ekf/runs/known_ab_mismatch.py --work results/work
    python env/tools/harvest_results.py --add-study known_ab_mismatch results/parameter_ekf/known_ab_mismatch

Case of Sec. 6.5 (truth M = 0.15, 51 nodes, orifice outlet, `bb_s2026_r0.2`, t = 20; filter
M = 0, ten mics, noise 2 %, seeds 0, 1, 2), a and b started at the truth with variance 1e-12,
impedance known, Q = 0, analysis every 0.01, every analysis logged. The truth is the shared truth
of `export_figures.py` (`make_truth`), regenerated bit for bit. The field error uses the same
function as `field_errors`; that function is now one helper, `integrated_squared_error`, and
`field_errors` gives the stored values unchanged.

| quantity | median of three seeds | first check |
|---|---|---|
| p error (∫∫ (p − p_t)² dx dt) | 9.402e-3 (all seeds 9.402e-3) | 9.40e-3 |
| u error | 4.406e-3 (all seeds 4.406e-3) | 4.41e-3 |
| innovation / σ | 11.07 (11.07, 11.11, 11.07) | ≈ 11.1 |
| a error | +0.0013 % | ≈ 0.001 % |
| b error | +0.0020 % | ≈ 0.002 % |
| sd_a, sd_b | 1.0e-6, 1.0e-6 | |

All within 1 % of the first check. For comparison, the stored field errors of the two field runs
are p 9.76e-3 and u 6.18e-3 (EKF, a and b estimated) and p 5.17e-3 and u 3.00e-3 (bias-aware EKF).
The p and u errors agree between seeds because, with the state prior variance and Q both zero
and a, b fixed, the analysis never corrects the state: the field is the M = 0 forecast with the
true a, b, whatever the noise. Filed as `studies/known_ab_mismatch`.

## 2. Figures 28, 29 and 53

The drawing code of the three figures and `spectra()` are back in `env/tools/export_figures.py`,
text for text as in `b991891`. Only these three were drawn, from the current `results.json`.

- 28 and 29: PNGs pixel-identical to their `b991891` versions; the PDFs differ only in the
  embedded creation date.
- 53: same layout, axes and style; the data are those of the re-tuned bandwidth sweep, so the
  bias-aware curve differs from the old figure. In the right panel the legend now overlaps the
  bias-aware point at He = 0.3; the code was not changed.

Captions are filed under `deliverables/figures` and in `results/figures/README.md`.

## 3. Paths relative to the repository

The grep found absolute paths in `results.json` (1420 occurrences: the candidate and model
paths of every ESN training summary, and the commands of two model provenances, which name the
repository's earlier folder) and in run files on disk (ESN summaries, impedance-estimation
provenances). All were made relative to the repository root, '/'-separated, by text
substitution, so nothing else in the files changed; each changed value was checked to be a string
that held an absolute path. Diff stat of the commit: `results.json` 1418 lines changed,
`train_bias_esn.py` +9 −3, `provenance.py` +15 −1.

Writers fixed: `train_bias_esn.py` stores repo-relative candidate and model paths;
`write_provenance` stores every argument that is a path within the repository relative to its root.

Not changed: one hit remains, the sentence in the forcing registry (`forcing.registry`, from
`references/forcing/forcing_registry.json`) "a search of C:\Projects and C:\Users\DELL found no
copy". It says where a search was made and points to no file, so it has no repository-relative
form; rewording it would change the registry text.

## 4. Test suite on the pinned environment

Environment: new virtual environment, Python 3.12, `pip install -r env/requirements.txt`
(numpy 1.26.4, scipy 1.13.1, matplotlib 3.9.2, pandas 2.2.3, pytest 8.3.3).

    python -m pytest -q

- Reproduction test (`test_two_parameter_run_reproduces_results_json`): passes on numpy 1.26.4;
  the tolerance is unchanged.
- Forcing checksum: `.gitattributes` now has `references/**/*.csv -text`. The CSV had been stored
  with LF line endings in git while Barrero's file has CRLF; it is now stored with its original
  bytes (blob SHA-256 `b42a7f…`, equal to his file), the working copy is unchanged. The test
  checksums the file as stored against the full SHA-256 of `wave_forcing600_1.csv` in
  `references/victor_original.sha256`.
- Result: 107 passed, none skipped (after task 6: 109 passed, none skipped).

## 5. Report numbers without a committed run

Filed in `results.json` under `studies/ablation_wall_times`, `studies/backscatter`,
`studies/static_state` and `studies/openloop_check`.

### a. Wall times, Table 6.3

    python parameter_ekf/runs/ablation_wall_times.py

From each run's filed report (`seconds`) and provenance (`wall_seconds`):

| run | loop [s] | total = truth + loop [s] | process [s] | report [s] |
|---|---|---|---|---|
| A | 48.9 | 53.4 | 54.0 | 26 |
| B | 97.1 | 97.1 | 97.4 | 50 |
| C | 47.8 | 47.8 | 48.2 | 25 |
| D | 93.0 | 93.0 | 93.3 | 49 |
| C2 | 39.3 | 39.3 | 39.6 | 25 |
| D2 | 90.2 | 90.2 | 90.5 | 49 |

The report's times are about half of the recorded ones; the runs that produced the report's
times are not among the filed runs, so they cannot be traced. The ratio every-step / every-third
step (about 2) is the same in both.

### b. Back-scatter, Sec. 4.4

    python acoustic_solver/runs/run_backscatter.py

N = 101, M = 0, anechoic outlet, peak |g| over the duct for 8 ≤ t ≤ 12 (the case of the solver
test):

| quantity | new | task list | report PDF |
|---|---|---|---|
| b = −0.4 | 3.251e-3 | 3.25e-3 | 3.25e-3 |
| b = −0.1 | 7.156e-4 | 7.16e-4 | 7.29e-4 |
| ratio | 4.543 | 4.54 | 4.46 |

### c. Pitfall, Sec. 4.8

    python acoustic_solver/runs/run_static_state.py

c = 1.2 − 0.4x, N = 51, orifice outlet:

| quantity | new | task list | report PDF |
|---|---|---|---|
| smallest eigenvalue modulus, M = 0 | 0.947 | 0.95 | 1.96 |
| smallest eigenvalue modulus, M = 0.15 | 0.929 | 0.93 | 2.00 |
| p/u of the static state at the outlet | −0.03166 | | −0.0317 |
| γ Z(0)/c(1) | −0.03166 | | −0.0317 (Z(0)/c(1)) |

The steady state of a constant inlet push is linear in p and uniform in u (2.056 per unit of
held forcing). The report's "u ≈ 0.9" belongs to the record of that early run, whose held last
value is not known; it would need a held value of about 0.44. Not reproduced.

### d. Barrero's long run, Sec. 4.7

Already committed and filed: `predecessor_benchmarks/solver_vs_victor/compare_victor_reference.py`,
`results.json` → `solver/files/solver_vs_victor~1victor_case~1victor_comparison_report.json` →
`E_full_window`. No new run.

| quantity at t = 200 | filed | task list | report PDF |
|---|---|---|---|
| his energy | 6.88e30 | 6.9e30 | 6.9e30 |
| his max \|p\| | 1.15e16 | 1.1e16 | |
| our energy | 0.0808 | 0.081 | 0.098 |
| our max \|p\| | 2.19 | 2.2 | |

### e. Open-loop check of the ESNs

    python bias_aware_ekf/runs/openloop_check.py

Teacher-forced on the validation duct (1.15, −0.5, seed 105). The ESNs are the report ESNs with
ten mics and 20 training ducts: `esn_n20_M0.1`, `esn_n20_M0.15_baekfmics_bb`, `esn_n20_M0.2`,
`esn_n20_M0.3`. The old check used, at M = 0.15, an ESN on Barrero's mic set
(`esn_n20_M0.15`), which is not a report ESN and was not re-tuned. Each run reproduces the
recorded teacher-forced validation NMSE of its training.

| M | correlation at x = 0.12, new | report | NMSE at x = 0.12 vs bias |
|---|---|---|---|
| 0.1 | 0.938 | 0.95 | 0.131 |
| 0.15 | 0.967 | 0.97 | 0.115 |
| 0.2 | 0.984 | 0.98 | 0.127 |
| 0.3 | 0.786 | 0.86 | 0.403 |

## 6. Comparison with Barrero Alvarez at M = 0.15

Re-implementation: `predecessor_benchmarks/solver_vs_victor/victor_convective_reference.py`, from
his `BaEKF/models_LEE.py` (class `LEEConvectiveTruth`: `_build_D2X`, `_build_A`, `step`), which
cell 1 of his `BaEKF/ab_acoustic_forcing_c_param_convective_test.ipynb` (and its copies) calls
for the M = 0.15 truth. His operator and wall rows, his mean-flow blocks (constant velocity M), his
placement of c² (D·(c² p), as at M = 0), his inlet, outlet and χ rows, explicit Euler at
dt = 1e-5, unchanged.

Proof: `predecessor_benchmarks/solver_vs_victor/test_victor_convective.py`. His notebooks
cannot be run here as they are. Cell 0 imports his `src.models_physical`, `src.create` and
`EKF_adaptive_bias_aware_VdP` (his filter package), and cell 1 integrates 2 000 001 steps and keeps
two 2 000 001 × 51 arrays. So the test runs his `models_LEE.py`, embedded verbatim (its SHA-256 with his line endings is
checked against `references/victor_original.sha256`), with the lines of cell 1 that build the
forcing and step the convective and the M = 0 engine (path of the forcing file and T_total = 0.5
changed, the velocity recorded as well). The re-implementation matches his code bit for bit
(maximum difference 0) at M = 0.15 and M = 0, and its operator equals his A exactly.

Comparison: `predecessor_benchmarks/solver_vs_victor/compare_victor_convective.py`

    python predecessor_benchmarks/solver_vs_victor/compare_victor_convective.py
    python env/tools/harvest_results.py --add-study solver_vs_victor_convective predecessor_benchmarks/solver_vs_victor/victor_convective_case

His duct c = 1.2 − 0.4x, mean velocity 0.15 (this solver's `mach_mode="uniform"` is the same),
orifice outlet, N = 51, record `victor_wave600`; his inlet driven by 2(γ/c₀) ds/dt as in Sec. 4.7.
Report: `predecessor_benchmarks/solver_vs_victor/victor_convective_case/report.json`, filed as
`studies/solver_vs_victor_convective`.

Whole field, his against ours (amplitude ratio his/ours, least squares):

| window | p corr. | p amp. ratio | p rel. RMS | u corr. | u amp. ratio | u rel. RMS |
|---|---|---|---|---|---|---|
| 5–10 | 0.995 | 1.11 | 0.16 | 0.200 | 0.27 | 1.50 |
| 10–20 | 0.995 | 1.18 | 0.21 | 0.710 | 1.21 | 1.22 |
| 20–30 | 0.991 | 1.18 | 0.24 | 0.818 | 1.69 | 1.37 |
| 30–40 | 0.924 | 1.18 | 0.52 | 0.682 | 1.17 | 1.26 |
| 40–50 | 0.234 | 1.18 | 4.9 | 0.198 | 1.09 | 5.4 |
| 50–60 | 0.029 | 1.17 | 40.3 | 0.028 | 1.56 | 56.0 |
| 0–20 | 0.990 | 1.18 | 0.24 | 0.645 | 1.15 | 1.37 |
| whole run 0–200 | −7e-7 | −9.4e9 | 1.3e16 | −9e-7 | −1.4e10 | 1.7e16 |

With his inlet as coded (b₀ = s), the p correlation over t ≤ 20 is 0.025 (at M = 0: −0.095).

Run to t = 200 (energy 0.5 Σ(p²/γ + γu²/c²) dx for both): his energy 3.7e33, max |p| 2.5e17;
ours 0.0796 (0.0913 in the solver's own norm), max |p| 2.19. His solution does not overflow
before t = 200.

Eigenvalues: his semi-discrete operator at M = 0.15 has a largest real part of +0.1987 per time unit
(25 of 103 modes unstable; +0.248 with the Euler step); at M = 0 the same code gives +0.19327
(22 modes), the value of Sec. 4.7. Ours: −0.232 at M = 0.15 (mean velocity 0.15) and −0.260 at
M = 0, no unstable mode.

Figure: `results/figures/60_solver_victor_convective_p` (pressure, t ≤ 20, style of figure 22).

Interpretation of the task: "velocity over the whole run" is given both per window and over 0–200;
over 0–200 it is dominated by his growth and says nothing beyond that.

## 7. Checks

- `python -m pytest -q` on the pinned environment: 109 passed, none skipped.
- Author of every new commit: Sri Aditya <sriadityay59@gmail.com>; no trailer in any message.
- Barrero's files: `references/victor_original/` (git-ignored, on disk) matches all 57 code
  entries of `references/victor_original.sha256`; `victor_reference.py` is unchanged.

Not done:

- `env/tools/harvest_results.py --check` stops with a KeyError on the bandwidth-sweep summary
  (it pops `published_BaEKF_mse_ab`, which the current file no longer has). This was already
  the case at `9a948fe`; it was not changed.
