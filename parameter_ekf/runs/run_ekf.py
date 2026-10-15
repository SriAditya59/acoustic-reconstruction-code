"""Stage 1: plain EKF for (a, b) on our own solver's data. Chunked and resumable.

    python parameter_ekf/runs/run_ekf.py --t-stop 5
    python parameter_ekf/runs/run_ekf.py --t-stop 5 --nx 41 --outdir results/parameter_ekf/ekf_nx41

Bias-aware runs (--bias-esn) go through bias_aware_ekf/runs/run_baekf.py, which takes the same
arguments and supplies the ESN; this file imports nothing from bias_aware_ekf.

The truth is generated on first use and saved to --truth-path; later runs
reuse it. Each chunk writes its (a, b) log plus the filter's x, P at the end,
so a killed run resumes from the last finished chunk. config.json pins the
settings a chunk directory was made with; resuming with different ones raises.

--log-fields STRIDE keeps the analysis p and u on the filter grid every STRIDE-th
analysis and at the last one, in fields.npz. Off (0) by default, and then nothing
it adds is computed or written.
"""

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig
from acoustic_solver.src.forcing_plotting import ForcingInterpolator
from parameter_ekf.src import ekf as E
from acoustic_solver.src.forcing_registry import (check as check_forcing, key_bandlimited, key_broadband,
                                             record as forcing_record)
from env.tools.provenance import git_state, write_provenance

# keys that change the filter's answer; anything else may differ on resume
FILTER_KEYS = ("nx", "assim_dt", "dt", "a0", "b0", "p0_state", "p0_a", "p0_b",
               "q_state", "q_param", "std_obs", "r_scale", "r_abs", "noise",
               "noise_seed", "noise_scaling", "n_mic", "convention",
               "chunk_t", "eps_fd", "mic_x", "mach_filter",
               "bias_esn")
# keys holding a path; stored relative to the repo root with forward slashes,
# so a results directory can move without breaking its resume check
PATH_KEYS = ("truth_path", "bias_esn")


def _rel(p):
    """p relative to the repo root, '/'-separated; absolute paths outside the
    repo are kept as they are. None stays None."""
    if p is None:
        return None
    q = Path(str(p).replace("\\", "/"))
    if q.is_absolute():
        if not q.is_relative_to(ROOT):
            return q.as_posix()
        q = q.relative_to(ROOT)
    return q.as_posix()


def truth_config(args):
    return MachConfig(nx=args.truth_nx, c_profile="linear", c_a=args.a_true,
                      c_b=args.b_true, mach=args.mach, outlet=args.outlet,
                      T=args.t_stop)


def mic_list(args):
    return [float(v) for v in args.mic_x.split(",")] if args.mic_x else None


def forcing_key(args):
    """Registry key of the truth's forcing (references/README.md)."""
    if args.forcing == "broadband":
        key = key_broadband(args.forcing_seed, args.t_ramp)
    elif args.forcing == "bandlimited":
        key = key_bandlimited(args.he_cut, args.forcing_seed, args.t_ramp)
    else:
        key = args.forcing
    check_forcing(key)
    return key


def make_or_load_truth(args, path):
    key = forcing_key(args)
    if path.exists():
        d = np.load(path, allow_pickle=False)
        truth = {k: d[k] for k in d.files}
        truth["dt"] = float(truth["dt"])
        truth["config"] = json.loads(str(truth["config_json"]))
        # truths from before the registry carry no key; they were all broadband
        stored = (str(d["forcing_key"]) if "forcing_key" in d.files
                  else key_broadband(args.forcing_seed, args.t_ramp))
        if stored != key:
            raise ValueError("truth at %s was made with forcing %s, this run asks for %s"
                             % (path, stored, key))
        truth["forcing_key"] = stored
        if truth["t"][-1] < args.t_stop - 1e-9:
            raise ValueError("truth at %s ends at t = %g, before --t-stop %g"
                             % (path, truth["t"][-1], args.t_stop))
        return truth, False
    cfg = truth_config(args)
    tg, sg = forcing_record(key, args.t_stop)
    # with explicit mics only those rows are kept; a T = 200 fine-grid field
    # would not fit in memory
    truth = E.generate_truth(cfg, tg, sg, save_x=mic_list(args))
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, t=truth["t"], x=truth["x"], p=truth["p"], u=truth["u"],
             dt=truth["dt"], forcing_t=truth["forcing_t"],
             forcing_s=truth["forcing_s"], forcing_key=key,
             config_json=json.dumps(truth["config"]))
    truth["forcing_key"] = key
    return truth, True


def check_config(chunkdir, settings):
    f = chunkdir / "config.json"
    if f.exists():
        old = json.loads(f.read_text())
        for k in PATH_KEYS:
            if k in old:
                old[k] = _rel(old[k])
        diff = {k: (old.get(k), settings[k]) for k in settings
                if old.get(k) != settings[k]}
        if diff:
            raise ValueError("%s was made with different settings %r; use a "
                             "new --outdir or delete it" % (chunkdir, diff))
    else:
        f.write_text(json.dumps(settings, indent=2))


def run(args, load_bias=None, check_bias=None, impedance_prior=None):
    """load_bias(args, H, obs, truth_config) -> (bias, info) and check_bias(bias) come
    from bias_aware_ekf/runs/run_baekf.py; without them --bias-esn is refused.
    impedance_prior(args, model, truth_config) -> {name: (prior, variance)} comes from
    parameter_ekf/runs/run_ekf_impedance.py; without it --estimate beyond a, b is refused."""
    git0, t_launch = git_state(), time.time()
    outdir = ROOT / args.outdir
    chunkdir = outdir / "chunks"
    for d in (chunkdir, outdir / "figures"):
        d.mkdir(parents=True, exist_ok=True)
    truth_path = (ROOT / args.truth_path if args.truth_path
                  else outdir / "truth.npz")

    t0 = time.time()
    truth, made = make_or_load_truth(args, truth_path)
    t_truth = time.time() - t0
    tcfg = truth["config"]
    a_true, b_true = tcfg["c_a"], tcfg["c_b"]

    obs = E.observations(truth, args.assim_dt, n_mic=args.n_mic,
                         convention=args.convention, std_obs=args.std_obs,
                         noise=args.noise, seed=args.noise_seed,
                         noise_scaling=args.noise_scaling, t_stop=args.t_stop,
                         mic_x=mic_list(args))
    # R is either relative to the noise level (--r-scale) or absolute (--r-abs);
    # the report carries both forms so each is traceable to the other
    if args.r_abs is not None:
        R = np.eye(obs["R"].shape[0]) * args.r_abs
        r_scale_equiv = args.r_abs / obs["sigma"] ** 2
    else:
        R = obs["R"] * args.r_scale
        r_scale_equiv = args.r_scale

    nx = args.nx or tcfg["nx"]
    # the filter's Mach defaults to the truth's; anything else is a deliberate
    # model error and shows in the report as mach_filter != truth mach
    mach_filter = tcfg["mach"] if args.mach_filter is None else args.mach_filter
    template = replace(MachConfig(**{k: tcfg[k] for k in tcfg
                                     if k in MachConfig.__dataclass_fields__}),
                       nx=nx, mach=mach_filter)
    forcing = ForcingInterpolator(truth["forcing_t"], truth["forcing_s"])
    params = tuple(args.estimate.split(","))
    extra = [k for k in params if k not in ("a", "b")]
    if extra and impedance_prior is None:
        raise SystemExit("--estimate %s: run parameter_ekf/runs/run_ekf_impedance.py with the same "
                         "arguments (it supplies the impedance priors)" % args.estimate)
    model = E.ForecastModel(template, forcing, dt=args.dt, params=params)
    H = E.observation_matrix(model.x_grid, obs["mic_x"], model.n)
    x0, P0 = E.initial_state(model, args.a0, args.b0, args.p0_state,
                             args.p0_a, args.p0_b,
                             extra=impedance_prior(args, model, tcfg) if extra else None)
    # the truth's own values of every parameter, for the report
    truth_theta = E.ForecastModel(replace(template, mach=tcfg["mach"]), forcing).base()
    bias = bias_info = None
    if args.bias_esn:
        if load_bias is None:
            raise SystemExit("--bias-esn: run bias_aware_ekf/runs/run_baekf.py with the same "
                             "arguments (it supplies the bias model)")
        bias, bias_info = load_bias(args, H, obs, tcfg)
    ekf = E.EKF(model, H, R, x0, P0, q_state=args.q_state,
                q_param=args.q_param, eps_fd=args.eps_fd, bias=bias)

    settings = {k: getattr(args, k) for k in FILTER_KEYS}
    settings["bias_esn"] = _rel(args.bias_esn)
    settings["truth_path"] = _rel(truth_path)
    if extra:
        settings.update(estimate=args.estimate, imp_offset=args.imp_offset)
    check_config(chunkdir, settings)

    t_obs, y_obs = obs["t_obs"], obs["y_obs"]
    chunk_of = np.floor((t_obs - 1e-9) / args.chunk_t).astype(int)
    n_chunks = int(chunk_of.max()) + 1

    start = 0
    for i in range(n_chunks):
        f = chunkdir / ("ekf_chunk_%04d.npz" % i)
        if not f.exists():
            break
        d = np.load(f)
        ekf.x, ekf.P, ekf.t = d["x_end"].copy(), d["P_end"].copy(), float(d["t_end"])
        if bias is not None:
            bias.set_state(d)
        start = i + 1
    if start:
        print("resuming after chunk %d, t = %.4f" % (start - 1, ekf.t))

    t_loop0 = time.time()
    nx_f = model.nx
    for ichunk in range(start, n_chunks):
        log = {k: [] for k in ("t", "a", "b", "var_a", "var_b", "cov_ab",
                               "innov_rms", "resid_rms", "bf_rms")
               + tuple("%s_%s" % (w, k) for k in extra for w in ("theta", "var"))}
        fields = {k: [] for k in ("field_t", "field_p", "field_u")}
        for k in np.flatnonzero(chunk_of == ichunk):
            try:
                innov = ekf.step(float(t_obs[k]), y_obs[k])
            except ValueError as exc:
                # the divergences the model detects: an analysis drove c(x) through
                # zero, or the outlet filter unstable. Leave a record, then fail.
                if "c(x) must be positive" not in str(exc) and "outlet filter unstable" not in str(exc):
                    raise
                a, b = ekf.ab
                (outdir / "diverged.json").write_text(json.dumps(dict(
                    message=str(exc), t_failed_forecast_to=float(t_obs[k]),
                    t_last_analysis=float(ekf.t), a=float(a), b=float(b),
                    min_c=float(min(a, a + b * model.x_grid[-1])),
                    chunk=ichunk, partial_chunk_log=log,
                    a_true=a_true, b_true=b_true,
                    **(dict(theta=ekf.theta, theta_true={k: truth_theta[k] for k in params})
                       if extra else {})), indent=2))
                resumed = start > 0 and (outdir / "PROVENANCE.json").exists()
                write_provenance(outdir, sys.argv, t_start=t_launch, git=git0,
                                 extra=dict(forcing_key=truth["forcing_key"], prior=dict(a0=args.a0, b0=args.b0),
                                    resumed_from_chunk=start, diverged=True),
                                 name="PROVENANCE_resume.json" if resumed else "PROVENANCE.json")
                raise
            a, b = ekf.ab
            C = ekf.ab_cov
            log["t"].append(ekf.t)
            log["a"].append(a)
            log["b"].append(b)
            log["var_a"].append(C[0, 0])
            log["var_b"].append(C[1, 1])
            log["cov_ab"].append(C[0, 1])
            log["innov_rms"].append(float(np.sqrt(np.mean(innov ** 2))))
            log["bf_rms"].append(0.0 if bias is None else
                                 float(np.sqrt(np.mean(bias.get_bias() ** 2))))
            for name in extra:
                log["theta_" + name].append(ekf.theta[name])
                log["var_" + name].append(ekf.theta_var[name])
            # analysis fit against the clean signal
            log["resid_rms"].append(float(np.sqrt(np.mean(
                (H @ ekf.x - obs["y_true"][k]) ** 2))))
            if args.log_fields and ((k + 1) % args.log_fields == 0 or k == t_obs.size - 1):
                fields["field_t"].append(ekf.t)
                fields["field_p"].append(ekf.x[:nx_f].copy())
                fields["field_u"].append(ekf.x[nx_f:2 * nx_f].copy())
        np.savez(chunkdir / ("ekf_chunk_%04d.npz" % ichunk),
                 x_end=ekf.x, P_end=ekf.P, t_end=ekf.t,
                 **({} if bias is None else bias.get_state()),
                 **{k: np.array(v) for k, v in log.items()},
                 **({k: np.array(v) for k, v in fields.items()} if args.log_fields else {}))
        print("chunk %d/%d  t = %.3f  a = %.5f  b = %.5f"
              % (ichunk + 1, n_chunks, ekf.t, *ekf.ab), flush=True)
    t_loop = time.time() - t_loop0

    hist = {k: [] for k in ("t", "a", "b", "var_a", "var_b", "cov_ab",
                            "innov_rms", "resid_rms", "bf_rms")
            + tuple("%s_%s" % (w, k) for k in extra for w in ("theta", "var"))}
    for i in range(n_chunks):
        d = np.load(chunkdir / ("ekf_chunk_%04d.npz" % i))
        for k in hist:
            # chunks from before the bias slot have no bf_rms; they ran without
            # a bias model, for which the log records 0.0
            if k == "bf_rms" and k not in d.files and bias is None:
                hist[k].append(np.zeros_like(d["t"]))
            else:
                hist[k].append(d[k])
    hist = {k: np.concatenate(v) for k, v in hist.items()}
    np.savez(outdir / "ab_history.npz", **hist)
    if args.log_fields:
        # chunks written before a resume with --log-fields have no fields; the
        # file's own t says which analyses it holds
        ch = [np.load(chunkdir / ("ekf_chunk_%04d.npz" % i)) for i in range(n_chunks)]
        ch = [d for d in ch if "field_t" in d.files and d["field_t"].size]
        np.savez(outdir / "fields.npz", x=model.x_grid, stride=args.log_fields,
                 t=np.concatenate([d["field_t"] for d in ch]),
                 p=np.concatenate([d["field_p"] for d in ch]),
                 u=np.concatenate([d["field_u"] for d in ch]))

    def at(tq):
        i = int(np.argmin(np.abs(hist["t"] - tq)))
        a, b = hist["a"][i], hist["b"][i]
        # MSE of c(x): on the filter's nx nodes over [0, L], and on the mics
        mse = E.mse_c(a, b, a_true, b_true, model.x_grid)
        mse_m = E.mse_c(a, b, a_true, b_true, obs["mic_x"])
        sd_a, sd_b = np.sqrt(hist["var_a"][i]), np.sqrt(hist["var_b"][i])
        # innovation over the unit of time ending here, for comparison with sigma_obs
        w = (hist["t"] > hist["t"][i] - 1.0) & (hist["t"] <= hist["t"][i])
        return dict(t=float(hist["t"][i]), a=float(a), b=float(b),
                    sd_a=float(sd_a), sd_b=float(sd_b),
                    a_err_pct=float(100 * (a - a_true) / abs(a_true)),
                    b_err_pct=float(100 * (b - b_true) / abs(b_true)),
                    # a parameter held fixed has no spread
                    a_err_sigma=float((a - a_true) / sd_a) if sd_a > 0 else None,
                    b_err_sigma=float((b - b_true) / sd_b) if sd_b > 0 else None,
                    mse_c=mse, rms_c=float(np.sqrt(mse)),
                    # Victor's section 6.3 "MSE_c" is this parameter MSE
                    mse_ab=E.mse_ab(a, b, a_true, b_true),
                    mse_c_mics=mse_m, rms_c_mics=float(np.sqrt(mse_m)),
                    innov_rms_window=float(np.sqrt(np.mean(hist["innov_rms"][w] ** 2))))

    times = [float(s) for s in args.report_times.split(",")
             if float(s) <= hist["t"][-1] + 1e-9]
    op0 = model.operator(*x0[model.nq:])
    report = dict(
        forcing_key=truth["forcing_key"], prior=dict(a0=args.a0, b0=args.b0),
        truth=dict(path=_rel(truth_path), generated_now=made, a=a_true, b=b_true,
                   nx=tcfg["nx"], mach=tcfg["mach"], outlet=tcfg["outlet"],
                   dt=truth["dt"], t_end=float(truth["t"][-1])),
        filter=dict(settings, nx=nx, mach=mach_filter, interval=obs["interval"],
                    dt_at_prior=(args.dt or float(model.substeps(op0, obs["interval"])[1])),
                    n_updates=int(hist["t"].size), mic_x=obs["mic_x"].tolist(),
                    sigma_obs=obs["sigma"], R_diag=float(R[0, 0]),
                    r_scale_equivalent=float(r_scale_equiv),
                    mse_c_grid=dict(nx=int(model.x_grid.size),
                                    x0=float(model.x_grid[0]),
                                    x1=float(model.x_grid[-1]))),
        table=[at(tq) for tq in times],
        final=at(hist["t"][-1]),
        innov_rms_last_unit=float(np.mean(hist["innov_rms"][hist["t"] > hist["t"][-1] - 1])),
        resid_rms_last_unit=float(np.mean(hist["resid_rms"][hist["t"] > hist["t"][-1] - 1])),
        bias=(None if bias is None else dict(
            bias_info, esn=_rel(args.bias_esn), steps=bias.steps,
            max_abs_bf=bias.max_abs_bf, max_abs_J=bias.max_abs_J,
            bf_rms_last_unit=float(np.sqrt(np.mean(
                hist["bf_rms"][hist["t"] > hist["t"][-1] - 1] ** 2))))),
        resumed_from_chunk=start,
        seconds=dict(truth=t_truth, loop=t_loop))
    if extra:
        def theta_at(i):
            out = {}
            for k in extra:
                v, sd, tv = hist["theta_" + k][i], np.sqrt(hist["var_" + k][i]), truth_theta[k]
                out[k] = dict(value=float(v), true=float(tv), err_pct=float(100 * (v - tv) / abs(tv)),
                              sd=float(sd), err_sigma=float((v - tv) / sd) if sd > 0 else None)
            return out
        report["impedance"] = dict(
            estimated=list(params), prior={k: dict(value=float(x0[model.index[k]]),
                                                   variance=float(P0[model.index[k], model.index[k]]))
                                           for k in extra},
            final=theta_at(-1),
            table={"%g" % tq: theta_at(int(np.argmin(np.abs(hist["t"] - tq)))) for tq in times})
    (outdir / args.report).write_text(json.dumps(report, indent=2))
    # a resume keeps the record of the run that made the chunks
    resumed = start > 0 and (outdir / "PROVENANCE.json").exists()
    write_provenance(outdir, sys.argv, t_start=t_launch, git=git0,
                     extra=dict(forcing_key=truth["forcing_key"], prior=dict(a0=args.a0, b0=args.b0),
                                    resumed_from_chunk=start),
                     name="PROVENANCE_resume.json" if resumed else "PROVENANCE.json")
    if bias is not None:
        check_bias(bias)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(7, 5.5), sharex=True)
    for axi, key, true, name in ((ax[0], "a", a_true, "a"),
                                 (ax[1], "b", b_true, "b")):
        v, sd = hist[key], np.sqrt(hist["var_" + key])
        axi.fill_between(hist["t"], v - 2 * sd, v + 2 * sd, color="C0",
                         alpha=0.2, lw=0, label="±2σ")
        axi.plot(hist["t"], v, color="C0", lw=1.0, label="EKF estimate")
        axi.axhline(true, color="k", ls="--", lw=0.9, label="truth %g" % true)
        axi.set_ylabel(name)
        axi.legend(loc="best", fontsize=8)
    ax[1].set_xlabel("t")
    ax[0].set_title("Stage 1 EKF, nx = %d, update every %.3g, prior (%g, %g)"
                    % (nx, obs["interval"], args.a0, args.b0), fontsize=9)
    ax[0].set_ylim(min(args.a0, a_true) - 0.3, max(args.a0, a_true) + 0.3)
    ax[1].set_ylim(min(args.b0, b_true) - 0.4, max(args.b0, b_true) + 0.4)
    fig.tight_layout()
    fig.savefig(outdir / "figures" / args.figure, dpi=140)
    print(json.dumps(report, indent=2))


def main(load_bias=None, check_bias=None, impedance_prior=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_argument_group("truth")
    g.add_argument("--truth-path", dest="truth_path", default=None,
                   help="npz; generated there if missing (default outdir/truth.npz)")
    g.add_argument("--a-true", dest="a_true", type=float, default=1.2)
    g.add_argument("--b-true", dest="b_true", type=float, default=-0.4)
    g.add_argument("--mach", type=float, default=0.0)
    g.add_argument("--truth-nx", dest="truth_nx", type=int, default=51)
    g.add_argument("--outlet", default="impedance", choices=["impedance", "anechoic"])
    g.add_argument("--t-ramp", dest="t_ramp", type=float, default=0.2)
    g.add_argument("--forcing-seed", dest="forcing_seed", type=int, default=2026)
    g.add_argument("--forcing", default="broadband",
                   choices=["broadband", "bandlimited", "victor_wave600"],
                   help="broadband: generated, key bb_s<seed>_r<t-ramp>; bandlimited: the "
                        "bandwidth-sweep family bw_he<he-cut>_s<seed>_r<t-ramp>; "
                        "victor_wave600: his record")
    g.add_argument("--he-cut", dest="he_cut", type=float, default=None,
                   help="low-pass cut-off (Helmholtz number) of --forcing bandlimited")

    g = p.add_argument_group("observations")
    g.add_argument("--n-mic", dest="n_mic", type=int, default=10)
    g.add_argument("--convention", default="baekf", choices=["baekf", "thesis"])
    g.add_argument("--mic-x", dest="mic_x", default=None,
                   help="comma-separated mic positions on truth nodes; overrides --convention")
    g.add_argument("--std-obs", dest="std_obs", type=float, default=0.02,
                   help="noise std as a fraction of max|y|")
    g.add_argument("--no-noise", dest="noise", action="store_false")
    g.add_argument("--noise-seed", dest="noise_seed", type=int, default=0)
    g.add_argument("--noise-scaling", dest="noise_scaling", default="global",
                   choices=["global", "per_channel"])
    gr = g.add_mutually_exclusive_group()
    gr.add_argument("--r-scale", dest="r_scale", type=float, default=None,
                    help="R = r_scale * (std_obs max|y|)^2 I (default 1)")
    gr.add_argument("--r-abs", dest="r_abs", type=float, default=None,
                    help="R = r_abs * I, absolute; e.g. Victor's 5e-4")

    g = p.add_argument_group("filter")
    g.add_argument("--nx", type=int, default=None, help="filter grid (default: truth grid)")
    g.add_argument("--bias-esn", dest="bias_esn", default=None,
                   help="trained ESN (.npz from train_bias_esn.py); only through run_baekf.py")
    g.add_argument("--estimate", default="a,b",
                   help="parameters in the state, comma-separated from a, b, d1, d0, n1, n0; "
                        "beyond a, b only through run_ekf_impedance.py")
    g.add_argument("--imp-offset", dest="imp_offset", type=float, default=None,
                   help="relative prior offset of the impedance coefficients (run_ekf_impedance.py)")
    g.add_argument("--allow-esn-mach-mismatch", dest="allow_esn_mach_mismatch",
                   action="store_true",
                   help="use an ESN trained for another truth M; recorded in the report")
    g.add_argument("--mach-filter", dest="mach_filter", type=float, default=None,
                   help="Mach number the filter assumes (default: the truth's)")
    g.add_argument("--assim-dt", dest="assim_dt", type=float, default=0.01)
    g.add_argument("--dt", type=float, default=None,
                   help="fixed RK4 step; default from the CFL of the current c")
    g.add_argument("--a0", type=float, default=1.0)
    g.add_argument("--b0", type=float, default=0.0)
    g.add_argument("--p0-state", dest="p0_state", type=float, default=0.0)
    g.add_argument("--p0-a", dest="p0_a", type=float, default=0.25)
    g.add_argument("--p0-b", dest="p0_b", type=float, default=0.25)
    g.add_argument("--q-state", dest="q_state", type=float, default=0.0,
                   help="state process-noise variance per unit time")
    g.add_argument("--q-param", dest="q_param", type=float, default=0.0,
                   help="(a, b) random-walk variance per unit time; 0 = constants")
    g.add_argument("--eps-fd", dest="eps_fd", type=float, default=1e-6)

    g = p.add_argument_group("run")
    g.add_argument("--t-stop", dest="t_stop", type=float, default=5.0)
    g.add_argument("--chunk-t", dest="chunk_t", type=float, default=1.0)
    g.add_argument("--outdir", default="results/parameter_ekf/stage1_baseline/t5")
    g.add_argument("--report", default="report.json")
    g.add_argument("--figure", default="ab.png")
    g.add_argument("--report-times", dest="report_times", default="1,2,3,5")
    g.add_argument("--log-fields", dest="log_fields", type=int, default=0,
                   help="keep the analysis p, u every STRIDE-th analysis and the last, "
                        "in fields.npz (0: off)")
    args = p.parse_args()
    # r_scale keeps its old default (1) unless R is absolute, so configs of
    # earlier runs still match on resume
    if args.r_abs is None and args.r_scale is None:
        args.r_scale = 1.0
    if (args.forcing == "bandlimited") != (args.he_cut is not None):
        p.error("--he-cut goes with --forcing bandlimited, and only with it")
    run(args, load_bias, check_bias, impedance_prior)


if __name__ == "__main__":
    main()
