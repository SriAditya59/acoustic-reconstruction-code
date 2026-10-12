"""Stage 2B: the ESN bias model.
    python -m pytest bias_aware_ekf/tests/test_bias_esn.py -q
"""

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig
from bias_aware_ekf.src.bias_esn import ESN, ESNBias, ESNConfig, assert_bias_live
from acoustic_solver.src.forcing_plotting import ForcingInterpolator
from parameter_ekf.src import ekf as E

M_IN = 10


def _esn(n_wash=5, sigma_in=0.5, random_out=True, seed=0, out_scale=0.1):
    cfg = ESNConfig(n_units=60, rho=0.9, sigma_in=sigma_in, n_wash=n_wash, seed=seed)
    esn = ESN(M_IN, M_IN, cfg, mu=np.zeros(M_IN), scale=np.full(M_IN, 0.1))
    if random_out:
        esn.W_out = np.random.default_rng(seed + 1).normal(size=esn.W_out.shape) * out_scale
    return esn


def _inputs(n, seed=3):
    """Independent smooth noise per channel, amplitude ~0.1."""
    from scipy.signal import butter, filtfilt
    w = np.random.default_rng(seed).standard_normal((max(n, 100), M_IN))
    bb, aa = butter(4, 0.1)
    s = filtfilt(bb, aa, w, axis=0)[:n]
    return 0.1 * s / s.std()


# --- the reservoir is alive and has one state

def test_reservoir_state_changes_between_steps():
    bias = ESNBias(_esn())
    U = _inputs(4)
    states = []
    for k, u in enumerate(U):
        bias.forecast(u, 0.01 * (k + 1))
        states.append(bias.esn.r.copy())
    for r0, r1 in zip(states, states[1:]):
        assert np.max(np.abs(r1 - r0)) > 1e-6


def test_bias_is_zero_during_washout_and_nonzero_after():
    bias = ESNBias(_esn(n_wash=5))
    for k, u in enumerate(_inputs(8)):
        bias.forecast(u, 0.01 * (k + 1))
        if k + 1 < 5:
            assert not np.any(bias.get_bias())
        else:
            assert np.max(np.abs(bias.get_bias())) > 0.0


def test_the_same_time_cannot_drive_the_reservoir_twice():
    bias = ESNBias(_esn())
    u = _inputs(1)[0]
    bias.forecast(u, 0.01)
    with pytest.raises(ValueError, match="once per analysis"):
        bias.forecast(u, 0.01)
    with pytest.raises(ValueError, match="last forecast"):
        bias.update(np.zeros(M_IN), 0.02)


def test_update_does_not_touch_the_reservoir():
    bias = ESNBias(_esn())
    bias.forecast(_inputs(1)[0], 0.01)
    r = bias.esn.r.copy()
    bias.update(np.ones(M_IN), 0.01)
    assert np.array_equal(bias.esn.r, r)


# --- Jacobian

def test_bias_jacobian_matches_finite_difference():
    esn = _esn(n_wash=0, sigma_in=0.8)
    U = _inputs(30)
    for u in U[:-1]:
        esn.advance(u)
    r_prev = esn.r.copy()
    u = U[-1]

    def b_of(uu):
        esn.r = r_prev.copy()
        esn.advance(uu)
        return esn.readout()

    esn.r = r_prev.copy()
    J = esn.jacobian(esn.advance(u))
    J_fd = np.zeros_like(J)
    for j in range(M_IN):
        h = 1e-6
        d = np.zeros(M_IN)
        d[j] = h
        J_fd[:, j] = (b_of(u + d) - b_of(u - d)) / (2 * h)
    rel = np.max(np.abs(J - J_fd)) / np.max(np.abs(J_fd))
    assert rel < 1e-6, rel
    # the tanh is actually curved here, not the linear regime
    esn.r = r_prev.copy()
    assert np.max(np.abs(np.tanh(esn._pre(u, r_prev)))) > 0.3


# --- training

def test_ridge_readout_learns_a_linear_map_with_memory():
    """Target: each channel's previous input, scaled. Needs one step of memory."""
    esn = ESN(M_IN, M_IN, ESNConfig(n_units=200, rho=0.5, sigma_in=0.1,
                                    n_wash=20, tikh=1e-10, seed=4),
              mu=np.zeros(M_IN), scale=np.full(M_IN, 0.1))
    U = [_inputs(1500, seed=s) for s in (5, 6)]
    Y = [np.vstack([np.zeros((1, M_IN)), 0.5 * u[:-1]]) for u in U]
    esn.fit(U[:1], Y[:1])
    A, T = esn.design(U[1:], Y[1:])
    nmse = np.mean((A @ esn.W_out - T) ** 2) / np.mean(T ** 2)
    assert nmse < 1e-3, nmse


def test_save_and_load_round_trip(tmp_path):
    esn = _esn()
    esn.to_npz(tmp_path / "e.npz", mach=0.1)
    back = ESN.from_npz(tmp_path / "e.npz")
    for k in ("W_in", "W", "W_out", "mu", "scale"):
        assert np.array_equal(getattr(esn, k), getattr(back, k))
    assert back.cfg == esn.cfg


def test_restored_state_continues_identically():
    U = _inputs(12)
    a, b = ESNBias(_esn()), ESNBias(_esn())
    for k, u in enumerate(U[:6]):
        a.forecast(u, 0.01 * (k + 1))
    b.set_state(a.get_state())
    for k, u in enumerate(U[6:], start=6):
        ba, Ja = a.forecast(u, 0.01 * (k + 1))
        bb, Jb = b.forecast(u, 0.01 * (k + 1))
        assert np.array_equal(ba, bb) and np.array_equal(Ja, Jb)


# --- inside the filter

@pytest.fixture(scope="module")
def short_case():
    cfg = MachConfig(nx=51, c_profile="linear", c_a=1.2, c_b=-0.4, mach=0.0,
                     outlet="impedance", T=0.5)
    tg, sg = E.default_forcing(0.5)
    tr = E.generate_truth(cfg, tg, sg)
    ob = E.observations(tr, 0.01, noise=True)
    return cfg, tg, sg, tr, ob


def _filter(short_case, bias):
    cfg, tg, sg, tr, ob = short_case
    m = E.ForecastModel(cfg, ForcingInterpolator(tg, sg), dt=tr["dt"])
    H = E.observation_matrix(m.x_grid, ob["mic_x"], m.n)
    x0, P0 = E.initial_state(m, 1.0, 0.0, 0.0, 0.25, 0.25)
    return E.EKF(m, H, ob["R"], x0, P0, bias=bias)


def _run(f, ob, n):
    for t, y in list(zip(ob["t_obs"], ob["y_obs"]))[:n]:
        f.step(t, y)


def test_zero_output_weights_reproduce_the_plain_filter(short_case):
    ob = short_case[-1]
    plain = _filter(short_case, None)
    dead = ESNBias(_esn(n_wash=3, random_out=False))
    zero = _filter(short_case, dead)
    _run(plain, ob, 30)
    _run(zero, ob, 30)
    assert np.array_equal(plain.x, zero.x)
    assert np.array_equal(plain.P, zero.P)
    # and the liveness record says so
    assert dead.max_abs_bf == 0.0 and dead.max_abs_J == 0.0


def test_liveness_bias_and_jacobian_are_nonzero_over_a_run(short_case):
    ob = short_case[-1]
    # small readout: a bias of order the noise, so the filter stays sane
    live = ESNBias(_esn(n_wash=5, out_scale=1e-5))
    f = _filter(short_case, live)
    _run(f, ob, 30)
    assert live.steps == 30
    assert live.max_abs_bf > 0.0
    assert live.max_abs_J > 0.0
    # and it changed the answer
    plain = _filter(short_case, None)
    _run(plain, ob, 30)
    assert not np.array_equal(plain.x, f.x)


def test_trained_models_are_alive():
    """Every ESN under results/bias_aware_ekf/bias_esn_training has non-zero readout weights
    and gives a non-zero bias and Jacobian on its own training input."""
    paths = sorted((ROOT / "results" / "bias_aware_ekf" / "bias_esn_training").glob("*/esn_M*.npz"))
    if not paths:
        pytest.skip("no trained ESNs; run bias_aware_ekf/runs/train_bias_esn.py")
    for p in paths:
        bias = ESNBias(ESN.from_npz(p))
        meta = np.load(p)
        # training data of the same Mach and the same mic layout as this ESN
        data = next(f for f in sorted((ROOT / "results" / "bias_aware_ekf" / "bias_esn_training"
                                       / "data").glob("M%g_*.npz" % float(meta["mach"])))
                    if np.load(f)["y_model"].shape[1] == bias.esn.n_in)
        U = np.load(data)["y_model"][:bias.esn.cfg.n_wash + 20]
        for k, u in enumerate(U):
            bias.forecast(u, 0.01 * (k + 1))
        assert bias.max_abs_bf > 0.0 and bias.max_abs_J > 0.0, p


def test_dead_bias_raises():
    """assert_bias_live refuses a bias model that never produced anything,
    which is what Victor's BaEKF did in every run; a live one passes."""
    esn = ESN(3, 3, ESNConfig(n_units=20, n_wash=2))
    dead = ESNBias(esn)                      # W_out = 0: b_f = 0 and J = 0
    for k in range(5):
        dead.forecast(np.ones(3) * 0.1 * k, 0.01 * (k + 1))
    with pytest.raises(RuntimeError, match="never contributed"):
        assert_bias_live(dead)
    never_run = ESNBias(ESN(3, 3, ESNConfig(n_units=20, n_wash=2)))
    with pytest.raises(RuntimeError, match="never contributed"):
        assert_bias_live(never_run)
    live = ESN(3, 3, ESNConfig(n_units=20, n_wash=2))
    live.W_out = np.random.default_rng(0).normal(size=live.W_out.shape)
    bias = ESNBias(live)
    for k in range(5):
        bias.forecast(np.ones(3) * 0.1 * k, 0.01 * (k + 1))
    assert_bias_live(bias)
