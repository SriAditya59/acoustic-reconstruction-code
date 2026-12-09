"""Unit tests: operators, waves, forcing, impedance, solvers, diagnostics.
    python -m pytest tests -q
"""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.core_tools import (sbp42, check_sbp_property, pu_to_fg, fg_to_pu,
                            victor_to_yao)
from acoustic_solver.src import core_tools as tools
from acoustic_solver.src.forcing_plotting import (broadband_forcing, ForcingInterpolator,
                                  smooth_ramp)
from predecessor_benchmarks.solver_vs_junting.junting_reference import SolverConfig, solve
from acoustic_solver.src.acoustic_solver_variable_c_mach import (
    MachConfig, solve_mach, build_operator, waves_mach, mean_velocity, local_mach,
    c_linear)
from predecessor_benchmarks.solver_vs_victor import victor_reference as vic

ZERO = lambda t: np.zeros_like(np.asarray(t, dtype=float))


def _gauss(nx, x0=0.5, w=0.06, amp=0.1):
    x = np.linspace(0, 1, nx)
    return amp * np.exp(-((x - x0) / w) ** 2)


# --- operators
@pytest.mark.parametrize("n", [8, 21, 51, 101])
def test_sbp_identity_holds(n):
    """SBP identity to machine precision."""
    H, HI, D = sbp42(n, 1.0 / (n - 1))
    assert check_sbp_property(H, D) < 1e-12


def test_derivative_is_fourth_order_in_interior():
    """Interior stencil must be 4th order on a smooth function."""
    errs = []
    for n in (101, 201):
        x, dx = np.linspace(0, 1, n, retstep=True)
        _, _, D = sbp42(n, dx)
        f = np.sin(4 * np.pi * x)
        exact = 4 * np.pi * np.cos(4 * np.pi * x)
        errs.append(np.max(np.abs((D @ f - exact)[6:-6])))
    order = np.log2(errs[0] / errs[1])
    assert errs[0] < 1e-3
    assert order > 3.8


def test_quadrature_weights_sum_to_domain_length():
    n, L = 51, 1.0
    H, _, _ = sbp42(n, L / (n - 1))
    assert np.isclose(np.sum(np.diag(H)), L)


# --- waves
def test_fg_roundtrip():
    rng = np.random.default_rng(0)
    p, u = rng.normal(size=40), rng.normal(size=40)
    f, g = pu_to_fg(p, u, gamma=1.4, c=1.0)
    p2, u2 = fg_to_pu(f, g, gamma=1.4, c=1.0)
    assert np.allclose(p, p2) and np.allclose(u, u2)


def test_victor_and_yao_conventions_agree_when_c_is_one():
    """The two conventions coincide at c = 1."""
    rng = np.random.default_rng(1)
    fv, gv = rng.normal(size=20), rng.normal(size=20)
    f, g = victor_to_yao(fv, gv, c=1.0)
    assert np.allclose(f, fv) and np.allclose(g, gv)


# --- forcing
def test_ramp_is_zero_at_start_and_one_at_end():
    t = np.linspace(0, 10, 501)
    r = smooth_ramp(t, 5.0)
    assert r[0] == 0.0
    assert np.isclose(r[-1], 1.0)
    assert np.all(np.diff(r) >= -1e-15)          # monotone


def test_forcing_is_band_limited():
    """Almost no energy above the cut-off."""
    T, he_cut = 100.0, 2.33
    t, s = broadband_forcing(T, he_cut=he_cut, amplitude=1.0, t_ramp=0.0)
    dt = t[1] - t[0]
    S = np.abs(np.fft.rfft(s)) ** 2
    fr = np.fft.rfftfreq(len(s), dt)
    in_band = S[fr <= he_cut].sum()
    out_band = S[fr > 1.5 * he_cut].sum()
    # filtfilt on a 4th-order Butterworth rolls off as ~f^-16 in power, so a
    # residue around 1e-3 above 1.5*cut-off is expected.
    assert out_band / in_band < 5e-3


# --- reference solver of Yao et al.
def test_anechoic_duct_reproduces_the_travelling_wave():
    """End-to-end physics check, short but complete."""
    cfg = SolverConfig(nx=101, T=12.0, cfl=0.2, save_dt=0.01, outlet="anechoic")
    tg, sg = broadband_forcing(cfg.T, amplitude=0.1, seed=7)
    fn = ForcingInterpolator(tg, sg)
    res = solve(cfg, forcing_fn=fn, verbose=False)

    X, T = np.meshgrid(res.x, res.t, indexing="ij")
    p_exact = (cfg.gamma / cfg.c) * fn(T - X / cfg.c)
    j0 = np.searchsorted(res.t, 7.0)
    num = np.sqrt(np.mean((res.p[:, j0:] - p_exact[:, j0:]) ** 2))
    den = np.sqrt(np.mean(p_exact[:, j0:] ** 2))
    assert num / den < 1e-3


def test_anechoic_outlet_produces_no_upstream_wave():
    """g must be machine zero, not just small."""
    cfg = SolverConfig(nx=51, T=8.0, cfl=0.2, save_dt=0.01, outlet="anechoic")
    res = solve(cfg, verbose=False)
    _, g = pu_to_fg(res.p, res.u, gamma=cfg.gamma, c=cfg.c)
    assert np.max(np.abs(g)) < 1e-12


def test_impedance_outlet_is_stable():
    """The case where an earlier outlet treatment blew up. Must stay bounded."""
    cfg = SolverConfig(nx=51, T=40.0, cfl=0.2, save_dt=0.02, outlet="impedance")
    res = solve(cfg, verbose=False)
    assert np.all(np.isfinite(res.energy_t))
    # No exponential growth: fit a straight line to ln E over the second half.
    n2 = len(res.energy_t) // 2
    t2 = res.energy_time[n2:]
    lnE = np.log(res.energy_t[n2:] + 1e-300)
    slope = np.polyfit(t2, lnE, 1)[0]
    assert slope < 1e-2


# --- impedance
def test_reflection_matches_direct_impedance_formula():
    """The rewritten R(s) must equal (Z-1)/(Z+1) exactly."""
    he = np.linspace(0.05, 5.0, 400)
    Z = tools.impedance(he)
    assert np.allclose(tools.reflection(he), (Z - 1) / (Z + 1), atol=1e-12)


def test_published_coefficients_are_marginally_active():
    """Pins the passivity finding so a refit would show up here."""
    rep = tools.passivity_report()
    assert rep["abs_R_at_zero"] > 1.0
    assert rep["Re_Z_at_zero"] < 0.0
    assert 0.1 < rep["crossover_He"] < 0.2


# ==================================== third solver: collapse-back to exact
@pytest.mark.parametrize("mach", [0.0, 0.2, -0.2])
def test_constant_c_reproduces_travelling_wave_at_speed_1_plus_M(mach):
    """c = 1, anechoic: the forcing just travels at 1 + M."""
    cfg = MachConfig(nx=101, T=14.0, c_profile="constant", mach=mach,
                     outlet="anechoic", save_dt=0.01)
    tg, sg = broadband_forcing(cfg.T, amplitude=0.1, seed=11)
    fn = ForcingInterpolator(tg, sg)
    r = solve_mach(cfg, forcing_fn=fn, verbose=False)

    X, T = np.meshgrid(r.x, r.t, indexing="ij")
    p_ex = cfg.gamma * fn(T - X / (1.0 + mach))
    j0 = np.searchsorted(r.t, 8.0)
    num = np.sqrt(np.mean((r.p[:, j0:] - p_ex[:, j0:]) ** 2))
    den = np.sqrt(np.mean(p_ex[:, j0:] ** 2))
    assert num / den < 5e-3


@pytest.mark.parametrize("mach", [0.0, 0.2])
def test_constant_c_produces_no_upstream_wave_at_all(mach):
    """At constant c the f and g equations decouple exactly, so g stays zero
    on any grid, forever."""
    cfg = MachConfig(nx=51, T=8.0, c_profile="constant", mach=mach,
                     outlet="anechoic", save_dt=0.02)
    r = solve_mach(cfg, verbose=False)
    _, g = waves_mach(r.p, r.u, r.c)
    assert np.max(np.abs(g)) < 1e-12


@pytest.mark.parametrize("mach", [0.0, 0.2])
def test_variable_c_outlet_absorbs_but_medium_backscatters(mach):
    """With dc/dx the outlet still absorbs (g ~ 1e-7 at the last node) but g is
    not zero inside the duct: the gradient scatters sound backwards. Physics,
    not an artefact, and it removes the exact decoupling.
    """
    cfg = MachConfig(nx=101, T=12.0, c_profile="linear", mach=mach,
                     outlet="anechoic", save_dt=0.01)
    r = solve_mach(cfg, verbose=False)
    f, g = waves_mach(r.p, r.u, r.c)
    j0 = np.searchsorted(r.t, 8.0)
    g_outlet = np.max(np.abs(g[-1, j0:]))
    g_interior = np.max(np.abs(g[:, j0:]))
    f_rms = np.sqrt(np.mean(f[:, j0:] ** 2))

    assert g_outlet < 1e-4 * f_rms          # termination absorbs properly
    assert g_interior > 10 * g_outlet       # but the medium back-scatters


def test_backscatter_scales_with_the_sound_speed_gradient():
    """Halve dc/dx, halve the back-scatter. Rules out a leaking boundary."""
    amp = {}
    for b in (-0.4, -0.1):
        cfg = MachConfig(nx=101, T=12.0, c_profile="linear", c_b=b,
                         mach=0.0, outlet="anechoic", save_dt=0.01)
        r = solve_mach(cfg, verbose=False)
        _, g = waves_mach(r.p, r.u, r.c)
        j0 = np.searchsorted(r.t, 8.0)
        amp[b] = np.max(np.abs(g[:, j0:]))
    ratio = amp[-0.4] / amp[-0.1]
    assert 2.5 < ratio < 7.0


def test_wave_speed_is_one_plus_mach():
    """Uniform M, constant c -> speed exactly 1 + M."""
    fn = ForcingInterpolator(*broadband_forcing(12.0, seed=11))
    for M in (0.0, 0.2):
        cfg = MachConfig(nx=201, T=10.0, save_dt=0.005, outlet="anechoic",
                         c_profile="constant", mach=M, mach_mode="uniform")
        r = solve_mach(cfg, forcing_fn=fn, verbose=False)
        Xg, Tg = np.meshgrid(r.x, r.t, indexing="ij")
        p_ex = (1.4 / 1.0) * fn(Tg - Xg / (1.0 + M))
        j0 = int(np.searchsorted(r.t, 6.0))
        num = np.sqrt(np.mean((r.p[:, j0:] - p_ex[:, j0:]) ** 2))
        den = np.sqrt(np.mean(p_ex[:, j0:] ** 2))
        assert num / den < 5e-3, (M, num / den)


def test_anechoic_outlet_stays_exact_with_mean_flow():
    """SAT touches only the incoming wave, so g stays at zero with mean flow."""
    fn = ForcingInterpolator(*broadband_forcing(8.0, seed=5))
    cfg = MachConfig(nx=51, T=8.0, save_dt=0.05, outlet="anechoic",
                     c_profile="constant", mach=0.2, mach_mode="uniform")
    r = solve_mach(cfg, forcing_fn=fn, verbose=False)
    _, g = waves_mach(r.p, r.u, r.c)
    assert np.max(np.abs(g)) < 1e-12


# --- energy stability
def test_both_c2_placements_agree_when_c_is_constant():
    """The two placements must agree exactly at constant c, which is why no
    constant-c result depends on the choice."""
    out = {}
    for place in ("inside", "outside"):
        cfg = MachConfig(nx=101, T=10.0, c_profile="constant", mach=0.0,
                         c2_placement=place, outlet="anechoic", save_dt=0.01)
        tg, sg = broadband_forcing(cfg.T, amplitude=0.1, seed=5)
        r = solve_mach(cfg, forcing_fn=ForcingInterpolator(tg, sg), verbose=False)
        out[place] = r.p
    assert np.allclose(out["inside"], out["outside"], atol=1e-12)


def test_solver_agrees_between_placements_at_constant_c():
    """Same thing, second configuration."""
    fn = ForcingInterpolator(*broadband_forcing(6.0, seed=7))
    out = []
    for place in ("inside", "outside"):
        cfg = MachConfig(nx=51, T=6.0, c_profile="constant", mach=0.0,
                         c2_placement=place, save_dt=0.05)
        out.append(solve_mach(cfg, forcing_fn=fn, verbose=False).p)
    assert np.max(np.abs(out[0] - out[1])) < 1e-12


def test_outside_is_the_default_placement():
    assert MachConfig().c2_placement == "outside"


def _acoustic_energy(r, gamma=1.4):
    """0.5 int (p^2/gamma + gamma u^2/c^2) dx from the saved field."""
    c = r.c[:, None]
    e = 0.5 * (r.p ** 2 / gamma + gamma * r.u ** 2 / c ** 2)
    return np.trapz(e, r.x, axis=0)


def test_outside_keeps_the_acoustic_energy_and_inside_does_not():
    """Pulse at M = 0 on c = 1.2 - 0.4x. The acoustic energy can only leave
    through the anechoic ends in the outside form. The inside form adds
    (2 c c_x/gamma) p to u_t and drives it above its start value."""
    E = {}
    for place in ("outside", "inside"):
        cfg = MachConfig(nx=201, T=3.0, cfl=0.2, save_dt=0.005, c_profile="linear",
                         mach=0.0, c2_placement=place, outlet="anechoic")
        r = solve_mach(cfg, forcing_fn=ZERO, p0=_gauss(cfg.nx), verbose=False)
        E[place] = _acoustic_energy(r)
    assert np.max(np.diff(E["outside"])) <= 1e-6 * E["outside"][0]
    assert np.max(E["inside"]) > 1.01 * E["inside"][0]


@pytest.mark.parametrize("mach", [0.0, 0.15, 0.3])
def test_outside_operator_is_eq_2_4(mach):
    """rhs of the outside form, mapped back to (p, u), against
    p_t = -M p_x - gamma u_x, u_t = -M u_x - (c^2/gamma) p_x on smooth fields,
    away from the boundary rows. Without the ubar (c_x/c) U entry of B0 the u_t
    error would be max|M (c_x/c) u|, about 0.07 at M = 0.15."""
    g = 1.4
    cfg = MachConfig(nx=201, c_profile="linear", mach=mach, outlet="anechoic", T=1.0)
    op = build_operator(cfg, forcing_fn=ZERO)
    x, c, M = op.x, op.c, op.ubar
    p = np.sin(2 * np.pi * x) * np.exp(-x)
    u = np.cos(3 * np.pi * x)
    px = (2 * np.pi * np.cos(2 * np.pi * x) - np.sin(2 * np.pi * x)) * np.exp(-x)
    ux = -3 * np.pi * np.sin(3 * np.pi * x)
    s = op.sym_scale()
    dq = op.rhs_forced(s * np.concatenate([p, u, [0.0, 0.0]]), 0.0) / s
    k = slice(8, cfg.nx - 8)
    n = cfg.nx
    assert np.max(np.abs(dq[:n][k] - (-M * px - g * ux)[k])) < 1e-5
    assert np.max(np.abs(dq[n:2 * n][k] - (-M * ux - (c ** 2 / g) * px)[k])) < 1e-5


@pytest.mark.parametrize("cprof,mach,place", [
    ("constant", 0.0, "outside"), ("linear", 0.0, "outside"),
    ("linear", -0.2, "outside"), ("linear", 0.2, "inside")])
def test_energy_decays_monotonically_for_uniform_mean_flow(cprof, mach, place):
    """Pulse, no forcing, volume term a sink (ubar c_x >= 0 outside,
    ubar c_x <= 0 inside). Energy can only leave, so E must not rise at any
    step. A positive step is numerical energy production, which is what made an
    earlier version of the solver blow up."""
    cfg = MachConfig(nx=201, T=3.0, cfl=0.2, save_dt=0.002,
                     c_profile=cprof, mach=mach, mach_mode="uniform",
                     c2_placement=place, outlet="anechoic")
    r = solve_mach(cfg, forcing_fn=ZERO, p0=_gauss(cfg.nx), verbose=False)
    E = r.energy_t
    assert np.all(np.isfinite(E))
    assert np.max(np.diff(E)) <= 1e-12 * E[0]


@pytest.mark.parametrize("mach,place", [(0.2, "outside"), (-0.2, "inside")])
def test_energy_decays_overall_even_with_the_exchange_term(mach, place):
    """The identity keeps -ubar int (c_x/c) U^2 dx (outside) or
    +ubar int (c_x/c) P^2 dx (inside). With c_x < 0 it is a source for positive
    ubar outside and negative ubar inside, so E can rise locally, but it must
    still decay overall. Exchange, not instability."""
    cfg = MachConfig(nx=201, T=30.0, cfl=0.2, save_dt=0.05,
                     c_profile="linear", mach=mach, mach_mode="uniform",
                     c2_placement=place, outlet="anechoic")
    r = solve_mach(cfg, forcing_fn=ZERO, p0=_gauss(cfg.nx), verbose=False)
    E = r.energy_t
    assert np.all(np.isfinite(E))
    k = E > 1e-40
    slope = np.polyfit(r.energy_time[k], np.log(E[k]), 1)[0]
    assert slope < -0.5


def test_nonuniform_mean_flow_exchange_is_small_and_physical():
    """rho*u = const means ubar varies, so a real exchange term appears. It has
    to be there but tiny. Written for the inside form; the outside form with
    non-uniform ubar still lacks gamma ubar_x p (module docstring) and is not
    used in the thesis."""
    cfg = MachConfig(nx=201, T=3.0, cfl=0.2, save_dt=0.002,
                     c_profile="linear", mach=0.2, c2_placement="inside",
                     mach_mode="const_mass_flux", outlet="anechoic")
    r = solve_mach(cfg, forcing_fn=ZERO, p0=_gauss(cfg.nx), verbose=False)
    E = r.energy_t
    assert np.all(np.isfinite(E))
    assert np.max(np.diff(E)) / E[0] < 1e-4


def test_impedance_outlet_stable_with_variable_c_and_mach():
    """Everything switched on at once."""
    cfg = MachConfig(nx=51, T=40.0, cfl=0.2, save_dt=0.02,
                     c_profile="linear", mach=0.2, outlet="impedance")
    r = solve_mach(cfg, verbose=False)
    assert np.all(np.isfinite(r.energy_t))
    n2 = len(r.energy_t) // 2
    slope = np.polyfit(r.energy_time[n2:],
                       np.log(r.energy_t[n2:] + 1e-300), 1)[0]
    assert slope < 1e-2


def test_variable_mach_runs_and_stays_bounded():
    """The new capability: variable c and variable ubar together."""
    fn = ForcingInterpolator(*broadband_forcing(15.0, seed=9))
    cfg = MachConfig(nx=51, T=15.0, save_dt=0.02, outlet="impedance",
                     c_profile="linear", mach=0.2, mach_mode="linear",
                     mach_b=0.5)
    r = solve_mach(cfg, forcing_fn=fn, verbose=False)
    M = local_mach(r.ubar, r.c)
    assert np.ptp(M) > 0.1                       # M genuinely varies
    assert np.all(np.isfinite(r.energy_t))
    assert np.all(np.abs(r.ubar) < r.c)          # still subsonic everywhere


# --- mean profiles
def test_uniform_mean_flow_is_exactly_constant():
    """ubar_x must be exactly zero, not nearly. The exchange term multiplies
    it, so any error here leaks energy forever."""
    x = np.linspace(0, 1, 51)
    c = 1.2 - 0.4 * x
    ub = mean_velocity(x, c, 0.2, "uniform")
    assert np.ptp(ub) == 0.0


def test_linear_mode_gives_a_genuinely_varying_mean_velocity():
    x = np.linspace(0, 1, 51)
    c = np.ones_like(x)
    ub = mean_velocity(x, c, 0.2, "linear", mach_b=0.5)
    assert np.isclose(ub[0], 0.2)
    assert np.isclose(ub[-1], 0.3)
    assert np.ptp(ub) > 0.05


def test_const_mass_flux_scales_like_c_squared():
    x = np.linspace(0, 1, 51)
    c = c_linear(x)
    ub = mean_velocity(x, c, 0.2, "const_mass_flux")
    assert np.allclose(ub / ub[0], (c / c[0]) ** 2)


def test_local_mach_varies_even_when_mean_velocity_is_uniform():
    """Easy to miss: M(x) = ubar/c already varies for uniform ubar."""
    x = np.linspace(0, 1, 51)
    c = 1.2 - 0.4 * x
    ub = mean_velocity(x, c, 0.2, "uniform")
    M = local_mach(ub, c)
    assert np.ptp(M) > 0.05


def test_unknown_mean_flow_mode_is_rejected():
    x = np.linspace(0, 1, 11)
    with pytest.raises(ValueError):
        mean_velocity(x, np.ones_like(x), 0.2, "nonsense")


def test_supersonic_mean_flow_is_refused():
    """Above Mach 1 the characteristics flip and the BC is invalid."""
    cfg = MachConfig(nx=51, T=1.0, c_profile="constant", mach=1.5)
    with pytest.raises(ValueError):
        solve_mach(cfg, verbose=False)


# --- diagnostics
def test_exchange_sign_matches_the_continuous_identity():
    """Sign of the exchange is the sign of -ubar * c_x outside, +ubar * c_x inside.
    For c = 1.2 - 0.4x a positive ubar is a source outside and a sink inside.

    Here because I had the sign backwards once, and only a predicted-vs-measured
    disagreement caught it.
    """
    x = np.linspace(0, 1, 51)
    c_x = np.full_like(x, -0.4)
    assert tools.exchange_term_sign(np.full_like(x, +0.2), c_x) == +1   # source
    assert tools.exchange_term_sign(np.full_like(x, -0.2), c_x) == -1   # sink
    assert tools.exchange_term_sign(np.full_like(x, +0.2), c_x, "inside") == -1
    assert tools.exchange_term_sign(np.full_like(x, -0.2), c_x, "inside") == +1
    assert tools.exchange_term_sign(np.zeros_like(x), c_x) == 0
    assert tools.exchange_term_sign(np.full_like(x, 0.2), np.zeros_like(x)) == 0


def test_unforced_energy_cannot_rise_when_there_is_no_exchange_source():
    """The decisive test, on the cases where monotone decay is required: the
    volume term is a sink for ubar c_x >= 0 outside and ubar c_x <= 0 inside."""
    for cprof, M, mode, place in [("constant", 0.0, "uniform", "outside"),
                                  ("linear", 0.0, "uniform", "outside"),
                                  ("linear", -0.2, "uniform", "outside"),
                                  ("linear", 0.2, "uniform", "inside")]:
        cfg = MachConfig(nx=51, T=8.0, save_dt=0.05, outlet="anechoic",
                         c_profile=cprof, mach=M, mach_mode=mode,
                         c2_placement=place)
        x = np.linspace(0.0, cfg.L, cfg.nx)
        d = tools.unforced_decay(solve_mach, cfg, x, strict=True)
        assert d["passed"], (cprof, M, mode, d)


def test_energy_growth_rate_ignores_the_fillup_transient():
    """False alarm I chased once: fitting ln E over the whole record of a
    forced run reports growth even for the exact case, because the duct is
    still filling up."""
    fn = ForcingInterpolator(*broadband_forcing(40.0, seed=3))
    cfg = MachConfig(nx=51, T=40.0, save_dt=0.02, outlet="anechoic",
                     c_profile="constant", mach=0.0)
    r = solve_mach(cfg, forcing_fn=fn, verbose=False)
    whole = tools.energy_growth_rate(r.energy_time, r.energy_t, 0.0)
    steady = tools.energy_growth_rate(r.energy_time, r.energy_t, 20.0)
    assert whole > 0                      # the artefact is real
    assert abs(steady) < abs(whole)       # and skipping the transient kills it


def test_bounded_energy_flags_a_finite_but_exploding_signal():
    t = np.linspace(0, 100, 500)
    assert not tools.bounded_energy(t, np.exp(0.2 * t), 0.0)["passed"]
    assert tools.bounded_energy(t, np.full_like(t, 1.0), 0.0)["passed"]
    assert not tools.bounded_energy(t, np.full_like(t, np.inf), 0.0)["passed"]


# --- forcing bands
def test_forcing_band_tracks_a_narrowband_signal():
    """The 107% phantom error: scoring outside the excited band divides noise
    by noise."""
    dt = 0.01
    t = np.arange(0, 400, dt)
    rng = np.random.default_rng(0)
    # narrowband signal centred near He = 0.5
    x = np.sin(2 * np.pi * 0.5 * t) + 0.001 * rng.standard_normal(t.size)
    lo, hi = tools.forcing_band(x, dt)
    assert lo <= 0.5 <= hi
    assert hi < 1.5                       # must NOT stretch to the 2.2 of Yao et al.


def test_forcing_band_floors_the_low_end():
    dt = 0.01
    t = np.arange(0, 400, dt)
    x = np.sin(2 * np.pi * 0.02 * t)      # essentially DC
    lo, _ = tools.forcing_band(x, dt)
    assert lo >= 0.1


# --- Barrero's scheme
def test_c2_placements_differ_only_through_the_gradient_of_c_squared():
    """Barrero's code puts c^2 inside the gradient, D(c^2 p); his thesis and
    the model here (Eq. 2.4) put it outside. On a uniform p only his form
    gives a non-zero du/dt."""
    res = vic.c2_placement_comparison()          # c = 1.2 - 0.4 x
    assert res["max_abs_difference"] > 0.1       # they genuinely differ
    assert res["max_abs_dudt_pressure_based"] < 1e-12


def test_c2_placements_coincide_for_constant_c():
    """Why no constant-c result can depend on the choice."""
    res = vic.c2_placement_comparison(c_a=1.0, c_b=0.0)
    assert res["max_abs_difference"] < 1e-12
    assert res["max_abs_dudt_density_based"] < 1e-12
    assert res["max_abs_dudt_pressure_based"] < 1e-12


def test_victor_derivative_matrix_is_not_sbp():
    """Barrero's one-sided closures break SBP, so no energy estimate exists."""
    nx, dx = 51, 1.0 / 50
    D = vic.build_victor_D(nx, dx)
    H = np.eye(nx) * dx                       # the natural trapezoid-ish norm
    assert check_sbp_property(H, D) > 1e-3    # violated by a wide margin
