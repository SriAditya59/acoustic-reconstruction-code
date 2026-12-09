# parameter_ekf/: the EKF for (a, b)

An extended Kalman filter on the solver in `acoustic_solver/`. The state is [p, u, s₁, s₂, a, b];
the forecast is the forced SBP-SAT-RK4 model, the Jacobian is taken by finite differences
(`--eps-fd`), and the observations are microphone pressures. This folder imports only from
`acoustic_solver/`. The bias model lives in `bias_aware_ekf/`, which plugs it into
`runs/run_ekf.py` through `bias_aware_ekf/runs/run_baekf.py`.

| file | contents |
|---|---|
| `src/ekf.py` | truth generation, observations, `ForecastModel` (which parameters are in the state is configurable, default `("a", "b")`), `EKF`, `mse_c`, `mse_ab` |
| `src/baekf_bridge.py` | microphone placement and observation noise (it also keeps Barrero's time grid and truth builder, which are tested but no longer used elsewhere) |
| `runs/run_ekf.py` | one filter run, in chunks that can be resumed; writes `report.json`, `ab_history.npz`, `PROVENANCE.json`, and with `--log-fields` also `fields.npz` |
| `runs/compare_ekf_runs.py` | overlays and tabulates several runs |
| `runs/run_ekf_impedance.py` | `run_ekf.py` with the outlet impedance added to the state: `--estimate` (any of a, b, d₁, d₀, n₁, n₀), `--imp-offset` (prior offset with alternating sign; the prior variance is its square). If the outlet filter becomes unstable (d₁ or d₀ ≤ 0) the run stops and writes `diverged.json` |
| `runs/impedance_estimation.py` | cases B (impedance only), C (all six), D (all six, filter at M = 0) for prior offsets of 5, 20 and 50 %, and E (D at 20 % with the ESN, through `bias_aware_ekf/runs/run_baekf.py`), each for noise seeds 0–2, summarised against the Cramér–Rao bound |
| `runs/impedance_sensitivity.py` | whether the outlet impedance coefficients can be identified at all: sensitivity of the microphone pressures to (a, b, d₁, d₀, n₁, n₀) by finite differences, Fisher information and Cramér–Rao bound, from 13 solver runs (under a minute); the filter is not used |
| `tests/test_ekf.py`, `test_baekf_plugin.py`, `test_forcing_registry.py` | the filter, the unchanged default output without `--log-fields`, the bridge, the forcing registry |

`run_ekf.py` in more detail:

- `--forcing {broadband, bandlimited, victor_wave600}` selects the truth's forcing by registry key.
  Broadband is `bb_s<--forcing-seed>_r<--t-ramp>`; bandlimited (with `--he-cut`) is the
  bandwidth-sweep family `bw_he<cut>_s<seed>_r<ramp>`. Truth files, reports and PROVENANCE all
  record the `forcing_key`, and reports also record the `prior`.
- `--q-param` and `--q-state` are given **per unit time** (a random walk of variance q per step Δt
  corresponds to q/Δt per unit time).
- `--r-abs R` sets an absolute R and cannot be combined with `--r-scale`. `--mach-filter` gives the
  filter a deliberately wrong Mach number. `--mic-x` sets explicit microphone positions, which must
  lie on truth grid nodes.
- `--log-fields STRIDE` stores the analysed p and u on the filter grid at every STRIDE-th analysis
  and at the last one, in `fields.npz`. It is off by default, and a test checks that the default
  output does not change.
- The report contains `mse_ab` (½[(a − a_t)² + (b − b_t)²]), `mse_c` (over c(x) on the filter grid)
  and `mse_c_mics`. If c(x) becomes negative the run stops and writes `diverged.json`.
- `chunks/config.json` fixes the settings of a run; resuming with different settings raises an
  error. A resumed run writes `PROVENANCE_resume.json` and keeps the original file.
- `--bias-esn` is not accepted here; `bias_aware_ekf/runs/run_baekf.py` takes the same arguments
  plus the ESN.

Results (in `results/results.json`, under `filters/parameter_ekf/…` and `studies/*`):

- Exact model (`studies/stage1`): the filter recovers (1.2, −0.4) to better than 0.2 %, both
  with the truth on the filter grid and with a 201-node truth and a 51-node filter. It stays
  stable to t = 200. On the same grid at t = 20, MSE_c = 4.48·10⁻⁸.
- Missing mean flow (`studies/stage2a`): with the truth at M > 0 and the filter at M = 0,
  a is off by +12 … 31 % and b by −38 … −66 %, and the innovation is 2.7–5.0 times the noise.
- Process noise (`studies/ablation_Q`): the process noise on (a, b) decides the result; the
  assimilation interval does not.
- Impedance identifiability (`studies/impedance_sensitivity`; matched filter at M = 0.15,
  10 mics, t = 20, noise 2 %): the Cramér–Rao bound is d₁ 0.17 %, d₀ 0.20 %, n₁ 0.17 % and n₀
  4.7 % of their values (z₁ₚ 0.25 %, z₂ₚ 0.14 %, z₁ᵤ 0.17 %, z₂ᵤ 4.7 %), a 0.028 %, b 0.14 %.
  Knowing (a, b) tightens the impedance bounds by only 1–27 %. The correlation of a or b with any
  impedance coefficient is at most 0.23; within the impedance set, d₁ and n₁ correlate at 0.94.
  The two-parameter bound on (a, b), 3.30·10⁻⁴ / 5.36·10⁻⁴, agrees closely with the EKF's
  posterior σ in the same case (σ/CRLB 0.999), so the filter is efficient. The bound assumes an
  exact model.
- Impedance estimation (`studies/impedance_estimation`; same case, 3 seeds, medians). With the
  exact model (filter at M = 0.15) the EKF recovers the impedance from every prior offset
  (5, 20, 50 %) at the bound: σ/CRLB is 1.00 for d₁ and n₁, and from 20 % on also for d₀ and n₀
  (below 1 at 5 %, where the prior alone is as tight as the bound). Case B: d₁ −0.1 %, d₀ +0.4 %,
  n₁ −0.07 %, n₀ +5 to +5.5 %. Case C (a, b estimated as well) gives the same, with a and b
  unchanged at −0.010 % / +0.07 %. In all nine runs d₀ and n₀ end +1 to +3.5 σ high, a small
  systematic offset whose cause was not investigated. With the mean flow missing from the model
  (D, filter at M = 0) the runs from 5 and 20 % finish, but wrong and overconfident: d₁ +67 … +71 %,
  n₀ −195 … −376 %, a +21.6 % and b −69 % (worse than the a, b-only filter's +19.3 % / −58.9 %),
  with errors of 20–700 σ while σ is 0.8–2.2 times the bound. From 50 % all three seeds drive d₀
  negative by t ≈ 1.3 and diverge. Case E (D at 20 % with the ESN bias model): all three seeds
  diverge, with d₀ < 0 at t = 1.15 while the bias model is active. Until then a and b are much
  closer to the truth than in D at the same time (+1.8 % / +14 % against +16 % / −33 %).
- Figures 30–32, 50, 51 (`deliverables/filter_runs`): the matched filter, with 10 or 5 mics, is
  within 0.1 % in the medians (every seed within 0.4 %). With the filter at M = 0 on M = 0.15
  data, a is off by +18 … 19 % and b by −47 … −59 %.

```bash
.venv_baekf/Scripts/python.exe parameter_ekf/runs/run_ekf.py --t-stop 5 --outdir <dir>
```
