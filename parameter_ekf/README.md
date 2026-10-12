# parameter_ekf/: the EKF for (a, b)

Extended Kalman filter on the solver of `acoustic_solver/`: state [p, u, s₁, s₂, a, b], forecast by
the forced SBP-SAT-RK4 model, Jacobian by finite differences (`--eps-fd`), microphone pressures
as observations. Imports from `acoustic_solver/` only. The bias model is not here: `bias_aware_ekf/`
plugs it into `runs/run_ekf.py` through `bias_aware_ekf/runs/run_baekf.py`.

| file | what |
|---|---|
| `src/ekf.py` | truth generation, observations, `ForecastModel`, `EKF`, `mse_c`, `mse_ab` |
| `src/baekf_bridge.py` | solver output → mic series (positions, indices, noise, Victor's time grid) |
| `runs/run_ekf.py` | one filter run, chunked and resumable; `report.json`, `ab_history.npz`, `PROVENANCE.json` |
| `runs/compare_ekf_runs.py` | overlay and tabulate several runs |
| `tests/test_ekf.py`, `test_baekf_plugin.py`, `test_forcing_registry.py` | filter, bridge, registry |

`run_ekf.py`:

- `--forcing {broadband, bandlimited, victor_wave600}`: the truth's forcing by registry key;
  broadband is `bb_s<--forcing-seed>_r<--t-ramp>`, bandlimited (with `--he-cut`) the
  bandwidth-sweep family `bw_he<cut>_s<seed>_r<ramp>`. Truth files store `forcing_key`; reports and
  PROVENANCE carry `forcing_key` and `prior`.
- `--q-param`, `--q-state` are **per unit time**. Victor's BaEKF 5·10⁻⁶/step = 0.5; his EKF
  (5·10⁻⁶)² = 2.5·10⁻¹¹/step = 2.5·10⁻⁶.
- `--r-abs R` absolute R, exclusive with `--r-scale`; `--mach-filter` for a deliberate model error.
- Report: `mse_ab` (Victor's §6.3 metric), `mse_c`, `mse_c_mics`; `diverged.json` if c(x) < 0.
- `chunks/config.json` pins the settings; paths in it are repo-root-relative
  (`env/tools/migrate_configs.py` rewrites them after a move). A resume writes
  `PROVENANCE_resume.json` and keeps the original.
- `--bias-esn` is refused here; `bias_aware_ekf/runs/run_baekf.py` takes the same arguments.

Results (`results/parameter_ekf/`; numbers in `report/generated/numbers.tex`):

- Stage 1/1b: (1.2, −0.4) to < 0.2 %, same grid and 201 → 51; stable to t = 200; same grid
  t = 20: MSE_c = 4.48·10⁻⁸.
- Stage 2A: truth with mean flow, filter M = 0 → a +12 … 31 %, b −38 … −66 %, innovation
  2.8–5.1× noise.
- Ablation: Q on (a, b) governs, the assimilation interval does not.

```bash
.venv_baekf/Scripts/python.exe parameter_ekf/runs/run_ekf.py --t-stop 5 --outdir results/parameter_ekf/<name>
```
