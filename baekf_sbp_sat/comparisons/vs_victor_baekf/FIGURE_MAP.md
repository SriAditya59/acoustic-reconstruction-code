# Figure map: every figure Victor's notebooks stored, and ours

His PNGs: `references/victor_extracted/<notebook>/fig_cell<NN>_<k>.png`, at the resolution his
notebooks stored. Thesis numbers come from matching each cell's titles to the captions of
[V] §6.3 (pp. 65–73); where no caption matches, the column says "—". Our panels:
`results/figures/` (`code/level3_figures.py`) and `results/level2/` (`code/level2_trajectories.py`).

**Field figures are NOT MEASURED.** His field panels need the filter's full state at every
step. `ekf/runs/run_ekf.py` logs (a, b), their variances, innovation and residual RMS, and the
state only at chunk ends. To measure: log `x` every k-th analysis in `run_ekf.py` (the
`log` dict in the chunk loop), re-run `code/run_his_conditions.py hiscov_esn_victor`, then
plot as his `comparison/plot_comparison.py` cells 9–14 do.

## §6.3 comparison notebook (`comparison_plot_comparison`, 16 figures): the thesis's Figs. 6.28–6.38

| his PNG | quantity | thesis | our panel | what differs |
|---|---|---|---|---|
| `fig_cell07_0` | forcing at the inlet, t ∈ [0, 20] | Fig. 6.28 | `results/figures/fig_6_28_ours.png` | same record (`victor_wave600`); ours holds f(0.0343) on [0, 0.0343) as his `np.interp` does |
| `fig_cell09_0` | p(x, t): numerical, EKF, BaEKF | Fig. 6.29 | **NOT MEASURED** | field log needed |
| `fig_cell09_1`, `_2` | squared error of p, EKF and BaEKF | Fig. 6.31 | **NOT MEASURED** | field log needed |
| `fig_cell10_0` | u(x, t): numerical, EKF, BaEKF | Fig. 6.30 | **NOT MEASURED** | field log needed |
| `fig_cell10_1`, `_2` | squared error of u | Fig. 6.32 | **NOT MEASURED** | field log needed |
| `fig_cell11_0` | spatially averaged MSE of p, u vs t | Fig. 6.33 | **NOT MEASURED** | ours logs only the mic residual (`resid_rms`), a different quantity |
| `fig_cell12_0` | p, u and squared error at the inlet | Fig. 6.34 | **NOT MEASURED** | field log needed |
| `fig_cell13_0` | p, u and squared error at the outlet | Fig. 6.35 | **NOT MEASURED** | field log needed |
| `fig_cell14_0..2` | p, u spatial profiles at t_mid | — | **NOT MEASURED** | field log needed |
| `fig_cell15_0` | a(t), b(t), EKF and BaEKF | Fig. 6.36 | `results/figures/fig_6_36_ours.png`; all runs: `results/level2/level2_trajectories.png` | his EKF curve is one point per unit (his plot takes every 100th of a 1000-step history); ours every analysis (0.01) |
| `fig_cell15_1` | final c(x): true, EKF, BaEKF | Fig. 6.37 | `results/figures/fig_6_37_ours.png` | his EKF final is t = 19 here (t = 20 only in the missing history file) |
| `fig_cell16_0` | MSE(a,b) = ½[(a−1.2)² + (b+0.4)²] vs t | Fig. 6.38 ("speed of sound mean squared error") | `results/figures/fig_6_38_ours.png` | the caption names it an MSE of c; the code is the parameter MSE, which ours plots |

## §6.3 BaEKF notebook (`BaEKF_ab_acoustic_forcing_c_param_convective_test`, 5)

| his PNG | quantity | thesis | our panel | what differs |
|---|---|---|---|---|
| `fig_cell01_0` | forcing | (as Fig. 6.28) | `fig_6_28_ours.png` | same record |
| `fig_cell02_0` | truth at the 10 mics (50-panel grid) | — | none | our truth is our solver's; not plotted per mic |
| `fig_cell02_1` | truth p(x, t), convective | — | none | our truth p(x, t) is in `his_conditions/truth_M0.15_T20_victor.npz` (51 nodes); not plotted |
| `fig_cell03_0`, `_1` | ESN training diagnostics (no titles) | — | ours: `baekf_sbp_sat/results/bias_esn_training/n20_M0.15_baekfmics_*/esn_M0.15.json` (numbers, no figure) | his trains on the test realisation; ours on 20 other ducts |

## §6.3 EKF notebook (`EKF_acoustic_forcing_c_param_copy`, 12)

| his PNG | quantity | thesis | our panel | what differs |
|---|---|---|---|---|
| `fig_cell02_0` | c(x) truth | — | (in `fig_6_37_ours.png`) | — |
| `fig_cell11_0..3` | p and u fields, numerical vs KF, last unit | — | **NOT MEASURED** | field log needed |
| `fig_cell12_0..2` | p, u at x_i = 12 and profile at t_i, with squared errors | — | **NOT MEASURED** | field log needed |
| `fig_cell13_0`, `_1` | a and b at the start of each unit | — | `fig_6_36_ours.png` (per analysis) | his is per unit |
| `fig_cell15_0`, `_1` | f and g at the outlet | — | none | not computed for the filter here |

## His figure notebook (`BaEKF_plots`, 17) and the §6.1 / §6.2 notebooks

| notebook | his PNGs | quantity | our panel |
|---|---|---|---|
| `BaEKF_plots` | `fig_cell01_0` | forcing | `fig_6_28_ours.png` |
| `BaEKF_plots` | `fig_cell02_0`, `fig_cell05_0..1` | truth and bias per mic (no titles) | none |
| `BaEKF_plots` | `fig_cell06_0..2`, `fig_cell07_0..2`, `fig_cell08_0..1` | p, u fields, errors, BaEKF vs "wrong" (non-convective) model, inlet/outlet | **NOT MEASURED** (field log) |
| `BaEKF_plots` | `fig_cell09_0..1` | impedance and a, b vs t | a, b: `fig_6_36_ours.png`; impedances not estimated in §6.3 |
| `BaEKF_plots` | `fig_cell10_0..1` | final c(x); MSE over c(x) vs t | `fig_6_37_ours.png`; MSE over c(x): `report.json` `mse_c` per table time, no figure |
| `BaEKF_plots` | `fig_cell12_0` | model residual RMS along the trajectory | ours: `ab_history.npz` `resid_rms` (mic residual), no figure |
| `EKF_acoustic_forcing_impedance_c_param` (§6.1, 16) | all | §6.1: fields, mic traces, z₁ₚ…z₂ᵤ, a, b, f/g | none: §6.1 (M = 0, impedance estimated, T = 50, Δt = 10⁻⁶) is not re-run on this filter |
| `BaEKF_ab_acoustic_forcing_impedance_c_param_convective` (§6.2, 5) | all | §6.2: forcing, truth, ESN training | none: §6.2 (impedance estimated, T = 25) is not re-run on this filter |
| `numsol_get_exact_impedance_copy4` (10) | all | his truth: forcing and df/dt, c(x), p(x, t), p at x = 0.6, f/g | none (our truth is our solver's; `solver_new/comparisons/vs_victor` compares the solvers) |

Count: 16 + 5 + 12 + 17 + 16 + 5 + 10 = 81 figures, all listed.
