# Acoustic reconstruction benchmark

1D duct acoustics for a semester thesis at TUM. Linearised Euler equations with a
spatially varying speed of sound c(x) and non-zero Mach number, SBP(4,2) operators,
SAT boundary conditions, RK4 in time, provably energy stable.

| folder | what it is |
|---|---|
| `externals/` | Victor Barrero's original BaEKF codebase, byte for byte as received. Nothing in here is edited; overrides live in `src/`. |
| `src/` | The solver and my own modules: `acoustic_solver_variable_c_mach.py`, `core_tools.py`, `forcing_plotting.py`, the two predecessor solvers, the BaEKF bridge and driver, and `mmm.py`. |
| `scripts/` | Drivers I still need: solver verification and the reference comparisons. |
| `tests/` | `test_all.py` (solver) and `test_baekf_plugin.py` (bridge). |
| `data/` | `wave_forcing600_1.csv`, Victor's forcing signal. |
| `useless/` | The completed diagnostic work on Victor's BaEKF, kept for the thesis. |

`WHY_VICTOR_BAEKF_FAILS.pdf` at the root is the write-up of that diagnostic work.

## Running

```
python -m pytest tests -q
python scripts/run_all.py
```

Victor's code needs numpy < 2, so it runs in a pinned virtual environment:
`.venv_baekf`, built from `requirements-baekf.txt`.
