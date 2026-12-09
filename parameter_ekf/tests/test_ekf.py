"""The EKF on data from this solver.
    python -m pytest parameter_ekf/tests/test_ekf.py -q
"""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import (MachConfig, build_operator,
                                                 rk4_step, solve_mach)
from acoustic_solver.src.forcing_plotting import ForcingInterpolator
from parameter_ekf.src import ekf as E

A_TRUE, B_TRUE = 1.2, -0.4


def _cfg(T, a=A_TRUE, b=B_TRUE, nx=51):
    return MachConfig(nx=nx, c_profile="linear", c_a=a, c_b=b, mach=0.0,
                      outlet="impedance", T=T)


@pytest.fixture(scope="module")
def truth_1():
    """Same-grid truth to t = 1, every solver step kept."""
    cfg = _cfg(1.0)
    tg, sg = E.default_forcing(1.0)
    return cfg, tg, sg, E.generate_truth(cfg, tg, sg)


def _model(truth_1, dt=None):
    cfg, tg, sg, tr = truth_1
    return E.ForecastModel(cfg, ForcingInterpolator(tg, sg),
                           dt=tr["dt"] if dt is None else dt)


# --- the single-step function

def test_rk4_step_reproduces_solve_mach(truth_1):
    cfg, tg, sg, tr = truth_1
    op = build_operator(cfg, ForcingInterpolator(tg, sg))
    s = op.sym_scale()
    Q = np.zeros(op.nq)
    for k in range(tr["t"].size - 1):
        Q = rk4_step(op, Q, tr["t"][k], tr["dt"])
    # same steps; only the P -> p conversion is written differently, so roundoff
    p_last = tr["p"][:, -1]
    assert np.max(np.abs((Q / s)[:op.nx] - p_last)) < 1e-12 * np.max(np.abs(p_last))


def test_operator_matrix_is_the_rhs(truth_1):
    cfg, tg, sg, _ = truth_1
    op = build_operator(cfg, ForcingInterpolator(tg, sg))
    rng = np.random.default_rng(1)
    Q = rng.standard_normal(op.nq)
    t = 0.37
    lhs = op.rhs(Q, t)
    rhs = op.matrix() @ Q + op.forcing_vector() * op.forcing_fn(t)
    assert np.max(np.abs(lhs - rhs)) < 1e-10 * np.max(np.abs(lhs))


def test_non_positive_c_is_refused():
    with pytest.raises(ValueError, match="positive"):
        build_operator(_cfg(1.0, a=0.3, b=-0.5))


# --- Jacobian

def test_jacobian_matches_full_finite_difference(truth_1):
    m = _model(truth_1)
    dt = m.dt
    # a non-trivial field and off-truth parameters
    a, b = 1.1, -0.3
    q = m.propagate(np.zeros(m.nq), a, b, 0.0, 150 * dt)
    x = np.concatenate([q, [a, b]])
    t0, gap = 150 * dt, 3 * dt

    x1, F = m.interval(x, t0, gap)

    def f(xx):
        return m.interval(xx, t0, gap)[0]

    F_fd = np.zeros_like(F)
    for j in range(m.n):
        h = (1e-5 if j >= m.nq else 1e-6) * max(1.0, abs(x[j]))
        d = np.zeros(m.n)
        d[j] = h
        F_fd[:, j] = (f(x + d) - f(x - d)) / (2 * h)

    assert np.array_equal(x1, f(x))
    rel = np.max(np.abs(F - F_fd)) / np.max(np.abs(F_fd))
    assert rel < 1e-8, rel
    # and the parameter columns are not trivially zero
    assert np.max(np.abs(F[:m.nq, m.i_a])) > 1e-4
    assert np.max(np.abs(F[:m.nq, m.i_b])) > 1e-4


# --- identifiability

def test_mics_separate_a_open_loop(truth_1):
    cfg, tg, sg, tr = truth_1
    m = _model(truth_1)
    ob = E.observations(tr, 0.01, noise=False)
    H = E.observation_matrix(m.x_grid, ob["mic_x"], m.n)[:, :m.nq]

    def mic_rms(a):
        q, t, err = np.zeros(m.nq), 0.0, []
        for tk, yk in zip(ob["t_obs"], ob["y_true"]):
            q = m.propagate(q, a, B_TRUE, t, tk - t)
            t = tk
            err.append(H @ q - yk)
        return float(np.sqrt(np.mean(np.square(err))))

    right, wrong = mic_rms(1.2), mic_rms(0.6)
    signal = float(np.sqrt(np.mean(ob["y_true"] ** 2)))
    assert wrong > 0.1 * signal
    assert wrong / max(right, 1e-300) > 1e6, (right, wrong)


# --- the gate

def test_perfect_model_recovers_a_and_b(truth_1):
    cfg, tg, sg, tr = truth_1
    m = _model(truth_1)
    ob = E.observations(tr, 0.01, noise=False)
    H = E.observation_matrix(m.x_grid, ob["mic_x"], m.n)
    x0, P0 = E.initial_state(m, 1.0, 0.0, p0_state=0.0, p0_a=0.25, p0_b=0.25)
    f = E.EKF(m, H, ob["R"], x0, P0)
    for t, y in zip(ob["t_obs"], ob["y_obs"]):
        f.step(t, y)
    a, b = f.ab
    assert abs(a - A_TRUE) < 0.01 * abs(A_TRUE), a
    assert abs(b - B_TRUE) < 0.01 * abs(B_TRUE), b


# --- observation operator and bias slot

def test_same_grid_mics_sit_on_nodes():
    x = np.linspace(0, 1, 51)
    H = E.observation_matrix(x, x[[1, 10, 50]], 104)
    assert np.array_equal(H.sum(axis=1), np.ones(3))
    assert set(np.unique(H)) == {0.0, 1.0}


def test_off_grid_mic_interpolates_linearly():
    x = np.linspace(0, 1, 11)
    H = E.observation_matrix(x, [0.25], 11)
    assert np.allclose(H @ x, 0.25)


class _ZeroBias:
    def __init__(self):
        self.calls = 0

    def forecast(self, y_model, t):
        return np.zeros_like(y_model), np.zeros((y_model.size,) * 2)

    def update(self, innovation, t):
        self.calls += 1


class _BadBias(_ZeroBias):
    def forecast(self, y_model, t):
        return np.zeros(3), np.zeros((3, 3))


def _short_filter(truth_1, bias):
    cfg, tg, sg, tr = truth_1
    m = _model(truth_1)
    ob = E.observations(tr, 0.01, noise=False)
    H = E.observation_matrix(m.x_grid, ob["mic_x"], m.n)
    x0, P0 = E.initial_state(m, 1.0, 0.0, 0.0, 0.25, 0.25)
    return E.EKF(m, H, ob["R"], x0, P0, bias=bias), ob


def test_zero_bias_model_is_the_plain_filter(truth_1):
    bias = _ZeroBias()
    f0, ob = _short_filter(truth_1, None)
    f1, _ = _short_filter(truth_1, bias)
    for t, y in list(zip(ob["t_obs"], ob["y_obs"]))[:20]:
        f0.step(t, y)
        f1.step(t, y)
    assert np.array_equal(f0.x, f1.x)
    assert bias.calls == 20


def test_badly_shaped_bias_is_refused(truth_1):
    f, ob = _short_filter(truth_1, _BadBias())
    with pytest.raises(ValueError, match="bias.forecast"):
        f.step(ob["t_obs"][0], ob["y_obs"][0])


# --- MSE of c(x), the metric Barrero reports ---------------------------------

def test_mse_c_by_hand():
    """MSE_c against values worked out by hand.

    Three nodes x = 0, 0.5, 1 with (a, b) = (1.3, -0.5) against (1.2, -0.4):
    errors 0.1 - 0.1 x = 0.1, 0.05, 0, so MSE = (0.01 + 0.0025) / 3.
    51 uniform nodes on [0, 1], same pair: mean(e^2) = da^2 + 2 da db mean(x)
    + db^2 mean(x^2), mean(x) = 1/2, mean(x^2) = 101/300, which with
    da = 0.1, db = -0.1 is 0.01 * 101/300.
    """
    assert E.mse_c(1.3, -0.5, 1.2, -0.4, [0.0, 0.5, 1.0]) == pytest.approx(
        0.0125 / 3, rel=1e-12)
    x51 = np.linspace(0.0, 1.0, 51)
    assert E.mse_c(1.3, -0.5, 1.2, -0.4, x51) == pytest.approx(
        0.01 * 101 / 300, rel=1e-12)
    # exact parameters give zero; the grid convention matters otherwise
    assert E.mse_c(1.2, -0.4, 1.2, -0.4, x51) == 0.0
    mics = [0.02, 0.12, 0.22, 0.34, 0.44, 0.54, 0.66, 0.76, 0.86, 0.98]
    assert E.mse_c(1.3, -0.5, 1.2, -0.4, mics) != pytest.approx(
        E.mse_c(1.3, -0.5, 1.2, -0.4, x51), rel=1e-3)


def test_mse_ab_is_victors_parameter_metric():
    """mse_ab is 0.5 (da^2 + db^2): (1.3, -0.5) against (1.2, -0.4) gives 0.01.
    Barrero's published 5.677e-4 comes from this formula, not from mse_c."""
    assert E.mse_ab(1.3, -0.5, 1.2, -0.4) == pytest.approx(0.01, rel=1e-12)
    assert E.mse_ab(1.2, -0.4, 1.2, -0.4) == 0.0
    # same pair, different metrics: 0.01 vs 0.01 * 101 / 300
    assert E.mse_ab(1.3, -0.5, 1.2, -0.4) != pytest.approx(
        E.mse_c(1.3, -0.5, 1.2, -0.4, np.linspace(0, 1, 51)))


# --- run_ekf.py --log-fields

# what a chunk held before --log-fields existed; the default must still write exactly this
CHUNK_KEYS = {"x_end", "P_end", "t_end", "t", "a", "b", "var_a", "var_b", "cov_ab",
              "innov_rms", "resid_rms", "bf_rms"}


def _run_ekf(monkeypatch, outdir, *extra):
    from parameter_ekf.runs import run_ekf
    monkeypatch.setattr(sys, "argv", ["run_ekf.py", "--t-stop", "0.3", "--chunk-t", "0.1",
                                      "--mach", "0.15", "--mach-filter", "0",
                                      "--report-times", "0.3", "--outdir", str(outdir), *extra])
    run_ekf.main()
    return np.load(outdir / "ab_history.npz")


def test_log_fields_off_by_default_and_changes_nothing(tmp_path, monkeypatch):
    """The default run writes no fields and the chunks it always wrote; logging the fields
    leaves every filter number bit-identical, and its last entry is the final analysis."""
    off = _run_ekf(monkeypatch, tmp_path / "off")
    on = _run_ekf(monkeypatch, tmp_path / "on", "--log-fields", "4",
                  "--truth-path", str(tmp_path / "off" / "truth.npz"))
    assert not (tmp_path / "off" / "fields.npz").exists()
    for f in sorted((tmp_path / "off" / "chunks").glob("ekf_chunk_*.npz")):
        assert set(np.load(f).files) == CHUNK_KEYS
    for k in off.files:
        assert np.array_equal(off[k], on[k]), k
    fl = np.load(tmp_path / "on" / "fields.npz")
    last = np.load(sorted((tmp_path / "on" / "chunks").glob("ekf_chunk_*.npz"))[-1])
    nx = fl["x"].size
    assert fl["t"][-1] == off["t"][-1]
    assert np.array_equal(fl["p"][-1], last["x_end"][:nx])
    assert np.array_equal(fl["u"][-1], last["x_end"][nx:2 * nx])
    # every 4th analysis plus the last
    n = off["t"].size
    assert fl["t"].size == n // 4 + (n % 4 != 0)


# --- runs/impedance_sensitivity.py

def test_impedance_map_is_the_solvers():
    """(d1, d0, n1, n0) -> z is the exact inverse of the solver's map, and the linear form agrees."""
    from parameter_ekf.runs import impedance_sensitivity as m
    theta = m.baseline_theta()
    cfg = m.config(theta)
    op = build_operator(cfg)
    assert np.allclose([op.d1, op.d0, op.n1, op.n0], theta[2:], rtol=0, atol=1e-14)
    z = m.z_from_dn(*theta[2:])
    assert np.allclose(m.Z_OF_DN @ theta[2:], [z[k] for k in m.Z_NAMES], rtol=0, atol=1e-14)
    assert np.allclose([z[k] for k in m.Z_NAMES], [cfg.z1p, cfg.z2p, cfg.z1u, cfg.z2u], rtol=0, atol=1e-14)


def test_impedance_unstable_outlet_filter_is_refused():
    from parameter_ekf.runs import impedance_sensitivity as m
    for j in (2, 3):                     # d1, d0
        theta = m.baseline_theta()
        theta[j] = 0.0
        with pytest.raises(ValueError, match="outlet filter unstable"):
            m.config(theta)


def test_impedance_time_step_pinned(monkeypatch):
    """A changed a moves dt through the CFL condition; the driver must keep the baseline's grid."""
    from parameter_ekf.runs import impedance_sensitivity as m
    from acoustic_solver.src.forcing_registry import record
    monkeypatch.setattr(m, "T", 0.5)
    theta = m.baseline_theta()
    forcing = record(m.FORCING, 0.5)
    tp = theta.copy()
    tp[0] *= 1.05
    assert build_operator(m.config(tp)).dt_cfl() != build_operator(m.config(theta)).dt_cfl()
    base, pert = m.mic_series(theta, theta, forcing), m.mic_series(tp, theta, forcing)
    assert np.array_equal(base["t_obs"], pert["t_obs"])
    assert not np.array_equal(base["y_true"], pert["y_true"])


def test_crlb_on_a_known_linear_model():
    """For y = S theta + noise the bound is sqrt(diag((S^T S / sigma^2)^-1)); a duplicated column
    is reported as rank-deficient, not inverted."""
    from parameter_ekf.runs import impedance_sensitivity as m
    rng = np.random.default_rng(3)
    S = rng.standard_normal((400, 3))
    theta, sigma = np.array([2.0, -0.5, 4.0]), 0.1
    r = m.crlb(S, sigma, theta, [0, 1, 2])
    expect = np.sqrt(np.diag(np.linalg.inv(S.T @ S / sigma ** 2)))
    assert np.allclose(r["crlb_abs"], expect, rtol=1e-10)
    assert np.allclose(r["crlb_pct"], 100 * expect / np.abs(theta), rtol=1e-10)
    assert r["rank"] == 3
    S[:, 2] = S[:, 0] * theta[0] / theta[2]           # column 2 carries no new information
    assert m.crlb(S, sigma, theta, [0, 1, 2])["rank"] == 2


# --- impedance in the state (ForecastModel params, run_ekf_impedance.py)

def test_two_parameter_run_reproduces_results_json(tmp_path, monkeypatch):
    """The default (a, b) filter is unchanged by the configurable parameter set: run_ekf.py
    --t-stop 5, every other setting at its default, gives the stored exact-model t = 5 result of results.json to a relative 1e-9."""
    import json
    from parameter_ekf.runs import run_ekf
    monkeypatch.setattr(sys, "argv", ["run_ekf.py", "--t-stop", "5", "--outdir", str(tmp_path)])
    run_ekf.main()
    new = json.loads((tmp_path / "report.json").read_text())
    doc = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))
    old = doc["filters"]["parameter_ekf/stage1_baseline/t5"]["files"]["report"]
    for k in ("a", "b", "sd_a", "sd_b", "mse_c", "mse_ab"):
        assert new["final"][k] == pytest.approx(old["final"][k], rel=1e-9), k
    assert len(new["table"]) == len(old["table"])
    for rn, ro in zip(new["table"], old["table"]):
        assert rn == pytest.approx(ro, rel=1e-9)


def test_impedance_parameters_map_onto_the_template(truth_1):
    cfg = _model(truth_1).template
    m6 = E.ForecastModel(cfg, _model(truth_1).forcing_fn, params=E.PARAMETERS)
    base = m6.base()
    c = m6.config(*[base[k] for k in E.PARAMETERS])
    assert np.allclose([c.z1p, c.z2p, c.z1u, c.z2u], [cfg.z1p, cfg.z2p, cfg.z1u, cfg.z2u],
                       rtol=0, atol=1e-13)
    # a parameter not estimated keeps the template's value exactly
    assert E.ForecastModel(cfg, None, params=("d1",)).config(base["d1"]).z2p == cfg.z2p
    for k in ("d1", "d0"):
        bad = dict(base, **{k: 0.0})
        with pytest.raises(ValueError, match="outlet filter unstable"):
            m6.operator(*[bad[p] for p in E.PARAMETERS])


def test_impedance_jacobian_columns(truth_1):
    """With the impedance in the state its columns of F are live, and the (a, b) columns agree
    with the two-parameter model's."""
    m2 = _model(truth_1)
    m6 = E.ForecastModel(m2.template, m2.forcing_fn, dt=m2.dt, params=E.PARAMETERS)
    rng = np.random.default_rng(5)
    q = 1e-2 * rng.standard_normal(m2.nq)
    base = m6.base()
    x2 = np.concatenate([q, [1.1, -0.3]])
    x6 = np.concatenate([q, [1.1, -0.3] + [base[k] for k in E.IMPEDANCE]])
    _, F2 = m2.interval(x2, 0.2, 0.05)
    _, F6 = m6.interval(x6, 0.2, 0.05)
    assert np.allclose(F6[:m2.nq, :m2.nq + 2], F2[:m2.nq, :m2.nq + 2], rtol=1e-6, atol=1e-12)
    for k in E.IMPEDANCE:
        assert np.max(np.abs(F6[:m6.nq, m6.index[k]])) > 0.0, k


def test_estimate_beyond_ab_needs_the_impedance_driver(tmp_path, monkeypatch):
    from parameter_ekf.runs import run_ekf
    monkeypatch.setattr(sys, "argv", ["run_ekf.py", "--t-stop", "0.2", "--estimate", "a,b,d1",
                                      "--outdir", str(tmp_path)])
    with pytest.raises(SystemExit, match="run_ekf_impedance.py"):
        run_ekf.main()


def test_unstable_outlet_filter_stops_the_run(tmp_path, monkeypatch):
    """A prior offset of 100 % puts d0 at zero: the first forecast raises, diverged.json records it."""
    import json
    from parameter_ekf.runs import run_ekf_impedance
    from parameter_ekf.runs import run_ekf
    monkeypatch.setattr(sys, "argv", ["run_ekf_impedance.py", "--t-stop", "0.2", "--estimate",
                                      "d1,d0,n1,n0", "--imp-offset", "1.0", "--outdir", str(tmp_path)])
    with pytest.raises(ValueError, match="outlet filter unstable"):
        run_ekf.main(impedance_prior=run_ekf_impedance.impedance_prior)
    d = json.loads((tmp_path / "diverged.json").read_text())
    assert d["theta"]["d0"] == 0.0 and "outlet filter unstable" in d["message"]
