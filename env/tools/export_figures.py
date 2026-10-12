"""F1-F8 and the workbook X1, recomputed from the code and the trained models alone.

    python env/tools/export_figures.py              # compute, compare with results.json, draw
    python env/tools/export_figures.py --update     # store the numbers (first run, or a deliberate change)
    python env/tools/export_figures.py --check      # every figure, caption and the workbook exist
    python env/tools/export_figures.py --work DIR   # runs and solver data (default: <tmp>/acoustic_thesis_work)

Nothing is read from an earlier result. The solver cases (F1-F6) are integrated here;
the filter runs (F7, F8, X1) go through parameter_ekf/runs/run_ekf.py and
bias_aware_ekf/runs/run_baekf.py with --log-fields, one thread each, so a rerun is
bit-identical. Every number lands in results.json["deliverables"]; if one is already
stored and the new value differs, this raises instead of overwriting (--update to accept).

Figures: results/figures/F<n>_<name>.pdf and .png. One style for all: 9 pt serif, thin
lines, the reference categorical palette in fixed order, line style as a second encoding,
truth in neutral ink.
"""

import argparse
import json
import os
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
from env.tools.harvest_results import run_summary

RESULTS = ROOT / "results" / "results.json"
FIGS = ROOT / "results" / "figures"
XLSX = ROOT / "results" / "data" / "generated_data.xlsx"
PY = sys.executable

SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
STYLES = ["-", "--", "-.", ":"]
TEXTWIDTH = 6.3   # inches

A_TRUE, B_TRUE = 1.2, -0.4
PROBE = 0.52                     # a node of the 51-point grid and one of Junting's mics
MICS10 = (0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1.0)
MICS5 = (0.02, 0.22, 0.44, 0.78, 1.0)
ESN = {10: "results/models/esn_n20_M0.15_baekfmics_bb.npz",
       5: "results/models/esn_n20_M0.15_5mics_bb.npz"}
SEEDS = (0, 1, 2)
# the truth every filter run and X1 share: M = 0.15, t = 20, 51 nodes, orifice outlet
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

CAPTIONS = {
    "F1": "Junting's solver (SBP-SAT + RK4, c = 1) and ours collapsed to her case: c = 1, M = 0, "
          "orifice outlet, 51 nodes, t = 200; p (top) and u (bottom) at x = 0.52, whole run (left) "
          "and the last two time units (right). Her forcing record was never handed over, so both "
          "solvers get the same synthetic-equivalent signal (registry key bb_s2026_r5): same input "
          "to both, a valid solver-vs-solver comparison, not her original record.",
    "F2": "Victor's scheme (FD6 + explicit Euler, dt = 1e-5, his inlet drive) and ours (SBP-SAT + RK4) "
          "on his duct: c = 1.2 - 0.4x, M = 0, orifice outlet, his forcing record (victor_wave600); "
          "p (top) and u (bottom) at x = 0.52. Left: to t = 20, where both are stable and overlay. "
          "His u carries a slowly varying offset at the probe. Right: to t = 50 on a symmetric-log axis. His semi-discrete operator has a most unstable "
          "mode growing at Re(lambda) = +0.19327 (22 of 103 modes unstable; ours: -0.260).",
    "F3": "This solver to t = 200, anechoic outlet, M = 0, c = 1.2 - 0.4x, 51 nodes, forcing "
          "bb_s2026_r0.2; p (top) and u (bottom) at x = 0.52, whole run (left), last five time units (right).",
    "F4": "As F3 with mean flow M = 0.15 (anechoic outlet).",
    "F5": "As F3 with the orifice impedance outlet, M = 0.",
    "F6": "As F3 with the orifice impedance outlet and mean flow M = 0.15.",
    "F7": "Plain EKF against the truth (M = 0.15, t = 20, orifice outlet, noise 2 % of max|p|), "
          "filter at the truth's Mach (matched) and at M = 0 (mismatched), 10 mics (solid) and "
          "5 mics (dashed); noise seed 0 shown, numbers are medians over three seeds. (a) a(t), "
          "(b) b(t), truth dashed, bands +-2 sigma; (c) c(x) = a + bx at t = 20; (d) p(x) and u(x) "
          "at t = 20, filter analysis against the truth field.",
    "F8": "Bias-aware EKF (ESN bias model) against the truth, filter at M = 0 on M = 0.15 data "
          "(mismatched), 10 mics (solid) and 5 mics (dashed); panels and conventions as in F7. "
          "Each ESN was trained on 20 other ducts with the run's own mic layout.",
}
NAMES = {"F1": "junting_vs_ours_t200", "F2": "victor_vs_ours_t20_t50", "F3": "ours_anechoic_M0",
         "F4": "ours_anechoic_M015", "F5": "ours_impedance_M0", "F6": "ours_impedance_M015",
         "F7": "ekf_vs_truth", "F8": "baekf_vs_truth"}
SOLVER_CASES = {"F3": ("anechoic", 0.0), "F4": ("anechoic", 0.15),
                "F5": ("impedance", 0.0), "F6": ("impedance", 0.15)}


# --- solver cases -----------------------------------------------------------

def probe_index(x):
    i = int(np.argmin(np.abs(np.asarray(x) - PROBE)))
    if abs(x[i] - PROBE) > 1e-12:
        raise ValueError("probe x = %g is not a grid node" % PROBE)
    return i


def rel_rms(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)) / np.sqrt(np.mean(b ** 2)))


def case_f1(work):
    """Junting's reference solver against ours at c = 1, M = 0, her orifice outlet, t = 200."""
    from predecessor_benchmarks.solver_vs_junting.junting_reference import SolverConfig, solve
    f = work / "solver" / "F1.npz"
    if not f.exists():
        tg, sg = record("bb_s2026_r5", 200.0)
        fn = ForcingInterpolator(tg, sg)
        rj = solve(SolverConfig(nx=51, T=200.0, cfl=0.2, save_dt=0.005, outlet="impedance"),
                   forcing_fn=fn, verbose=False)
        ro = solve_mach(MachConfig(nx=51, T=200.0, cfl=0.2, save_dt=0.005, outlet="impedance",
                                   c_profile="constant", c0=1.0, mach=0.0), forcing_fn=fn, verbose=False)
        n = min(rj.t.size, ro.t.size)
        i = probe_index(ro.x)
        nums = dict(forcing_key="bb_s2026_r5", T=200.0, nx=51, probe_x=PROBE,
                    max_time_mismatch=float(np.max(np.abs(rj.t[:n] - ro.t[:n]))),
                    rel_rms_p=rel_rms(ro.p[:, :n], rj.p[:, :n]), rel_rms_u=rel_rms(ro.u[:, :n], rj.u[:, :n]),
                    max_abs_p_diff=float(np.max(np.abs(ro.p[:, :n] - rj.p[:, :n]))),
                    max_abs_p=float(np.max(np.abs(ro.p))))
        save(f, nums, t=ro.t[:n], p_ours=ro.p[i, :n], u_ours=ro.u[i, :n],
             p_ref=rj.p[i, :n], u_ref=rj.u[i, :n])
    return load(f)


def case_f2(work):
    """Victor's scheme against ours on his duct, to t = 50."""
    from predecessor_benchmarks.solver_vs_victor import victor_reference as vic
    from predecessor_benchmarks.solver_vs_victor.compare_victor_reference import VICTOR, victor_inlet_drive
    f = work / "solver" / "F2.npz"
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
                              c2_placement="inside", integrator="euler", save_dt=0.005, verbose=False)
        tv = rv["t"]
        po = np.array([np.interp(tv, ro.t, r) for r in ro.p])
        uo = np.array([np.interp(tv, ro.t, r) for r in ro.u])
        i = probe_index(ro.x)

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
        save(f, nums, t=tv, p_ours=po[i], u_ours=uo[i], p_ref=rv["p"][i], u_ref=rv["u"][i])
    return load(f)


def case_ours(work, fig):
    """This solver alone to t = 200 on the variable-c duct."""
    outlet, mach = SOLVER_CASES[fig]
    f = work / "solver" / ("%s.npz" % fig)
    if not f.exists():
        cfg = MachConfig(nx=51, c_profile="linear", c_a=A_TRUE, c_b=B_TRUE, mach=mach, outlet=outlet,
                         T=200.0, cfl=0.2, save_dt=0.005)
        tg, sg = record("bb_s2026_r0.2", 200.0)
        r = solve_mach(cfg, forcing_fn=ForcingInterpolator(tg, sg), verbose=False)
        skip = tools.default_skip(c_min=float(r.c.min()))
        bnd = tools.bounded_energy(r.energy_time, r.energy_t, skip)
        lam = np.linalg.eigvals(build_operator(cfg).matrix())
        i = probe_index(r.x)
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
        save(f, nums, t=r.t, p=r.p[i], u=r.u[i])
    return load(f)


def save(f, nums, **arrays):
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez(f, numbers=json.dumps(nums), **arrays)


def load(f):
    d = np.load(f)
    return json.loads(str(d["numbers"])), {k: d[k] for k in d.files if k != "numbers"}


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


def command(work, g, s):
    drv, mics, extra = GROUPS[g]
    return [PY, drv, *COMMON, *extra, "--mic-x", ",".join("%g" % v for v in mics),
            "--noise-seed", str(s), "--truth-path", str(truth_path(work)), "--outdir", str(run_dir(work, g, s))]


def filter_runs(work, workers):
    """Launch every run without a report; one BLAS thread each, so reruns are bit-identical."""
    for g, (_, mics, extra) in GROUPS.items():
        if "--bias-esn" in extra:
            d = np.load(ROOT / extra[extra.index("--bias-esn") + 1])
            if d["mic_x"].tolist() != list(mics) or float(d["mach"]) != 0.15:
                raise ValueError("%s: ESN mics %r / Mach %g do not fit the run's %r / 0.15"
                                 % (g, d["mic_x"].tolist(), float(d["mach"]), mics))
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    todo = [(g, s) for g in GROUPS for s in SEEDS
            if not (run_dir(work, g, s) / "report.json").exists()
            and not (run_dir(work, g, s) / "diverged.json").exists()]
    running = []
    while todo or running:
        while todo and len(running) < workers:
            g, s = todo.pop(0)
            run_dir(work, g, s).mkdir(parents=True, exist_ok=True)
            log = open(run_dir(work, g, s) / "run.log", "w")
            running.append((g, s, log, subprocess.Popen(command(work, g, s), cwd=ROOT, env=env,
                                                        stdout=log, stderr=subprocess.STDOUT)))
            print("started", g, s, flush=True)
        time.sleep(2)
        for item in list(running):
            g, s, log, proc = item
            if proc.poll() is not None:
                log.close()
                running.remove(item)
                print("finished", g, s, "exit", proc.returncode, flush=True)


def run_result(work, g, s):
    """Summary of one run; a run that diverged or whose bias stayed dead is reported, not dropped."""
    d = run_dir(work, g, s)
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
        rs = [run_result(work, g, s) for s in SEEDS]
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


# --- X1 ------------------------------------------------------------------------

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
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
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
    """X1 from the mismatched truth, noise seed 0: what the filter runs of F7/F8 saw."""
    import hashlib
    from parameter_ekf.src import ekf as E
    truth = make_truth(work)
    cfg = truth["config"]
    rows = [["name", "value", "unit"],
            ["source", "truth of F7/F8 (results.json deliverables/filter_runs/truth), made by "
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

def style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "font.family": "serif",
        "mathtext.fontset": "cm", "lines.linewidth": 1.0, "axes.linewidth": 0.6,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
        "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "pdf.fonttype": 42, "savefig.bbox": "tight"})
    return plt


def draw_pair(plt, arr, ref_label, ours_label, windows, symlog=None):
    """p (top row) and u (bottom row) at the probe; one column per time window."""
    fig, ax = plt.subplots(2, len(windows), figsize=(TEXTWIDTH, 3.8), sharex="col", squeeze=False)
    fig.subplots_adjust(wspace=0.3, hspace=0.15)
    for j, (t0, t1, sl, title) in enumerate(windows):
        m = (arr["t"] >= t0) & (arr["t"] <= t1)
        for i, q in enumerate(("p", "u")):
            a = ax[i, j]
            if "%s_ref" % q in arr:
                a.plot(arr["t"][m], arr["%s_ref" % q][m], color=SERIES[1], lw=0.9, label=ref_label)
                a.plot(arr["t"][m], arr["%s_ours" % q][m], color=SERIES[0], lw=0.8, ls="--", label=ours_label)
            else:
                a.plot(arr["t"][m], arr[q][m], color=SERIES[0], lw=0.6, label=ours_label)
            if sl:
                a.set_yscale("symlog", linthresh=sl[q])
                ticks = [v for v in (-10, -1, 0, 1, 10) if abs(v) <= 1.2 * np.max(np.abs(arr["%s_ref" % q][m]))]
                a.set_yticks(ticks, ["%g" % v for v in ticks])
            a.set_xlim(t0, t1)
        ax[0, j].set_title(title)
        ax[1, j].set_xlabel("t")
    ax[0, 0].set_ylabel(r"$p(x = %g, t)$" % PROBE)
    ax[1, 0].set_ylabel(r"$u(x = %g, t)$" % PROBE)
    if ref_label:
        fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="lower center",
                   bbox_to_anchor=(0.5, 0.97), ncol=2)
    return fig


def fig_solver(plt, fig, work):
    if fig == "F1":
        nums, arr = case_f1(work)
        return draw_pair(plt, arr, "Junting's solver", "this solver",
                         ((0, 200, None, "t = 0 to 200"), (198, 200, None, "last two time units"))), nums
    if fig == "F2":
        nums, arr = case_f2(work)
        # linear within the stable amplitude, logarithmic beyond, so his growth stays visible
        sl = {q: float(np.max(np.abs(arr["%s_ours" % q]))) for q in ("p", "u")}
        f = draw_pair(plt, arr, "Victor's scheme", "this solver",
                      ((0, 20, None, "t = 0 to 20, linear axis"), (0, 50, sl, "t = 0 to 50, symmetric-log axis")))
        return f, nums
    nums, arr = case_ours(work, fig)
    return draw_pair(plt, arr, None, "this solver",
                     ((0, 200, None, "t = 0 to 200"), (195, 200, None, "last five time units"))), nums


def fig_filter(plt, work, groups):
    """(a) a(t), (b) b(t), (c) c(x) at the end, (d) p(x), u(x) at the end; seed 0."""
    import matplotlib.gridspec as gs
    truth = np.load(truth_path(work))
    fig = plt.figure(figsize=(TEXTWIDTH, 5.4))
    g = gs.GridSpec(4, 2, figure=fig, hspace=0.9, wspace=0.32)
    axa, axc = fig.add_subplot(g[0:2, 0]), fig.add_subplot(g[0:2, 1])
    axb = fig.add_subplot(g[2:4, 0], sharex=axa)
    axp = fig.add_subplot(g[2, 1])
    axu = fig.add_subplot(g[3, 1], sharex=axp)
    x = np.linspace(0.0, 1.0, 51)
    k_end = int(np.argmin(np.abs(truth["t"] - 20.0)))
    for (grp, color, ls, label) in groups:
        d = run_dir(work, grp, 0)
        h, fl = np.load(d / "ab_history.npz"), np.load(d / "fields.npz")
        for a, k in ((axa, "a"), (axb, "b")):
            sd = np.sqrt(h["var_" + k])
            a.fill_between(h["t"], h[k] - 2 * sd, h[k] + 2 * sd, color=color, alpha=0.18, lw=0)
            a.plot(h["t"], h[k], color=color, ls=ls, label=label)
        axc.plot(x, h["a"][-1] + h["b"][-1] * x, color=color, ls=ls)
        axp.plot(fl["x"], fl["p"][-1], color=color, ls=ls)
        axu.plot(fl["x"], fl["u"][-1], color=color, ls=ls)
    for a, v, k in ((axa, A_TRUE, "a"), (axb, B_TRUE, "b")):
        a.axhline(v, color=INK, ls="--", lw=0.8, label="truth")
        a.set_ylabel(k)
        a.set_xlim(0, 20)
    for a in (axa, axb):
        lines = [l.get_ydata()[np.asarray(l.get_xdata()) >= 1.0] for l in a.get_lines() if len(l.get_xdata()) > 2]
        lo = min(min(np.min(v) for v in lines), a.get_lines()[-1].get_ydata()[0])
        hi = max(max(np.max(v) for v in lines), a.get_lines()[-1].get_ydata()[0])
        pad = 0.15 * (hi - lo)
        a.set_ylim(lo - pad, hi + pad)
    axb.set_xlabel("t")
    axc.plot(x, A_TRUE + B_TRUE * x, color=INK, ls="--", lw=0.8)
    axp.plot(truth["x"], truth["p"][:, k_end], color=INK, ls="--", lw=0.8)
    axu.plot(truth["x"], truth["u"][:, k_end], color=INK, ls="--", lw=0.8)
    for a in (axa, axp):
        a.tick_params(labelbottom=False)
    axp.set_ylabel("p")
    axu.set_ylabel("u")
    axu.set_xlabel("x")
    axc.set_xlabel("x")
    for a, t in ((axa, "(a) a(t)"), (axb, "(b) b(t)"), (axc, "(c) c(x) at t = 20"),
                 (axp, "(d) p(x) and u(x) at t = 20")):
        a.set_title(t, loc="left")
    axc.set_ylabel("c")
    fig.legend(*axa.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=3)
    return fig


def draw(plt, fig, work):
    if fig == "F7":
        f = fig_filter(plt, work, (("EKFMatchedTen", SERIES[0], "-", "EKF, matched M, 10 mics"),
                                   ("EKFMatchedFive", SERIES[0], "--", "EKF, matched M, 5 mics"),
                                   ("EKFMismatchedTen", SERIES[1], "-", "EKF, filter M = 0, 10 mics"),
                                   ("EKFMismatchedFive", SERIES[1], "--", "EKF, filter M = 0, 5 mics")))
        return f, None
    if fig == "F8":
        f = fig_filter(plt, work, (("BaEKFMismatchedTen", SERIES[2], "-", "BaEKF, filter M = 0, 10 mics"),
                                   ("BaEKFMismatchedFive", SERIES[2], "--", "BaEKF, filter M = 0, 5 mics")))
        return f, None
    return fig_solver(plt, fig, work)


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


def check():
    doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    dl = doc.get("deliverables", {})
    bad = []
    for f, name in NAMES.items():
        for ext in ("pdf", "png"):
            if not (FIGS / ("%s_%s.%s" % (f, name, ext))).exists():
                bad.append("%s_%s.%s missing" % (f, name, ext))
        if not dl.get("figures", {}).get(f, {}).get("caption"):
            bad.append("%s: no caption in results.json" % f)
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
        print("MISSING", b)
    print("%d figures, %d problems" % (len(NAMES), len(bad)))
    sys.exit(1 if bad else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true", help="store the numbers even where they differ")
    ap.add_argument("--work", default=str(Path(tempfile.gettempdir()) / "acoustic_thesis_work"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only", default=None, help="comma-separated figures, e.g. F2,F7")
    args = ap.parse_args()
    if args.check:
        check()
    work = Path(args.work)
    figs = args.only.split(",") if args.only else list(NAMES)
    t0 = time.time()
    if any(f in ("F7", "F8") for f in figs) or not args.only:
        make_truth(work)
        filter_runs(work, args.workers)

    doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    dl = doc.setdefault("deliverables", {})
    new = json.loads(json.dumps(dl))      # a deep copy: dl stays the stored state
    plt = style()
    FIGS.mkdir(parents=True, exist_ok=True)
    for f in figs:
        fig, nums = draw(plt, f, work)
        stem = FIGS / ("%s_%s" % (f, NAMES[f]))
        fig.savefig(stem.with_suffix(".pdf"))
        fig.savefig(stem.with_suffix(".png"), dpi=200)
        plt.close(fig)
        new.setdefault("figures", {})[f] = dict(file="results/figures/%s_%s.pdf" % (f, NAMES[f]),
                                                caption=CAPTIONS[f])
        if nums is not None:
            new.setdefault("solver", {})[f] = nums
        print("wrote", stem.name, flush=True)
    if any(f in ("F7", "F8") for f in figs):
        new["filter_runs"] = filter_numbers(work)
    if not args.only:
        new["x1"] = make_x1(work)
        print("wrote results/data/generated_data.xlsx")
    diffs = [d for k in ("solver", "filter_runs", "x1") if k in dl and k in new
             for d in compare(dl[k], new[k], "/" + k)]
    if diffs and not args.update:
        for d in diffs[:30]:
            print("DIFFERS", *d)
        sys.exit("%d stored numbers differ from the recomputed ones; nothing written to "
                 "results.json (--update to accept)" % len(diffs))
    new["about"] = ("written by env/tools/export_figures.py; the runs behind filter_runs are "
                    "recomputed from the commands recorded per run (<work> = any directory)")
    doc["deliverables"] = new
    RESULTS.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print("results.json deliverables %s; %.0f s" % ("updated" if diffs else "match", time.time() - t0))


if __name__ == "__main__":
    main()
