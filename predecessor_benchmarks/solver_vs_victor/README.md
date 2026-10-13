# Solver vs Victor Barrero's scheme (master's thesis, TUM 2026)

His conditions per section, from his code and prose (`references/README.md`, "Reference values"):

| | §6.1 non-convective EKF | §6.2 convective BaEKF | §6.3 EKF vs BaEKF |
|---|---|---|---|
| truth M | 0 | 0.15 | 0.15 |
| horizon, step | T = 50, Δt = 10⁻⁶ | T = 25, Δt = 10⁻⁵ | T = 20, Δt = 10⁻⁵ |
| c(x) | 1.2 − 0.4x | 1.2 − 0.4x | 1.2 − 0.4x |
| scheme | FD6 + explicit Euler | FD6 + explicit Euler (inline truth) | FD6 + explicit Euler |
| forcing | **not confirmed** (`victor_6_1_unconfirmed`) | `victor_wave600` | `victor_wave600` |

One record serves §6.2 and §6.3: every truth and BaEKF notebook of his loads
`wave_forcing600 1.csv`, whose SHA-256 equals `references/forcing/wave_forcing600_1.csv`
(`references/README.md`).

Code: this folder (his scheme re-implemented in `victor_reference.py`, `compare_victor_reference.py`,
`compare_field_plots.py`, `victor_scheme_stability.py` with his operator in `victor_operator.py`). Results: `results.json` (`solver_vs_victor/victor_case/`)
(incl. `field_plots/`), `results.json` (`solver_vs_victor/scheme_stability/`). Each has `PROVENANCE.json`; reports carry
`forcing_key`.

| claim | our value | his value | source | forcing key | verdict |
|---|---|---|---|---|---|
| new solver collapses to his equations at M = 0 | mean flow exactly 0 (max\|ū\| = 0) | — | his §6.1 model | `bb_s2026_r5` (self-verification) | reproduced |
| head-to-head against his scheme, M = 0, T = 20 | correlation 0.977, amplitude ratio 0.977 with his inlet driven by 2(γ/c₀) ds/dt; −0.095 as his notebook codes it (b₀ = s) | his FD6 + Euler, re-implemented | his §6.1 scheme; `victor_reference.py` | `victor_wave600` | reproduced (his equations, his inlet convention corrected) |
| outlet reflection vs the orifice model, his c(x) | 1.62 %, coherence 0.996; 103 % if Junting's band is used on his narrowband record | [J] eq. (28) model | [J] Table 1 | `victor_wave600` | reproduced |
| his semi-discrete operator is unstable | max growth +0.19327 (22 of 103 modes), SAT inlet +0.19336, ×47.7 at t = 20 | — | eigenvalues of his operator, `victor_scheme_stability.py` | none | reproduced; this solver −0.260 (M = 0), −0.285 (M = 0.15), no unstable mode |
| his scheme over the full window | correlation > 0.95 only up to t = 40; energy slope +0.41 per unit, E(200) = 6.9·10³⁰ vs ours 0.098 | — | his T_total 50 (§6.1) | `victor_wave600` | his scheme unusable at T = 200 |
| both to t = 50 (figures 22, 23 show t ≤ 20), M = 0, his record, his inlet drive 2(γ/c₀) ds/dt | field correlation 0.978 for t ≤ 20, 0.57 over 40–45, 0.32 over 45–50; max\|p\| over 45–50: his 14.3, ours 2.13; energy at t = 50: his 11.4, ours 0.43 | — | his operator's +0.19327 growth | `victor_wave600` | his solution diverges after t ≈ 40 (`results.json` `deliverables/solver/victor_t50`) |
| solver vs his scheme at his §6.2/§6.3 Mach number (M = 0.15) | — | — | — | `victor_wave600` | **NOT MEASURED**: `victor_reference.py` has no Mach term |

To measure the last row: add his `A[0:nx, 0:nx] = M·D2X` and `A[nx:2nx, nx:2nx] = M·D2X`
blocks (his `numsol/get_exact_impedance copy 4.ipynb`, cell 04, line 50) to
`victor_reference.py::solve_victor`, then run the head-to-head of
`compare_victor_reference.py` section C at M = 0.15, T = 20 (about 15 min for his
explicit-Euler loop at Δt = 10⁻⁵).
