# parameter_ekf/: the EKF for (a, b)

Extended Kalman filter on the solver of `acoustic_solver/`: state [p, u, s₁, s₂, a, b], forecast by
the forced SBP-SAT-RK4 model, Jacobian by finite differences (`--eps-fd`), microphone pressures
as observations. Imports from `acoustic_solver/` only. The bias model is not here: `bias_aware_ekf/`
plugs it into `runs/run_ekf.py` through `bias_aware_ekf/runs/run_baekf.py`.

| file | what |
|---|---|
| `src/ekf.py` | truth generation, observations, `ForecastModel`, `EKF`, `mse_c`, `mse_ab` |
| `src/baekf_bridge.py` | mic placement and observation noise (plus Victor's time grid and truth-dict builder, tested, used by nothing else since 2026-10-12) |
| `runs/run_ekf.py` | one filter run, chunked and resumable; `report.json`, `ab_history.npz`, `PROVENANCE.json`, with `--log-fields` also `fields.npz` |
| `runs/compare_ekf_runs.py` | overlay and tabulate several runs |
| `runs/impedance_sensitivity.py` | can the outlet impedance coefficients be learned? Finite-difference sensitivity of the mic pressures to (a, b, d₁, d₀, n₁, n₀), Fisher information and Cramér–Rao bound, solver runs only (13, under a minute); the EKF is not touched |
| `tests/test_ekf.py`, `test_baekf_plugin.py`, `test_forcing_registry.py` | filter, `--log-fields` default unchanged, bridge, registry |

`run_ekf.py`:

- `--forcing {broadband, bandlimited, victor_wave600}`: the truth's forcing by registry key;
  broadband is `bb_s<--forcing-seed>_r<--t-ramp>`, bandlimited (with `--he-cut`) the
  bandwidth-sweep family `bw_he<cut>_s<seed>_r<ramp>`. Truth files store `forcing_key`; reports and
  PROVENANCE carry `forcing_key` and `prior`.
- `--q-param`, `--q-state` are **per unit time** (a random walk of variance q per step Δt is q/Δt
  per unit time).
- `--r-abs R` absolute R, exclusive with `--r-scale`; `--mach-filter` for a deliberate model error;
  `--mic-x` explicit mic positions (on truth nodes).
- `--log-fields STRIDE`: the analysis p, u on the filter grid every STRIDE-th analysis and the last,
  in `fields.npz`. Off by default; a test checks the default output is unchanged.
- Report: `mse_ab` (½[(a − a_t)² + (b − b_t)²]), `mse_c` (over c(x) on the filter grid),
  `mse_c_mics`; `diverged.json` if c(x) < 0.
- `chunks/config.json` pins the settings; resuming with different ones raises. A resume writes
  `PROVENANCE_resume.json` and keeps the original.
- `--bias-esn` is refused here; `bias_aware_ekf/runs/run_baekf.py` takes the same arguments.

Results (`results/results.json`, `filters/parameter_ekf/…` and `studies/*`; macros in
`report/generated/numbers.tex`):

- Stage 1/1b: (1.2, −0.4) to < 0.2 %, same grid and 201 → 51; stable to t = 200; same grid
  t = 20: MSE_c = 4.48·10⁻⁸.
- Stage 2A: truth with mean flow, filter M = 0 → a +12 … 31 %, b −38 … −66 %, innovation
  2.7–5.0× noise.
- Ablation: Q on (a, b) governs, the assimilation interval does not.
- Impedance identifiability (`studies/impedance_sensitivity`; thesis filter case, matched M = 0.15,
  10 mics, t = 20, noise 2 %): Cramér–Rao bound d₁ 0.17 %, d₀ 0.20 %, n₁ 0.17 %, n₀ 4.7 % of their
  values (z₁ₚ 0.25 %, z₂ₚ 0.14 %, z₁ᵤ 0.17 %, z₂ᵤ 4.7 %), a 0.028 %, b 0.14 %; knowing (a, b) tightens
  the impedance bounds by only 1–27 %. Correlation of a, b with any impedance coefficient ≤ 0.23;
  inside the impedance set d₁–n₁ 0.94. The 2-parameter bound on (a, b), 3.30·10⁻⁴ / 5.36·10⁻⁴,
  equals the EKF's posterior σ in the same case, so the filter is efficient. The bound assumes an
  exact model: under the mean-flow error the impedance estimates would carry bias as (a, b) do.
- Figures 30–32, 50, 51 (`deliverables/filter_runs`): matched, 10 and 5 mics, medians within 0.1 % (every seed within
  0.4 %); filter at M = 0 on M = 0.15 data, a +18 … 19 %, b −47 … −59 %.

```bash
.venv_baekf/Scripts/python.exe parameter_ekf/runs/run_ekf.py --t-stop 5 --outdir <dir>
```
