# Acoustic reconstruction with an energy-stable solver and a bias-aware EKF

Code and results of the semester thesis *Assessing Acoustic Reconstruction Capabilities of
Data Assimilation Methods Using Synthetic Data* (Sri Aditya Yaddanapudi, Professur für
Thermofluiddynamik, TU München, 2026; supervisor Camilo F. Silva). The report is in `report/`:
the LaTeX source in `report/Report_final_v1/` and the compiled PDF `report/Report_final.pdf`.

The thesis estimates the speed-of-sound profile c(x) = a + b x of a 1D duct, together with its
acoustic field and its outlet impedance, from a few microphone pressures. The estimator is an
extended Kalman filter (EKF) built on a new energy-stable acoustic solver. A second, bias-aware
version of the filter learns its own model error with an echo state network (ESN).

## Layout

| folder | contents |
|---|---|
| `acoustic_solver/` | the linearised Euler solver with variable c(x) and uniform mean flow: SBP(4,2) operators, SAT boundary conditions, RK4 (`src/acoustic_solver_variable_c_mach.py`); verification scripts in `runs/`, tests in `tests/` |
| `acoustic_solver_outside/` | the same solver with c² outside the gradient (Eq. 2.4) as default, and the inside/outside energy check; the submitted folders are unchanged |
| `parameter_ekf/` | the extended Kalman filter on that solver, which estimates the field together with (a, b) and, optionally, the outlet impedance (`src/ekf.py`); run scripts in `runs/` |
| `bias_aware_ekf/` | the ESN bias model and the bias-aware filter (`src/bias_esn.py`); training and sweep scripts in `runs/` |
| `predecessor_benchmarks/` | re-implementations of the two earlier solvers (Yao et al.; Barrero) used for the solver comparisons, and the multi-microphone method as a cross-check |
| `env/` | `requirements.txt`, `pyproject.toml` and `tools/` (figures, collecting results, run provenance) |
| `references/` | fixed inputs: the forcing records and their registry, and the published values of the earlier work |
| `results/` | `results.json` (every number in the report, with the command and commit that produced it), `figures/` (the report figures), `models/` (trained ESNs), `data/generated_data.xlsx` |
| `report/` | the report: LaTeX source in `Report_final_v1/` (figures in `Report_final_v1/media/`) and the compiled `Report_final.pdf` |

Imports go one way, from the repository root: `acoustic_solver` ← `parameter_ekf` ← `bias_aware_ekf`.
Each folder has its own README.

## Setup

Python 3.12 with the pinned packages in `env/requirements.txt` (NumPy 1.26.4, SciPy 1.13.1):

```
python -m venv .venv
.venv/Scripts/activate            # Windows; on Linux/macOS: source .venv/bin/activate
pip install -r env/requirements.txt
```

## Running

All commands are run from the repository root.

```
python -m pytest -q                                              # test suite, about 7 min
python acoustic_solver/runs/run_all.py                           # full solver verification, about 2 h
python parameter_ekf/runs/run_ekf.py --mach 0.15 --mach-filter 0 --t-stop 20 --outdir <dir>     # one EKF run, about 1 min
python bias_aware_ekf/runs/run_baekf.py --mach 0.15 --mach-filter 0 --t-stop 20 --outdir <dir> --bias-esn results/models/esn_n20_M0.15_baekfmics_bb.npz   # bias-aware run, about 2 min
python bias_aware_ekf/runs/train_bias_esn.py --mach 0.15 --n-train 20 --truth-nx 51 --mic-x <mics> --outdir <dir>   # train an ESN, 5 to 8 min
python env/tools/export_figures.py                               # redraw the report figures from code and models
python env/tools/export_figures.py --check                       # check that figures and captions are current
```

Useful `run_ekf.py` options: `--forcing` (a forcing registry key), `--q-param`, `--q-state`,
`--r-abs`, `--mach-filter` (to give the filter a deliberately wrong Mach number), `--mic-x`,
`--log-fields`. Each run writes its own folder to wherever `--outdir` points. Those folders are
working output; the numbers quoted in the report all come from `results/results.json`.

The exact command behind every report case is stored with it in `results.json`
(`deliverables/filter_runs/runs/<case>/seed0/command`). Rerunning them gives the stored values
again.

## Not pursued

A filter-level comparison with the bias-aware EKF code handed over by Barrero was started and
then dropped; it is not part of the thesis. What it found, for completeness:

- The ESN bias output of that code is zero in every run, because two bare `except` blocks hide
  an error. Its bias-aware filter therefore behaves as a plain EKF.
- With the bias and its Jacobian at zero, its bias-aware update is the same as its EKF update
  term for term. The difference between his published EKF and BaEKF results therefore comes from
  different settings (Q, P0, R, noise, microphones, forcing), not from the bias term.
- The parameter error published in his Section 6.3 is ½[(a − 1.2)² + (b + 0.4)²], a parameter
  MSE, whereas the value in his Section 6.1 is an MSE over c(x).

His work is therefore used at the solver level only (Chapter 4 of the report).

## Outlet reflection

The solver's outlet reflection agrees with the analytical orifice model to 1.29 % (the
constant-c duct of Yao et al.) and 1.62 % (Barrero's duct). Other numbers are in
`results/results.json` and in Chapters 4 and 6 of the report.
