# parameter_ekf/: the EKF for (a, b)

Extended Kalman filter on the solver of `acoustic_solver/`: state [p, u, s₁, s₂, a, b], forecast by
the forced SBP-SAT-RK4 model, Jacobian by finite differences (`--eps-fd`), microphone pressures
as observations. Imports from `acoustic_solver/` only. The bias model is not here: `bias_aware_ekf/`
plugs it into `runs/run_ekf.py` through `bias_aware_ekf/runs/run_baekf.py`.

| file | what |
|---|---|
| `src/ekf.py` | truth generation, observations, `ForecastModel` (parameters in the state configurable, default `("a", "b")`), `EKF`, `mse_c`, `mse_ab` |
| `src/baekf_bridge.py` | mic placement and observation noise (plus Victor's time grid and truth-dict builder, tested, used by nothing else since 2026-10-12) |
| `runs/run_ekf.py` | one filter run, chunked and resumable; `report.json`, `ab_history.npz`, `PROVENANCE.json`, with `--log-fields` also `fields.npz` |
| `runs/compare_ekf_runs.py` | overlay and tabulate several runs |
| `runs/run_ekf_impedance.py` | `run_ekf.py` with the outlet impedance in the state: `--estimate` (from a, b, d₁, d₀, n₁, n₀), `--imp-offset` (prior offset, sign alternating, variance its square); an unstable outlet filter (d₁ or d₀ ≤ 0) stops the run with `diverged.json` |
| `runs/impedance_estimation.py` | runs B (impedance only), C (all six), D (all six, filter M = 0) × prior offsets 5 / 20 / 50 %, and E (D at 20 % with the ESN, through `bias_aware_ekf/runs/run_baekf.py`), × noise seeds 0–2 and summarises against the Cramér–Rao bound |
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
  agrees closely with the EKF's posterior σ in the same matched M = 0.15 case (σ/CRLB 0.999), so the
  filter is efficient. The bound assumes an exact model.
- Impedance estimation (`studies/impedance_estimation`; same case, 3 seeds, medians). With the model
  exact (filter M = 0.15) the EKF recovers the impedance from every prior offset (5, 20, 50 %), at the
  bound: σ/CRLB 1.00 for d₁, n₁ and from 20 % on for d₀, n₀ (below 1 at 5 %, where the prior itself is
  as tight as the bound). B: d₁ −0.1 %, d₀ +0.4 %, n₁ −0.07 %, n₀ +5 to +5.5 %; C (a, b estimated
  too) the same, and a, b unchanged at −0.010 % / +0.07 %. d₀ and n₀ sit +1 to +3.5 σ high in all
  nine runs: a small systematic offset, cause not tested. Under the mean-flow error (D, filter M = 0)
  the runs finish from 5 and 20 % but wrong and overconfident: d₁ +67 … +71 %, n₀ −195 … −376 %,
  a +21.6 % and b −69 % (worse than the a, b-only filter's +19.3 % / −58.9 %), errors 20–700 σ with
  σ at 0.8–2.2× the bound; from 50 % all three drive d₀ negative by t ≈ 1.3 and diverge. E (D at
  20 % with the ESN bias model): all three diverge, d₀ < 0 at t = 1.15 with the bias live; until then
  a, b are much closer than D's at the same instant (+1.8 % / +14 % against +16 % / −33 %).
- Figures 30–32, 50, 51 (`deliverables/filter_runs`): matched, 10 and 5 mics, medians within 0.1 % (every seed within
  0.4 %); filter at M = 0 on M = 0.15 data, a +18 … 19 %, b −47 … −59 %.

```bash
.venv_baekf/Scripts/python.exe parameter_ekf/runs/run_ekf.py --t-stop 5 --outdir <dir>
```
