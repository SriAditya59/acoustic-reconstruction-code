# acoustic_solver/: the energy-stable LEE solver

1D linearised Euler equations in a duct with c(x) = a + b x and a mean flow of Mach number M,
SBP(4,2) operators, SAT boundaries (inlet forcing, impedance or anechoic outlet), RK4.
Standalone: imports nothing from `parameter_ekf/`, `bias_aware_ekf/` or `predecessor_benchmarks/`
(only `env/tools/provenance.py` in the drivers). The other areas import from here:
`acoustic_solver ← parameter_ekf ← bias_aware_ekf`.

| file | what |
|---|---|
| `src/acoustic_solver_variable_c_mach.py` | the solver: `MachConfig`, `build_operator`, `solve_mach`, `waves_mach` |
| `src/core_tools.py` | SBP(4,2) operators and their checks, f/g waves, impedance and reflection, spectra, energy |
| `src/forcing_plotting.py` | the broadband forcing generator (`broadband_forcing`, `ForcingInterpolator`) and plot helpers |
| `src/forcing_registry.py` | forcing records by registry key; refuses any key not in `references/README.md` § Forcing registry |
| `runs/run_v3_verification.py` | self-verification (numbers: `results.json`, `solver/files/acoustic_solver/self_verification/…`) |
| `runs/run_main_new_case.py` | variable c and Mach case (`…/self_verification/main_new_case/…`) |
| `runs/run_all.py` | every solver driver incl. the two predecessor comparisons, tripwire checks, pytest; about 2 h |
| `tests/test_all.py` | SBP identity and order, f/g waves, forcing band, travelling wave, outlets and reflection, wave speed 1 + M, energy with mean flow, Victor's derivative matrix not SBP. Imports the reference schemes in `predecessor_benchmarks/solver_vs_{junting,victor}/` (test-only) |

Verified (numbers in `results/results.json`, `solver` and `deliverables/solver`):

- energy-stable SBP-SAT; collapses to Junting's case at round-off: rel. RMS p 1.35·10⁻¹⁵
  (anechoic), 1.49·10⁻¹⁵ (orifice); at M = 0 the mean flow is exactly zero;
- wave speed 1 + M at constant c; convergence order 3.06;
- outlet reflection against the analytic orifice model 1.29 % (Junting's case), 1.62 % (Victor's);
- Victor's operator: max growth +0.19327 (22 of 103 unstable), SAT inlet +0.19336; this solver −0.260
  (M = 0), −0.285 (M = 0.15);
- stable to t = 200 with both outlets at M = 0 and 0.15 (figures 24–27); to t = 200 identical to Junting's
  solver at round-off in her case (figures 20, 21).

The comparisons with Junting's and Victor's schemes: `predecessor_benchmarks/solver_vs_junting/`,
`predecessor_benchmarks/solver_vs_victor/`.

```bash
.venv_baekf/Scripts/python.exe acoustic_solver/runs/run_all.py
```
