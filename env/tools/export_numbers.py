"""Every number the thesis quotes, as LaTeX macros read from results/results.json alone.

    python env/tools/export_numbers.py           # write report/generated/numbers.tex
    python env/tools/export_numbers.py --check   # fail if it is stale or a value is missing

The thesis text writes \\ConvOrderOurs, never 3.06. Rules:
- every macro is read from results/results.json; a missing key raises, so a stale value
  can never be emitted, and the line of each macro names the JSON pointer it came from;
- names say where the number is from: ...pub = published by someone else (copied into
  results.json from references/reference_values.json), ...Ours = measured in this repo;
- the number of significant figures is set per format, in FMT, and nowhere else;
- macros expand in text or math mode (\\ensuremath).
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "results.json"
OUT = ROOT / "report" / "generated" / "numbers.tex"


def _sci(v, sig):
    if v == 0:
        return "0"
    e = int(np.floor(np.log10(abs(v))))
    m = v / 10 ** e
    if round(abs(m), sig - 1) >= 10:
        m, e = m / 10, e + 1
    if e == 0:
        return "%.*f" % (sig - 1, m)
    return "%.*f\\times 10^{%d}" % (sig - 1, m, e)


# significant figures, set here once
FMT = {
    "sci4": lambda v: _sci(v, 4),
    "sci3": lambda v: _sci(v, 3),       # spreads, residuals, round-off
    "sci2": lambda v: _sci(v, 2),
    "fix5": lambda v: "%.5f" % v,       # a, b
    "fix4": lambda v: "%.4f" % v,
    "fix3": lambda v: "%.3f" % v,       # NMSE, correlation, t
    "fix2": lambda v: "%.2f" % v,       # convergence order, ratios
    "pct1": lambda v: "%.1f" % v,       # percent, value already in %
    "pct2": lambda v: "%.2f" % v,
    "spct2": lambda v: "%+.2f" % v,     # signed percent
    "int": lambda v: "%d" % int(round(v)),
}

_doc = None


def doc():
    global _doc
    if _doc is None:
        if not RESULTS.exists():
            raise FileNotFoundError("results/results.json is missing")
        _doc = json.loads(RESULTS.read_text(encoding="utf-8"))
    return _doc


def esc(k):
    return str(k).replace("~", "~0").replace("/", "~1")


def get(*keys):
    """(value, JSON pointer) of results.json[k0][k1]...; raises on a missing or null key."""
    d = doc()
    for k in keys:
        if isinstance(d, list):
            d = d[k]
        elif k not in d:
            raise KeyError("results.json has no key %r (path %r)" % (k, keys))
        else:
            d = d[k]
    if d is None:
        raise ValueError("results.json %r is null" % (keys,))
    return d, "/" + "/".join(esc(k) for k in keys)


def run(rid, *keys):
    """A run's report.json, as harvested."""
    return get("filters", rid, "files", "report", *keys)


def study(name, path, *keys):
    return get("studies", name, "files", path, *keys)


def solver(path, *keys):
    return get("solver", "files", path, *keys)


def pub(key):
    return get("published", "junting", key, "value")


def gap_closed(off, on, key):
    """Percent of the bias-off parameter error the bias model removes."""
    true, p1 = run(off, "truth", key)
    fo, p2 = run(off, "final", key)
    fn, p3 = run(on, "final", key)
    return 100.0 * (1.0 - abs(fn - true) / abs(fo - true)), "%s, %s" % (p2, p3)


def ratio(num, den):
    (a, pa), (b, pb) = num, den
    return a / b, "%s / %s" % (pa, pb)


def scaled(v, f):
    return v[0] * f, v[1]


C = "solver_vs_junting/collapse/collapse.json"
J = "solver_vs_junting/junting_case/junting_comparison_report.json"
V = "solver_vs_victor/victor_case/victor_comparison_report.json"
ST = "solver_vs_victor/scheme_stability/stability.json"
V3 = "acoustic_solver/self_verification/v3_verification_report.json"
V3M = "acoustic_solver/self_verification/main_new_case/main_new_case_report.json"
BW = "bias_aware_ekf/bandwidth_sweep/summary.json"
OL = "bias_aware_ekf/openloop/openloop.json"
MMM = "mmm_cross_check/mmm_cross_check/mmm_cross_check.json"
S2B = "bias_aware_ekf/bias_stage2b_esn/n20"
# macro names are letters only
BW_CUT = {0.3: "ZeroThree", 0.5: "ZeroFive", 0.64: "ZeroSixFour", 1.0: "One", 1.5: "OneFive",
          2.33: "TwoThreeThree"}
BW_GROUP = {("1_0", "off"): "OffPriorNear", ("4_-2", "off"): "OffPriorFar",
            ("1_0", "on"): "ESNPriorNear", ("4_-2", "on"): "ESNPriorFar"}
NUM = {"0.1": "One", "0.2": "Two", "0.3": "Three"}


def mmm_case(name):
    cases, p = study("mmm_cross_check", MMM, "cases")
    i = next(i for i, c in enumerate(cases) if c["case"] == name)
    return i


def openloop(m):
    rows, _ = study("openloop", OL)
    return next(i for i, r in enumerate(rows) if abs(r["mach"] - m) < 1e-9)


# (macro, format, value-and-pointer function)
def entries():
    E = []

    def add(name, fmt, fn):
        E.append((name, fmt, fn))

    # published, Yao et al.
    for f, fl in (("p", "P"), ("u", "U")):
        for n, nl in (("clean", "Clean"), ("noisy", "Noisy")):
            for m in ("EKF", "PINN", "MMM"):
                add("JuntingAcc%s%s%spub" % (fl, nl, m), "pct2",
                    lambda k="acc_%s_%s_%s" % (f, n, m): pub(k))
    add("JuntingStiffnesspub", "int", lambda: pub("stiffness"))

    # solver
    add("CollapseJuntingAnechoicOurs", "sci2", lambda: solver(C, "cases", "anechoic", "rel_rms_p"))
    add("CollapseJuntingImpedanceOurs", "sci2", lambda: solver(C, "cases", "impedance", "rel_rms_p"))
    add("TravellingWaveErrOurs", "sci2", lambda: solver(V3, "A_collapse", "junting_vs_analytical"))
    add("ConvOrderOurs", "fix2", lambda: solver(J, "convergence", "observed_order"))
    add("ConvOrderUniformMachOurs", "fix2", lambda: solver(V3, "D_convergence", "uniform_mean_flow", "observed_order"))
    add("ConvOrderVaryingMachOurs", "fix2", lambda: solver(V3, "D_convergence", "varying_mean_flow", "observed_order"))
    add("ReflJuntingOurs", "pct2", lambda: scaled(solver(J, "reflection_vs_model", "mean_relative_complex_error"), 100))
    add("ReflVictorOurs", "pct2", lambda: scaled(solver(V, "B_reflection", "mean_relative_complex_error"), 100))
    add("AnechoicResidualOurs", "sci2", lambda: solver(J, "R_anechoic", "mean_abs_R_in_band"))
    add("AnechoicResidualMachOurs", "sci2", lambda: solver(V3M, "anechoic_outlet", "mean_abs_R_in_band"))
    add("HeadToHeadCorrOurs", "fix3", lambda: solver(V, "C_headtohead", "corrected_b0_equals_dsdt", "correlation"))
    add("VictorUsableUntilOurs", "int", lambda: solver(V, "E_full_window", "victor_usable_until"))
    add("GrowthVictorOurs", "fix5", lambda: solver(ST, "victor_inlet", "max_growth_rate"))
    add("GrowthVictorSATOurs", "fix5", lambda: solver(ST, "victor_sat_inlet", "max_growth_rate"))
    add("GrowthVictorTtwentyOurs", "pct1", lambda: solver(ST, "victor_inlet", "amplification_at_t20"))
    add("UnstableModesVictorOurs", "int", lambda: solver(ST, "victor_inlet", "n_unstable_modes"))
    add("ModesVictorOurs", "int", lambda: solver(ST, "victor_inlet", "n_modes"))
    add("GrowthSolverOurs", "fix5", lambda: solver(ST, "this_solver_M0", "max_growth_rate"))
    add("GrowthSolverMachOurs", "fix5", lambda: solver(ST, "this_solver_M0.15", "max_growth_rate"))

    # Stage 1
    for tag, d in (("Tfive", "t5"), ("Ttwenty", "t20"), ("GridMismatch", "gridmismatch")):
        rid = "parameter_ekf/stage1_baseline/" + d
        add("aStageOne%sOurs" % tag, "fix5", lambda r=rid: run(r, "final", "a"))
        add("bStageOne%sOurs" % tag, "fix5", lambda r=rid: run(r, "final", "b"))
        add("MSEcStageOne%sOurs" % tag, "sci4", lambda r=rid: get("filters", r, "summary", "mse_c"))
    rid = "parameter_ekf/stage1_long_t200"
    add("aErrLongOurs", "spct2", lambda r=rid: run(r, "final", "a_err_pct"))
    add("bErrLongOurs", "spct2", lambda r=rid: run(r, "final", "b_err_pct"))
    # ablation
    for r in ("A", "B", "C", "C2", "D", "D2"):
        rid = "parameter_ekf/ablation_Q/" + r
        add("aErrAblation%sOurs" % r.replace("2", "two"), "spct2", lambda r=rid: run(r, "final", "a_err_pct"))
        add("MSEcAblation%sOurs" % r.replace("2", "two"), "sci3", lambda r=rid: get("filters", r, "summary", "mse_c"))
    # Stage 2A / 2B
    for m, ml in NUM.items():
        rid = "parameter_ekf/bias_stage2a_mismatch/mis_M" + m
        add("aErrMismatchM%sOurs" % ml, "spct2", lambda r=rid: run(r, "final", "a_err_pct"))
        add("bErrMismatchM%sOurs" % ml, "spct2", lambda r=rid: run(r, "final", "b_err_pct"))
        off, on = "%s/off_M%s" % (S2B, m), "%s/on_M%s" % (S2B, m)
        add("GapAESNM%sOurs" % ml, "pct1", lambda off=off, on=on: gap_closed(off, on, "a"))
        add("GapBESNM%sOurs" % ml, "pct1", lambda off=off, on=on: gap_closed(off, on, "b"))
        for side, d in (("Off", off), ("On", on)):
            add("InnovESN%sM%sOurs" % (side, ml), "fix2",
                lambda d=d: ratio(run(d, "innov_rms_last_unit"), run(d, "filter", "sigma_obs")))

    # open-loop bias, teacher-forced ESN on a held-out duct
    for m, ml in ((0.1, "One"), (0.15, "OneFive"), (0.2, "Two"), (0.3, "Three")):
        add("NMSEOpenLoopM%sOurs" % ml, "fix3", lambda m=m: study("openloop", OL, openloop(m), "nmse_fig_vs_bias"))
        add("CorrOpenLoopM%sOurs" % ml, "fix3", lambda m=m: study("openloop", OL, openloop(m), "corr_fig_vs_bias"))
        add("MaxBfClosedM%sOurs" % ml, "fix3",
            lambda m=m: study("openloop", OL, openloop(m), "closed_loop", "max_abs_bf"))

    # bandwidth sweep: every measured group; a group not measured has no macro
    groups, _ = study("bandwidth_sweep", BW, "groups")
    for name, g in groups.items():
        tag = BW_CUT[g["he_cut"]] + BW_GROUP[(g["prior"], g["bias"])]
        add("DivergedBand%sOurs" % tag, "int", lambda n=name: study("bandwidth_sweep", BW, "groups", n, "n_diverged"))
        if "mse_ab" in g:
            for k, kl, f in (("mse_ab", "MSEab", "sci3"), ("sd_b", "Sdb", "sci2"), ("sd_a", "Sda", "sci2"),
                             ("b_err_sigma", "BerrSigma", "int"), ("innov_over_sigma", "Innov", "fix2")):
                add("%sBand%sOurs" % (kl, tag), f,
                    lambda n=name, k=k: study("bandwidth_sweep", BW, "groups", n, k, "median"))
                if k == "mse_ab":
                    for s, sl in (("min", "Min"), ("max", "Max")):
                        add("MSEabBand%s%sOurs" % (tag, sl), "sci3",
                            lambda n=name, s=s: study("bandwidth_sweep", BW, "groups", n, "mse_ab", s))
            add("aBand%sOurs" % tag, "fix4", lambda n=name: study("bandwidth_sweep", BW, "groups", n, "a", "median"))
            add("bBand%sOurs" % tag, "fix4", lambda n=name: study("bandwidth_sweep", BW, "groups", n, "b", "median"))
    for c, cl in BW_CUT.items():
        add("HeNinetyNineBand%sOurs" % cl, "fix2",
            lambda n="He%g_prior1_0_off" % c: study("bandwidth_sweep", BW, "groups", n, "record", "welch_he_99"))
    add("RmsBandOurs", "sci3", lambda: study("bandwidth_sweep", BW, "groups", "He2.33_prior1_0_off", "record", "rms"))
    add("BiasGainBandTwoThreeThreeOurs", "fix2", lambda: ratio(
        study("bandwidth_sweep", BW, "groups", "He2.33_prior1_0_off", "mse_ab", "median"),
        study("bandwidth_sweep", BW, "groups", "He2.33_prior1_0_on", "mse_ab", "median")))

    # MMM
    for c, cl in (("J", "Junting"), ("V", "Victor"), ("S1", "StageOne"), ("V63", "SixThree")):
        add("MMMRefl%sOurs" % cl, "pct1",
            lambda c=c: scaled(study("mmm_cross_check", MMM, "cases", mmm_case(c), "mmm", "10", "R_err"), 100))
        add("FullRefl%sOurs" % cl, "pct2",
            lambda c=c: scaled(study("mmm_cross_check", MMM, "cases", mmm_case(c), "R_err_full_field"), 100))
    for n, nl in (("5", "Five"), ("3", "Three")):
        add("MMMReflVictor%sOurs" % nl, "pct1",
            lambda n=n: scaled(study("mmm_cross_check", MMM, "cases", mmm_case("V"), "mmm", n, "R_err"), 100))
    for f, fl in (("p", "P"), ("u", "U")):
        add("MMMAcc%sCleanJuntingOurs" % fl, "pct1",
            lambda f=f: scaled(study("mmm_cross_check", MMM, "cases", mmm_case("J"), "accuracy_no_noise", f), 100))
        add("MMMAcc%sNoisyJuntingOurs" % fl, "pct1",
            lambda f=f: scaled(study("mmm_cross_check", MMM, "cases", mmm_case("J"), "accuracy_snr10dB", f), 100))

    # the filter runs of figures 30-51 (export_figures.py), medians over the noise seeds
    dl = doc().get("deliverables", {}).get("filter_runs", {}).get("groups", {})
    for g in sorted(dl):
        tag = g                     # group names are letters only, e.g. BaEKFMismatchedFive
        for k, kl, f in (("a", "a", "fix4"), ("b", "b", "fix4"), ("a_err_pct", "aErr", "spct2"),
                         ("b_err_pct", "bErr", "spct2"), ("mse_ab", "MSEab", "sci3"),
                         ("innov_rms_over_sigma", "Innov", "fix2")):
            add("%sDeliv%sOurs" % (kl, tag), f,
                lambda g=g, k=k: get("deliverables", "filter_runs", "groups", g, k, "median"))
    return E


def render():
    lines = ["% Generated by env/tools/export_numbers.py from results/results.json. Do not edit.",
             "% Every macro: the JSON pointer it was read from.", ""]
    seen = set()
    for name, fmt, fn in entries():
        if name in seen:
            raise ValueError("duplicate macro %s" % name)
        if not name.isalpha():
            raise ValueError("macro name %r: letters only" % name)
        seen.add(name)
        v, ptr = fn()
        v = float(v)
        if not np.isfinite(v):
            raise ValueError("%s is not finite" % name)
        lines.append("\\newcommand{\\%s}{\\ensuremath{%s}}%% %s" % (name, FMT[fmt](v), ptr))
    return "\n".join(lines) + "\n", len(seen)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text, n = render()
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("report/generated/numbers.tex is missing or stale; run export_numbers.py")
            sys.exit(1)
        print("numbers.tex up to date, %d macros" % n)
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print("wrote report/generated/numbers.tex, %d macros" % n)


if __name__ == "__main__":
    main()
