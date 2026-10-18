# bias_aware_ekf/: the bias-aware EKF (ESN bias model)

An echo state network learns the model error of a filter that ignores the mean flow (truth
M > 0, filter M = 0) and corrects the forecast at the mics inside the EKF of `parameter_ekf/`.
Imports from `acoustic_solver/` and `parameter_ekf/`; nothing imports from here.

| file | what |
|---|---|
| `src/bias_esn.py` | `ESN`, `ESNBias` (the filter's bias slot), `assert_bias_live` (a dead bias is an error, not a result) |
| `runs/train_bias_esn.py` | trains one ESN per Mach number on generated ducts; hyperparameters picked in closed loop on a held-out duct. `--forcing {broadband, bandlimited, victor_wave600}` (`--he-cut` with bandlimited), `--convention`, `--mic-x` |
| `runs/run_baekf.py` | `parameter_ekf/runs/run_ekf.py` with the ESN plugged in (and, with `--estimate` / `--imp-offset`, the impedance priors of `parameter_ekf/runs/run_ekf_impedance.py`: case E); same arguments plus `--bias-esn PATH`, `--allow-esn-mach-mismatch` (recorded); refuses an ESN whose `n_in`, `mic_x` or Mach do not fit the run |
| `runs/bandwidth_sweep.py` | the bandwidth sweep: runs, `summary.json`, figure and tables (into a scratch folder under `results/`) |
| `tests/test_bias_esn.py` | ESN, bias slot, dead-bias guard, every trained model alive |

An ESN is tied to the mic layout and the Mach number it was trained on: every new layout or Mach
needs its own (about 5 min for 20 ducts). The trained models are in `results/models/`, each
listed with its `mic_x` and Mach in `results/README.md`.

Results (`results/results.json`; macros in `report/generated/numbers.tex`):

- Stage 2B, 20 training ducts (`studies/stage2b`): the a-gap of the M = 0 filter 87–95 % closed;
  b 89 % at M = 0.1 / 0.2; at M = 0.3 b overshoots to +25 %.
- Bandwidth sweep (`studies/bandwidth_sweep`): with bias off the parameter MSE rises with
  bandwidth (bias, not missing information); with the ESN it falls, 23× below bias off at He 2.33.
- Figures 40–42, 50, 51 (`deliverables/filter_runs`, M = 0.15, t = 20): 10 mics a +3.3 %, b −12 %
  (bias off +19 %, −59 %); 5 mics a +4.4 %, b +31 %, innovation 11σ: the 5-mic model over-corrects b.
  The reconstructed field is worse than the plain EKF's (integrated squared error 1.8× in p,
  1.3× in u), better upstream and worse near the outlet (`deliverables/field_runs`).

```bash
.venv_baekf/Scripts/python.exe bias_aware_ekf/runs/train_bias_esn.py --mach 0.15 --n-train 20 --truth-nx 51 --mic-x 0.02,0.22,0.44,0.78,1.0 --outdir <dir>
```

```bash
.venv_baekf/Scripts/python.exe bias_aware_ekf/runs/run_baekf.py --mach 0.15 --mach-filter 0 --t-stop 20 --bias-esn results/models/esn_n20_M0.15_baekfmics_bb.npz --outdir <dir>
```
