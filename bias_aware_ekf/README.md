# bias_aware_ekf/: the bias-aware EKF (ESN bias model)

An echo state network learns the model error of a filter that ignores the mean flow (truth at
M > 0, filter at M = 0) and corrects the predicted microphone pressures inside the EKF of
`parameter_ekf/`. This folder imports from `acoustic_solver/` and `parameter_ekf/`; nothing
imports from it.

| file | contents |
|---|---|
| `src/bias_esn.py` | `ESN`, `ESNBias` (the bias model the filter calls), `assert_bias_live` (raises if the bias model never contributed, so a silent failure cannot pass as a result) |
| `runs/train_bias_esn.py` | trains one ESN per Mach number on generated ducts; the hyperparameters are chosen in closed loop on a held-out duct. Options: `--forcing {broadband, bandlimited, victor_wave600}` (`--he-cut` with bandlimited), `--convention`, `--mic-x` |
| `runs/run_baekf.py` | `parameter_ekf/runs/run_ekf.py` with the ESN plugged in (with `--estimate` / `--imp-offset` it also takes the impedance priors of `parameter_ekf/runs/run_ekf_impedance.py`, which is case E). Same arguments plus `--bias-esn PATH` and `--allow-esn-mach-mismatch` (recorded in the report). It refuses an ESN whose `n_in`, `mic_x` or Mach number do not match the run |
| `runs/bandwidth_sweep.py` | the bandwidth sweep: runs, `summary.json`, figure and tables (written to a working folder under `results/`) |
| `tests/test_bias_esn.py` | the ESN, the bias interface, the check for an inactive bias, and that every trained model produces a non-zero bias |

An ESN only works for the microphone layout and Mach number it was trained on, so every new
layout or Mach number needs its own training (about 5 min for 20 ducts). The trained models are in
`results/models/`, each listed with its `mic_x` and Mach number in `results/README.md`.

Results (in `results/results.json`):

- Bias model across Mach numbers (`studies/stage2b`, 20 training ducts): it removes 87–95 % of
  the error in a of the M = 0 filter, and 89 % of the error in b at M = 0.1 and 0.2. At M = 0.3
  it overshoots b to +25 %.
- Bandwidth sweep (`studies/bandwidth_sweep`): without the bias model the parameter MSE grows
  with the forcing bandwidth (a bias, not a lack of information); with the ESN it falls, and at
  He 2.33 it is 23 times lower than without.
- Figures 40–42, 50, 51 (`deliverables/filter_runs`, M = 0.15, t = 20): with 10 mics a is off by
  +3.3 % and b by −12 % (without the bias model +19 % and −59 %). With 5 mics a is off by +4.4 %
  and b by +31 % and the innovation is 11σ, so the 5-mic model over-corrects b. The reconstructed
  field is worse than the plain EKF's (integrated squared error 1.8 times higher in p, 1.3 times
  in u): better upstream, worse near the outlet (`deliverables/field_runs`).

```bash
.venv_baekf/Scripts/python.exe bias_aware_ekf/runs/train_bias_esn.py --mach 0.15 --n-train 20 --truth-nx 51 --mic-x 0.02,0.22,0.44,0.78,1.0 --outdir <dir>
```

```bash
.venv_baekf/Scripts/python.exe bias_aware_ekf/runs/run_baekf.py --mach 0.15 --mach-filter 0 --t-stop 20 --bias-esn results/models/esn_n20_M0.15_baekfmics_bb.npz --outdir <dir>
```
