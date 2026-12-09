# acoustic_solver/: the energy-stable LEE solver

Solves the 1D linearised Euler equations in a duct with c(x) = a + b x and a mean flow of Mach
number M. Space is discretised with SBP(4,2) operators, the boundaries (inlet forcing, impedance
or anechoic outlet) are imposed with SAT terms, and time is integrated with RK4.

This folder does not import from `parameter_ekf/`, `bias_aware_ekf/` or `predecessor_benchmarks/`;
the run scripts only use `env/tools/provenance.py`. The other folders build on this one:
`acoustic_solver ← parameter_ekf ← bias_aware_ekf`.

| file | contents |
|---|---|
| `src/acoustic_solver_variable_c_mach.py` | the solver: `MachConfig`, `build_operator`, `solve_mach`, `waves_mach` |
| `src/core_tools.py` | SBP(4,2) operators and their checks, f/g waves, impedance and reflection, spectra, energy |
| `src/forcing_plotting.py` | the broadband forcing generator (`broadband_forcing`, `ForcingInterpolator`) and plot helpers |
| `src/forcing_registry.py` | loads forcing records by registry key and refuses any key that is not listed in `references/README.md` ("Forcing registry") |
| `runs/run_v3_verification.py` | self-verification (results in `results.json` under `solver/files/acoustic_solver/self_verification/…`) |
| `runs/run_main_new_case.py` | the variable-c, mean-flow case (`…/self_verification/main_new_case/…`) |
| `runs/run_all.py` | runs every solver script, including both predecessor comparisons, then the tests; about 2 h |
| `tests/test_all.py` | SBP identity and order, f/g waves, forcing band, travelling wave, outlets and reflection, wave speed 1 + M, energy with mean flow, and a check that Barrero's derivative matrix is not SBP. Uses the reference schemes in `predecessor_benchmarks/solver_vs_{junting,victor}/` |

What has been checked (numbers in `results/results.json`, under `solver` and `deliverables/solver`):

- The scheme is energy-stable. In the setting of Yao et al. (c = 1, M = 0) it reproduces their
  scheme to round-off: relative RMS difference in p of 1.35·10⁻¹⁵ (anechoic outlet) and
  1.49·10⁻¹⁵ (orifice outlet). At M = 0 the mean flow is exactly zero.
- Waves travel at 1 + M for constant c; the measured convergence order is 3.06.
- The outlet reflection agrees with the analytical orifice model to 1.29 % (Yao et al.'s case)
  and 1.62 % (Barrero's case).
- Barrero's semi-discrete operator has growing modes, with a maximum growth rate of +0.19327
  (22 of 103 modes unstable; +0.19336 with the SAT inlet). This solver's slowest mode decays at
  −0.260 (M = 0) and −0.285 (M = 0.15).
- The solver stays stable to t = 200 with both outlets at M = 0 and 0.15 (figures 24–27), and
  matches Yao et al.'s scheme to round-off over that whole time (figures 20, 21).

The comparisons with the two earlier schemes are in `predecessor_benchmarks/solver_vs_junting/`
and `predecessor_benchmarks/solver_vs_victor/`.

```bash
.venv_baekf/Scripts/python.exe acoustic_solver/runs/run_all.py
```
