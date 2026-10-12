# bias_aware_ekf/: the bias-aware EKF (ESN bias model)

An echo state network learns the model error of a filter that ignores the mean flow (truth
M > 0, filter M = 0) and corrects the forecast at the mics inside the EKF of `parameter_ekf/`.
Imports from `acoustic_solver/` and `parameter_ekf/`; nothing imports from here.

| file | what |
|---|---|
| `src/bias_esn.py` | `ESN`, `ESNBias` (the filter's bias slot), `assert_bias_live` (a dead bias is an error, not a result) |
| `runs/train_bias_esn.py` | trains one ESN per Mach number on generated ducts; hyperparameters picked in closed loop on a held-out duct. `--forcing {broadband, bandlimited, victor_wave600}` (`--he-cut` with bandlimited), `--convention` |
| `runs/run_baekf.py` | `parameter_ekf/runs/run_ekf.py` with the ESN plugged in; same arguments plus `--bias-esn PATH`, `--allow-esn-mach-mismatch` (recorded); checks the ESN's mics and Mach against the run |
| `runs/bandwidth_sweep.py` | the bandwidth sweep on Victor's §6.3 conditions: runs, `summary.json`, figure, README tables → `results/bias_aware_ekf/bandwidth_sweep/` |
| `tests/test_bias_esn.py` | ESN, bias slot, dead-bias guard |

Results (`results/bias_aware_ekf/`; numbers in `report/generated/numbers.tex`):

- Stage 2B, 20 training ducts: the a-gap of the M = 0 filter 87–95 % closed; b 89 % at
  M = 0.1 / 0.2; at M = 0.3 b overshoots to +25 %.
- On Victor's §6.3 conditions, his forcing and his prior the bias-aware filter does not beat
  his 5.677·10⁻⁴: `predecessor_benchmarks/baekf_vs_victor/README.md`.
- Bandwidth sweep (`results/bias_aware_ekf/bandwidth_sweep/README.md`): the forcing's bandwidth
  does not explain the gap to his value; with bias off the parameter MSE rises with bandwidth.
- ESNs for his conditions: `results/bias_aware_ekf/bias_esn_training/n20_M0.15_baekfmics_{bb,victor}`;
  hyperparameters selected from prior (1, 0) because from (4, −2) every candidate diverged.

```bash
.venv_baekf/Scripts/python.exe bias_aware_ekf/runs/train_bias_esn.py --mach 0.1,0.2,0.3
```

```bash
.venv_baekf/Scripts/python.exe bias_aware_ekf/runs/run_baekf.py --mach 0.15 --mach-filter 0 --t-stop 20 --bias-esn results/bias_aware_ekf/bias_esn_training/n20_M0.15/esn_M0.15.npz --outdir results/bias_aware_ekf/<name>
```
