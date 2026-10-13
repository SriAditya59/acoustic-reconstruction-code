# Solver vs Junting Yao et al. (SSRN 5847090)

Her conditions ([J] §4.1, Table 1; `references/README.md`): c = 1, M = 0, γ = 1.4,
L = 1, Nₓ = 51 (Δx = 0.02), T = 200, outlet z₁ₚ = 3.464, z₂ₚ = 32.78, z₁ᵤ = 7.588,
z₂ᵤ = −0.5931, R_in = 0, 10 mics at x = 0.02, 0.12, … 0.92, noise SNR 10 dB, forcing
low-pass white noise He ∈ [0, 2.33].

**Forcing: synthetic-equivalent.** Her record (`forcing_intense1.csv`, loaded by her
original code) was never handed over (`references/README.md`,
`junting_forcing_intense1`). Every row below uses `bb_s2026_r5`: the same class (white noise,
4th-order Butterworth low-pass at He 2.33), not her realisation, at amplitude 0.1 rather
than her max|f| = 1 (a linear problem: relative metrics are unaffected).

Code: this folder (her reference scheme re-implemented in `junting_reference.py`,
`compare_junting_reference.py`, `solver_collapse.py`). Numbers: `results/results.json`, keys
`solver_vs_junting/junting_case/…`, `solver_vs_junting/collapse/…` (harvested with their
provenance), and `deliverables/solver/junting_t200` (both solvers to t = 200, rel. RMS p 2.73·10⁻¹⁵;
figures 20, 21).

| claim | our value | her value | source | forcing key | verdict |
|---|---|---|---|---|---|
| new solver collapses to her case (c = 1, M = 0) | rel. RMS p 1.35·10⁻¹⁵ (anechoic), 1.49·10⁻¹⁵ (orifice); same time grid | exact (same SBP(4,2)-SAT-RK4 scheme) | `junting_reference.py` | `bb_s2026_r5` | reproduced (round-off) |
| travelling wave vs analytic | rel. RMS p 2.37·10⁻³ (nx 51); 2.29·10⁻³ in the self-verification | 0 | analytic | `bb_s2026_r5` | reproduced (discretisation error) |
| convergence order | 3.06 (nx 51 → 401) | ≈ 3 by design | SBP(4,2) | `bb_s2026_r5` | reproduced |
| outlet reflection vs her orifice model | 1.29 % mean relative complex error, coherence 0.997 | her eq. (28) model | [J] Table 1, p. 17 | `bb_s2026_r5` | reproduced |
| anechoic outlet residual | mean \|R\| 3.5·10⁻¹⁷ in band | 0 | — | `bb_s2026_r5` | reproduced |
| her orifice coefficients are marginally active near DC | \|R(0)\| = 1.037 | — | [J] Table 1 values | none | finding (not claimed by her) |
| her field accuracies η (Table 2), EKF / PINN | — | p 97.39/95.65 %, u 97.92/91.84 % (EKF); p 93.61/83.58 %, u 83.59/49.27 % (PINN) | [J] Table 2, p. 38 | — | **NOT MEASURED**: the EKF can log fields (`--log-fields`) but was not run on her case; PINN out of scope |
| her MMM field accuracies η (Table 2) | p 90.2/89.9 %, u 87.8/77.3 % | p 88.07/15.18 %, u 17.44/15.84 % | [J] Table 2 | `bb_s2026_r5` | **not reproduced**; cause open (`predecessor_benchmarks/mmm_cross_check/README.md`) |
| stiffness ratio of her scheme | — | ≈ 118522 | [J] eq. (31), p. 17 | none | **NOT MEASURED**: her FD6 + Euler operator is not in this repo |

To measure the two NOT MEASURED rows: a run on her case with `--log-fields 1`, `parameter_ekf/runs/run_ekf.py --mach 0 --a-true 1
--b-true 0 --t-stop 200 --mic-x 0.02,0.12,0.22,0.32,0.42,0.52,0.62,0.72,0.82,0.92`, then
η over t = 175–200. The stiffness ratio needs the operator behind her published value
(sixth-order FD + explicit Euler, [J] §4.1), which is not in this repo; the two files named
after her on this machine (`junting_original_SBPSAT.py` in an old v3 copy,
`get_exact_SBPSAT.py` outside the repo) are SBP-SAT codes and were not checked as that
operator.
