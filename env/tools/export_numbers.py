"""Every number the thesis quotes, as LaTeX macros read from the result files.

    python env/tools/export_numbers.py           # write report/generated/numbers.tex
    python env/tools/export_numbers.py --check   # fail if it is stale or a source is missing

The thesis text writes \\MSEabVictorEKFpub, never 6.029e-4. Rules:
- every macro comes from a result or comparison file of an area; a missing file
  or key raises, so a stale value can never be emitted;
- names say where the number is from: ...pub = published by someone else
  (references/reference_values.json, which must agree verbatim with
  references/README.md, section "Reference values"), ...Ours = measured in this repo;
- the number of significant figures is set per format, in FMT, and nowhere else;
- macros expand in text or math mode (\\ensuremath).
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from new_ekf.src.ekf import mse_c

OUT = ROOT / "report" / "generated" / "numbers.tex"
REF_JSON = "references/reference_values.json"
REF_MD = ROOT / "references" / "README.md"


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
    "sci4": lambda v: _sci(v, 4),       # MSE_c, published to 4 figures
    "sci3": lambda v: _sci(v, 3),       # spreads, residuals, round-off
    "sci2": lambda v: _sci(v, 2),
    "fix5": lambda v: "%.5f" % v,       # a, b
    "fix4": lambda v: "%.4f" % v,       # a, b from Victor's logs (printed to 4 decimals)
    "fix3": lambda v: "%.3f" % v,       # NMSE, correlation, t
    "fix2": lambda v: "%.2f" % v,       # convergence order, ratios
    "pct1": lambda v: "%.1f" % v,       # percent, value already in %
    "pct2": lambda v: "%.2f" % v,
    "spct2": lambda v: "%+.2f" % v,     # signed percent
    "int": lambda v: "%d" % int(round(v)),
}

_cache = {}


def load(path):
    if path not in _cache:
        f = ROOT / path
        if not f.exists():
            raise FileNotFoundError("numbers source missing: %s" % path)
        _cache[path] = json.loads(f.read_text(encoding="utf-8"))
    return _cache[path]


def dig(path, *keys):
    d = load(path)
    for k in keys:
        if isinstance(d, list):
            d = d[k]
        elif k not in d:
            raise KeyError("%s has no key %r (path %r)" % (path, k, keys))
        else:
            d = d[k]
    if d is None:
        raise ValueError("%s %r is null" % (path, keys))
    return d


def pub(group, key):
    entry = dig(REF_JSON, group, key)
    if entry["text"] not in REF_MD.read_text(encoding="utf-8"):
        raise ValueError("reference_values.json %s/%s text %r is not in references/README.md"
                         % (group, key, entry["text"]))
    return entry["value"]


def report_mse_c(run, which="final"):
    """MSE_c of a run_ekf report, on its filter grid; older reports from (a, b)."""
    rep = load(run + "/report.json")
    row = rep[which]
    if "mse_c" in row:
        return row["mse_c"]
    x = np.linspace(0.0, 1.0, int(rep["filter"]["nx"]))
    return mse_c(row["a"], row["b"], rep["truth"]["a"], rep["truth"]["b"], x)


def gap_closed(off, on, key):
    """Percent of the bias-off parameter error the bias model removes."""
    fo, fn = load(off + "/report.json"), load(on + "/report.json")
    true = fo["truth"][key]
    return 100.0 * (1.0 - abs(fn["final"][key] - true) / abs(fo["final"][key] - true))


V01 = "results_all/solver_vs_junting/junting_case/junting_comparison_report.json"
V02 = "results_all/solver_vs_victor/victor_case/victor_comparison_report.json"
V03 = "results_all/new_solver/self_verification/v3_verification_report.json"
V03M = "results_all/new_solver/self_verification/main_new_case/main_new_case_report.json"
V03C = "results_all/solver_vs_junting/collapse/collapse.json"
V04 = "results_all/solver_vs_victor/scheme_stability/stability.json"
V05 = "results_all/baekf_vs_victor/prose_settings/summary.json"
V06 = "results_all/baekf_vs_victor/openloop_fig623/openloop.json"
V07 = "results_all/mmm_cross_check/mmm_cross_check/mmm_cross_check.json"
S1 = "results_all/new_ekf/stage1_baseline"
S2B = "results_all/new_baekf/bias_stage2b_esn/n20"
HC = "results_all/baekf_vs_victor/his_conditions/summary.json"
L2 = "results_all/baekf_vs_victor/level2/level2.json"
BW = "results_all/new_baekf/bandwidth_sweep/summary.json"
# macro names are letters only
BW_CUT = {0.3: "ZeroThree", 0.5: "ZeroFive", 0.64: "ZeroSixFour", 1.0: "One", 1.5: "OneFive",
          2.33: "TwoThreeThree"}
BW_GROUP = {("1_0", "off"): "OffOursPrior", ("4_-2", "off"): "OffHisPrior",
            ("1_0", "on"): "ESNOursPrior", ("4_-2", "on"): "ESNHisPrior"}


def mmm_case(name):
    return next(c for c in load(V07)["cases"] if c["case"] == name)


def openloop(m):
    return next(r for r in load(V06) if abs(r["mach"] - m) < 1e-9)


# (macro, format, sources, value): sources are the files the value is read from
def entries():
    E = []

    def add(name, fmt, sources, fn):
        E.append((name, fmt, sources, fn))

    # published, Victor
    # his 6.3 headline is a parameter MSE, 0.5(da^2 + db^2): MSEab; his 6.1 one is over c(x)
    for name, key, fmt in (("MSEabVictorEKFpub", "MSEab_EKF_6_3", "sci4"),
                           ("MSEabVictorBaEKFpub", "MSEab_BaEKF_6_3", "sci4"),
                           ("MSEcVictorSixOnepub", "MSEc_6_1", "sci4"),
                           ("MachVictorSixThreepub", "mach_6_3", "fix2"),
                           ("DtVictorSixThreepub", "dt_6_3", "sci2"),
                           ("RVictorSixThreepub", "R_6_3", "sci2"),
                           ("PVictorSixThreepub", "P_6_3", "fix2"),
                           ("QVictorSixThreepub", "Q_6_3", "sci2"),
                           ("QVictorBaEKFPerUnitTimepub", "Q_per_unit_time_BaEKF_6_3", "fix2"),
                           ("QVictorEKFPerUnitTimepub", "Q_per_unit_time_EKF_6_3", "sci2"),
                           ("NoiseVictorpub", "noise_sigma", "fix2"),
                           ("EsnUnitsVictorpub", "esn_units", "int")):
        add(name, fmt, [REF_JSON], lambda k=key: pub("victor", k))
    add("GapVictorpub", "pct1", [REF_JSON], lambda: 100 * (pub("victor", "MSEab_EKF_6_3")
        - pub("victor", "MSEab_BaEKF_6_3")) / pub("victor", "MSEab_EKF_6_3"))
    # published, Junting
    for f, fl in (("p", "P"), ("u", "U")):
        for n, nl in (("clean", "Clean"), ("noisy", "Noisy")):
            for m in ("EKF", "PINN", "MMM"):
                add("JuntingAcc%s%s%spub" % (fl, nl, m), "pct2", [REF_JSON],
                    lambda k="acc_%s_%s_%s" % (f, n, m): pub("junting", k))
    add("JuntingStiffnesspub", "int", [REF_JSON], lambda: pub("junting", "stiffness"))

    # solver validation
    add("CollapseJuntingAnechoicOurs", "sci2", [V03C], lambda: dig(V03C, "cases", "anechoic", "rel_rms_p"))
    add("CollapseJuntingImpedanceOurs", "sci2", [V03C], lambda: dig(V03C, "cases", "impedance", "rel_rms_p"))
    add("TravellingWaveErrOurs", "sci2", [V03], lambda: dig(V03, "A_collapse", "junting_vs_analytical"))
    add("ConvOrderOurs", "fix2", [V01], lambda: dig(V01, "convergence", "observed_order"))
    add("ConvOrderUniformMachOurs", "fix2", [V03], lambda: dig(V03, "D_convergence", "uniform_mean_flow", "observed_order"))
    add("ConvOrderVaryingMachOurs", "fix2", [V03], lambda: dig(V03, "D_convergence", "varying_mean_flow", "observed_order"))
    add("ReflJuntingOurs", "pct2", [V01], lambda: 100 * dig(V01, "reflection_vs_model", "mean_relative_complex_error"))
    add("ReflVictorOurs", "pct2", [V02], lambda: 100 * dig(V02, "B_reflection", "mean_relative_complex_error"))
    add("AnechoicResidualOurs", "sci2", [V01], lambda: dig(V01, "R_anechoic", "mean_abs_R_in_band"))
    add("AnechoicResidualMachOurs", "sci2", [V03M], lambda: dig(V03M, "anechoic_outlet", "mean_abs_R_in_band"))
    add("HeadToHeadCorrOurs", "fix3", [V02], lambda: dig(V02, "C_headtohead", "corrected_b0_equals_dsdt", "correlation"))
    add("GrowthVictorOurs", "fix5", [V04], lambda: dig(V04, "victor_inlet", "max_growth_rate"))
    add("GrowthVictorSATOurs", "fix5", [V04], lambda: dig(V04, "victor_sat_inlet", "max_growth_rate"))
    add("GrowthVictorTtwentyOurs", "pct1", [V04], lambda: dig(V04, "victor_inlet", "amplification_at_t20"))
    add("GrowthSolverOurs", "fix5", [V04], lambda: dig(V04, "this_solver_M0", "max_growth_rate"))

    # Stage 1
    for tag, d in (("Tfive", "t5"), ("Ttwenty", "t20"), ("GridMismatch", "gridmismatch")):
        run = "%s/%s" % (S1, d)
        add("aStageOne%sOurs" % tag, "fix5", [run + "/report.json"], lambda r=run: dig(r + "/report.json", "final", "a"))
        add("bStageOne%sOurs" % tag, "fix5", [run + "/report.json"], lambda r=run: dig(r + "/report.json", "final", "b"))
        add("MSEcStageOne%sOurs" % tag, "sci4", [run + "/report.json"], lambda r=run: report_mse_c(r))
    run = "results_all/new_ekf/stage1_long_t200"
    add("aErrLongOurs", "spct2", [run + "/report.json"], lambda: dig(run + "/report.json", "final", "a_err_pct"))
    add("bErrLongOurs", "spct2", [run + "/report.json"], lambda: dig(run + "/report.json", "final", "b_err_pct"))
    # ablation
    for r in ("A", "B", "C", "C2", "D", "D2"):
        p = "results_all/new_ekf/ablation_Q/%s/report.json" % r
        add("aErrAblation%sOurs" % r.replace("2", "two"), "spct2", [p], lambda p=p: dig(p, "final", "a_err_pct"))
        add("MSEcAblation%sOurs" % r.replace("2", "two"), "sci3", [p],
            lambda r=r: report_mse_c("results_all/new_ekf/ablation_Q/" + r))
    # Stage 2A / 2B
    for m, ml in (("0.1", "One"), ("0.2", "Two"), ("0.3", "Three")):
        p = "results_all/new_ekf/bias_stage2a_mismatch/mis_M%s/report.json" % m
        add("aErrMismatchM%sOurs" % ml, "spct2", [p], lambda p=p: dig(p, "final", "a_err_pct"))
        add("bErrMismatchM%sOurs" % ml, "spct2", [p], lambda p=p: dig(p, "final", "b_err_pct"))
        off, on = "%s/off_M%s" % (S2B, m), "%s/on_M%s" % (S2B, m)
        srcs = [off + "/report.json", on + "/report.json"]
        add("GapAESNM%sOurs" % ml, "pct1", srcs, lambda off=off, on=on: gap_closed(off, on, "a"))
        add("GapBESNM%sOurs" % ml, "pct1", srcs, lambda off=off, on=on: gap_closed(off, on, "b"))
        for side, d in (("Off", off), ("On", on)):
            add("InnovESN%sM%sOurs" % (side, ml), "fix2", [d + "/report.json"],
                lambda d=d: dig(d + "/report.json", "innov_rms_last_unit")
                / dig(d + "/report.json", "filter", "sigma_obs"))

    # Victor 6.3 on this filter
    for r in ("A", "C", "E2", "F", "G", "H"):
        rn = r.replace("2", "two")
        add("MSEcSixThree%sOurs" % rn, "sci4", [V05], lambda r=r: dig(V05, "runs", r, "mse_c"))
        add("MSEabSixThree%sOurs" % rn, "sci4", [V05], lambda r=r: dig(V05, "runs", r, "mse_ab"))
        # on his metric, against his BaEKF
        add("RatioSixThree%sOurs" % rn, "fix2", [V05],
            lambda r=r: dig(V05, "runs", r, "mse_ab") / dig(V05, "published", "MSEab_BaEKF"))
    for r in ("B", "D", "E"):
        add("tDivSixThree%sOurs" % r, "fix3", [V05], lambda r=r: dig(V05, "runs", r, "t_fail"))
    for r in ("C", "G", "H"):
        for metric, ml in (("mse_ab", "Ab"), ("mse_c", "C")):
            for stat, sl, f in (("median", "Median", "sci3"), ("min", "Min", "sci3"),
                                ("max", "Max", "sci3"), ("max_over_min", "Spread", "fix2")):
                add("Seeds%s%s%sOurs" % (ml, r, sl), f, [V05],
                    lambda r=r, m=metric, s=stat: dig(V05, "seeds", r, m, s))
    add("aSixThreeCOurs", "fix5", [V05], lambda: dig(V05, "runs", "C", "a"))
    add("bSixThreeCOurs", "fix5", [V05], lambda: dig(V05, "runs", "C", "b"))
    add("sdaSixThreeHOurs", "fix2", [V05], lambda: dig(V05, "runs", "H", "sd_a"))
    add("sdaSixThreeCOurs", "sci2", [V05], lambda: dig(V05, "runs", "C", "sd_a"))

    # Victor's 6.3 conditions, forcing and prior (his metric, medians over six seeds)
    for c, cl in (("off_ours_prior", "OffOursPrior"), ("esn_bb_ours_prior", "ESNBbOursPrior"),
                  ("esn_victor_ours_prior", "ESNVictorOursPrior"), ("off", "OffHisPrior"),
                  ("esn_victor", "ESNVictorHisPrior"), ("hiscov_off", "HisCovOff")):
        add("MSEabHisCond%sOurs" % cl, "sci3", [HC], lambda c=c: dig(HC, "baekf", c, "mse_ab", "median"))
        add("RatioHisCond%sOurs" % cl, "fix2", [HC],
            lambda c=c: dig(HC, "baekf", c, "mse_ab", "median") / dig(HC, "published", "BaEKF"))
        add("DivergedHisCond%sOurs" % cl, "int", [HC], lambda c=c: dig(HC, "baekf", c, "n_diverged"))
    for c, cl in (("hiscov_esn_bb", "HisCovESNBb"), ("hiscov_esn_victor", "HisCovESNVictor")):
        add("DivergedHisCond%sOurs" % cl, "int", [HC], lambda c=c: dig(HC, "baekf", c, "n_diverged"))
    for r, rl in (("EKF_ours_prior", "OursPrior"), ("EKF_his_prior", "HisPrior"), ("EKF_his_cov", "HisCov")):
        add("MSEabHisCondEKF%sOurs" % rl, "sci3", [HC], lambda r=r: dig(HC, "ekf", r, "mse_ab"))
    # his own logs (extracted from his notebooks), parsed in level2.json
    add("aVictorBaEKFlog", "fix4", [L2], lambda: dig(L2, "his_BaEKF", "a_end"))
    add("bVictorBaEKFlog", "fix4", [L2], lambda: dig(L2, "his_BaEKF", "b_end"))
    add("MSEabVictorBaEKFlog", "sci3", [L2], lambda: dig(L2, "his_BaEKF", "mse_ab_end"))
    add("tCrossVictorBaEKFlog", "fix3", [L2], lambda: dig(L2, "his_BaEKF", "a_crosses_truth_at"))
    add("aVictorEKFlogTnineteen", "fix5", [L2], lambda: dig(L2, "his_EKF", "a_end"))
    add("tCrossHisCovOurs", "fix3", [L2], lambda: dig(L2, "ours, his BaEKF cov., bias off", "a_crosses_truth_at"))

    # open-loop bias
    for m, ml in ((0.1, "One"), (0.15, "OneFive"), (0.2, "Two"), (0.3, "Three")):
        add("NMSEOpenLoopM%sOurs" % ml, "fix3", [V06], lambda m=m: openloop(m)["nmse_fig_vs_bias"])
        add("CorrOpenLoopM%sOurs" % ml, "fix3", [V06], lambda m=m: openloop(m)["corr_fig_vs_bias"])
        add("MaxBfClosedM%sOurs" % ml, "fix3", [V06], lambda m=m: openloop(m)["closed_loop"]["max_abs_bf"])

    # bandwidth sweep: every measured group; a group not measured has no macro
    for name, g in load(BW)["groups"].items():
        tag = BW_CUT[g["he_cut"]] + BW_GROUP[(g["prior"], g["bias"])]
        add("DivergedBand%sOurs" % tag, "int", [BW], lambda name=name: dig(BW, "groups", name, "n_diverged"))
        if "mse_ab" in g:
            for k, kl, f in (("mse_ab", "MSEab", "sci3"), ("sd_b", "Sdb", "sci2"), ("sd_a", "Sda", "sci2"),
                             ("b_err_sigma", "BerrSigma", "int"), ("innov_over_sigma", "Innov", "fix2")):
                add("%sBand%sOurs" % (kl, tag), f, [BW], lambda name=name, k=k: dig(BW, "groups", name, k, "median"))
                if k == "mse_ab":
                    for s, sl in (("min", "Min"), ("max", "Max")):
                        add("MSEabBand%s%sOurs" % (tag, sl), "sci3", [BW],
                            lambda name=name, s=s: dig(BW, "groups", name, "mse_ab", s))
            add("aBand%sOurs" % tag, "fix4", [BW], lambda name=name: dig(BW, "groups", name, "a", "median"))
            add("bBand%sOurs" % tag, "fix4", [BW], lambda name=name: dig(BW, "groups", name, "b", "median"))
    for c, cl in BW_CUT.items():
        add("HeNinetyNineBand%sOurs" % cl, "fix2", [BW],
            lambda n="He%g_prior1_0_off" % c: dig(BW, "groups", n, "record", "welch_he_99"))
    add("RmsBandOurs", "sci3", [BW], lambda: dig(BW, "groups", "He2.33_prior1_0_off", "record", "rms"))

    # MMM
    for c, cl in (("J", "Junting"), ("V", "Victor"), ("S1", "StageOne"), ("V63", "SixThree")):
        add("MMMRefl%sOurs" % cl, "pct1", [V07], lambda c=c: 100 * mmm_case(c)["mmm"]["10"]["R_err"])
        add("FullRefl%sOurs" % cl, "pct2", [V07], lambda c=c: 100 * mmm_case(c)["R_err_full_field"])
    add("MMMReflVictorFiveOurs", "pct1", [V07], lambda: 100 * mmm_case("V")["mmm"]["5"]["R_err"])
    add("MMMReflVictorThreeOurs", "pct1", [V07], lambda: 100 * mmm_case("V")["mmm"]["3"]["R_err"])
    for f, fl in (("p", "P"), ("u", "U")):
        add("MMMAcc%sCleanJuntingOurs" % fl, "pct1", [V07],
            lambda f=f: 100 * mmm_case("J")["accuracy_no_noise"][f])
        add("MMMAcc%sNoisyJuntingOurs" % fl, "pct1", [V07],
            lambda f=f: 100 * mmm_case("J")["accuracy_snr10dB"][f])
    return E


def render():
    lines = ["% Generated by env/tools/export_numbers.py. Do not edit.",
             "% Every macro: value read from the file named on its line.", ""]
    seen = set()
    for name, fmt, sources, fn in entries():
        if name in seen:
            raise ValueError("duplicate macro %s" % name)
        if not name.isalpha():
            raise ValueError("macro name %r: letters only" % name)
        seen.add(name)
        v = float(fn())
        if not np.isfinite(v):
            raise ValueError("%s is not finite" % name)
        lines.append("\\newcommand{\\%s}{\\ensuremath{%s}}%% %s" % (name, FMT[fmt](v), ", ".join(sources)))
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
