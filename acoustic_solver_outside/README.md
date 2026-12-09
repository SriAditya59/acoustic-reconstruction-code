# acoustic_solver_outside

The solver of `acoustic_solver/` with c² outside the gradient (thesis Eq. 2.4) as the default.
Nothing in the other folders is changed; they still hold the submitted code, which uses
Eq. 2.5 (c² inside).

## Why

| | momentum equation | gives |
|---|---|---|
| outside, Eq. 2.4 | u_t = −(c²/γ) p_x | p_tt = ∂ₓ(c² pₓ) |
| inside, Eq. 2.5 | u_t = −(1/γ) ∂ₓ(c² p) | p_tt = ∂ₓ²(c² p) |

They differ by (2 c c′/γ) p, so they agree at constant c and not for c = 1.2 − 0.4x. Barrero's
thesis and Silva's wave equation use the outside form. The submitted solver and Barrero's code
use the inside form.

## Contents

| path | what |
|---|---|
| `src/acoustic_solver_variable_c_mach.py` | copy of the solver, `c2_placement="outside"` by default, docstring updated. `"inside"` is still available |
| `runs/check_c2_placement.py` | inside vs outside on the same pulse; writes `results/c2_placement_check.json` |
| `tests/test_outside_default.py` | default, energy, constant-c agreement, Eq. 2.4 residual |

Run from the repository root:

```
python acoustic_solver_outside/runs/check_c2_placement.py
python -m pytest acoustic_solver_outside -q
```

## Result of the check

Gaussian pulse, no forcing, M = 0, anechoic outlet, c = 1.2 − 0.4x, 201 points, T = 3.
Energy is E = ½∫(p²/γ + γu²/c²)dx.

| | largest rise of E | rising steps | max E / E₀ |
|---|---|---|---|
| inside | +0.23 % of E₀ per save step | 38 | 1.049 |
| outside | none | 0 | 1.000 |

At constant c the two solutions agree to 1e-16. In the symmetrised norm the outside operator's
energy rate is ≤ 2e-16 at M = 0, 0.15 and 0.3.

## Filter runs with the outside form

`runs/with_outside.py` runs any script of the repository with the outside solver in place of
the old one, so truth, forecast model and ESN training ducts all use Eq. 2.4:

```
python acoustic_solver_outside/runs/with_outside.py parameter_ekf/runs/run_ekf.py <args>
python acoustic_solver_outside/runs/with_outside.py bias_aware_ekf/runs/run_baekf.py <args>
python acoustic_solver_outside/runs/with_outside.py bias_aware_ekf/runs/train_bias_esn.py <args>
python acoustic_solver_outside/runs/collect_filter_results.py     # table below
```

Case: the bandwidth-sweep case He = 2.33, truth M = 0.15, filter M = 0, 10 mics, impedance
outlet, T = 20, prior (a₀, b₀) = (1, 0), noise seeds 0 to 2. True values a = 1.2, b = −0.4. The
inside numbers are the stored ones in `results/results.json`; the inside EKF run was also
repeated here and reproduces them (a = 1.4316, b = −0.6361).

| | seed | inside a, b | outside a, b | mse_ab inside → outside |
|---|---|---|---|---|
| bias off | 0 | 1.4316, −0.6361 | 1.4646, −0.6291 | 0.0547 → 0.0613 |
| bias off | 1 | 1.4313, −0.6356 | 1.3913, −0.4369 | 0.0545 → 0.0190 |
| bias off | 2 | 1.4300, −0.6327 | 1.2231, +0.0389 | 0.0535 → 0.0966 |
| bias on | 0 | 1.2436, −0.4553 | 1.2715, −0.4432 | 0.00248 → 0.00349 |
| bias on | 1 | 1.2430, −0.4536 | 1.2752, −0.4090 | 0.00236 → 0.00287 |
| bias on | 2 | 1.2423, −0.4471 | 1.2658, −0.3535 | 0.00200 → 0.00325 |

- Median mse_ab, bias off over bias on: 23.0 inside, 18.9 outside. The bias-aware filter still
  helps by about the same factor.
- Matched Mach number (truth and filter M = 0.15, outside): a = 1.1992, b = −0.3987,
  mse_ab = 1.1e-6.
- Without the bias model the outside runs scatter much more between noise seeds (a from 1.22 to
  1.46, b from −0.63 to +0.04) than the inside runs (all near 1.43, −0.635). The outside seeds
  all fix c at x ≈ 0.36 (c = 1.231 to 1.239, true 1.056) and disagree on the slope. Run to
  T = 100 (`results/runs/T100_off_seed*`), seed 0 ends at (1.520, −0.803) and seed 2 at
  (1.204, +0.084), both with c(0.36) = 1.23: the filter locks into different points along a
  weakly determined direction, with a quoted sd of about 4e-4. The inside runs converge to the
  same point by t ≈ 10. Why the two forms differ in this is not established.
- The outside ESN was trained on 20 outside-form ducts with a reduced grid (18 candidates:
  ρ 0.9, 0.99; σ_in 1e-4, 1e-3, 1e-2; tikh 1e-9, 1e-6, 1e-4) against 72 for the stored one.
  It picked ρ = 0.9, σ_in = 1e-3, tikh = 1e-6.
- The seeds change only the observation noise; the truth is the same in all three.
- Run folders are in `results/runs/` (reports and logs; the chunk files are git-ignored).

## Open

- With mean flow (M > 0) and c′ ≠ 0 the symmetrised outside form has the extra term
  ū (c′/c) u in u_t (deviation 2e-10 once it is included, 2.5e-2 without). At M = 0 it is
  exactly Eq. 2.4. Whether that term is the intended mean-flow model has to be decided before
  the M > 0 results above are quoted.
- Only one case is repeated: He = 2.33, M = 0.15, three seeds. The Mach sweep, the microphone
  sweep, the Q ablation, the long runs to T = 100 and T = 200, the mismatch study (stage 2) and
  the bandwidth sweep are not repeated.
- `parameter_ekf/` and `bias_aware_ekf/` themselves are unchanged and still default to the
  inside form when run directly.
