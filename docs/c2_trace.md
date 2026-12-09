# c² placement: trace of report, annotations, references and code

## Sources used

| item | file | note |
|---|---|---|
| submitted report | `report/Report_final.pdf` of the local submission folder (not in this repository) | 68 pages; printed page = PDF page − 10 in the main matter |
| LaTeX of the report | `NOT NOW/acoustic_reconstruction_benchmark_v5_extended/report/Report_final_v1/` (not in this repository) | identical to `Report_final_v1.zip` next to it; same date as the PDF (24 Oct 2026). Line numbers below refer to this copy |
| annotated report (Silva) | `Projektarbeit_Assessing Acoustic Reconstruction Capabilities of Data Assimilation Methods Using_CS.pdf` | the report with Silva's comments typeset in red, highlights and underlines; same pagination as the submitted PDF |
| Silva's handwritten notes | `NotesForSri.pdf` | 6 pages; pages 3 to 6 are on the report |
| Barrero thesis | `Paper Publication/Master_Thesis_Victor.pdf` (= `Master_Thesis_Barrero.pdf`, same SHA-256) | printed page = PDF page − 11 |
| Barrero code | `Victor_Final Code/` (= `references/victor_original/` of the submission folder) | notebooks and `BaEKF/current.py` |
| Yao et al. | `Paper Publication/Junting paper.pdf` (= `ssrn-5847090.pdf`) | SSRN preprint, 76 pages |
| code | this repository at `93f512c` | `acoustic_solver/src/acoustic_solver_variable_c_mach.py` is called "solver" below |

## 1. Silva's annotations

PDF page / printed page. "mark" = highlight or underline without a comment.

| page | quoted text | what Silva asks | touches |
|---|---|---|---|
| 5 / v | "flush-mounted" (replaces "wall") | wording: "a few flush-mounted microphones" | `abstract.tex:1` |
| 16 / 6 | "Recall the reason of why placing c inside the derivative. Victor Equations seem alright to me at first glance)" | why c² was put inside the gradient; he finds Barrero's written equations (outside) correct | Eq. 2.5, `physical_model.tex:91-97`; solver docstring lines 3-10, config line 94 |
| 16 / 6 | "Note: I think Victor's formulation is the correct one. Check notes 30 Dec 2026" | outside (Eq. 2.4) is correct; see his notes | Eq. 2.4/2.5; `NotesForSri.pdf` p. 3 |
| 16 / 6 | "This is quite elegant. Where did get this from?" | source of the symmetrisation | Sec. 2.3, Eqs. 2.6-2.8, `physical_model.tex:101-131` |
| 16 / 6 | "I am not sure about Eq. 2.5. If you can do this with Eq. (2.4), why did you prefer the alternative Eq. 2.4?" (he means 2.5) | if the outside form symmetrises too, why use the inside form | highlighted paragraph `physical_model.tex:133-135` |
| 16 / 6 | "How do you define a "physical" and a "non-physical" acoustic energy?" | define the two energies | same paragraph; Eq. 2.9 `physical_model.tex:140-143` |
| 16 / 6 | mark: "so that a downstream wave continuously scatters a weak upstream wave as it crosses the temperature gradient" | none | `physical_model.tex:128` |
| 17 / 7 | "is c' = dc/dx ? => yes" | notation of c′ (answered himself) | text before Eq. 2.11, `physical_model.tex:149` |
| 17 / 7 | "?" next to the underlined "Writing the boundary term in characteristic variables, qᵀAq = 2λ₊w₊² + 2λ₋w₋²" | checks this identity; verified on p. 5-6 of his notes | `physical_model.tex:154` |
| 17 / 7 | "Fantastic" | none | Eq. 2.12 |
| 17 / 7 | marks: "The volume term is the only part of (2.12) that is not a boundary flux. It is zero without mean flow or without a temperature gradient;" and "the energy cannot grow without forcing" holds only when Mc′ ≤ 0 | none | `physical_model.tex:164-172`, Eq. 2.13 |
| 19 / 9 | mark: "low-pass filtered with a fourth-order Butterworth filter at He = 2.33 applied forwards and backwards (zero phase)" | none | `physical_model.tex:247` |
| 20 / 10 | "are these 'type' of references listed somewhere?" (arrows to `bb_s2026_r0.2` and `victor_wave600`) | where the forcing registry keys are defined | `physical_model.tex:256-259`; `references/forcing/`, `env/tools/build_forcing_registry.py` |
| 22 / 12 | mark: "In the continuous limit (3.4) is (2.7);" | none | `numerical_method.tex:51` |
| 24 / 14 | "How is L defined?" | define **L** of Eq. 3.11 | `numerical_method.tex:125` |
| 24 / 14 | "I assume this has nothing to do with Eq. 3.1. Am I right?" | **Q** in Eq. 3.11 (state) vs Q in Eq. 3.1 (SBP matrix): name clash | `numerical_method.tex:12, 125` |
| 27 / 17 | "what is the reference solution in here?" (mark: "no exact solution exists,") | reference of the c(x), M = 0.2 convergence curve | Sec. 4.2, `solver_verification.tex:37-41`, Fig. 4.1 |
| 34 / 24 | "Only for M=0?" (marks "M = 0," and "His re-implementation has no mean-flow terms, so no comparison at M = 0.15 was made.") | was the Barrero comparison only at M = 0 | Sec. 4.7, `solver_verification.tex:181-185` |
| 36 / 26 | "Victor didn't provide the code?" (mark: "no comparison with another code exists at M ≠ 0.") | does Barrero's convective code exist | Sec. 4.9, `solver_verification.tex:251`; Barrero's convective notebooks `Victor_Final Code/BaEKF/*convective*.ipynb` |
| 38 / 28 | "hmmm, this is what Victor did? Junting treat this as unknown" (mark: "The forcing s(t) is assumed known,") | known forcing vs Yao's unknown forcing (Yao Eq. 36, no-input EKF) | Sec. 5.2, `data_assimilation.tex:39` |
| 39 / 29 | "Verify how that affect the Kalman Gain. Update: As long as the state covariance is nonzero, it should be alright" | effect of the analysis interval / Q = 0 on the gain (answered himself) | Sec. 5.4, `data_assimilation.tex:99-101` |
| 40 / 30 | "To be better understood (to discuss with Sri). How did you get to this conclusion? Any Source? AI?" (mark: "The bias model is driven by the model's own predicted pressures at the microphones, Hx_k^f, and not by the innovation, which is the input in [1, Sec. 5.4] and [13]", bracket on the next two sentences) | source and reasoning for the ESN input choice | Sec. 5.5, `data_assimilation.tex:136-139` |
| 45 / 35 | "Very good results!" | none | Table 6.2, `synthetic_results.tex:82` |
| 46 / 36 | "How do you calculate confidence?" (mark: "same confidence") | define confidence (σ_a, σ_b from P) | Sec. 6.3, `synthetic_results.tex:111` |
| 46 / 36 | mark: "The one quantity that reveals the problem is the innovation." | none | `synthetic_results.tex:133` |
| 47 / 37 | mark: "The bias at M = 0.3 is apparently too large to be represented by a readout trained on the variety of the training ducts;" | none | `synthetic_results.tex:168` |
| 50 / 40 | "hmmm ... that is quite interesting. Why worse? Perhaps because the time window [0,20] is not long enough?" (mark: "The bias-aware field is thus 1.8 times worse ... five time units.", underline of the last sentence) | why the bias-aware field is worse; test a longer window | Sec. 6.6, `synthetic_results.tex:218-235`, Figs. 6.5-6.10 |
| 56 / 46 | "It would be interesting to add a case with model mismatch but with known values of a and b." (ticks on rows B and C of Table 6.7) | new case: mismatch with a, b known, impedance free | Table 6.7, `synthetic_results.tex:329` |
| 57 / 47 | "I don't understand. How is this error calculated?" (mark: "the broadband forcing of this chapter, and 90 % ... so the error is that of the method, not of the data.") | definition of the MMM error in R_out | Sec. 6.9, `synthetic_results.tex:358-363` |
| 59 / 49 | marks: "Three microphones were enough, and the estimate did not drift over 20 000 analyses." and "Process noise on (a, b), which looks like harmless regularisation, lets the parameters absorb noise and discrepancies of every kind;" | none | `discussion.tex:6, 9` |
| 60 / 50 | mark: "The outlet coefficients, which were never varied in training," | none | `discussion.tex:45` |
| 62 / 52 | tick next to "Refining the bias model" | none | `discussion.tex:100` |
| notes p. 3 | momentum derived from (1/ρ̄)∂p̂′/∂x̂ with p̄/ρ̄ = c̄²/γ gives (c²/γ)∂p/∂x; "NOTE: Alvaro's version holds for P̄(x) = constant"; for the report's form: "I don't see how Sri's formulation is correct" | outside is the derivation; inside is not justified | Eq. 2.3-2.5 |
| notes p. 4-5 | Sec. 2.3: with P = cp/√γ, U = √γu, the system (2.7) gives p_t + M p_x + γu_x = 0 ✓ and u_t + (c²/γ)p_x + (2pc/γ)c_x + M u_x = (1/γ)(c²p)_x ✓ | confirms (2.6)-(2.7) reproduce Eq. 2.5 (the inside form) | Eqs. 2.6, 2.7 |
| notes p. 5-6 | Sec. 2.4: qᵀAq = MP² + 2cPU + MU² = 2λ₊w₊² + 2λ₋w₋² ✓ | answers the "?" on p. 17 | Eq. 2.12 |
| notes p. 1-2 | Bayesian inference priors, flow work, energy balance of an open system | not on the report | none |

## 2. Every equation with c² (and the later uses of c)

Form: in = inside the gradient (Eq. 2.5), out = outside (Eq. 2.4), both = the same in either form.

| eq. | page (PDF / printed) | LaTeX | content | form | code | change for outside |
|---|---|---|---|---|---|---|
| 2.2 | 14 / 4 | `physical_model.tex:37` | c(x) = a + bx | both | solver `c_linear` 52-54, `MachConfig` 89-92 | none |
| 2.3 | 15 / 5 | `physical_model.tex:68-74` | dimensional LEE, (1/ρ̄)∂p̂′/∂x̂ | out | none (the solver starts from 2.4/2.5) | none |
| 2.4 | 15 / 5 | `physical_model.tex:83-88` | u_t + M u_x + (c²/γ) p_x = 0 | out | solver `rhs_forced` 211-229 with `c2_placement="outside"` (B0 at 224-226) | becomes the model; B0 for U must be (ū_x + ū c′/c) U, see `c2_derivation.md` |
| text | 15-16 / 5-6 | `physical_model.tex:91` | "keeps c² inside ... as agreed with the supervisor" | in | solver docstring 3-10, config 94 | rewrite |
| 2.5 | 16 / 6 | `physical_model.tex:93-98` | u_t + M u_x + (1/γ)(c²p)_x = 0 | in | solver `rhs_forced` with `c2_placement="inside"` (B0 at 221-223), default at line 94 | keep only for Barrero comparisons |
| text | 16 / 6 | `physical_model.tex:99-100` | "inside form ... energy norm is the sum of squared travelling waves" | in | none | rewrite |
| 2.6 | 16 / 6 | `physical_model.tex:106-108` | P = cp/√γ, U = √γu | in | solver `sym_scale` 280-281, `solve_mach` 355-360, 409-411 | P = p/√γ, U = √γu/c (lines 282-283, 412-414 already) |
| 2.7 | 16 / 6 | `physical_model.tex:110-115` | A = [[M, c], [c, M]], B = [[−Mc′/c, 0], [c′, 0]] | in | solver 211-226 | B = [[0, c′], [0, M c′/c]] |
| 2.8 | 16 / 6 | `physical_model.tex:120-124` | w± = (P ± U)/2 = √γ (f, g), f = ½(cp/γ + u) | in (scale) | solver 232, 239-240; `w_in_scale` 182-186; `waves_mach` 426-433 | w± = (√γ/c)(f, g); f, g unchanged |
| text | 16 / 6 | `physical_model.tex:133-135` | outside form, same A, different B, "physical acoustic energy" | out | none | becomes the main text |
| 2.9 | 16 / 6 | `physical_model.tex:140-143` | E = ½∫(c²p²/γ + γu²)dx | in | `solve_mach` 394 (E = ½(PᵀHP + UᵀHU)) | E = ½∫(p²/γ + γu²/c²)dx; code line unchanged |
| 2.10 | 17 / 7 | `physical_model.tex:146-148` | dE/dt = −∫qᵀAq_x − ∫qᵀBq | both | none | none |
| 2.11 | 17 / 7 | `physical_model.tex:149-153` | ½qᵀA_xq − qᵀBq = M(c′/c)P² | in | `test_all.py:268-295` (energy tests) | = −M(c′/c)U² |
| 2.12 | 17 / 7 | `physical_model.tex:156-160` | volume term +M∫(c′/c)P² | in | solver docstring 22-24 | −M∫(c′/c)U² |
| 2.13 | 17 / 7 | `physical_model.tex:168-170` | bound, "cannot grow" only if Mc′ ≤ 0 | in | none | bound with (−c′/c)₊; "cannot grow" only if Mc′ ≥ 0; the thesis duct (M > 0, c′ < 0) then has a source |
| 2.14 | 17 / 7 | `physical_model.tex:181-184` | w₊(0,t) = √γ s(t) | in (scale) | solver 182-186, 232-236 | w₊(0,t) = (√γ/c(0)) s(t) (code already does this for outside) |
| 2.15 | 17 / 7 | `physical_model.tex:188-190` | g(1,t) = 0 | both | solver 247 | none |
| 2.16-2.18 | 18 / 8 | `physical_model.tex:194-212` | impedance, R_out = g/f, filter (ξ₁, ξ₂) | both | solver 191-194, 242-245 | none (the √γ/c factor cancels in the linear filter, as for √γ now) |
| passivity | 19 / 9 | `physical_model.tex:229-232` | \|R\|² ≤ (c+M)/(c−M) | both | none | none |
| 3.3 | 22 / 12 | `numerical_method.tex:42-44` | split form | both | solver 211-219 | none |
| 3.4 | 22 / 12 | `numerical_method.tex:47-49` | semi-discrete system with 𝓐, 𝓐_x, 𝓑 | in (via 𝓑) | solver 228-229 | 𝓑 of the outside form |
| 3.5 | 22 / 12 | `numerical_method.tex:58-63` | SAT_in with √γ s | in (scale) | solver 231-236 | (√γ/c(0)) s |
| 3.6 | 22 / 12 | `numerical_method.tex:67-69` | σ_in = M + c(0), σ_out = c(1) − M | both | solver 175-176 | none |
| 3.8 | 23 / 13 | `numerical_method.tex:91-96` | discrete volume term M Σ h_i (c′_i/c_i) P_i² | in | solver 218-226 | −M Σ h_i (c′_i/c_i) U_i² |
| 3.9 | 23 / 13 | `numerical_method.tex:100-108` | dE_h/dt with forcing √γ s | in | none | s* = (√γ/c(0)) s; volume term as above |
| 3.13 | 24 / 14 | `numerical_method.tex:144-146` | Δt from max(\|M\| + c) | both | solver `dt_cfl` 196-198 | none |
| 4.x | 25-36 / 15-26 | `solver_verification.tex` | energy decay, convergence, eigenvalues, Barrero comparison | in | `acoustic_solver/runs/run_v3_verification.py`, `run_main_new_case.py:56`, `env/tools/export_figures.py:199` | rerun with outside (Step 4 lists them) |
| 5.1 | 37 / 27 | `data_assimilation.tex:12` | state (p, u, ξ, a, b) | both | `parameter_ekf/src/ekf.py` | none |
| 5.2 | 38 / 28 | `data_assimilation.tex:33` | forecast with the solver | in (model) | `parameter_ekf/src/ekf.py:117` (`build_operator`, placement from the run's `MachConfig`, default inside) | default outside |
| 5.3 | 38 / 28 | `data_assimilation.tex:50` | ∂q_k/∂q_{k−1} = S⁻¹R(ΔtL)ⁿS | both (S differs) | `parameter_ekf/src/ekf.py:138, 158-160` (`sym_scale`) | none in code (S follows the placement) |
| 5.4 | 38 / 28 | `data_assimilation.tex:55` | ∂/∂a by central differences | both | `parameter_ekf/src/ekf.py:162-` | none |
| 5.7-5.11 | 40-41 / 30-31 | `data_assimilation.tex:122-189` | bias model, ESN | both (trained on solver data) | `bias_aware_ekf/` | ESN training ducts must be outside-form data |
| A.1-A.5 | 65 / 55 | `appendix.tex:5-43` | SBP coefficients, impedance derivation | both | `acoustic_solver/src/core_tools.py` (`sbp42`) | none |

## 3. References

Only the Barrero thesis and Yao et al. are available in the project folders; the other sources are not, so their claims cannot be checked here.

| key | claim in report | where checked | verdict |
|---|---|---|---|
| Yao2025 | Eq. (6) is the M = 0, c = 1 case of Eq. 2.4 | Yao p. 7, Eq. 6: (1/γ)p_t + u_x = 0, u_t + (c̄²/γ)p_x = 0 | OK (c̄² outside, constant) |
| Yao2025 | f, g of Eq. (8) | Yao p. 7, Eq. 8: f = ½((c̄/γ)p + u) | OK |
| Yao2025 | R_in = 0 | Yao Table 1, p. 16 | OK |
| Yao2025 | Z(s) Eq. (28), Table 1 values, taken from Silva2020 | Yao p. 15, Eq. 28; Table 1: 3.464, 32.78, 7.588, −0.5931; Fig. 3 cites [28] = Silva et al. 2020 | OK |
| Yao2025 | impedance imposed as boundary-pressure equation, Eq. (30) | Yao p. 16, Eq. 30 | OK |
| Yao2025 | Sec. 4.1: forcing low-pass white noise, He ≤ 2.33, 800 Hz | Yao p. 15: He ∈ [0, 2.33], [0, 800] Hz, c_ref = 343 m/s | OK |
| Yao2025 | Sec. 4.1: sixth-order differences, Euler Δt = 1.25·10⁻⁵, stiffness ratio ≈ 1.2·10⁵ | Yao p. 16-17: Δt = 1.25·10⁻⁵, ratio 118522 | OK |
| Yao2025 | Sec. 4.1: ten microphones at x = 0.02, 0.12, …, 0.92 | Yao p. 17 | OK |
| Yao2025 | standard EKF update as in Eq. (20) | Yao p. 10, Eq. 20 (correction step, not Joseph form) | OK |
| Yao2025 | impedance coefficients in the state, Eq. (35); reflection inferred from them | Yao p. 20, Eq. 35; Sec. 4.4 | OK |
| Yao2025 | MMM 88 % (p) and 17 % (u) on noise-free record, Table 2 | Yao p. 38, Table 2: 88.07 %, 17.44 %, t = 175-200 | OK |
| Yao2025 | Z_out = (1 + R)/(1 − R) is Eq. (11) | Yao p. 8, Eq. 11 | OK |
| Yao2025 | EKF better than PINN and MMM, more robust against noise | Yao Table 2 and conclusions | OK |
| Yao2025 | unpublished SBP script of the same group | code given by the authors, not a publication | cannot check |
| Yao2025 | bib entry `@unpublished` | it is an SSRN preprint (abstract 5847090) | entry could name SSRN |
| Barrero2026 | a = 1.2, b = −0.4 | thesis Fig. 3.1 (c from 1.2 to 0.8); code `c = a + b*x` | OK |
| Barrero2026 | Eqs. (2.22)-(2.23): convective LEE with uniform U₀ | thesis p. 7 (PDF 18) | OK |
| Barrero2026 | Eqs. (2.26)-(2.27) equal Eq. 2.4 | thesis p. 8 (PDF 19) | OK |
| Barrero2026 | his written Eq. (2.27) places c² outside, his code inside | thesis Eq. 2.27; code `BaEKF/current.py:548` | OK (see section 4) |
| Barrero2026 | Eq. (2.18): impedance as boundary-pressure equation | thesis p. 6 (PDF 17) | OK |
| Barrero2026 | same inlet and outlet conditions with and without mean flow | thesis Sec. 2.2.3, Eq. 2.32 | OK |
| Barrero2026 | Eq. (4.31): a, b and impedance coefficients in the state | thesis p. 20 | OK |
| Barrero2026 | Ch. 3: sixth-order central, first-order one-sided wall rows, rows overwritten, explicit Euler | thesis Eq. 3.3-3.5 (PDF 22) | OK |
| Barrero2026 | Ch. 6: horizons 20 to 50 | thesis Secs. 6.1-6.3: T_total = 50, 25, 20 | OK |
| Barrero2026 | Secs. 6.1-6.2: Δt = 10⁻⁶ to 10⁻⁵ | thesis Sec. 6.1 (Δt = 10⁻⁶), Sec. 6.2 (Δt = 10⁻⁵) | OK |
| Barrero2026 | Sec. 5.4: innovation is the ESN input | thesis Sec. 5.4.3 | OK |
| Barrero2026 | Ch. 5 and Eqs. (5.1)-(5.2): ESN architecture | thesis Sec. 5, Eqs. 5.1-5.2 | OK |
| Barrero2026 | code microphones differ "in the last four positions" from Eq. (6.10): 0.54, 0.76, 0.86, 0.98 | Eq. 6.10: 0.02, 0.12, 0.22, 0.34, 0.44, 0.54, 0.66, 0.76, 0.86, 0.98 vs code 0.56, 0.66, 0.78, 0.88, 1.00 | wrong wording: the four listed positions are right, but they are positions 6, 8, 9, 10 (0.66 is shared), not the last four |
| Barrero2026 | "MSE_c" of Sec. 6.3 is ½[(a − a_t)² + (b − b_t)²] | thesis Sec. 6.3 prints values only (5.677·10⁻⁴, 6.029·10⁻⁴); every MSE_c in his notebooks is the mean over nodes of (c_est − c_true)² (`EKF/plot copy.py:597`, `BaEKF/plots.ipynb`) | not supported by the sources found |
| Barrero2026 | Sec. 6.1 MSE of c(x) over the grid nodes | thesis p. 45; `EKF/plot copy.py:597` | OK |
| YaoSilva2024 | MMM, PINN and EKF on a constant-c duct | not available | cannot check |
| Niebler2022 | PINN fits LEE residual | not available; bib year 2023, booktitle "Inter-Noise 2022", Yao ref. [32] gives 2022 | cannot check; year inconsistent |
| Poinsot2017 | instabilities load hardware, limit operation | not available | cannot check |
| Schuller2020 | same | not available | cannot check |
| Silva2020 | source of the orifice impedance | cited as such by Yao [28]; paper not available | cannot check directly |
| Chung1980 | two-microphone decomposition; noise sensitivity; H₁ estimator | not available | cannot check |
| Fujimori1984 | reflection coefficient from wave decomposition | not available | cannot check |
| Welch1967 | Welch averaging | not available | cannot check |
| Strand1994 | SBP(4,2) operator, coefficients | not available | cannot check |
| Carpenter1994 | SAT penalties | not available | cannot check |
| Svard2014 | SBP definition; third-order global accuracy for this closure | not available | cannot check |
| Kalman1960 | Kalman filter | not available | cannot check |
| Grewal2014 | Joseph form | not available | cannot check |
| Drecourt2006 | bias-aware Kalman filters in hydrology | not available | cannot check |
| Novoa2022 | bias-aware framework | not available | cannot check |
| Novoa2024 | bias-aware framework; ESN bias model driven by the innovation | not available | cannot check |
| Jaeger2004 | ESN, trained readout | not available | cannot check |
| Lukosevicius2012 | ESN practice | not available | cannot check |
| Huhn2020 | input bias breaks tanh symmetry | not available | cannot check |

## 4. Barrero: written equations against code

| item | where | c² placement | note |
|---|---|---|---|
| Eq. 2.9 | thesis p. 5 (PDF 16) | out: u_t + (c̃²/γ) p_x = 0 | confirmed |
| Eq. 2.10 | thesis p. 5 (PDF 16) | out: p_tt − ∂ₓ(c̃² ∂ₓp) = 0 | confirmed; Silva's wave equation |
| Eq. 2.24 | thesis p. 7 (PDF 18) | out: ∂ₓ(c² ∂ₓp′) | confirmed |
| Eq. 2.27 | thesis p. 8 (PDF 19) | out: u_t + (c̃²/γ) p_x + M u_x = 0 | confirmed |
| Eq. 2.28 | thesis p. 8 (PDF 19) | out: ∂ₓ(c̃² ∂ₓp) | confirmed |
| Eq. 3.4-3.5 | thesis p. 11 (PDF 22) | out: block (c̃²/γ)𝓕, c² as a diagonal multiplying rows | confirmed (written as a product c²𝓕) |
| Eq. 4.34 | thesis p. 22 (PDF 33) | out: U^{k+1} = U^k − Δt (c²/γ)𝓕P^k with c² = a² + b²x² + 2abx per row | confirmed; his ∂U/∂a = −2Δt(c/γ)𝓕P^k is also the row form |
| code, interior | `Victor_Final Code/BaEKF/current.py:548` | in: `(1/gamma * np.tile(c, (dimX, 1))**2) * D2X` | `np.tile(c,(n,1))[i,j] = c_j`, so the block is D2X[i,j]·c_j², i.e. D(c²p) |
| code, notebooks | `EKF/acoustic_forcing_c_param.ipynb:142, 291`, `EKF/acoustic_forcing_impedance_c_param.ipynb:142, 305`, `BaEKF/ab_acoustic_forcing_impedance_c_param_convective.ipynb:694`, `numsol/get_exact_impedance.ipynb:210` and copies | in | same expression |
| code, Jacobian | `EKF/acoustic_forcing_c_param.ipynb:254` and others: `Phi[...] = -C_me*np.tile(c,(dimX,1))**2 * D2X` | in | Jacobian built from the column-scaled block too |
| code, column form spelled out | `BaEKF/acoustic_forcing_impedance_c_param_convective copy.ipynb:732`: `D2X * ((c**2 / gamma)[None, :])` | in | explicit column scaling |
| code, impedance row | `BaEKF/current.py:560-561`: `z1u * c[-2]**2 * ...`, `z1u * c[-1]**2 * ...` | in | c_j² paired with p_j, i.e. ∂ₓ(c²p) at the outlet |
| this repository | `predecessor_benchmarks/solver_vs_victor/victor_reference.py:53-56` (both forms), `:67-68` (impedance row), `:145` (comparison); `victor_operator.py:57, 67-68` | in by default | reproduces his code; `"outside"` uses `c[:, None]**2 * D` (row scaling) |
