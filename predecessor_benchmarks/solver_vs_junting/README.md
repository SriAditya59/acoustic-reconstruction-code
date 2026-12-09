# Solver against Yao et al. (SSRN 5847090)

Their setting ([Y] §4.1, Table 1; `references/README.md`): c = 1, M = 0, γ = 1.4,
L = 1, Nₓ = 51 (Δx = 0.02), T = 200, outlet z₁ₚ = 3.464, z₂ₚ = 32.78, z₁ᵤ = 7.588,
z₂ᵤ = −0.5931, R_in = 0, 10 mics at x = 0.02, 0.12, … 0.92, noise at SNR 10 dB, and as forcing
low-pass white noise with He ∈ [0, 2.33].

**Forcing: a synthetic equivalent.** The original record (`forcing_intense1.csv`, which their code
loads) was not available (`references/README.md`, `junting_forcing_intense1`). Every row below
uses `bb_s2026_r5` instead: the same kind of signal (white noise through a 4th-order Butterworth
low-pass at He 2.33), but not the same realisation, and at amplitude 0.1 instead of max|f| = 1.
The problem is linear, so relative measures are not affected by the amplitude.

Code in this folder: their scheme re-implemented in `junting_reference.py`, plus
`compare_junting_reference.py` and `solver_collapse.py`. Numbers: `results/results.json`, keys
`solver_vs_junting/junting_case/…` and `solver_vs_junting/collapse/…` (stored with their
provenance), and `deliverables/solver/junting_t200` (both solvers to t = 200, rel. RMS p
2.73·10⁻¹⁵; figures 20, 21).

| claim | our value | their value | source | forcing key | verdict |
|---|---|---|---|---|---|
| the new solver reproduces their case (c = 1, M = 0) | rel. RMS p 1.35·10⁻¹⁵ (anechoic), 1.49·10⁻¹⁵ (orifice); same time grid | exact (same SBP(4,2)-SAT-RK4 scheme) | `junting_reference.py` | `bb_s2026_r5` | reproduced (round-off) |
| travelling wave against the analytical solution | rel. RMS p 2.37·10⁻³ (nx 51); 2.29·10⁻³ in the self-verification | 0 | analytic | `bb_s2026_r5` | reproduced (discretisation error) |
| convergence order | 3.06 (nx 51 → 401) | ≈ 3 by design | SBP(4,2) | `bb_s2026_r5` | reproduced |
| outlet reflection against their orifice model | 1.29 % mean relative complex error, coherence 0.997 | their eq. (28) model | [Y] Table 1, p. 17 | `bb_s2026_r5` | reproduced |
| residual reflection of the anechoic outlet | mean \|R\| 3.5·10⁻¹⁷ in band | 0 | — | `bb_s2026_r5` | reproduced |
| their orifice coefficients are slightly active near zero frequency | \|R(0)\| = 1.037 | — | [Y] Table 1 values | none | observation (not claimed in [Y]) |
| their field accuracies η (Table 2), EKF / PINN | — | p 97.39/95.65 %, u 97.92/91.84 % (EKF); p 93.61/83.58 %, u 83.59/49.27 % (PINN) | [Y] Table 2, p. 38 | — | **not measured**: the EKF can store fields (`--log-fields`) but was not run on their case; PINN is out of scope |
| their MMM field accuracies η (Table 2) | p 90.2/89.9 %, u 87.8/77.3 % | p 88.07/15.18 %, u 17.44/15.84 % | [Y] Table 2 | `bb_s2026_r5` | **not reproduced**; cause open (`predecessor_benchmarks/mmm_cross_check/README.md`) |
| stiffness ratio of their scheme | — | ≈ 118522 | [Y] eq. (31), p. 17 | none | **not measured**: the FD6 + Euler operator it refers to is not in this repository |

To measure the two rows marked "not measured": run their case with `--log-fields 1`,
`parameter_ekf/runs/run_ekf.py --mach 0 --a-true 1 --b-true 0 --t-stop 200 --mic-x
0.02,0.12,0.22,0.32,0.42,0.52,0.62,0.72,0.82,0.92`, then compute η over t = 175–200. The stiffness
ratio needs the operator behind their published value (sixth-order FD with explicit Euler,
[Y] §4.1), which is not part of this repository.
