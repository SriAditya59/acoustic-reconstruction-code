# Speed-of-sound estimation in a duct: EKF on an energy-stable LEE solver

Semester thesis, Chair of Thermofluid Dynamics, TU Munich. 1D linearised Euler equations
with c(x) = a + b x and mean flow, SBP(4,2) + SAT + RK4, energy-stable. An extended Kalman
filter estimates (a, b) from microphone pressures; an echo state network learns the model
error of a filter that ignores the mean flow. Compared against Yao et al. (SSRN 5847090) and
Barrero (master's thesis, TUM 2026).

## Layout: four work areas

| folder | contents |
|---|---|
| `solver_new/` | our SBP-SAT solver: `src/`, `runs/`, `results/`, `comparisons/vs_junting`, `comparisons/vs_victor` |
| `ekf/` | our EKF (the bias-off baseline): `src/`, `runs/`, `results/`, `comparisons/vs_victor_ekf`, `comparisons/vs_mmm` |
| `baekf_sbp_sat/` | our bias-aware EKF (ESN): `src/`, `runs/`, `results/`, `comparisons/vs_victor_baekf` |
| `references/` | read-only inputs and what is extracted from them: PDFs, Victor's code (`victor_original/`, not in git), forcing records, `REFERENCE_VALUES.md`, `FORCING_REGISTRY.md`, `victor_extracted/` |
| `common/` | shared code (`src/`) and repo tools (`tools/`) |
| `report/` | the LaTeX thesis; figures and numbers are generated, never typed |
| `env/` | environment files |
| `tests/` | pytest suite |
| `archive/` | everything superseded, never deleted (`archive/LAYOUT_MIGRATION.md` maps old paths) |

`<area>/results/` holds only that area's own output. Each comparison owns its `code/` and
`results/` and a write-up.

## Comparisons with predecessor work (start here)

| comparison | write-up | headline |
|---|---|---|
| solver vs Junting | `solver_new/comparisons/vs_junting/COMPARISON.md` | collapse to her case at round-off (1.35e-15); reflection 1.29 %; forcing **synthetic-equivalent** (her record was never handed over) |
| solver vs Victor | `solver_new/comparisons/vs_victor/COMPARISON.md` | reflection 1.62 %; head-to-head correlation 0.977; his operator unstable (+0.19327) |
| our EKF vs Victor's EKF | `ekf/comparisons/vs_victor_ekf/results/` (in the BaEKF conclusion) | on his conditions and prior: 9.0e-3 from our prior, 3.44 from his (his 6.029e-4) |
| our BaEKF vs Victor's BaEKF | `baekf_sbp_sat/comparisons/vs_victor_baekf/CONCLUSION.md` | **does not beat** his 5.677e-4 on his forcing, conditions and prior; ledger with D1–D9 |
| MMM | `ekf/comparisons/vs_mmm/results/mmm_cross_check/FINDING.md` | 21 % and 51.5 % are both right, on different ducts |
| his thesis vs his code | `references/victor_extracted/PROSE_VS_CODE_DIFF.md` | his §6.3 "MSE_c" is a parameter MSE; his two filters used different covariances, data and mics |

## Reproduce

Everything runs in `.venv_baekf` (numpy < 2 for Victor's code; `env/README.md`).

```bash
.venv_baekf/Scripts/python.exe -m pytest tests -q
```

```bash
.venv_baekf/Scripts/python.exe solver_new/runs/run_all.py
```

```bash
.venv_baekf/Scripts/python.exe report/build.py
```

Every output directory carries a `PROVENANCE.json` (git SHA, dirty flag, command, time,
versions, wall time, and for filter runs the forcing registry key and the prior). Results
from before provenance existed say so, with a reconstructed equivalent command.
