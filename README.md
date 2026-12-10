# Acoustic reconstruction with an energy-stable solver and a bias-aware EKF

Code for the semester thesis *Assessing Acoustic Reconstruction Capabilities of Data
Assimilation Methods Using Synthetic Data* (Sri Aditya Yaddanapudi, Professur für
Thermofluiddynamik, TU München, 2026).

The code estimates the speed-of-sound profile c(x) = a + b x of a 1D duct, together with the
acoustic field and optionally the outlet impedance, from a few microphone pressures.

## Layout

- `acoustic_solver/` – linearised Euler solver (SBP-SAT, RK4) with variable c(x) and mean flow
- `parameter_ekf/` – extended Kalman filter for the field and (a, b)
- `bias_aware_ekf/` – echo state network bias model and the bias-aware filter
- `predecessor_benchmarks/` – re-implementations of earlier solvers and the multi-microphone method
- `env/` – requirements and helper tools (figures, results collection)
- `references/` – forcing records and published reference values
- `results/` – `results.json`, report figures and trained models

## Setup

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r env/requirements.txt
```

## Running

Run from the repository root:

```
python -m pytest -q
python parameter_ekf/runs/run_ekf.py --mach 0.15 --mach-filter 0 --t-stop 20 --outdir <dir>
python bias_aware_ekf/runs/run_baekf.py --mach 0.15 --mach-filter 0 --t-stop 20 --outdir <dir> --bias-esn <model.npz>
python env/tools/export_figures.py
```

## Not pursued

A filter-level comparison with the earlier bias-aware EKF code was not part of the thesis; that
work is compared at the solver level only.
