# Solver against Barrero's scheme (master's thesis, TUM 2026)

His settings per section, taken from his code and text (`references/README.md`, "Reference values"):

| | §6.1 non-convective EKF | §6.2 convective BaEKF | §6.3 EKF vs BaEKF |
|---|---|---|---|
| truth M | 0 | 0.15 | 0.15 |
| horizon, step | T = 50, Δt = 10⁻⁶ | T = 25, Δt = 10⁻⁵ | T = 20, Δt = 10⁻⁵ |
| c(x) | 1.2 − 0.4x | 1.2 − 0.4x | 1.2 − 0.4x |
| scheme | FD6 + explicit Euler | FD6 + explicit Euler (truth computed inline) | FD6 + explicit Euler |
| forcing | **not confirmed** (`victor_6_1_unconfirmed`) | `victor_wave600` | `victor_wave600` |

§6.2 and §6.3 use the same record: every truth and BaEKF notebook of his loads
`wave_forcing600 1.csv`, whose SHA-256 equals that of `references/forcing/wave_forcing600_1.csv`
(`references/README.md`).

Code in this folder: his scheme re-implemented in `victor_reference.py` (M = 0) and
`victor_convective_reference.py` (M = 0.15), plus `compare_victor_convective.py`,
`compare_victor_reference.py`, `compare_field_plots.py`, and `victor_scheme_stability.py` with his
operator in `victor_operator.py`. Results: `results.json` (`solver_vs_victor/victor_case/`,
including `field_plots/`) and `results.json` (`solver_vs_victor/scheme_stability/`). Each comes
with its `PROVENANCE.json`, and the reports record the `forcing_key`.

| claim | our value | his value | source | forcing key | verdict |
|---|---|---|---|---|---|
| the new solver reduces to his equations at M = 0 | mean flow exactly 0 (max\|ū\| = 0) | — | his §6.1 model | `bb_s2026_r5` (self-verification) | reproduced |
| head-to-head against his scheme, M = 0, T = 20 | correlation 0.977, amplitude ratio 0.977 with his inlet driven by 2(γ/c₀) ds/dt; −0.095 with the inlet as coded in his notebook (b₀ = s) | his FD6 + Euler, re-implemented | his §6.1 scheme; `victor_reference.py` | `victor_wave600` | reproduced (same equations, with his inlet convention corrected) |
| outlet reflection against the orifice model, his c(x) | 1.62 %, coherence 0.996; 103 % if the frequency band of Yao et al. is used on his narrowband record | [Y] eq. (28) model | [Y] Table 1 | `victor_wave600` | reproduced |
| his semi-discrete operator is unstable | max growth +0.19327 (22 of 103 modes), SAT inlet +0.19336, ×47.7 at t = 20 | — | eigenvalues of his operator, `victor_scheme_stability.py` | none | reproduced; this solver −0.260 (M = 0), −0.285 (M = 0.15), no unstable mode |
| his scheme over the full window | correlation > 0.95 only up to t = 40; energy grows at +0.41 per unit time, E(200) = 6.9·10³⁰ against our 0.098 | — | his T_total 50 (§6.1) | `victor_wave600` | his scheme cannot be used to T = 200 |
| both to t = 50 (figures 22, 23 show t ≤ 20), M = 0, his record, his inlet drive 2(γ/c₀) ds/dt | field correlation 0.978 for t ≤ 20, 0.57 over 40–45, 0.32 over 45–50; max\|p\| over 45–50: his 14.3, ours 2.13; energy at t = 50: his 11.4, ours 0.43 | — | his operator's +0.19327 growth | `victor_wave600` | his solution diverges after t ≈ 40 (`results.json` `deliverables/solver/victor_t50`) |
| this solver against his scheme at the Mach number of his §6.2/§6.3 (M = 0.15), his inlet drive 2(γ/c₀) ds/dt | field correlation of p 0.995 (5–10), 0.995 (10–20), 0.991 (20–30), 0.924 (30–40), 0.234 (40–50), 0.029 (50–60); amplitude ratio his/ours 1.11–1.18; at t = 200 energy his 3.7·10³³, ours 0.080, max\|p\| his 2.5·10¹⁷, ours 2.19; growth of his operator +0.1987 (25 of 103 modes), ours −0.232 | — | his `models_LEE.py` (truth of his §6.2/§6.3) | `victor_wave600` | his solution leaves ours after t ≈ 35, as at M = 0 (figure 60) |

His convective scheme is re-implemented in `victor_convective_reference.py` from his
`BaEKF/models_LEE.py`, which cell 1 of his `ab_acoustic_forcing_c_param_convective*` notebooks
calls for the M = 0.15 truth. `test_victor_convective.py` runs his file (embedded verbatim, checked
against `references/victor_original.sha256`) for t ≤ 0.5 and matches the re-implementation bit
for bit. `compare_victor_convective.py` writes `victor_convective_case/report.json` (filed in
`results.json` under `studies/solver_vs_victor_convective`).
