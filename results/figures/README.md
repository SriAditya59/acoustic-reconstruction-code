# results/figures/: the thesis figures

Written by `env/tools/export_figures.py` (style and field maps: `env/tools/field_plots.py`); PDF copies in `report/Report_final_v1/media/`. One caption line each.

- `10_setup_mic_locations`: The two microphone sets on the speed-of-sound profile c(x) = 1.2 - 0.4x: 10 mics (0.02, 0.12, ..., 1.00) and 5 mics (0.02, 0.22, 0.44, 0.78, 1.00).
- `11_setup_mic_signal`: Pressure at the microphone at x = 0.44 as the filter sees it: truth M = 0.15, orifice outlet, forcing bb_s2026_r0.2, noise 2 % of max|p| (seed 0), one sample every 0.0089.
- `12_setup_forcing`: The inlet forcing bb_s2026_r0.2 of every filter run: time trace (top) and Welch power spectrum against the Helmholtz number (bottom), low-pass cut-off He = 2.33 (800 Hz) marked.
- `20_solver_junting_p`: Pressure, Junting's solver against ours collapsed to her case (c = 1, M = 0, orifice outlet, 51 nodes), last 15 time units of a run to t = 200, and their difference (round-off). The forcing is synthetic-equivalent: her record was never handed over, so both solvers are driven by the same generated signal (bb_s2026_r5). Valid solver-vs-solver, not her original record.
- `21_solver_junting_u`: Velocity, as figure 20. The forcing is synthetic-equivalent: her record was never handed over, so both solvers are driven by the same generated signal (bb_s2026_r5). Valid solver-vs-solver, not her original record.
- `22_solver_victor_p`: Pressure, Victor's scheme (FD6 + explicit Euler, dt = 1e-5, inlet driven by 2(gamma/c0) ds/dt) against ours on his duct (c = 1.2 - 0.4x, M = 0, orifice outlet, his record victor_wave600), t = 0 to 20, and their difference. His operator has a mode growing at +0.19327 per time unit; beyond t = 40 his solution leaves ours.
- `23_solver_victor_u`: Velocity, as figure 22.
- `24_solver_anechoic_M0`: This solver to t = 200, anechoic outlet, M = 0, c = 1.2 - 0.4x, forcing bb_s2026_r0.2: pressure and velocity over the last 15 time units.
- `25_solver_anechoic_M015`: As figure 24 with mean flow M = 0.15.
- `26_solver_impedance_M0`: As figure 24 with the orifice impedance outlet.
- `27_solver_impedance_M015`: As figure 24 with the orifice impedance outlet and mean flow M = 0.15.
- `28_solver_convergence`: Grid convergence of the pressure: c = 1, M = 0 against the exact travelling wave, and c = 1.2 - 0.4x, M = 0.2 against a run on 801 nodes. The dotted line has slope three.
- `29_operator_spectra`: Eigenvalues of the semi-discrete operators for c = 1.2 - 0.4x, 51 nodes and the orifice outlet: Victor's operator and this solver at M = 0 (left, full range), and enlarged near the imaginary axis with this solver also at M = 0.15 (right). Positive real parts are growing modes.
- `30_ekf_pressure`: Pressure: truth (M = 0.15) against the analysis of the plain EKF that assumes M = 0, 10 mics, noise seed 0, t = 0 to 20, and their difference.
- `31_ekf_velocity`: Velocity, as figure 30.
- `32_ekf_squared_error`: Squared error of the EKF analysis, (p_f - p_t)^2 and (u_f - u_t)^2, case of figure 30; logarithmic colour scale shared with figure 42.
- `40_baekf_pressure`: Pressure: truth (M = 0.15) against the analysis of the bias-aware EKF (filter M = 0, ESN bias model trained on 20 other ducts), 10 mics, noise seed 0, t = 0 to 20, and their difference.
- `41_baekf_velocity`: Velocity, as figure 40.
- `42_baekf_squared_error`: Squared error of the bias-aware EKF analysis, case of figure 40; colour scale identical to figure 32.
- `50_params_convergence`: a(t) (left) and b(t) (right), truth dashed, bands +-2 sigma: EKF at the truth's Mach (blue), EKF at M = 0 (orange), bias-aware EKF at M = 0 (green); 10 mics solid, 5 mics dashed; truth M = 0.15, noise seed 0.
- `51_c_profile`: Reconstructed c(x) = a + bx at t = 20 against the truth, filters and line styles as in figure 50.
- `52_summary_cases`: Every filter case on the same data (truth M = 0.15, 10 mics, t = 20, noise 2 %, medians of three seeds; impedance cases from a prior 20 % off): matched filter Mach shaded blue, filter at M = 0 shaded orange. Estimating a, b is exact with the right model; the missing mean flow breaks it, the bias model repairs most of a, b, and with the impedance in the state as well the bias-aware filter diverges (d0 driven below zero early in every seed; the time is in the table).
- `53_bandwidth_sweep`: Parameter error (left; median and range over three noise seeds) and final b (right; median) against the cut-off of the forcing, truth M = 0.15, filter at M = 0 without (EKF) and with (BaEKF) bias model, prior (1, 0), 10 mics, t = 20.
- `60_solver_victor_convective_p`: Pressure at mean flow M = 0.15: Victor's convective scheme (FD6 + explicit Euler, dt = 1e-5, inlet driven by 2(gamma/c0) ds/dt) against ours on his duct (c = 1.2 - 0.4x, constant mean velocity 0.15, orifice outlet, his record victor_wave600), t = 0 to 20, and their difference. Numbers in predecessor_benchmarks/solver_vs_victor/victor_convective_case/report.json.
