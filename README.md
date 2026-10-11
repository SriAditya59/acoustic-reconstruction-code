# Speed-of-sound estimation in a duct: EKF on an energy-stable LEE solver

Semester thesis, Chair of Thermofluid Dynamics, TU Munich. 1D linearised Euler equations
with c(x) = a + b x and mean flow, SBP(4,2) + SAT boundaries + RK4, energy-stable. An
extended Kalman filter estimates (a, b) from microphone pressures; an echo state network
learns the model error left by a filter that ignores the mean flow. The work is compared
against Yao et al. (SSRN 5847090) and Barrero (master's thesis, TUM 2026).

## Layout

| folder | what it holds |
|---|---|
| `src/` | the solver, the EKF (`ekf.py`), the ESN bias model (`bias_esn.py`), MMM (`mmm.py`), the predecessor solvers for comparison |
| `scripts/production/` | `run_ekf.py` (filter driver), `train_bias_esn.py`, `compare_ekf_runs.py`; output lands in `results/` |
| `scripts/validation/` | every comparison and verification driver; output lands in `validation/` |
| `scripts/reporting/` | `export_figures.py`, `export_numbers.py`, `provenance.py`, `backfill_provenance.py`, `migrate_configs.py` |
| `results/` | the thesis contribution, see `results/README.md` |
| `validation/` | evidence that the code reproduces, or fails to reproduce, predecessor work; start at `validation/README.md` |
| `report/` | the LaTeX thesis; figures and numbers are generated, never typed |
| `tests/` | pytest suite |
| `data/` | Victor's forcing record |
| `externals/victor_baekf/` | Victor's code as received, read-only, gitignored |
| `archive/` | the finished diagnostic of Victor's BaEKF (`archive/TUESDAY_22-09.md`) and superseded material, kept, not used |

`WHY_VICTOR_BAEKF_FAILS.pdf` is the write-up of the diagnostic.

## Reproduce

Victor's code needs numpy < 2: everything runs in `.venv_baekf` (`requirements-baekf.txt`).

```bash
.venv_baekf/Scripts/python.exe -m pytest tests -q
```

```bash
.venv_baekf/Scripts/python.exe scripts/validation/run_all.py
```

```bash
.venv_baekf/Scripts/python.exe report/build.py
```

`run_all.py` regenerates `validation/01-03` (~35 min alone). The other validation folders
each have their driver named in `validation/README.md`. Every output directory carries a
`PROVENANCE.json` (git SHA, dirty flag, command, time, versions, wall time); a directory
without one is not citable. `report/build.py` (or `make` in `report/`) checks that every
figure is newer than its data, regenerates `report/generated/numbers.tex` from the result
JSONs, and compiles `report/Report.pdf`.

A `run_ekf.py` run is chunked and resumes from its last finished chunk.
`chunks/config.json` pins the settings, with paths stored relative to the repo root.
