# c² outside the gradient: derivation and the ū (c′/c) u term

Notation as in the report: x, t scaled with L and L/c_ref, p = p′/p̄, u = u′/c_ref,
c = c̄/c_ref, M(x) = ū/c_ref, ' = d/dx for mean quantities, subscripts for partial
derivatives of perturbations.

## 1. Linearisation

Base state: uniform mean pressure p̄, mean speed of sound c̄(x), mean density
ρ̄(x) = γp̄/c̄(x)², mean velocity ū(x). Perturbations of an inviscid ideal gas, with
the pressure equation Dp/Dt + γp ∂u/∂x = 0 (isentropic perturbations):

| | dimensional | non-dimensional |
|---|---|---|
| pressure | p′_t + ū p′_x + u′ p̄_x + γp̄ u′_x + γ p′ ū_x = 0 | p_t + M p_x + γ u_x + γ M′ p = 0 |
| momentum | ρ̄ (u′_t + ū u′_x + u′ ū_x) + ρ′ ū ū_x + p′_x = 0 | u_t + M u_x + M′ u + (c²/γ) p_x + (ρ′/ρ̄) M M′ = 0 |

- p̄_x = 0 removes u′p̄_x.
- The pressure gradient term: (1/ρ̄) p′_x = (p̄/ρ̄)(1/L) p_x = (c̄²/γ)(1/L) p_x, so after
  scaling it is (c²/γ) p_x. c² multiplies the gradient because it comes from 1/ρ̄,
  which is not differentiated. This is the derivation on p. 3 of Silva's notes.
- The term (ρ′/ρ̄) M M′ needs ρ′, i.e. an entropy equation; it is O(M²) and dropped.
- A steady inviscid mean flow with uniform p̄ needs ρ̄ ū ū_x = −p̄_x = 0, so ū_x ≠ 0
  is only consistent to O(M²). The report uses uniform M throughout (all report figures,
  all filter runs). Then M′ = 0 and

      p_t + M p_x + γ u_x = 0,
      u_t + M u_x + (c²/γ) p_x = 0,                                    (Eq. 2.4)

  which is Barrero's Eqs. 2.26-2.27 and, for M = 0, his Eqs. 2.8-2.9.

## 2. Wave equation (M = 0)

Outside: p_tt = −γ ∂ₓ(u_t) = −γ ∂ₓ(−(c²/γ) p_x) = ∂ₓ(c² ∂ₓ p).
This is Silva's formula and Barrero's Eq. 2.10.

Inside, u_t = −(1/γ)(c²p)_x: p_tt = ∂ₓ²(c² p) = ∂ₓ(c² ∂ₓ p) + ∂ₓ(2 c c′ p).

The two momentum equations differ by

    (1/γ)(c²p)_x − (c²/γ) p_x = (2 c c′/γ) p,

which is zero only for c′ = 0.

## 3. Acoustic energy

The acoustic energy density of a medium at rest with variable ρ̄, c̄ is
e = p′²/(2ρ̄c̄²) + ρ̄u′²/2 with flux p′u′. With ρ̄ = γp̄/c̄² and the scaling above,
e = (p̄/2)(p²/γ + γu²/c²), so

    E = ½ ∫₀¹ (p²/γ + γ u²/c²) dx.

This is what "physical" means: it is the energy whose rate without flow is a pure
boundary flux. The "non-physical" one is the report's Eq. 2.9,
E_in = ½∫(c²p²/γ + γu²) dx, which is a conserved norm of the inside model but not the
acoustic energy (Section 5).

Rate for the outside form with uniform M:

    dE/dt = ∫ [ (p/γ)(−M p_x − γ u_x) + (γu/c²)(−M u_x − (c²/γ) p_x) ] dx
          = −[ M p²/(2γ) + p u + M γ u²/(2c²) ]₀¹ − M γ ∫ (c′/c³) u² dx.

At M = 0 only the flux −[pu]₀¹ remains. With M ≠ 0 and c′ ≠ 0 there is a volume
term. For the thesis duct (M > 0, c′ = b < 0) it adds energy, at a rate bounded by
2M max(−c′/c)₊ E (= 0.15 E per unit time at M = 0.15 on c = 1.2 − 0.4x). This is a
property of the uniform-M model with variable c, the same kind as the report's Eq. 2.13,
with the opposite sign.

## 4. Symmetric form of the outside equations

Scaled variables P = p/√γ, U = √γ u/c. Then p = √γ P, u = cU/√γ,
u_x = (c U_x + c′ U)/√γ.

Pressure equation, divided by √γ:

    P_t + M P_x + c U_x + c′ U = 0.

Momentum equation, multiplied by √γ/c:

    (√γ/c) u_t = U_t
    (√γ/c) M u_x = M U_x + M (c′/c) U
    (√γ/c)(c²/γ) p_x = c P_x

    U_t + M U_x + c P_x + M (c′/c) U = 0.

So q_t + A q_x + B₀ q = 0 with

    A = [[M, c], [c, M]],     B₀ = [[0, c′], [0, M c′/c]].

For non-uniform M with the M′ terms of Section 1 kept,
B₀ = [[γM′, c′], [0, M′ + M c′/c]].

A is the same as for the inside form, with eigenvalues M ± c and eigenvectors (1, ±1).
The characteristic variables are

    w± = (P ± U)/2 = (√γ/c) f, (√γ/c) g,     f, g = ½((c/γ) p ± u),

so f and g are the same physical waves as in the report; only the factor between w and
f changes from √γ to √γ/c. The inlet target becomes w₊(0) = (√γ/c(0)) s(t); in the
outlet filter the factor cancels.

Energy check with E = ½∫(P² + U²) dx, A_x = [[0, c′], [c′, 0]] for uniform M:

    ½ qᵀA_x q − qᵀB₀ q = c′PU − c′PU − M (c′/c) U² = −M (c′/c) U²,

    dE/dt = [λ₊w₊² + λ₋w₋²]_{x=0} − [λ₊w₊² + λ₋w₋²]_{x=1} − M ∫ (c′/c) U² dx.

With U² = γu²/c² the volume term is −Mγ∫(c′/c³)u² dx, the same as in Section 3. The
split form of Section 3.2 of the report reproduces it node by node as
−M Σᵢ hᵢ (c′ᵢ/cᵢ) Uᵢ², provided B₀ contains M c′/c in the U row.

## 5. The inside form creates energy

At M = 0 the inside form gives

    dE/dt = −[p u]₀¹ − ∫ (2 c′/c) p u dx,

with E the acoustic energy of Section 3. The volume term has no sign and feeds energy in
whenever c′pu > 0 on average. Its own norm E_in is conserved instead:
dE_in/dt = −[c² p u]₀¹. The existing check
(`acoustic_solver_outside/results/c2_placement_check.json` at commit `93f512c`, since removed; Gaussian pulse, M = 0,
anechoic, c = 1.2 − 0.4x, 201 points) shows this:

| | max E/E₀ | steps with E rising | largest rise per save step |
|---|---|---|---|
| inside | 1.049 | 38 | +0.23 % of E₀ |
| outside | 1.000 | 0 | none |

At constant c both forms give the same p to 1e-16.

## 6. The ū (c′/c) u term: decision

The outside branch of the solver (`acoustic_solver_variable_c_mach.py:224-226`) uses

    B0P = c_x U,     B0U = ubar_x U,

i.e. the U row of B₀ lacks M c′/c. Mapped back to u, its momentum equation is

    u_t + M u_x + M′ u − M (c′/c) u + (c²/γ) p_x = 0,

so u_t carries an extra +M (c′/c) u compared with Section 1.

**Decision: the term is an artefact of the symmetrisation, not physics.** The physical
model (Section 1) has no M c′/c term in either equation. It enters only because the
convective term M u_x was carried over to U as M U_x, which drops the derivative of the
1/c in U = √γu/c (Section 4, second line). The code is fixed by

    B0U = (ubar_x + ubar * c_x / c) * U,

which reproduces Eq. 2.4 and, for non-uniform ū, keeps the physical M′u term.

Check on smooth fields (p = sin 2πx · e⁻ˣ, u = cos 3πx), interior nodes,
c = 1.2 − 0.4x, anechoic, the solver's `rhs_forced` against Eq. 2.4 with exact
derivatives (short script, not committed):

| N | M | \|u_t − u_t(Eq. 2.4)\| as coded | with M c′/c in B₀ | max \|M (c′/c) u\| |
|---|---|---|---|---|
| 201 | 0 | 1.3e-7 | 1.3e-7 | 0 |
| 201 | 0.15 | 6.8e-2 | 3.3e-7 | 6.8e-2 |
| 201 | 0.30 | 1.4e-1 | 5.5e-7 | 1.4e-1 |
| 401 | 0.15 | 7.3e-2 | 2.0e-8 | 7.3e-2 |
| 401 | 0.30 | 1.5e-1 | 3.4e-8 | 1.5e-1 |

As coded, the error equals the extra term and does not shrink with the grid. With the
fix it is truncation error and converges. The p equation is right in both cases.

Consequences:

- The README of `acoustic_solver_outside/` (commit `93f512c`, since removed) reported an energy rate ≤ 2e-16 for the
  outside operator at M = 0.15 and 0.3. That holds only because the missing term exactly
  cancels the physical volume term −M(c′/c)U². With the fix the outside operator has
  that volume term, positive for the thesis duct.
- The corrected operator is still stable. Largest real part of the eigenvalues, N = 51,
  orifice outlet:

  | M | inside | outside as coded | outside fixed |
  |---|---|---|---|
  | 0 | −0.2605 | −0.2605 | −0.2605 |
  | 0.15 | −0.2846 | −0.2582 | −0.2319 |
  | 0.30 | −0.3087 | −0.2558 | −0.2030 |

- All M > 0 outside runs in `acoustic_solver_outside/results/` (truth at M = 0.15)
  used the uncorrected operator and are not valid for Eq. 2.4; the folder is removed. The M = 0 parts, and
  every filter at M = 0 run against an M = 0 truth, are unaffected.

## 7. Non-uniform ū in the current code (not used in the report)

| term | physics (Section 1) | inside branch | outside branch as coded | outside fixed |
|---|---|---|---|---|
| γ M′ p in the p equation | yes | missing | missing | missing |
| M′ u in the u equation | yes | missing (docstring says it is there) | present | present |
| M (c′/c) u | no | no | spurious | no |

The γM′p term is missing in both branches. It matters only for `mach_mode="linear"`
or `"const_mass_flux"`. These are used in `run_v3_verification.py:163-164, 219`,
`compare_field_plots.py:246` (figure 43, not in the report) and
`test_all.py:301, 324`, but in no report figure or filter run. Adding it is outside the
c² change, so the plan is to leave it and state it in the docstring.

## 8. What this changes in the report

| report item | inside (submitted) | outside |
|---|---|---|
| model, Eq. 2.5 | u_t + M u_x + (1/γ)(c²p)_x = 0 | Eq. 2.4 becomes the model |
| Eq. 2.6 | P = cp/√γ, U = √γu | P = p/√γ, U = √γu/c |
| Eq. 2.7 | B = [[−Mc′/c, 0], [c′, 0]] | B = [[0, c′], [0, Mc′/c]] |
| Eq. 2.8 | w± = √γ (f, g) | w± = (√γ/c)(f, g) |
| Eq. 2.9 | E = ½∫(c²p²/γ + γu²) | E = ½∫(p²/γ + γu²/c²), the acoustic energy |
| Eq. 2.11-2.12 | volume term +M∫(c′/c)P² | −M∫(c′/c)U² |
| Eq. 2.13 and text | energy cannot grow if Mc′ ≤ 0; thesis duct dissipative | cannot grow if Mc′ ≥ 0; thesis duct has a bounded source |
| Eq. 2.14, 3.5, 3.9 | √γ s(t) | (√γ/c(0)) s(t) |
| Eq. 3.8 | M Σ hᵢ (c′ᵢ/cᵢ) Pᵢ² | −M Σ hᵢ (c′ᵢ/cᵢ) Uᵢ² |
| Sec. 2.2 text | "keeps c² inside ... as agreed with the supervisor" | remove; inside only as Barrero's code form |
