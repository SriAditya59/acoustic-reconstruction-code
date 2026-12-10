"""Train the ESN bias model for a truth-M / filter-M = 0 mismatch.

    python bias_aware_ekf/runs/train_bias_esn.py --mach 0.1,0.2,0.3

Training data never touches the test case. Each training duct has its own
c(x) = a + b x (none is the test's 1.2 - 0.4x), its own forcing seed and its
own noise seed. On each, the filter the test will use (51 points, M = 0,
same mics, same update interval) runs with (a, b) fixed at that duct's true
values, so every mismatch it sees comes from the missing mean flow. At each
analysis it records the model's forecast at the mics, y_model, and the
observation; the target is y_obs - y_model.

Hyperparameters (rho, sigma_in, tikh) are picked in closed loop: each
candidate readout, fitted on the training ducts, runs inside the bias-on
filter on a held-out duct from the test's prior, and the lowest innovation
RMS over the last time units wins.
Writes <outdir>/esn_M<M>.npz and a JSON summary. The mic positions are
stored in the .npz (mic_x); run_ekf.py refuses an ESN whose mics differ from
the run's. --convention thesis trains on the mic set of Barrero's eq. 6.10.
"""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from env.tools.provenance import git_state, write_provenance

# the default mic set: --convention baekf on the 51-point grid. Every ESN
# trained before mic_x was stored in the .npz used exactly this set.
MICS = (0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1.0)
MICS_THESIS = (0.02, 0.12, 0.22, 0.34, 0.44, 0.54, 0.66, 0.76, 0.86, 0.98)
# (a, b, seed); seed sets both forcing and noise. Test: (1.2, -0.4), seeds 2026 / 0.
# --n-train N takes the first N. 4: the original set; 12 and 20 add ducts
# spread over the prior range. None is the test duct or the validation duct.
DUCTS = ((1.0, 0.0, 101), (1.1, -0.2, 102), (1.3, -0.6, 103), (1.4, -0.3, 104),
         (0.9, 0.1, 201), (1.05, -0.35, 202), (1.25, -0.15, 203), (1.35, -0.7, 204),
         (1.2, -0.55, 205), (1.5, -0.5, 206), (0.95, -0.1, 207), (1.3, -0.25, 208),
         (1.0, -0.4, 209), (1.45, -0.15, 210), (0.85, -0.05, 211), (1.1, -0.5, 212),
         (1.35, -0.45, 213), (1.25, -0.65, 214), (1.05, 0.05, 215), (1.4, -0.55, 216))
VAL = ((1.15, -0.5, 105),)


def duct_forcing(args, seed):
    """A training duct's forcing, by registry key: its own broadband seed, the same seed
    low-passed at --he-cut (the bandwidth sweep), or Barrero's record, shared by every duct
    (each keeps its own c(x) and noise seed)."""
    from acoustic_solver.src.forcing_registry import key_bandlimited, key_broadband, record
    if args["forcing"] == "victor_wave600":
        key = "victor_wave600"
    elif args["forcing"] == "bandlimited":
        key = key_bandlimited(args["he_cut"], seed, 0.2)
    else:
        key = key_broadband(seed, 0.2)
    tg, sg = record(key, args["t_train"])
    return tg, sg, key


def make_case(job):
    """One training duct: truth, then the fixed-parameter M = 0 filter."""
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig
    from acoustic_solver.src.forcing_plotting import ForcingInterpolator
    from parameter_ekf.src import ekf as E

    mach, (a, b, seed), args, path = job
    if Path(path).exists():
        return path
    cfg = MachConfig(nx=args["truth_nx"], c_profile="linear", c_a=a, c_b=b,
                     mach=mach, outlet="impedance", T=args["t_train"])
    tg, sg, key = duct_forcing(args, seed)
    mics = args["mics"]
    truth = E.generate_truth(cfg, tg, sg, save_x=mics)
    obs = E.observations(truth, args["assim_dt"], std_obs=args["std_obs"],
                         noise=True, seed=seed, mic_x=mics)

    model = E.ForecastModel(replace(cfg, nx=args["nx"], mach=0.0),
                            ForcingInterpolator(tg, sg))
    H = E.observation_matrix(model.x_grid, obs["mic_x"], model.n)
    # zero prior variance on (a, b): they stay at the duct's true values
    x0, P0 = E.initial_state(model, a, b, 0.0, 0.0, 0.0)
    f = E.EKF(model, H, obs["R"], x0, P0)
    y_model = np.empty_like(obs["y_obs"])
    for k, (t, y) in enumerate(zip(obs["t_obs"], obs["y_obs"])):
        f.forecast(t)
        y_model[k] = H @ f.x
        f.update(y)
    if f.ab != (a, b):
        raise RuntimeError("parameters moved to %r in a fixed-parameter run" % (f.ab,))
    np.savez(path, t=obs["t_obs"], y_model=y_model, y_obs=obs["y_obs"],
             y_true=obs["y_true"], sigma=obs["sigma"], a=a, b=b, seed=seed,
             mach=mach, mic_x=np.array(mics), truth_nx=args["truth_nx"], forcing_key=key)
    return path


def closed_loop(job):
    """The bias-on filter on a held-out duct, parameters free from the test prior.

    Returns the innovation RMS over the last `tail` time units against the
    noise sigma, and where (a, b) ended. A candidate that drives c(x) through
    zero is recorded as diverged with the solver's message; that ValueError is
    the only thing caught, and only here, where diverging is a result.
    """
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig
    from acoustic_solver.src.forcing_plotting import ForcingInterpolator
    from bias_aware_ekf.src.bias_esn import ESN, ESNBias
    from parameter_ekf.src import ekf as E

    esn_path, data_path, args, prior = job
    d = np.load(data_path)
    a, b, seed, mach = float(d["a"]), float(d["b"]), int(d["seed"]), float(d["mach"])
    t_obs, y_obs, sigma = d["t"], d["y_obs"], float(d["sigma"])
    keep = t_obs <= args["t_closed"] + 1e-9
    cfg = MachConfig(nx=args["nx"], c_profile="linear", c_a=a, c_b=b, mach=0.0,
                     outlet="impedance", T=args["t_train"])
    tg, sg, _ = duct_forcing(args, seed)
    model = E.ForecastModel(cfg, ForcingInterpolator(tg, sg))
    mics = args["mics"]
    H = E.observation_matrix(model.x_grid, mics, model.n)
    x0, P0 = E.initial_state(model, prior[0], prior[1], 0.0, prior[2], prior[2])
    bias = None if esn_path is None else ESNBias(ESN.from_npz(esn_path))
    f = E.EKF(model, H, np.eye(len(mics)) * sigma ** 2, x0, P0, bias=bias)
    innov = []
    try:
        for t, y in zip(t_obs[keep], y_obs[keep]):
            innov.append(f.step(float(t), y))
    except ValueError as exc:
        if "c(x) must be positive" not in str(exc):
            raise
        return dict(esn=esn_path, diverged=str(exc), t_fail=float(f.t))
    innov = np.array(innov)
    tail = t_obs[keep] > args["t_closed"] - args["tail"]
    return dict(esn=esn_path, diverged=None,
                innov_ratio=float(np.sqrt(np.mean(innov[tail] ** 2)) / sigma),
                a_err_pct=float(100 * (f.ab[0] - a) / abs(a)),
                b_err_pct=float(100 * (f.ab[1] - b) / abs(b)),
                max_abs_bf=None if bias is None else bias.max_abs_bf,
                max_abs_J=None if bias is None else bias.max_abs_J)


def repo_path(p):
    """p relative to the repository root, '/'-separated, for the JSON summary."""
    p = Path(p).resolve()
    return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()


def train_one(mach, paths_train, paths_val, args, outdir, train_cases):
    from bias_aware_ekf.src.bias_esn import ESN, ESNConfig, ridge

    def load(paths):
        d = [np.load(p) for p in paths]
        return ([x["y_model"] for x in d], [x["y_obs"] - x["y_model"] for x in d],
                [float(x["sigma"]) for x in d])

    U_tr, Y_tr, _ = load(paths_train)
    U_va, Y_va, sig_va = load(paths_val)
    U_all = np.vstack(U_tr)
    mu, scale = U_all.mean(axis=0), U_all.std(axis=0)

    var_va = float(np.mean(np.vstack(Y_va) ** 2))
    noise_floor = float(np.mean(np.square(sig_va))) / var_va

    # every candidate's readout is fitted on the training ducts only, then run
    # inside the bias-on filter on the held-out duct. Teacher-forced one-step
    # error is recorded but does not choose: it favours near-zero ridge and
    # huge readouts whose J ~ 1e3 blows up once the loop is closed.
    base = ESNConfig(n_units=args["n_units"], n_wash=args["n_wash"])
    cand_dir = outdir / ("candidates_M%g" % mach)
    cand_dir.mkdir(parents=True, exist_ok=True)
    grid, jobs = [], []
    for rho in args["rho"]:
        for s_in in args["sigma_in"]:
            cfg = replace(base, rho=rho, sigma_in=s_in)
            esn = ESN(U_tr[0].shape[1], Y_tr[0].shape[1], cfg, mu, scale)
            A_tr, T_tr = esn.design(U_tr, Y_tr)
            A_va, T_va = esn.design(U_va, Y_va)
            for tikh in args["tikh"]:
                esn.W_out = ridge(A_tr, T_tr, tikh)
                esn.cfg = replace(cfg, tikh=tikh)
                nmse = float(np.mean((A_va @ esn.W_out - T_va) ** 2) / np.mean(T_va ** 2))
                p = cand_dir / ("rho%g_sin%g_tikh%g.npz" % (rho, s_in, tikh))
                esn.to_npz(p, mach=mach, mic_x=np.array(args["mics"]), forcing=args["forcing"])
                grid.append(dict(rho=rho, sigma_in=s_in, tikh=tikh,
                                 teacher_forced_val_nmse=nmse, esn=repo_path(p)))
                jobs.append((str(p), paths_val[0], args, args["prior"]))
    jobs.append((None, paths_val[0], args, args["prior"]))      # bias off, reference
    with ProcessPoolExecutor(max_workers=args["workers"]) as ex:
        results = list(ex.map(closed_loop, jobs))
    baseline = results.pop()
    for g, r in zip(grid, results):
        g.update({k: v for k, v in r.items() if k != "esn"})

    ok = [g for g in grid if g["diverged"] is None]
    if not ok:
        raise RuntimeError("every candidate diverged in closed loop at M = %g" % mach)
    best = min(ok, key=lambda g: g["innov_ratio"])

    esn = ESN.from_npz(ROOT / best["esn"])
    cfg = esn.cfg
    out = outdir / ("esn_M%g.npz" % mach)
    esn.to_npz(out, mach=mach, mic_x=np.array(args["mics"]), forcing=args["forcing"])
    A, T = esn.design(U_tr, Y_tr)
    fit_nmse = float(np.mean((A @ esn.W_out - T) ** 2) / np.mean(T ** 2))
    summary = dict(mach=mach, best=best, closed_loop_bias_off=baseline,
                   n_diverged=len(grid) - len(ok), n_candidates=len(grid),
                   fit_nmse_train=fit_nmse,
                   val_noise_floor_nmse=noise_floor,
                   val_bias_rms=float(np.sqrt(var_va)),
                   val_sigma_obs=float(np.mean(sig_va)),
                   train_cases=[list(c) for c in train_cases], val_cases=[list(c) for c in VAL],
                   mic_x=list(args["mics"]), truth_nx=args["truth_nx"], forcing=args["forcing"],
                   mu=mu.tolist(), scale=scale.tolist(), config=cfg.__dict__,
                   grid=grid, path=repo_path(out))
    (outdir / ("esn_M%g.json" % mach)).write_text(json.dumps(summary, indent=2))
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--mach", default="0.1,0.2,0.3")
    p.add_argument("--t-train", dest="t_train", type=float, default=20.0)
    p.add_argument("--truth-nx", dest="truth_nx", type=int, default=201)
    p.add_argument("--nx", type=int, default=51)
    p.add_argument("--assim-dt", dest="assim_dt", type=float, default=0.01)
    p.add_argument("--std-obs", dest="std_obs", type=float, default=0.02)
    p.add_argument("--forcing", default="broadband", choices=["broadband", "bandlimited", "victor_wave600"],
                   help="training ducts: own broadband seed each, the same low-passed at --he-cut, "
                        "or Victor's record for all")
    p.add_argument("--he-cut", dest="he_cut", type=float, default=None,
                   help="cut-off of --forcing bandlimited (a bandwidth-sweep value)")
    p.add_argument("--convention", default="baekf", choices=["baekf", "thesis"],
                   help="mic set on the 51-point grid; thesis = Victor's eq. 6.10")
    p.add_argument("--mic-x", dest="mic_x", default=None,
                   help="comma-separated mic positions; overrides --convention")
    p.add_argument("--n-units", dest="n_units", type=int, default=200)
    p.add_argument("--n-wash", dest="n_wash", type=int, default=50)
    p.add_argument("--rho", default="0.5,0.9,0.99")
    p.add_argument("--sigma-in", dest="sigma_in", default="1e-4,1e-3,1e-2,1e-1")
    p.add_argument("--tikh", default="1e-12,1e-9,1e-6,1e-4,1e-2,1")
    p.add_argument("--t-closed", dest="t_closed", type=float, default=10.0,
                   help="closed-loop validation horizon on the held-out duct")
    p.add_argument("--tail", type=float, default=5.0,
                   help="innovation ratio is taken over the last `tail` time units")
    p.add_argument("--prior", default="1.0,0.0,0.25",
                   help="a0,b0,P0 for the closed-loop validation (the test's)")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--outdir", default="results/bias_aware_ekf/bias_esn_training/n4")
    p.add_argument("--n-train", dest="n_train", type=int, default=4,
                   help="training ducts, the first N of DUCTS")
    p.add_argument("--data-dir", dest="data_dir", default="results/bias_aware_ekf/bias_esn_training/data",
                   help="cache of per-duct training data, shared between runs")
    a = p.parse_args()
    if (a.forcing == "bandlimited") != (a.he_cut is not None):
        p.error("--he-cut goes with --forcing bandlimited, and only with it")
    git0 = git_state()
    args = dict(vars(a))
    for k in ("rho", "sigma_in", "tikh", "prior"):
        args[k] = [float(v) for v in args[k].split(",")]
    args["mics"] = (tuple(float(v) for v in a.mic_x.split(",")) if a.mic_x
                    else MICS_THESIS if a.convention == "thesis" else MICS)
    machs = [float(v) for v in a.mach.split(",")]
    outdir = ROOT / a.outdir
    data_dir = ROOT / a.data_dir
    data_dir.mkdir(parents=True, exist_ok=True)
    outdir.mkdir(parents=True, exist_ok=True)
    if not 1 <= a.n_train <= len(DUCTS):
        raise ValueError("--n-train must be 1..%d" % len(DUCTS))
    train = DUCTS[:a.n_train]

    # the default mics and truth grid keep the original cache names
    tag = "" if args["mics"] == MICS else (
        "_mthesis" if args["mics"] == MICS_THESIS else
        "_m" + "-".join("%g" % v for v in args["mics"]))
    tag += "" if a.truth_nx == 201 else "_nx%d" % a.truth_nx
    tag += {"broadband": "", "victor_wave600": "_fvictor"}.get(a.forcing, "_fbw%g" % (a.he_cut or 0))

    def path(m, c):
        return str(data_dir / ("M%g_a%g_b%g_s%d_T%g%s.npz"
                               % (m, c[0], c[1], c[2], a.t_train, tag)))

    jobs = [(m, c, args, path(m, c)) for m in machs for c in train + VAL]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for done in ex.map(make_case, jobs):
            print("data", done, flush=True)
    t_data = time.time() - t0

    for m in machs:
        s = train_one(m, [path(m, c) for c in train], [path(m, c) for c in VAL],
                      args, outdir, train)
        print(json.dumps({k: s[k] for k in ("mach", "best", "closed_loop_bias_off",
                                            "n_diverged", "n_candidates",
                                            "fit_nmse_train", "val_bias_rms",
                                            "val_sigma_obs")}), flush=True)
    print("data generation %.0f s, total %.0f s" % (t_data, time.time() - t0))
    write_provenance(outdir, sys.argv, t_start=t0, git=git0)


if __name__ == "__main__":
    main()
