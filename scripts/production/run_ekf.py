"""Stage 1: plain EKF for (a, b) on our own solver's data. Chunked and resumable.

    python scripts/production/run_ekf.py --t-stop 5
    python scripts/production/run_ekf.py --t-stop 5 --nx 41 --outdir results/ekf_nx41

The truth is generated on first use and saved to --truth-path; later runs
reuse it. Each chunk writes its (a, b) log plus the filter's x, P at the end,
so a killed run resumes from the last finished chunk. config.json pins the
settings a chunk directory was made with; resuming with different ones raises.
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

from src.acoustic_solver_variable_c_mach import MachConfig
from src.forcing_plotting import ForcingInterpolator
from src import ekf as E
from src.bias_esn import ESN, ESNBias

# keys that change the filter's answer; anything else may differ on resume
FILTER_KEYS = ("nx", "assim_dt", "dt", "a0", "b0", "p0_state", "p0_a", "p0_b",
               "q_state", "q_param", "std_obs", "r_scale", "noise",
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
        try:
            q = q.relative_to(ROOT)
        except ValueError:
            return q.as_posix()
    return q.as_posix()


def truth_config(args):
    return MachConfig(nx=args.truth_nx, c_profile="linear", c_a=args.a_true,
                      c_b=args.b_true, mach=args.mach, outlet=args.outlet,
                      T=args.t_stop)


def mic_list(args):
    return [float(v) for v in args.mic_x.split(",")] if args.mic_x else None


def make_or_load_truth(args, path):
    if path.exists():
        d = np.load(path, allow_pickle=False)
        truth = {k: d[k] for k in d.files}
        truth["dt"] = float(truth["dt"])
        truth["config"] = json.loads(str(truth["config_json"]))
        if truth["t"][-1] < args.t_stop - 1e-9:
            raise ValueError("truth at %s ends at t = %g, before --t-stop %g"
                             % (path, truth["t"][-1], args.t_stop))
        return truth, False
    cfg = truth_config(args)
    tg, sg = E.default_forcing(args.t_stop, t_ramp=args.t_ramp,
                               seed=args.forcing_seed)
    # with explicit mics only those rows are kept; a T = 200 fine-grid field
    # would not fit in memory
    truth = E.generate_truth(cfg, tg, sg, save_x=mic_list(args))
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, t=truth["t"], x=truth["x"], p=truth["p"], u=truth["u"],
             dt=truth["dt"], forcing_t=truth["forcing_t"],
             forcing_s=truth["forcing_s"],
             config_json=json.dumps(truth["config"]))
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


def run(args):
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
    R = obs["R"] * args.r_scale

    nx = args.nx or tcfg["nx"]
    # the filter's Mach defaults to the truth's; anything else is a deliberate
    # model error and shows in the report as mach_filter != truth mach
    mach_filter = tcfg["mach"] if args.mach_filter is None else args.mach_filter
    template = replace(MachConfig(**{k: tcfg[k] for k in tcfg
                                     if k in MachConfig.__dataclass_fields__}),
                       nx=nx, mach=mach_filter)
    forcing = ForcingInterpolator(truth["forcing_t"], truth["forcing_s"])
    model = E.ForecastModel(template, forcing, dt=args.dt)
    H = E.observation_matrix(model.x_grid, obs["mic_x"], model.n)
    x0, P0 = E.initial_state(model, args.a0, args.b0, args.p0_state,
                             args.p0_a, args.p0_b)
    bias = None
    if args.bias_esn:
        esn_path = ROOT / args.bias_esn
        esn = ESN.from_npz(esn_path)
        if esn.n_in != H.shape[0]:
            raise ValueError("ESN at %s takes %d mics, this run has %d"
                             % (esn_path, esn.n_in, H.shape[0]))
        esn_mach = float(np.load(esn_path)["mach"])
        if esn_mach != tcfg["mach"]:
            raise ValueError("ESN at %s was trained for truth M = %g, this truth "
                             "has M = %g" % (esn_path, esn_mach, tcfg["mach"]))
        bias = ESNBias(esn)
    ekf = E.EKF(model, H, R, x0, P0, q_state=args.q_state,
                q_param=args.q_param, eps_fd=args.eps_fd, bias=bias)

    settings = {k: getattr(args, k) for k in FILTER_KEYS}
    settings["bias_esn"] = _rel(args.bias_esn)
    settings["truth_path"] = _rel(truth_path)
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
    for ichunk in range(start, n_chunks):
        log = {k: [] for k in ("t", "a", "b", "var_a", "var_b", "cov_ab",
                               "innov_rms", "resid_rms", "bf_rms")}
        for k in np.flatnonzero(chunk_of == ichunk):
            innov = ekf.step(float(t_obs[k]), y_obs[k])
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
            # analysis fit against the clean signal
            log["resid_rms"].append(float(np.sqrt(np.mean(
                (H @ ekf.x - obs["y_true"][k]) ** 2))))
        np.savez(chunkdir / ("ekf_chunk_%04d.npz" % ichunk),
                 x_end=ekf.x, P_end=ekf.P, t_end=ekf.t,
                 **({} if bias is None else bias.get_state()),
                 **{k: np.array(v) for k, v in log.items()})
        print("chunk %d/%d  t = %.3f  a = %.5f  b = %.5f"
              % (ichunk + 1, n_chunks, ekf.t, *ekf.ab), flush=True)
    t_loop = time.time() - t_loop0

    hist = {k: [] for k in ("t", "a", "b", "var_a", "var_b", "cov_ab",
                            "innov_rms", "resid_rms", "bf_rms")}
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

    def at(tq):
        i = int(np.argmin(np.abs(hist["t"] - tq)))
        a, b = hist["a"][i], hist["b"][i]
        sd_a, sd_b = np.sqrt(hist["var_a"][i]), np.sqrt(hist["var_b"][i])
        # innovation over the unit of time ending here, for comparison with sigma_obs
        w = (hist["t"] > hist["t"][i] - 1.0) & (hist["t"] <= hist["t"][i])
        return dict(t=float(hist["t"][i]), a=float(a), b=float(b),
                    sd_a=float(sd_a), sd_b=float(sd_b),
                    a_err_pct=float(100 * (a - a_true) / abs(a_true)),
                    b_err_pct=float(100 * (b - b_true) / abs(b_true)),
                    a_err_sigma=float((a - a_true) / sd_a),
                    b_err_sigma=float((b - b_true) / sd_b),
                    innov_rms_window=float(np.sqrt(np.mean(hist["innov_rms"][w] ** 2))))

    times = [float(s) for s in args.report_times.split(",")
             if float(s) <= hist["t"][-1] + 1e-9]
    op0 = model.operator(args.a0, args.b0)
    report = dict(
        truth=dict(path=_rel(truth_path), generated_now=made, a=a_true, b=b_true,
                   nx=tcfg["nx"], mach=tcfg["mach"], outlet=tcfg["outlet"],
                   dt=truth["dt"], t_end=float(truth["t"][-1])),
        filter=dict(settings, nx=nx, mach=mach_filter, interval=obs["interval"],
                    dt_at_prior=(args.dt or float(model.substeps(op0, obs["interval"])[1])),
                    n_updates=int(hist["t"].size), mic_x=obs["mic_x"].tolist(),
                    sigma_obs=obs["sigma"]),
        table=[at(tq) for tq in times],
        final=at(hist["t"][-1]),
        innov_rms_last_unit=float(np.mean(hist["innov_rms"][hist["t"] > hist["t"][-1] - 1])),
        resid_rms_last_unit=float(np.mean(hist["resid_rms"][hist["t"] > hist["t"][-1] - 1])),
        bias=(None if bias is None else dict(
            esn=args.bias_esn, n_wash=bias.esn.cfg.n_wash, steps=bias.steps,
            max_abs_bf=bias.max_abs_bf, max_abs_J=bias.max_abs_J,
            bf_rms_last_unit=float(np.sqrt(np.mean(
                hist["bf_rms"][hist["t"] > hist["t"][-1] - 1] ** 2))))),
        resumed_from_chunk=start,
        seconds=dict(truth=t_truth, loop=t_loop))
    (outdir / args.report).write_text(json.dumps(report, indent=2))
    if bias is not None and (bias.max_abs_bf == 0.0 or bias.max_abs_J == 0.0):
        raise RuntimeError("bias model never contributed: max|b_f| = %g, max|J| = %g"
                           % (bias.max_abs_bf, bias.max_abs_J))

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


def main():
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
    g.add_argument("--r-scale", dest="r_scale", type=float, default=1.0,
                   help="R = r_scale * (std_obs max|y|)^2 I")

    g = p.add_argument_group("filter")
    g.add_argument("--nx", type=int, default=None, help="filter grid (default: truth grid)")
    g.add_argument("--bias-esn", dest="bias_esn", default=None,
                   help="trained ESN (.npz from train_bias_esn.py); default: no bias model")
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
    g.add_argument("--outdir", default="results/stage1_baseline/t5")
    g.add_argument("--report", default="report.json")
    g.add_argument("--figure", default="ab.png")
    g.add_argument("--report-times", dest="report_times", default="1,2,3,5")
    run(p.parse_args())


if __name__ == "__main__":
    main()
