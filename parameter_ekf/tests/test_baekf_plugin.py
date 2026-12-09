"""The bridge from this solver to the truth dict of Barrero's BaEKF.
    python -m pytest parameter_ekf/tests/test_baekf_plugin.py -q
"""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig, solve_mach
from acoustic_solver.src.forcing_plotting import broadband_forcing, ForcingInterpolator
from parameter_ekf.src.baekf_bridge import (mic_indices, mic_positions, victor_time_grid,
                              resample_to_grid, observation_noise,
                              build_truth, truth_from_result)

TRUTH_KEYS = {"t", "dt", "y_true", "y_raw", "t_obs", "y_obs", "std_obs", "model"}


def _chirp_field(nx=51, nt=801, t_stop=2.0):
    """A travelling wave, so every microphone sees the same shape at a different time."""
    t = np.linspace(0.0, t_stop, nt)
    x = np.linspace(0.0, 1.0, nx)
    return t, np.sin(2 * np.pi * 3.0 * (t[None, :] - x[:, None]))


# --- microphone conventions

def test_thesis_convention_stops_short_of_the_outlet():
    idx = mic_indices(51, 10, "thesis")
    xs = mic_positions(idx, 51)
    assert idx.size == 10
    assert np.isclose(xs[-1], 0.98)
    assert np.isclose(xs[0], 0.02)


def test_baekf_convention_measures_the_outlet():
    idx = mic_indices(51, 10, "baekf")
    xs = mic_positions(idx, 51)
    assert np.isclose(xs[-1], 1.00)
    assert idx[-1] == 50


def test_the_two_conventions_differ_in_four_of_ten_sensors():
    a = mic_indices(51, 10, "thesis")
    b = mic_indices(51, 10, "baekf")
    assert np.count_nonzero(a != b) == 4


def test_unknown_convention_is_refused():
    with pytest.raises(ValueError):
        mic_indices(51, 10, "whatever")


# --- time grid

def test_grid_matches_victors_step_count():
    t, dt_eff = victor_time_grid(20.0, 1e-5)
    assert t.size == 2000001
    assert np.isclose(dt_eff, 1e-5)


def test_dt_eff_absorbs_a_non_integral_window():
    t, dt_eff = victor_time_grid(0.000203, 1e-5)
    assert t.size == 21
    assert np.isclose(t[-1], 0.000203)
    assert np.isclose(dt_eff, 0.000203 / 20)


def test_half_a_step_rounds_down_as_victors_formula_does():
    """np.round is half-to-even, so 20.5 steps becomes 20. His formula, kept."""
    t, dt_eff = victor_time_grid(0.000205, 1e-5)
    assert t.size == 21
    assert dt_eff > 1e-5


# --- resampling

def test_resampling_preserves_amplitude_and_timing():
    t_src, field = _chirp_field(nt=4001, t_stop=2.0)
    y_src = field[[10, 40], :].T
    t_dst = np.linspace(0.0, 2.0, 20001)
    y_dst = resample_to_grid(t_src, y_src, t_dst)

    assert np.isclose(y_dst.max(), y_src.max(), atol=2e-3)
    exact = np.sin(2 * np.pi * 3.0 * (t_dst[:, None] - np.array([0.2, 0.8])[None, :]))
    assert np.max(np.abs(y_dst - exact)) < 5e-3


def test_resampling_will_not_extrapolate_past_the_solver_window():
    t_src, field = _chirp_field(nt=201, t_stop=1.0)
    with pytest.raises(ValueError):
        resample_to_grid(t_src, field[[1, 2], :].T, np.linspace(0.0, 1.5, 100))


def test_resampling_rejects_a_mismatched_row_count():
    t_src, field = _chirp_field(nt=201, t_stop=1.0)
    with pytest.raises(ValueError):
        resample_to_grid(t_src[:-1], field[[1, 2], :].T, t_src[:-1])


# --- noise

def test_noise_reproduces_victors_expression_exactly():
    y = _chirp_field(nt=301, t_stop=1.0)[1][[1, 20, 49], :].T * np.array([1.0, 0.1, 0.01])
    ref = np.random.default_rng(0).normal(scale=0.02 * np.abs(y).max(), size=y.shape)
    assert np.array_equal(observation_noise(y, 0.02, 0, "global"), ref)


def test_noise_seed_is_reproducible_and_seeds_differ():
    y = _chirp_field(nt=301, t_stop=1.0)[1][[1, 20], :].T
    assert np.array_equal(observation_noise(y, 0.02, 5), observation_noise(y, 0.02, 5))
    assert not np.array_equal(observation_noise(y, 0.02, 5), observation_noise(y, 0.02, 6))


def test_global_noise_level_is_the_one_asked_for():
    y = _chirp_field(nt=20001, t_stop=4.0)[1][[1, 20], :].T
    n = observation_noise(y, 0.02, 3, "global")
    assert np.isclose(n.std(), 0.02 * np.abs(y).max(), rtol=0.05)


def test_per_channel_scaling_quietens_the_quiet_channels():
    y = _chirp_field(nt=20001, t_stop=4.0)[1][[1, 20], :].T * np.array([1.0, 0.01])
    g = observation_noise(y, 0.02, 3, "global").std(axis=0)
    pc = observation_noise(y, 0.02, 3, "per_channel").std(axis=0)
    assert np.isclose(g[0], g[1], rtol=0.1)          # Barrero: same noise everywhere
    assert pc[1] < 0.05 * pc[0]                      # per-channel tracks the signal
    assert np.isclose(pc[0], g[0], rtol=0.1)         # loudest channel is unchanged


def test_unknown_scaling_is_refused():
    y = _chirp_field(nt=101)[1][[1, 2], :].T
    with pytest.raises(ValueError):
        observation_noise(y, 0.02, 0, "sqrt")


# --- the dict

def test_dict_has_every_key_with_the_right_shapes_and_dtypes():
    t, field = _chirp_field(nt=2001, t_stop=2.0)
    idx = mic_indices(51, 10, "thesis")
    truth = build_truth(t, field, idx, dt=1e-3, t_stop=1.0)

    assert set(truth) == TRUTH_KEYS
    nt = truth["t"].size
    assert nt == 1001
    for key in ("t", "t_obs"):
        assert truth[key].shape == (nt,)
        assert truth[key].dtype == np.float64
    for key in ("y_true", "y_raw", "y_obs"):
        assert truth[key].shape == (nt, 10)
        assert truth[key].dtype == np.float64
    assert isinstance(truth["dt"], float)
    assert isinstance(truth["std_obs"], float)
    assert truth["model"] == "LEEConvective"


def test_y_obs_is_the_clean_signal_and_y_raw_is_not():
    t, field = _chirp_field(nt=2001, t_stop=2.0)
    truth = build_truth(t, field, mic_indices(51), dt=1e-3, t_stop=1.0)
    assert np.array_equal(truth["y_obs"], truth["y_true"])
    assert not np.array_equal(truth["y_raw"], truth["y_true"])
    assert np.allclose(truth["y_raw"] - truth["y_true"],
                       observation_noise(truth["y_true"], 0.02, 0))


def test_a_transposed_field_is_refused():
    t, field = _chirp_field(nt=201, t_stop=1.0)
    with pytest.raises(ValueError):
        build_truth(t, field.T, mic_indices(51), dt=1e-2, t_stop=1.0)


def test_microphones_off_the_grid_are_refused():
    t, field = _chirp_field(nx=21, nt=201, t_stop=1.0)
    with pytest.raises(ValueError):
        build_truth(t, field, np.array([1, 25]), dt=1e-2, t_stop=1.0)


# --- round trip through the solver

def test_round_trip_from_a_short_solver_run():
    cfg = MachConfig(nx=51, T=1.0, c_profile="linear", c_a=1.2, c_b=-0.4,
                     mach=0.15, outlet="impedance", save_dt=0.002)
    tg, sg = broadband_forcing(cfg.T, amplitude=0.1, seed=11)
    r = solve_mach(cfg, forcing_fn=ForcingInterpolator(tg, sg), verbose=False)

    truth, idx = truth_from_result(r, dt=1e-4, t_stop=0.5, seed=0)

    t_obs = np.asarray(truth["t"], float)          # what the loop reads
    y_obs = np.asarray(truth["y_raw"], float)
    assert t_obs.shape == (5001,)
    assert y_obs.shape == (5001, 10)
    assert np.all(np.isfinite(t_obs)) and np.all(np.isfinite(y_obs))
    assert np.isclose(mic_positions(idx, r.x.size)[-1], 0.98)
    assert np.max(np.abs(y_obs)) > 0.0


def test_round_trip_survives_the_baekf_microphone_convention():
    cfg = MachConfig(nx=51, T=1.0, c_profile="linear", mach=0.15,
                     outlet="impedance", save_dt=0.002)
    r = solve_mach(cfg, verbose=False)
    truth, idx = truth_from_result(r, convention="baekf", dt=1e-4, t_stop=0.5)
    assert idx[-1] == r.x.size - 1
    assert np.all(np.isfinite(truth["y_raw"]))


# --- reduced-row solver output, which is what makes the long run fit

def test_save_rows_matches_the_full_field_on_those_rows():
    cfg = MachConfig(nx=51, T=0.5, c_profile="linear", mach=0.15,
                     outlet="impedance", save_dt=0.01)
    rows = mic_indices(51, 10, "baekf")
    full = solve_mach(cfg, verbose=False)
    part = solve_mach(cfg, verbose=False, save_rows=rows)

    assert part.p.shape == (10, full.p.shape[1])
    assert np.array_equal(part.x, full.x[rows])
    assert np.max(np.abs(part.p - full.p[rows])) < 1e-14


def test_save_rows_off_the_grid_is_refused():
    cfg = MachConfig(nx=51, T=0.1, c_profile="linear", save_dt=0.05)
    with pytest.raises(ValueError):
        solve_mach(cfg, verbose=False, save_rows=np.array([0, 51]))
