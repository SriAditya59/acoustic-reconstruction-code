"""The thesis figures and the data workbook, recomputed from the code and the trained models alone.

    python env/tools/export_figures.py              # compute what is missing, compare with results.json, draw
    python env/tools/export_figures.py --update     # store the numbers (first run, or a deliberate change)
    python env/tools/export_figures.py --check      # every figure, caption, copy and the workbook present and current
    python env/tools/export_figures.py --work DIR   # filter-run folders (default: <tmp>/acoustic_thesis_work)

Nothing is read from an earlier result. The solver cases are integrated here; the filter runs
go through parameter_ekf/runs/run_ekf.py and bias_aware_ekf/runs/run_baekf.py, one BLAS thread
each, so a rerun is bit-identical. Two of them are rerun with --log-fields 1 for the field
figures; their a, b, mse_ab, sigma_a, sigma_b must equal the stored ones before anything is
drawn. Every array a figure shows is kept in results/data/fields/*.npz (git-ignored), so
figures can be redrawn without rerunning. Every number lands in results.json["deliverables"];
if one is already stored and the new value differs, this raises instead of overwriting.

Figures: results/figures/<id>_<name>.pdf and .png, captions in results/figures/README.md,
PDF copies in report/Report_final_v1/media/. Style and field maps: env/tools/field_plots.py.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from argparse import Namespace
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from acoustic_solver.src import core_tools as tools
from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig, build_operator, solve_mach
from acoustic_solver.src.forcing_plotting import ForcingInterpolator
from acoustic_solver.src.forcing_registry import record
from env.tools import field_plots as fp
from env.tools.field_plots import INK, INK2, SERIES, style   # noqa: F401  (bandwidth_sweep.py draws with these)
from env.tools.harvest_results import run_summary

RESULTS = ROOT / "results" / "results.json"
FIGS = ROOT / "results" / "figures"
FIELDS = ROOT / "results" / "data" / "fields"
MEDIA = ROOT / "report" / "Report_final_v1" / "media"
XLSX = ROOT / "results" / "data" / "generated_data.xlsx"
PY = sys.executable
STYLES = ["-", "--", "-.", ":"]
TEXTWIDTH = fp.FIGSIZE[0]

A_TRUE, B_TRUE = 1.2, -0.4
PROBE = 0.52                     # a node of the 51-point grid and one of the mics of Yao et al.
MIC_SIGNAL = 0.44                # in both mic sets
MICS10 = (0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1.0)
MICS5 = (0.02, 0.22, 0.44, 0.78, 1.0)
ESN = {10: "results/models/esn_n20_M0.15_baekfmics_bb.npz",
       5: "results/models/esn_n20_M0.15_5mics_bb.npz"}
SEEDS = (0, 1, 2)
WINDOW = 15.0                    # the last time units of a t = 200 run shown in a field map
# the truth every filter run and the workbook share: M = 0.15, t = 20, 51 nodes, orifice outlet
TRUTH = dict(a_true=A_TRUE, b_true=B_TRUE, mach=0.15, truth_nx=51, outlet="impedance",
             t_stop=20.0, forcing="broadband", forcing_seed=2026, t_ramp=0.2, he_cut=None)
COMMON = ["--mach", "0.15", "--t-stop", "20", "--truth-nx", "51", "--forcing", "broadband",
          "--forcing-seed", "2026", "--t-ramp", "0.2", "--std-obs", "0.02", "--a0", "1.0",
          "--b0", "0.0", "--p0-a", "0.25", "--p0-b", "0.25", "--report-times", "5,10,20",
          "--log-fields", "10"]
# group -> (driver, mics, extra arguments); names are letters only (numbers.tex macros)
GROUPS = {
    "EKFMatchedTen": ("parameter_ekf/runs/run_ekf.py", MICS10, []),
    "EKFMatchedFive": ("parameter_ekf/runs/run_ekf.py", MICS5, []),
    "EKFMismatchedTen": ("parameter_ekf/runs/run_ekf.py", MICS10, ["--mach-filter", "0"]),
    "EKFMismatchedFive": ("parameter_ekf/runs/run_ekf.py", MICS5, ["--mach-filter", "0"]),
    "BaEKFMismatchedTen": ("bias_aware_ekf/runs/run_baekf.py", MICS10,
                           ["--mach-filter", "0", "--bias-esn", ESN[10]]),
    "BaEKFMismatchedFive": ("bias_aware_ekf/runs/run_baekf.py", MICS5,
                            ["--mach-filter", "0", "--bias-esn", ESN[5]]),
}
# the two field figures' runs: mismatched, 10 mics, noise seed 0, every analysis logged
FIELD_RUNS = {"ekf": "EKFMismatchedTen", "baekf": "BaEKFMismatchedTen"}
GATE_KEYS = ("a", "b", "mse_ab", "sigma_a", "sigma_b")
SOLVER_CASES = {"anechoic_M0": ("anechoic", 0.0), "anechoic_M015": ("anechoic", 0.15),
                "impedance_M0": ("impedance", 0.0), "impedance_M015": ("impedance", 0.15)}

FIGURES = {
    "10_setup_mic_locations": "The two microphone sets on the speed-of-sound profile c(x) = 1.2 - 0.4x: "
        "10 mics (0.02, 0.12, ..., 1.00) and 5 mics (0.02, 0.22, 0.44, 0.78, 1.00).",
    "11_setup_mic_signal": "Pressure at the microphone at x = 0.44 as the filter sees it: truth M = 0.15, "
        "orifice outlet, forcing bb_s2026_r0.2, noise 2 % of max|p| (seed 0), one sample every 0.0089.",
    "12_setup_forcing": "The inlet forcing bb_s2026_r0.2 of every filter run: time trace (top) and Welch "
        "power spectrum against the Helmholtz number (bottom), low-pass cut-off He = 2.33 (800 Hz) marked.",
    "20_solver_junting_p": "Pressure, Junting's solver against ours collapsed to her case (c = 1, M = 0, "
        "orifice outlet, 51 nodes), last 15 time units of a run to t = 200, and their difference (round-off). "
        "The forcing is synthetic-equivalent: her record was never handed over, so both solvers are driven "
        "by the same generated signal (bb_s2026_r5). Valid solver-vs-solver, not her original record.",
    "21_solver_junting_u": "Velocity, as figure 20. The forcing is synthetic-equivalent: her record was "
        "never handed over, so both solvers are driven by the same generated signal (bb_s2026_r5). Valid "
        "solver-vs-solver, not her original record.",
    "22_solver_victor_p": "Pressure, Victor's scheme (FD6 + explicit Euler, dt = 1e-5, inlet driven by "
        "2(gamma/c0) ds/dt) against ours on his duct (c = 1.2 - 0.4x, M = 0, orifice outlet, his record "
        "victor_wave600), t = 0 to 20, and their difference. His operator has a mode growing at +0.19327 "
        "per time unit; beyond t = 40 his solution leaves ours.",
    "23_solver_victor_u": "Velocity, as figure 22.",
    "24_solver_anechoic_M0": "This solver to t = 200, anechoic outlet, M = 0, c = 1.2 - 0.4x, forcing "
        "bb_s2026_r0.2: pressure and velocity over the last 15 time units.",
    "25_solver_anechoic_M015": "As figure 24 with mean flow M = 0.15.",
    "26_solver_impedance_M0": "As figure 24 with the orifice impedance outlet.",
    "27_solver_impedance_M015": "As figure 24 with the orifice impedance outlet and mean flow M = 0.15.",
    "28_solver_convergence": "Grid convergence of the pressure: c = 1, M = 0 against the exact travelling "
        "wave, and c = 1.2 - 0.4x, M = 0.2 against a run on 801 nodes. The dotted line has slope three.",
    "29_operator_spectra": "Eigenvalues of the semi-discrete operators for c = 1.2 - 0.4x, 51 nodes and the "
        "orifice outlet: Victor's operator and this solver at M = 0 (left, full range), and enlarged near "
        "the imaginary axis with this solver also at M = 0.15 (right). Positive real parts are growing modes.",
    "30_ekf_pressure": "Pressure: truth (M = 0.15) against the analysis of the plain EKF that assumes "
        "M = 0, 10 mics, noise seed 0, t = 0 to 20, and their difference.",
    "31_ekf_velocity": "Velocity, as figure 30.",
    "32_ekf_squared_error": "Squared error of the EKF analysis, (p_f - p_t)^2 and (u_f - u_t)^2, case of "
        "figure 30; logarithmic colour scale shared with figure 42.",
    "40_baekf_pressure": "Pressure: truth (M = 0.15) against the analysis of the bias-aware EKF (filter "
        "M = 0, ESN bias model trained on 20 other ducts), 10 mics, noise seed 0, t = 0 to 20, and their difference.",
    "41_baekf_velocity": "Velocity, as figure 40.",
    "42_baekf_squared_error": "Squared error of the bias-aware EKF analysis, case of figure 40; colour "
        "scale identical to figure 32.",
    "50_params_convergence": "a(t) (left) and b(t) (right), truth dashed, bands +-2 sigma: EKF at the "
        "truth's Mach (blue), EKF at M = 0 (orange), bias-aware EKF at M = 0 (green); 10 mics solid, "
        "5 mics dashed; truth M = 0.15, noise seed 0.",
    "51_c_profile": "Reconstructed c(x) = a + bx at t = 20 against the truth, filters and line styles as in figure 50.",
    "52_summary_cases": "Every filter case on the same data (truth M = 0.15, 10 mics, t = 20, noise 2 %, medians "
        "of three seeds; impedance cases from a prior 20 % off): matched filter Mach shaded blue, filter at "
        "M = 0 shaded orange. Estimating a, b is exact with the right model; the missing mean flow breaks "
        "it, the bias model repairs most of a, b, and with the impedance in the state as well the bias-aware "
        "filter diverges (d0 driven below zero early in every seed; the time is in the table).",
    "53_bandwidth_sweep": "Parameter error (left; median and range over three noise seeds) and final b "
        "(right; median) against the cut-off of the forcing, truth M = 0.15, filter at M = 0 without (EKF) "
        "and with (BaEKF) bias model, prior (1, 0), 10 mics, t = 20.",
    "60_solver_victor_convective_p": "Pressure at mean flow M = 0.15: Victor's convective scheme (FD6 + "
        "explicit Euler, dt = 1e-5, inlet driven by 2(gamma/c0) ds/dt) against ours on his duct (c = 1.2 - 0.4x, "
        "constant mean velocity 0.15, orifice outlet, his record victor_wave600), t = 0 to 20, and their difference. "
        "Numbers in predecessor_benchmarks/solver_vs_victor/victor_convective_case/report.json.",
}
FIELD_FIGS = [f for f in FIGURES if f[:2] in ("20", "21", "22", "23", "24", "25", "26", "27",
                                               "30", "31", "32", "40", "41", "42", "60")]


# --- solver cases -------------------------------------------------------------

def probe_index(x):
    i = int(np.argmin(np.abs(np.asarray(x) - PROBE)))
    if abs(x[i] - PROBE) > 1e-12:
        raise ValueError("probe x = %g is not a grid node" % PROBE)
    return i


def rel_rms(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)) / np.sqrt(np.mean(b ** 2)))


def save(f, nums, **arrays):
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez(f, numbers=json.dumps(nums), **arrays)


def load(f):
    d = np.load(f)
    return json.loads(str(d["numbers"])), {k: d[k] for k in d.files if k != "numbers"}


def case_junting():
    """The reference solver of Yao et al. against ours at c = 1, M = 0, their orifice outlet, t = 200."""
    from predecessor_benchmarks.solver_vs_junting.junting_reference import SolverConfig, solve
    f = FIELDS / "solver_junting_t200.npz"
    if not f.exists():
        tg, sg = record("bb_s2026_r5", 200.0)
        fn = ForcingInterpolator(tg, sg)
        rj = solve(SolverConfig(nx=51, T=200.0, cfl=0.2, save_dt=0.005, outlet="impedance"),
                   forcing_fn=fn, verbose=False)
        ro = solve_mach(MachConfig(nx=51, T=200.0, cfl=0.2, save_dt=0.005, outlet="impedance",
                                   c_profile="constant", c0=1.0, mach=0.0), forcing_fn=fn, verbose=False)
        n = min(rj.t.size, ro.t.size)
        nums = dict(forcing_key="bb_s2026_r5", T=200.0, nx=51, probe_x=PROBE,
                    max_time_mismatch=float(np.max(np.abs(rj.t[:n] - ro.t[:n]))),
                    rel_rms_p=rel_rms(ro.p[:, :n], rj.p[:, :n]), rel_rms_u=rel_rms(ro.u[:, :n], rj.u[:, :n]),
                    max_abs_p_diff=float(np.max(np.abs(ro.p[:, :n] - rj.p[:, :n]))),
                    max_abs_p=float(np.max(np.abs(ro.p))))
        w = ro.t[:n] >= 200.0 - WINDOW
        save(f, nums, x=ro.x, t=ro.t[:n][w], p_ref=rj.p[:, :n][:, w], p_ours=ro.p[:, :n][:, w],
             u_ref=rj.u[:, :n][:, w], u_ours=ro.u[:, :n][:, w])
    return load(f)


def case_victor():
    """Barrero's scheme against ours on his duct, to t = 50; the map shows t = 0 to 20."""
    from predecessor_benchmarks.solver_vs_victor import victor_reference as vic
    from predecessor_benchmarks.solver_vs_victor.compare_victor_reference import VICTOR, victor_inlet_drive
    f = FIELDS / "solver_victor_t50.npz"
    if not f.exists():
        T = 50.0
        tg, sg = record("victor_wave600", T)
        fn = ForcingInterpolator(tg, sg)
        ro = solve_mach(MachConfig(L=VICTOR["L"], nx=VICTOR["nx"], gamma=VICTOR["gamma"], c_profile="linear",
                                   c_a=VICTOR["c_a"], c_b=VICTOR["c_b"], mach=0.0, T=T, cfl=0.2,
                                   save_dt=0.005, outlet="impedance", z1p=VICTOR["z1p"], z2p=VICTOR["z2p"],
                                   z1u=VICTOR["z1u"], z2u=VICTOR["z2u"]), forcing_fn=fn, verbose=False)
        rv = vic.solve_victor(nx=VICTOR["nx"], L=VICTOR["L"], T=T, dt=1e-5, gamma=VICTOR["gamma"],
                              c_a=VICTOR["c_a"], c_b=VICTOR["c_b"],
                              forcing_fn=victor_inlet_drive(fn, VICTOR["gamma"], VICTOR["c_a"]),
                              z1p=VICTOR["z1p"], z2p=VICTOR["z2p"], z1u=VICTOR["z1u"], z2u=VICTOR["z2u"],
                              integrator="euler", save_dt=0.005, verbose=False)
        tv = rv["t"]
        po = np.array([np.interp(tv, ro.t, r) for r in ro.p])
        uo = np.array([np.interp(tv, ro.t, r) for r in ro.u])

        def window(a, b):
            m = (tv >= a) & (tv <= b)
            pv, pw = rv["p"][:, m], po[:, m]
            return dict(t_from=a, t_to=b,
                        correlation=float(np.sum(pv * pw) / np.sqrt(np.sum(pv ** 2) * np.sum(pw ** 2))),
                        max_abs_p_victor=float(np.max(np.abs(pv))), max_abs_p_ours=float(np.max(np.abs(pw))),
                        max_abs_u_victor=float(np.max(np.abs(rv["u"][:, m]))),
                        max_abs_u_ours=float(np.max(np.abs(uo[:, m]))))
        wins = [window(a, b) for a, b in ((0, 20), (20, 30), (30, 40), (40, 45), (45, 50))]
        last = wins[-1]
        nums = dict(forcing_key="victor_wave600", T=T, nx=51, victor_dt=1e-5, probe_x=PROBE,
                    victor_blew_up=bool(rv["blew_up"]), windows=wins,
                    max_abs_p_ratio_45_50=last["max_abs_p_victor"] / last["max_abs_p_ours"],
                    energy_victor_t50=float(rv["energy_t"][-1]), energy_ours_t50=float(ro.energy_t[-1]),
                    growth_rate_victor=0.19327215407543363, expected_amplification_t50=float(np.exp(0.19327215407543363 * 50)))
        w = tv <= 20.0
        save(f, nums, x=ro.x, t=tv[w], p_ref=rv["p"][:, w], p_ours=po[:, w], u_ref=rv["u"][:, w], u_ours=uo[:, w])
    return load(f)


def case_ours(case):
    """This solver alone to t = 200 on the variable-c duct."""
    outlet, mach = SOLVER_CASES[case]
    f = FIELDS / ("solver_%s.npz" % case)
    if not f.exists():
        cfg = MachConfig(nx=51, c_profile="linear", c_a=A_TRUE, c_b=B_TRUE, mach=mach, outlet=outlet,
                         T=200.0, cfl=0.2, save_dt=0.005)
        # generated for the whole horizon: a record shorter than the run is held at its last
        # value, which drives the duct to a steady state instead of sound
        tg, sg = record("bb_s2026_r0.2", 200.0)
        r = solve_mach(cfg, forcing_fn=ForcingInterpolator(tg, sg), verbose=False)
        skip = tools.default_skip(c_min=float(r.c.min()))
        bnd = tools.bounded_energy(r.energy_time, r.energy_t, skip)
        lam = np.linalg.eigvals(build_operator(cfg).matrix())
        half = r.t >= 100.0
        nums = dict(forcing_key="bb_s2026_r0.2", T=200.0, nx=51, outlet=outlet, mach=mach, probe_x=PROBE,
                    finite=bool(np.isfinite(r.p).all() and np.isfinite(r.u).all()),
                    energy_ratio_second_over_first_half=bnd["ratio"], energy_t_skip=skip,
                    energy_bounded=bnd["passed"], energy_final=float(r.energy_t[-1]),
                    max_abs_p_first_half=float(np.max(np.abs(r.p[:, ~half]))),
                    max_abs_p_second_half=float(np.max(np.abs(r.p[:, half]))),
                    max_growth_rate=float(lam.real.max()),
                    # an anechoic outlet leaves the two outlet-filter states inert: two exact zeros
                    n_zero_eigenvalues=int(np.sum(np.abs(lam) < 1e-12)),
                    max_growth_rate_acoustic=float(lam.real[np.abs(lam) >= 1e-12].max()))
        w = r.t >= 200.0 - WINDOW
        save(f, nums, x=r.x, t=r.t[w], p=r.p[:, w], u=r.u[:, w])
    return load(f)


def victor_convective():
    """Fields of Barrero's convective scheme and ours, t <= 20, written by
    predecessor_benchmarks/solver_vs_victor/compare_victor_convective.py."""
    f = FIELDS / "solver_victor_convective_t20.npz"
    if not f.exists():
        raise FileNotFoundError("%s: run predecessor_benchmarks/solver_vs_victor/compare_victor_convective.py" % f)
    return dict(np.load(f))


def spectra():
    """Eigenvalues of Victor's operator (growth = -lambda(A)) and of this solver at M = 0 and 0.15."""
    from predecessor_benchmarks.solver_vs_victor import victor_scheme_stability as vs
    f = FIELDS / "operator_spectra.npz"
    if not f.exists():
        disc = vs.build_discretisation(vs.DIMX, L=1.0, Rin=0.0, gamma=vs.GAMMA)
        state = np.concatenate([np.zeros(2 * vs.DIMX + 1), [A_TRUE, B_TRUE]])
        A_v = vs.build_A_from_state_ab(state, disc, vs.DIMX, *(vs.Z[k] for k in ("z_1p", "z_2p", "z_1u", "z_2u")))
        ours = {m: np.linalg.eigvals(build_operator(MachConfig(nx=vs.DIMX, c_profile="linear", c_a=A_TRUE,
                                                               c_b=B_TRUE, mach=m, outlet="impedance",
                                                               T=1.0)).matrix()) for m in (0.0, 0.15)}
        save(f, {}, victor=-np.linalg.eigvals(A_v), ours_M0=ours[0.0], ours_M015=ours[0.15])
    return load(f)[1]


# --- filter runs --------------------------------------------------------------

def truth_path(work):
    return work / "truth_M0.15_T20.npz"


def make_truth(work):
    """The full-field truth all filter runs share, made by run_ekf's own truth function."""
    from parameter_ekf.runs import run_ekf
    path = truth_path(work)
    truth, _ = run_ekf.make_or_load_truth(Namespace(**TRUTH, mic_x=None), path)
    return truth


def run_dir(work, g, s):
    return work / "runs" / g / ("seed%d" % s)


def field_dir(work, g):
    return work / "field_runs" / g


def command(work, g, s, outdir=None, stride="10"):
    drv, mics, extra = GROUPS[g]
    common = COMMON[:-1] + [stride]
    return [PY, drv, *common, *extra, "--mic-x", ",".join("%g" % v for v in mics),
            "--noise-seed", str(s), "--truth-path", str(truth_path(work)),
            "--outdir", str(outdir or run_dir(work, g, s))]


def launch(jobs, workers):
    """jobs: [(label, argv, outdir)]; one BLAS thread each, so reruns are bit-identical."""
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    todo = [j for j in jobs if not (j[2] / "report.json").exists() and not (j[2] / "diverged.json").exists()]
    running = []
    while todo or running:
        while todo and len(running) < workers:
            label, argv, d = todo.pop(0)
            d.mkdir(parents=True, exist_ok=True)
            log = open(d / "run.log", "w")
            running.append((label, log, subprocess.Popen(argv, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)))
            print("started", label, flush=True)
        time.sleep(2)
        for item in list(running):
            label, log, proc = item
            if proc.poll() is not None:
                log.close()
                running.remove(item)
                print("finished", label, "exit", proc.returncode, flush=True)


def filter_runs(work, workers):
    for g, (_, mics, extra) in GROUPS.items():
        if "--bias-esn" in extra:
            d = np.load(ROOT / extra[extra.index("--bias-esn") + 1])
            if d["mic_x"].tolist() != list(mics) or float(d["mach"]) != 0.15:
                raise ValueError("%s: ESN mics %r / Mach %g do not fit the run's %r / 0.15"
                                 % (g, d["mic_x"].tolist(), float(d["mach"]), mics))
    jobs = [("%s seed%d" % (g, s), command(work, g, s), run_dir(work, g, s)) for g in GROUPS for s in SEEDS]
    jobs += [("%s seed0 fields" % g, command(work, g, 0, field_dir(work, g), stride="1"), field_dir(work, g))
             for g in FIELD_RUNS.values()]
    launch(jobs, workers)


def run_result(d, g, s, work):
    """Summary of one run; a run that diverged or whose bias stayed dead is reported, not dropped."""
    log = (d / "run.log").read_text(errors="replace") if (d / "run.log").exists() else ""
    rep = json.loads((d / "report.json").read_text()) if (d / "report.json").exists() else None
    div = json.loads((d / "diverged.json").read_text()) if (d / "diverged.json").exists() else None
    if rep is None and div is None:
        raise RuntimeError("%s seed %d left neither report.json nor diverged.json:\n%s" % (g, s, log[-2000:]))
    s_ = run_summary(rep, div, None)
    for k in ("command", "wall_seconds", "bias_esn"):
        s_.pop(k, None)
    s_["bias_dead"] = "never contributed" in log
    if s_["bias_dead"]:
        s_["status"] = "bias dead (assert_bias_live raised)"
    if rep is not None:
        s_["table"] = rep["table"]
    s_["command"] = " ".join(Path(c).name if i == 0 else c for i, c in enumerate(command(Path("<work>"), g, s)))
    return s_


def filter_numbers(work):
    groups, runs = {}, {}
    for g in GROUPS:
        rs = [run_result(run_dir(work, g, s), g, s, work) for s in SEEDS]
        runs[g] = {"seed%d" % s: r for s, r in zip(SEEDS, rs)}
        ok = [r for r in rs if r["status"] == "finished"]
        stats = {}
        for k in ("a", "b", "a_err_pct", "b_err_pct", "mse_ab", "mse_c", "mse_c_mics", "sigma_a", "sigma_b",
                  "innov_rms_over_sigma", "max_abs_bf"):
            v = [r[k] for r in ok if r.get(k) is not None]
            if v:
                stats[k] = dict(median=float(np.median(v)), min=float(np.min(v)), max=float(np.max(v)))
        groups[g] = dict(stats, n_runs=len(rs), n_finished=len(ok),
                         n_diverged=sum(r["status"] == "diverged" for r in rs),
                         n_bias_dead=sum(r["bias_dead"] for r in rs),
                         mic_x=list(GROUPS[g][1]),
                         esn=GROUPS[g][2][GROUPS[g][2].index("--bias-esn") + 1] if "--bias-esn" in GROUPS[g][2] else None)
    return dict(truth=dict(TRUTH, std_obs=0.02, noise_seeds=list(SEEDS),
                           note="generated by parameter_ekf/runs/run_ekf.py make_or_load_truth, full field"),
                groups=groups, runs=runs)


def gate(work, stored):
    """The field runs must be the runs the stored numbers came from: same a, b, mse_ab, sigma_a,
    sigma_b, exactly. Anything else means the figure would show a different run."""
    out = {}
    for key, g in FIELD_RUNS.items():
        new = run_result(field_dir(work, g), g, 0, work)
        ref = stored["runs"][g]["seed0"]
        bad = {k: (ref[k], new[k]) for k in GATE_KEYS if ref[k] != new[k]}
        if bad:
            raise SystemExit("field run %s does not reproduce results.json: %r" % (g, bad))
        out[key] = dict(group=g, seed=0, log_fields_stride=1, reproduces=list(GATE_KEYS), bit_identical=True)
    return out


def filter_fields(work):
    """Analysis fields of the two field runs with the truth at the same instants, and seed-0 (a, b)
    histories of every group, into results/data/fields."""
    f = FIELDS / "filter_fields.npz"
    if not f.exists():
        tr = np.load(truth_path(work))
        arrays = {}
        for key, g in FIELD_RUNS.items():
            fl, h = np.load(field_dir(work, g) / "fields.npz"), np.load(field_dir(work, g) / "ab_history.npz")
            k = np.searchsorted(tr["t"], fl["t"] - 1e-9)
            if np.max(np.abs(tr["t"][k] - fl["t"])) > 1e-9 or not np.array_equal(fl["x"], tr["x"]):
                raise ValueError("analysis times or grid of %s are not truth samples" % g)
            arrays.update({"%s_t" % key: fl["t"], "%s_p" % key: fl["p"].T, "%s_u" % key: fl["u"].T,
                           "%s_p_true" % key: tr["p"][:, k], "%s_u_true" % key: tr["u"][:, k]})
        arrays["x"] = tr["x"]
        for g in GROUPS:
            h = np.load(run_dir(work, g, 0) / "ab_history.npz")
            arrays.update({"%s_%s" % (g, k): h[k] for k in ("t", "a", "b", "var_a", "var_b")})
        save(f, {}, **arrays)
    return load(f)[1]


def integrated_squared_error(f, f_true, x, t):
    """(f - f_true)^2 integrated by the trapezoid rule over x (axis 0), then over t."""
    trapz = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
    return float(trapz(trapz((f - f_true) ** 2, x, axis=0), t))


def field_errors(d):
    """Squared error integrated over x and t (trapezoid), per field run, and the EKF / BaEKF ratio."""
    out = {}
    for key in FIELD_RUNS:
        for q in ("p", "u"):
            out["%s_%s" % (key, q)] = integrated_squared_error(
                d["%s_%s" % (key, q)], d["%s_%s_true" % (key, q)], d["x"], d["%s_t" % key])
    for q in ("p", "u"):
        out["ratio_%s_ekf_over_baekf" % q] = out["ekf_%s" % q] / out["baekf_%s" % q]
    return out


def setup_data(work):
    f = FIELDS / "setup.npz"
    if not f.exists():
        from parameter_ekf.src import ekf as E
        from scipy.signal import welch
        truth = make_truth(work)
        ob = E.observations(truth, 0.01, std_obs=0.02, noise=True, seed=0, mic_x=list(MICS10))
        i = int(np.argmin(np.abs(ob["mic_x"] - MIC_SIGNAL)))
        tg, sg = record("bb_s2026_r0.2", 20.0)
        he, psd = welch(sg, fs=1.0 / (tg[1] - tg[0]), nperseg=512)
        save(f, {}, t_obs=ob["t_obs"], y_obs=ob["y_obs"][:, i], y_true=ob["y_true"][:, i],
             forcing_t=tg, forcing_s=sg, he=he, psd=psd)
    return load(f)[1]


# --- data workbook (X1) ------------------------------------------------------------------------

def col(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(path, sheets):
    """A minimal .xlsx (zipped SpreadsheetML): inline strings and numbers, no styles.
    The environment has no xlsx writer and is not to be changed for one."""
    def cell(r, c, v):
        ref = "%s%d" % (col(c), r + 1)
        if isinstance(v, str):
            return '<c r="%s" t="inlineStr"><is><t>%s</t></is></c>' % (ref, escape(v))
        return '<c r="%s"><v>%r</v></c>' % (ref, float(v))
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        # fixed entry dates: the same content gives the same bytes, so a redraw is not a change
        class Z:
            @staticmethod
            def writestr(name, data):
                zf.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), data,
                            compress_type=zipfile.ZIP_DEFLATED)
        z = Z
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   + "".join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/'
                             'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1)
                             for i in range(len(sheets))) + '</Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                   'relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(n), i + 1, i + 1)
                             for i, (n, _) in enumerate(sheets)) + '</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/'
                             '2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1)
                             for i in range(len(sheets))) + '</Relationships>')
        for i, (_, rows) in enumerate(sheets):
            body = "".join('<row r="%d">%s</row>' % (r + 1, "".join(cell(r, c, v) for c, v in enumerate(row)))
                           for r, row in enumerate(rows))
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1),
                       '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                       '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                       '<sheetData>%s</sheetData></worksheet>' % body)


def make_x1(work):
    """The data workbook (X1) from the mismatched truth, noise seed 0: what the filter runs of figures 30-51 saw."""
    import hashlib
    from parameter_ekf.src import ekf as E
    truth = make_truth(work)
    cfg = truth["config"]
    rows = [["name", "value", "unit"],
            ["source", "truth of figures 30-51 (results.json deliverables/filter_runs/truth), made by "
                       "parameter_ekf/runs/run_ekf.py make_or_load_truth", ""],
            ["truth_p_sha256", hashlib.sha256(np.ascontiguousarray(truth["p"]).tobytes()).hexdigest(), ""],
            ["a", cfg["c_a"], "-"], ["b", cfg["c_b"], "-"], ["L", cfg["L"], "-"], ["nx", cfg["nx"], "-"],
            ["gamma", cfg["gamma"], "-"], ["M", cfg["mach"], "-"], ["T", float(truth["t"][-1]), "-"],
            ["dt", truth["dt"], "-"], ["outlet", cfg["outlet"] + " (orifice model)", ""],
            ["z1p", cfg["z1p"], "-"], ["z2p", cfg["z2p"], "-"], ["z1u", cfg["z1u"], "-"], ["z2u", cfg["z2u"], "-"],
            ["forcing key", truth["forcing_key"], ""], ["noise seed", 0, "-"],
            ["noise std", "0.02 x max|p| over the mic set", ""]]
    sheets = []
    for n, mics in ((10, MICS10), (5, MICS5)):
        ob = E.observations(truth, 0.01, std_obs=0.02, noise=True, seed=0, mic_x=list(mics))
        rows += [["sigma_obs (%d mics)" % n, ob["sigma"], "-"],
                 ["mic positions (%d mics)" % n, ", ".join("%g" % v for v in ob["mic_x"]), "-"],
                 ["assimilation interval (%d mics)" % n, ob["interval"], "-"]]
        head = ["t"] + ["p(x=%g)" % v for v in ob["mic_x"]]
        sheets.append(("mics_%d" % n, [head] + [[t, *y] for t, y in zip(ob["t_obs"], ob["y_obs"])]))
        sheets.append(("mics_%d_clean" % n, [head] + [[t, *y] for t, y in zip(ob["t_obs"], ob["y_true"])]))
    rows += [["c_ref", 343.0, "m/s"], ["L physical", 1.0, "m"], ["time unit L/c_ref", 1e3 / 343.0, "ms"],
             ["frequency", "f = 343 He", "Hz"], ["c(x) physical", "343 (1.2 - 0.4 x): 412 m/s at the inlet, 274 m/s at the outlet", ""]]
    x = np.linspace(0.0, cfg["L"], cfg["nx"])
    cprof = [["x", "c(x) = a + b x"]] + [[float(v), float(cfg["c_a"] + cfg["c_b"] * v)] for v in x]
    write_xlsx(XLSX, [("parameters", rows)] + sheets + [("c_profile", cprof)])
    return dict(file="results/data/generated_data.xlsx",
                sheets=["parameters"] + [n for n, _ in sheets] + ["c_profile"],
                rows={n: len(r) - 1 for n, r in sheets})




# --- figures ---------------------------------------------------------------------

# seed-0 series of figures 50 and 51: (group, colour, line style, label)
PARAM_SERIES = (("EKFMatchedTen", SERIES[0], "-", "EKF, filter M = truth M, 10 mics"),
                ("EKFMatchedFive", SERIES[0], "--", "EKF, filter M = truth M, 5 mics"),
                ("EKFMismatchedTen", SERIES[1], "-", "EKF, filter M = 0, 10 mics"),
                ("EKFMismatchedFive", SERIES[1], "--", "EKF, filter M = 0, 5 mics"),
                ("BaEKFMismatchedTen", SERIES[2], "-", "BaEKF, filter M = 0, 10 mics"),
                ("BaEKFMismatchedFive", SERIES[2], "--", "BaEKF, filter M = 0, 5 mics"))


def error_limits(d):
    """One log colour scale for figures 32 and 42: the largest squared error of either filter in
    either field, down eight decades."""
    hi = max(float(np.max((d["%s_%s" % (k, q)] - d["%s_%s_true" % (k, q)]) ** 2))
             for k in FIELD_RUNS for q in ("p", "u"))
    return hi * 1e-8, hi


def draw(plt, name, work, cache):
    fid = name[:2]
    if fid == "10":
        fig, ax = fp.figure(plt, 1)
        a = ax[0, 0]
        x = np.linspace(0.0, 1.0, 201)
        a.plot(x, A_TRUE + B_TRUE * x, color=INK, lw=1.0, label="c(x) = 1.2 - 0.4x")
        m10, m5 = np.array(MICS10), np.array(MICS5)
        a.plot(m10, A_TRUE + B_TRUE * m10, "o", ms=7, mfc="none", color=SERIES[0], label="10 mics")
        a.plot(m5, A_TRUE + B_TRUE * m5, "o", ms=3.5, color=SERIES[1], label="5 mics")
        a.set_xlabel(r"$x$ [-]")
        a.set_ylabel(r"$c$ [-]")
        fp.x_ticks(a)
        a.legend(loc="upper right")
        return fig
    if fid == "11":
        s = cache["setup"]
        fig, ax = fp.figure(plt, 1)
        ax[0, 0].plot(s["t_obs"], s["y_obs"], color=SERIES[0], lw=0.6)
        ax[0, 0].set_xlabel(r"$t$ [-]")
        ax[0, 0].set_ylabel(r"$p(x = %g, t)$ [-]" % MIC_SIGNAL)
        ax[0, 0].set_xlim(0, 20)
        return fig
    if fid == "12":
        s = cache["setup"]
        fig, ax = fp.figure(plt, 1, nrows=2)
        ax[0, 0].plot(s["forcing_t"], s["forcing_s"], color=SERIES[0], lw=0.6)
        ax[0, 0].set_xlabel(r"$t$ [-]")
        ax[0, 0].set_ylabel(r"$s(t)$ [-]")
        ax[0, 0].set_xlim(0, 20)
        ax[1, 0].semilogy(s["he"], s["psd"], color=SERIES[0], lw=0.8)
        ax[1, 0].axvline(2.33, color=INK, ls="--", lw=0.8, label="cut-off He = 2.33")
        ax[1, 0].set_xlim(0, 6)
        ax[1, 0].set_ylim(s["psd"][s["he"] <= 6].max() * 1e-6, s["psd"].max() * 3)
        ax[1, 0].set_xlabel("He [-]")
        ax[1, 0].set_ylabel("PSD [-]")
        ax[1, 0].legend(loc="upper right")
        return fig
    if fid in ("20", "21", "22", "23"):
        d = cache["junting"] if fid in ("20", "21") else cache["victor"]
        q = "p" if fid in ("20", "22") else "u"
        ref = "Junting's solver" if fid in ("20", "21") else "Victor's scheme"
        fig, _ = fp.compare_maps(plt, d["x"], d["t"], d["%s_ref" % q], d["%s_ours" % q], (ref, "this solver"), q)
        return fig
    if fid == "60":
        d = cache["victor_convective"]
        fig, _ = fp.compare_maps(plt, d["x"], d["t"], d["p_ref"], d["p_ours"], ("Victor's scheme", "this solver"), "p")
        return fig
    if fid in ("24", "25", "26", "27"):
        d = cache[name[len("24_solver_"):]]
        return fp.pair_maps(plt, d["x"], d["t"], d["p"], d["u"])
    if fid == "28":
        f = cache["results"]["solver"]["files"]
        jun = f["solver_vs_junting/junting_case/junting_comparison_report.json"]["convergence"]["levels"]
        var = f["acoustic_solver/self_verification/v3_verification_report.json"]["D_convergence"][
            "uniform_mean_flow"]["levels"]
        fig, ax = fp.figure(plt, 1)
        a = ax[0, 0]
        for lv, k, color, mk, label in ((jun, "rel_rms_error_p", SERIES[0], "o", r"$c = 1$, $M = 0$ vs. exact"),
                                        (var, "rel_err", SERIES[1], "s", r"$c(x)$, $M = 0.2$, vs. 801 nodes")):
            a.loglog([v["dx"] for v in lv], [v[k] for v in lv], color=color, marker=mk, ms=4, label=label)
        dx = np.array([v["dx"] for v in jun])
        a.loglog(dx, jun[0]["rel_rms_error_p"] * (dx / dx[0]) ** 3, color=INK, ls=":", lw=0.8, label="slope 3")
        a.set_xlabel(r"$\Delta x$ [-]")
        a.set_ylabel(r"rel. RMS error of $p$ [-]")
        a.legend(loc="upper left", fontsize=fp.FONT - 2)
        return fig
    if fid == "29":
        d = cache["spectra"]
        fig, ax = fp.figure(plt, 2)
        sets = ((d["victor"], SERIES[1], "o", "Victor's operator"), (d["ours_M0"], SERIES[0], "x", "this solver, $M = 0$"),
                (d["ours_M015"], SERIES[2], "^", "this solver, $M = 0.15$"))
        for i, a in enumerate(ax[0]):
            for lam, color, mk, label in sets[:2] if i == 0 else sets:
                a.plot(lam.real, lam.imag, ls="none", marker=mk, ms=2.5, color=color, label=label)
            a.axvline(0.0, color=INK, lw=0.6)
            a.set_xlabel(r"Re$(\lambda)$ [-]")
        ax[0, 0].set_ylabel(r"Im$(\lambda)$ [-]")
        ax[0, 1].set_xlim(-1.0, 0.4)
        fig.legend(*ax[0, 1].get_legend_handles_labels(), loc="outside lower center", ncol=3,
                   fontsize=fp.FONT - 2)
        return fig
    if fid in ("30", "31", "40", "41"):
        d = cache["filter"]
        key = "ekf" if fid[0] == "3" else "baekf"
        q = "p" if fid[1] == "0" else "u"
        lab = "EKF, filter M = 0" if key == "ekf" else "BaEKF, filter M = 0"
        fig, _ = fp.compare_maps(plt, d["x"], d["%s_t" % key], d["%s_%s_true" % (key, q)],
                                 d["%s_%s" % (key, q)], ("truth, M = 0.15", lab), q)
        return fig
    if fid in ("32", "42"):
        d = cache["filter"]
        key = "ekf" if fid == "32" else "baekf"
        e = [(d["%s_%s" % (key, q)] - d["%s_%s_true" % (key, q)]) ** 2 for q in ("p", "u")]
        return fp.error_maps(plt, d["x"], d["%s_t" % key], e[0], e[1], error_limits(d))
    if fid == "50":
        d = cache["filter"]
        fig, ax = fp.figure(plt, 2)
        for g, color, ls, label in PARAM_SERIES:
            for a, k in ((ax[0, 0], "a"), (ax[0, 1], "b")):
                v, sd = d["%s_%s" % (g, k)], np.sqrt(d["%s_var_%s" % (g, k)])
                a.fill_between(d["%s_t" % g], v - 2 * sd, v + 2 * sd, color=color, alpha=0.15, lw=0)
                a.plot(d["%s_t" % g], v, color=color, ls=ls, label=label)
        for a, v, k in ((ax[0, 0], A_TRUE, "a"), (ax[0, 1], B_TRUE, "b")):
            a.axhline(v, color=INK, ls="--", lw=0.8, label="truth")
            a.set_xlim(0, 20)
            a.set_xlabel(r"$t$ [-]")
            a.set_ylabel(r"$%s$ [-]" % k)
            late = [d["%s_%s" % (g, k)][d["%s_t" % g] >= 1.0] for g, *_ in PARAM_SERIES]
            lo, hi = min(min(np.min(x) for x in late), v), max(max(np.max(x) for x in late), v)
            a.set_ylim(lo - 0.15 * (hi - lo), hi + 0.15 * (hi - lo))
        fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=4,
                   fontsize=fp.FONT - 2)
        return fig
    if fid == "52":
        rows = summary_rows(cache["results"])
        fig, ax = fp.figure(plt, 1)
        a = ax[0, 0]
        a.axis("off")
        light = {True: "#dce9f8", False: "#fbe3d6"}           # matched: palette blue, light; mismatched: orange
        tab = a.table(cellText=[r["cells"] for r in rows], colLabels=SUMMARY_HEAD, loc="upper center",
                      cellLoc="center", colLoc="center",
                      colWidths=[0.07, 0.07, 0.06, 0.28, 0.12, 0.12, 0.15, 0.09])
        tab.auto_set_font_size(False)
        tab.set_fontsize(fp.FONT - 1)
        tab.scale(1.0, 1.35)
        notes = [r["note"] for r in rows if r.get("note")]
        if notes:
            a.text(0.5, 0.0, "\n".join(notes), transform=a.transAxes, ha="center", va="bottom",
                   fontsize=fp.FONT - 1, color=SERIES[7])
        for (r, c), cell in tab.get_celld().items():
            cell.set_edgecolor(INK2)
            cell.set_linewidth(0.4)
            if r == 0:
                cell.set_text_props(weight="bold")
                cell.set_height(cell.get_height() * 1.7)      # two-line headers
                continue
            row = rows[r - 1]
            cell.set_facecolor(light[row["matched"]])
            if row["diverged"] and c >= 4:
                cell.set_text_props(color=SERIES[7], weight="bold")
        return fig
    if fid == "53":
        from acoustic_solver.src.forcing_registry import SWEEP_HE
        g = cache["results"]["studies"]["bandwidth_sweep"]["files"][
            "bias_aware_ekf/bandwidth_sweep/summary.json"]["groups"]
        fig, ax = fp.figure(plt, 2)
        for bias, color, label in (("off", SERIES[1], "EKF, filter M = 0"), ("on", SERIES[2], "BaEKF, filter M = 0")):
            rows = [(c, g.get("He%g_prior1_0_%s" % (c, bias))) for c in SWEEP_HE]
            rows = [(c, r) for c, r in rows if r is not None and "mse_ab" in r]
            he = np.array([c for c, _ in rows])
            med = np.array([r["mse_ab"]["median"] for _, r in rows])
            lo = np.array([r["mse_ab"]["min"] for _, r in rows])
            hi = np.array([r["mse_ab"]["max"] for _, r in rows])
            ax[0, 0].errorbar(he, med, yerr=[med - lo, hi - med], color=color, marker="o", ms=3.5, capsize=2,
                              label=label)
            ax[0, 1].plot(he, [r["b"]["median"] for _, r in rows], color=color, marker="o", ms=3.5, label=label)
        ax[0, 1].axhline(B_TRUE, color=INK, ls="--", lw=0.8, label="truth")
        ax[0, 0].set_yscale("log")
        ax[0, 0].set_ylabel(r"$\frac{1}{2}[(a - a_t)^2 + (b - b_t)^2]$ [-]")
        ax[0, 1].set_ylabel(r"$b(t = 20)$, median [-]")
        for a in ax[0]:
            a.set_xscale("log")
            a.set_xticks(SWEEP_HE)
            a.set_xticklabels(["%g" % c for c in SWEEP_HE])
            a.minorticks_off()
            a.set_xlabel(r"forcing cut-off He$_{cut}$ [-]")
        ax[0, 0].legend(loc="upper left", fontsize=fp.FONT - 2)
        ax[0, 1].legend(loc="lower left", fontsize=fp.FONT - 2)
        return fig
    if fid == "51":
        d = cache["filter"]
        fig, ax = fp.figure(plt, 1)
        x = np.linspace(0.0, 1.0, 51)
        for g, color, ls, label in PARAM_SERIES:
            ax[0, 0].plot(x, d["%s_a" % g][-1] + d["%s_b" % g][-1] * x, color=color, ls=ls, label=label)
        ax[0, 0].plot(x, A_TRUE + B_TRUE * x, color=INK, ls=":", lw=1.2, label="truth")
        ax[0, 0].set_xlabel(r"$x$ [-]")
        ax[0, 0].set_ylabel(r"$c(x)$ at $t = 20$ [-]")
        fp.x_ticks(ax[0, 0])
        ax[0, 0].legend(loc="upper right", fontsize=fp.FONT - 2)
        return fig
    raise KeyError(name)


# rows of figure 52: (truth M, filter M, bias, estimated, where the numbers are)
SUMMARY_ROWS = (("0.15", "0.15", "no", "a, b", ("filter_runs", "EKFMatchedTen")),
                ("0.15", "0", "no", "a, b", ("filter_runs", "EKFMismatchedTen")),
                ("0.15", "0", "yes", "a, b", ("filter_runs", "BaEKFMismatchedTen")),
                ("0.15", "0.15", "no", "a, b + impedance (C)", ("impedance", "C_off0.2")),
                ("0.15", "0", "no", "a, b + impedance (D)", ("impedance", "D_off0.2")),
                ("0.15", "0", "yes", "a, b + impedance (E)", ("impedance", "E_off0.2")))
SUMMARY_HEAD = ("truth\nM", "filter\nM", "bias", "estimated", "a error\n[%]", "b error\n[%]",
                "worst imped.\nerror [%]", "innov.\n/ σ")


def summary_rows(doc):
    """Figure 52's cells, every value read from results.json; a case whose runs all diverged says so."""
    imp = doc["studies"]["impedance_estimation"]["files"][
        "parameter_ekf/impedance_estimation/impedance_estimation.json"]["groups"]
    fr = doc["deliverables"]["filter_runs"]["groups"]
    rows = []
    for tm, fm, bias, est, (src, key) in SUMMARY_ROWS:
        g = fr[key] if src == "filter_runs" else imp[key]
        n_div = g.get("n_diverged", 0)
        if src == "impedance" and "params" not in g:
            t = [r["t_failed"] for r in g["runs"].values() if r["status"] == "diverged"]
            note = "%s: %d of %d seeds diverged (%s at t = %.2f)" % (
                est, n_div, g["n_seeds"], "d0 < 0" if all("d0 = -" in r["message"] for r in g["runs"].values()
                                                           if r["status"] == "diverged") else "unstable",
                float(np.median(t)))
            rows.append(dict(cells=[tm, fm, bias, est] + ["diverged"] * 3 + ["–"], diverged=True,
                             matched=tm == fm, note=note))
            continue
        if src == "filter_runs":
            a, b, innov, worst = (g["a_err_pct"]["median"], g["b_err_pct"]["median"],
                                  g["innov_rms_over_sigma"]["median"], None)
        else:
            a, b, innov = g["a"]["err_pct"]["median"], g["b"]["err_pct"]["median"], g["innov_over_sigma"]["median"]
            worst = max(abs(v["err_pct"]["median"]) for v in g["params"].values())
        cells = ["%+.2f" % a, "%+.2f" % b, "–" if worst is None else "%.1f" % worst, "%.2f" % innov]
        if n_div:
            cells[0] += " (%d diverged)" % n_div
        rows.append(dict(cells=[tm, fm, bias, est] + cells, diverged=False, matched=tm == fm))
    return rows


# data file behind each figure, for --check
def sources(name):
    fid = name[:2]
    if fid in ("10", "28", "52", "53"):
        # drawn from results.json itself; for 52 --check compares its cells instead
        return []
    if fid == "29":
        return [FIELDS / "operator_spectra.npz"]
    if fid in ("11", "12"):
        return [FIELDS / "setup.npz"]
    if fid in ("20", "21"):
        return [FIELDS / "solver_junting_t200.npz"]
    if fid in ("22", "23"):
        return [FIELDS / "solver_victor_t50.npz"]
    if fid == "60":
        return [FIELDS / "solver_victor_convective_t20.npz"]
    if fid in ("24", "25", "26", "27"):
        return [FIELDS / ("solver_%s.npz" % name[len("24_solver_"):])]
    return [FIELDS / "filter_fields.npz"]


# --- bookkeeping -------------------------------------------------------------------

def compare(old, new, path=""):
    """Paths where a stored number and the recomputed one differ (exact)."""
    out = []
    if isinstance(old, dict) and isinstance(new, dict):
        for k in set(old) | set(new):
            out += compare(old.get(k), new.get(k), "%s/%s" % (path, k))
    elif isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        for i, (a, b) in enumerate(zip(old, new)):
            out += compare(a, b, "%s/%d" % (path, i))
    elif old != new:
        out.append((path, old, new))
    return out


def readme():
    lines = ["# results/figures/: the thesis figures", "",
             "Written by `env/tools/export_figures.py` (style and field maps: `env/tools/field_plots.py`); "
             "PDF copies in `report/Report_final_v1/media/`. One caption line each.", ""]
    lines += ["- `%s`: %s" % (n, c) for n, c in FIGURES.items()]
    return "\n".join(lines) + "\n"


def check():
    doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    dl = doc.get("deliverables", {})
    bad = []
    text = (FIGS / "README.md").read_text(encoding="utf-8") if (FIGS / "README.md").exists() else ""
    for n in FIGURES:
        for ext in ("pdf", "png"):
            f = FIGS / ("%s.%s" % (n, ext))
            if not f.exists():
                bad.append("%s missing" % f.name)
            elif any(s.exists() and s.stat().st_mtime > f.stat().st_mtime for s in sources(n)):
                bad.append("%s older than its data" % f.name)
        if "- `%s`: %s" % (n, FIGURES[n]) not in text:
            bad.append("%s: caption missing from results/figures/README.md" % n)
        if dl.get("figures", {}).get(n, {}).get("caption") != FIGURES[n]:
            bad.append("%s: caption missing from results.json" % n)
        src, m = FIGS / ("%s.pdf" % n), MEDIA / ("%s.pdf" % n)
        if not (src.exists() and m.exists() and m.read_bytes() == src.read_bytes()):
            bad.append("report/Report_final_v1/media/%s.pdf missing or not the current figure" % n)
    if dl.get("figures", {}).get("52_summary_cases", {}).get("table") != [r["cells"] for r in summary_rows(doc)]:
        bad.append("52_summary_cases: its cells differ from results.json")
    extra = sorted(p.name for p in FIGS.iterdir() if p.stem not in FIGURES and p.name != "README.md")
    bad += ["%s: not one of the %d figures" % (e, len(FIGURES)) for e in extra]
    if not XLSX.exists():
        bad.append("results/data/generated_data.xlsx missing")
    else:
        with zipfile.ZipFile(XLSX) as z:
            n = sum(1 for k in z.namelist() if k.startswith("xl/worksheets/sheet"))
        if n != 6:
            bad.append("generated_data.xlsx has %d sheets, not 6" % n)
    for m in ESN.values():
        if not (ROOT / m).exists():
            bad.append("%s missing" % m)
    for b in bad:
        print("PROBLEM", b)
    print("%d figures, %d problems" % (len(FIGURES), len(bad)))
    sys.exit(1 if bad else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true", help="store the numbers even where they differ")
    ap.add_argument("--work", default=str(Path(tempfile.gettempdir()) / "acoustic_thesis_work"))
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    if args.check:
        check()
    work = Path(args.work)
    t0 = time.time()
    doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    dl = doc.setdefault("deliverables", {})
    new = json.loads(json.dumps(dl))      # a deep copy: dl stays the stored state

    make_truth(work)
    filter_runs(work, args.workers)
    new["filter_runs"] = filter_numbers(work)
    # the field runs are checked against the stored numbers, never against ones made just now
    new["field_runs"] = gate(work, dl.get("filter_runs") or new["filter_runs"])
    cache = dict(filter=filter_fields(work), setup=setup_data(work), spectra=spectra(),
                 victor_convective=victor_convective(), results=doc)
    new["field_runs"]["integrated_squared_error"] = field_errors(cache["filter"])
    new["field_runs"]["squared_error_colour_limits"] = list(error_limits(cache["filter"]))
    nums, cache["junting"] = case_junting()
    new.setdefault("solver", {})["junting_t200"] = nums
    nums, cache["victor"] = case_victor()
    new["solver"]["victor_t50"] = nums
    for case in SOLVER_CASES:
        nums, cache[case] = case_ours(case)
        new["solver"][case] = nums
    new["x1"] = make_x1(work)

    diffs = [d for k in ("solver", "filter_runs", "field_runs", "x1") if k in dl and k in new
             for d in compare(dl[k], new[k], "/" + k)]
    if diffs and not args.update:
        for d in diffs[:30]:
            print("DIFFERS", *d)
        sys.exit("%d stored numbers differ from the recomputed ones; no figure drawn, nothing "
                 "written to results.json (--update to accept)" % len(diffs))

    plt = style()
    FIGS.mkdir(parents=True, exist_ok=True)
    MEDIA.mkdir(parents=True, exist_ok=True)
    new["figures"] = {}
    for name, caption in FIGURES.items():
        fig = draw(plt, name, work, cache)
        fp.save(fig, FIGS / name)
        plt.close(fig)
        shutil.copy2(FIGS / ("%s.pdf" % name), MEDIA / ("%s.pdf" % name))
        new["figures"][name] = dict(file="results/figures/%s.pdf" % name, caption=caption)
        if name == "52_summary_cases":
            new["figures"][name]["table"] = [r["cells"] for r in summary_rows(doc)]
        print("wrote", name, flush=True)
    (FIGS / "README.md").write_text(readme(), encoding="utf-8")
    new["about"] = ("written by env/tools/export_figures.py; the runs behind filter_runs and field_runs "
                    "are recomputed from the commands recorded per run (<work> = any directory)")
    doc["deliverables"] = new
    RESULTS.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print("results.json deliverables %s; %.0f s" % ("updated" if diffs else "match", time.time() - t0))


if __name__ == "__main__":
    main()
