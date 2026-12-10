# acoustic_solver

1D linearised Euler solver for a duct with c(x) = a + b x and uniform mean flow M.
SBP(4,2) finite differences, SAT boundary conditions (forced inlet, anechoic or orifice outlet), RK4.

- `src/acoustic_solver_variable_c_mach.py` – the solver
- `src/core_tools.py` – SBP operators, waves, impedance, spectra, energy
- `src/forcing_registry.py` – forcing records by key
- `runs/` – verification scripts
- `tests/` – unit tests
