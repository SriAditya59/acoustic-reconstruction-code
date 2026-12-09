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

## Open

- With mean flow (M > 0) and c′ ≠ 0 the symmetrised outside form has the extra term
  ū (c′/c) u in u_t (deviation 2e-10 once it is included, 2.5e-2 without). At M = 0 it is
  exactly Eq. 2.4. Whether that term is the intended mean-flow model has to be decided before
  any M > 0 result is quoted from the outside form.
- `parameter_ekf/` and `bias_aware_ekf/` still import the old solver. The filter runs of
  chapters 4 to 6 have not been repeated with the outside form.
