"""Collapse the per-run result tree into results/results.json, once.

    python env/tools/harvest_results.py           # write results/results.json
    python env/tools/harvest_results.py --check   # every harvested file is in it, verbatim

Every JSON file under results/ (report, diverged, PROVENANCE, chunk config, study
summaries, ESN training summaries) is copied verbatim into exactly one place, and
`index` maps its path at harvest time to that place (a JSON pointer). On top of the
verbatim copies, `filters` carries a flat summary per run and `solver` / `headline` the
numbers the thesis quotes. Nothing is computed except where a field says so in
`derived_at_harvest`.

Not harvested: the filter-level comparisons with Barrero's code (results/baekf_vs_victor
except the open-loop bias check, results/ekf_vs_victor); they were dropped
(README.md, "Not pursued"). The one key of the bandwidth-sweep summary that quoted his
published value, published_BaEKF_mse_ab, is dropped for the same reason.

This could run only once: the source files have since been removed, and running it
again would find nothing. The `deliverables` block (written by export_figures.py) is
kept when the file is rewritten.
"""

import argparse
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parameter_ekf.src.ekf import mse_ab, mse_c

RES = ROOT / "results"
OUT = RES / "results.json"
EXCLUDE = ("baekf_vs_victor/", "ekf_vs_victor/")
OPENLOOP_OLD = "baekf_vs_victor/openloop_fig623"
OPENLOOP_NEW = "bias_aware_ekf/openloop"
DROP_KEYS = {"bias_aware_ekf/bandwidth_sweep/summary.json": ("published_BaEKF_mse_ab",)}

# study -> run-id prefixes (relative to results/) and its summary files
STUDIES = {
    "stage1": (["parameter_ekf/stage1_baseline/", "parameter_ekf/stage1_long_t200"], []),
    "sweep_mach": (["parameter_ekf/sweep_mach/"], ["parameter_ekf/sweep_mach/mach_sweep.json"]),
    "sweep_mics": (["parameter_ekf/sweep_mics/"], ["parameter_ekf/sweep_mics/mic_sweep.json"]),
    "ablation_Q": (["parameter_ekf/ablation_Q/"], []),
    "stage2a": (["parameter_ekf/bias_stage2a_mismatch/"],
                ["parameter_ekf/bias_stage2a_mismatch/stage2a.json"]),
    "stage2b": (["bias_aware_ekf/bias_stage2b_esn/"],
                ["bias_aware_ekf/bias_stage2b_esn/n20/stage2b_n20_M%s.json" % m for m in ("0.1", "0.2", "0.3")]
                + ["bias_aware_ekf/bias_stage2b_esn/n4/stage2b_M%s.json" % m for m in ("0.1", "0.2", "0.3")]),
    "bandwidth_sweep": (["bias_aware_ekf/bandwidth_sweep/He"], ["bias_aware_ekf/bandwidth_sweep/summary.json"]),
    "openloop": ([], [OPENLOOP_NEW + "/openloop.json"]),
    "mmm_cross_check": ([], ["mmm_cross_check/mmm_cross_check/mmm_cross_check.json"]),
}
SOLVER_FILES = ("solver_vs_junting/collapse/collapse.json",
                "solver_vs_junting/junting_case/junting_comparison_report.json",
                "solver_vs_victor/scheme_stability/stability.json",
                "solver_vs_victor/victor_case/victor_comparison_report.json",
                "solver_vs_victor/victor_case/field_plots/field_comparison_report.json",
                "acoustic_solver/self_verification/v3_verification_report.json",
                "acoustic_solver/self_verification/main_new_case/main_new_case_report.json")


def rel(p):
    """Path relative to results/, '/'-separated; the open-loop check under its new name. A file
    not under results/ (a study folder filed with --add-study) is named relative to the repository root."""
    if not p.is_relative_to(RES):
        return p.relative_to(ROOT).as_posix()
    r = p.relative_to(RES).as_posix()
    return r.replace(OPENLOOP_OLD, OPENLOOP_NEW, 1) if r.startswith(OPENLOOP_OLD) else r


def sources():
    """Every JSON to harvest: {relative path: file}."""
    out = {}
    for f in sorted(RES.rglob("*.json")):
        r = f.relative_to(RES).as_posix()
        if f == OUT or (r.startswith(EXCLUDE) and not r.startswith(OPENLOOP_OLD)):
            continue
        out[rel(f)] = f
    return out


def load(f, r):
    d = json.loads(f.read_text(encoding="utf-8"))
    for k in DROP_KEYS.get(r, ()):
        d.pop(k)
    return d


def run_summary(rep, div, prov):
    """The flat per-run view; every value read from the run's own files."""
    derived = []
    if rep is None:
        return dict(status="diverged", a=div["a"], b=div["b"], a_true=div["a_true"],
                    b_true=div["b_true"], t_failed=div["t_failed_forecast_to"],
                    min_c=div["min_c"], message=div["message"],
                    wall_seconds=(prov or {}).get("wall_seconds"),
                    command=(prov or {}).get("command"))
    fin, flt, tr = rep["final"], rep["filter"], rep["truth"]
    mic_x = flt["mic_x"]

    def get(k, fn):
        if k in fin:
            return fin[k]
        derived.append(k)
        return fn()
    x = np.linspace(0.0, 1.0, int(flt["nx"]))
    s = dict(
        status="finished",
        a=fin["a"], b=fin["b"], a_true=tr["a"], b_true=tr["b"],
        a_err_pct=fin["a_err_pct"], b_err_pct=fin["b_err_pct"],
        mse_ab=get("mse_ab", lambda: mse_ab(fin["a"], fin["b"], tr["a"], tr["b"])),
        mse_c=get("mse_c", lambda: mse_c(fin["a"], fin["b"], tr["a"], tr["b"], x)),
        mse_c_mics=get("mse_c_mics", lambda: mse_c(fin["a"], fin["b"], tr["a"], tr["b"], mic_x)),
        sigma_a=fin["sd_a"], sigma_b=fin["sd_b"], t_end=fin["t"],
        innov_rms_over_sigma=rep["innov_rms_last_unit"] / flt["sigma_obs"],
        max_abs_bf=(rep.get("bias") or {}).get("max_abs_bf"),
        bias_esn=(rep.get("bias") or {}).get("esn"),
        n_mics=len(mic_x), mic_x=mic_x,
        prior=rep.get("prior", dict(a0=flt.get("a0"), b0=flt.get("b0"))),
        p0=dict(a=flt.get("p0_a"), b=flt.get("p0_b"), state=flt.get("p0_state")),
        q=dict(param=flt.get("q_param"), state=flt.get("q_state")),
        noise_seed=flt.get("noise_seed"), std_obs=flt.get("std_obs"), n_updates=flt.get("n_updates"),
        truth=dict(mach=tr["mach"], nx=tr["nx"], outlet=tr["outlet"]),
        # reports from before mach_filter existed ran the filter at the truth's Mach
        filter=dict(mach=flt.get("mach", tr["mach"]), nx=flt["nx"]),
        forcing_key=rep.get("forcing_key"),
        wall_seconds=(prov or {}).get("wall_seconds",
                                      sum(rep["seconds"].values()) if "seconds" in rep else None),
        command=(prov or {}).get("command"))
    if derived:
        s["derived_at_harvest"] = derived
    return s


def put(index, path, pointer):
    if path in index:
        raise ValueError("%s harvested twice (%s, %s)" % (path, index[path], pointer))
    index[path] = pointer


def harvest():
    src = sources()
    index, filters, studies, solver_files, models_meta, other = {}, {}, {}, {}, {}, {}

    # runs: a directory with a report.json or a diverged.json
    run_dirs = sorted({r.rsplit("/", 1)[0] for r in src
                       if r.endswith(("/report.json", "/diverged.json"))})
    for rd in run_dirs:
        entry = {}
        for name in ("report.json", "diverged.json", "PROVENANCE.json", "PROVENANCE_resume.json",
                     "chunks/config.json"):
            r = "%s/%s" % (rd, name)
            if r in src:
                entry[name.replace("chunks/", "chunk_").replace(".json", "")] = load(src[r], r)
                put(index, r, "/filters/%s/files/%s" % (rd.replace("/", "~1"), name.replace("chunks/", "chunk_").replace(".json", "")))
        filters[rd] = dict(summary=run_summary(entry.get("report"), entry.get("diverged"),
                                               entry.get("PROVENANCE")), files=entry)

    for name, (prefixes, files) in STUDIES.items():
        st = dict(runs=[rd for rd in run_dirs if rd.startswith(tuple(prefixes))] if prefixes else [],
                  files={})
        for r in files:
            st["files"][r] = load(src[r], r)
            put(index, r, "/studies/%s/files/%s" % (name, r.replace("/", "~1")))
        prov = files[0].rsplit("/", 1)[0] + "/PROVENANCE.json" if files else None
        if prov in src and prov not in index:
            st["provenance"] = load(src[prov], prov)
            put(index, prov, "/studies/%s/provenance" % name)
        studies[name] = st

    for r in SOLVER_FILES:
        solver_files[r] = load(src[r], r)
        put(index, r, "/solver/files/%s" % r.replace("/", "~1"))
        prov = r.rsplit("/", 1)[0] + "/PROVENANCE.json"
        if prov in src and prov not in index:
            solver_files[prov] = load(src[prov], prov)
            put(index, prov, "/solver/files/%s" % prov.replace("/", "~1"))

    # ESN training: one entry per trained model, summary and provenance verbatim
    for r in src:
        if r.rsplit("/", 1)[-1].startswith("esn_M") and r.endswith(".json"):
            mid = model_id(r)
            m = models_meta.setdefault(mid, dict(files={}))
            m["files"][r] = load(src[r], r)
            put(index, r, "/models/%s/files/%s" % (mid, r.replace("/", "~1")))
            prov = r.rsplit("/", 1)[0] + "/PROVENANCE.json"
            if prov in src and prov not in index:
                m["files"][prov] = load(src[prov], prov)
                put(index, prov, "/models/%s/files/%s" % (mid, prov.replace("/", "~1")))

    # whatever is left: provenance of a study's sub-folders goes with the study, the
    # provenance of whole areas (written by the folder moves) under other
    for r, f in src.items():
        if r in index:
            continue
        name = next((n for n, (pre, _) in STUDIES.items() if pre and r.startswith(tuple(pre))), None)
        if name:
            studies[name]["files"][r] = load(f, r)
            put(index, r, "/studies/%s/files/%s" % (name, r.replace("/", "~1")))
        else:
            other[r] = load(f, r)
            put(index, r, "/other/%s" % r.replace("/", "~1"))
    return src, index, filters, studies, solver_files, models_meta, other


def model_id(r):
    """esn_<training folder>[_<cut-off>]_M<M>: unique and readable."""
    parts = r.split("/")
    if parts[1] == "bandwidth_sweep":                # bias_aware_ekf/bandwidth_sweep/esn/He0.3/esn_M0.15.json
        return "esn_bandwidth_%s_%s" % (parts[3], parts[4][4:-5])
    # bias_aware_ekf/bias_esn_training/n20/esn_M0.1.json; a folder that names its Mach keeps it once
    return "esn_" + parts[2] if "_M" in parts[2] else "esn_%s_%s" % (parts[2], parts[3][4:-5])


def model_meta(mid, files):
    """n_in, mic_x, Mach, forcing of the trained model, read from its .npz."""
    js = next(v for k, v in files.items() if k.rsplit("/", 1)[-1].startswith("esn_M"))
    jpath = next(k for k in files if k.rsplit("/", 1)[-1].startswith("esn_M"))
    npz = RES / jpath.replace(".json", ".npz")
    d = np.load(npz)
    return dict(file="results/models/%s.npz" % mid, trained_at=jpath.replace(".json", ".npz"),
                n_in=int(d["n_in"]), mic_x=[float(v) for v in d["mic_x"]] if "mic_x" in d.files else None,
                mic_x_note=None if "mic_x" in d.files else
                "not stored (trained before mic_x existed); bias_aware_ekf/runs/run_baekf.py assumes LEGACY_ESN_MICS",
                mach=float(d["mach"]), forcing=str(d["forcing"]) if "forcing" in d.files else js.get("forcing"),
                n_units=int(d["cfg_n_units"]), rho=float(d["cfg_rho"]), sigma_in=float(d["cfg_sigma_in"]),
                tikh=float(d["cfg_tikh"]))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def solver_numbers(f):
    """The solver results the thesis quotes, each read from its file."""
    col = f["solver_vs_junting/collapse/collapse.json"]
    jun = f["solver_vs_junting/junting_case/junting_comparison_report.json"]
    vic = f["solver_vs_victor/victor_case/victor_comparison_report.json"]
    stab = f["solver_vs_victor/scheme_stability/stability.json"]
    v3 = f["acoustic_solver/self_verification/v3_verification_report.json"]
    mn = f["acoustic_solver/self_verification/main_new_case/main_new_case_report.json"]
    return dict(
        collapse_junting_rel_rms_p_anechoic=col["cases"]["anechoic"]["rel_rms_p"],
        collapse_junting_rel_rms_p_impedance=col["cases"]["impedance"]["rel_rms_p"],
        collapse_junting_rel_rms_u_anechoic=col["cases"]["anechoic"]["rel_rms_u"],
        collapse_junting_rel_rms_u_impedance=col["cases"]["impedance"]["rel_rms_u"],
        travelling_wave_error=v3["A_collapse"]["junting_vs_analytical"],
        convergence_order_junting_case=jun["convergence"]["observed_order"],
        convergence_order_uniform_mach=v3["D_convergence"]["uniform_mean_flow"]["observed_order"],
        convergence_order_varying_mach=v3["D_convergence"]["varying_mean_flow"]["observed_order"],
        reflection_error_junting_case=jun["reflection_vs_model"]["mean_relative_complex_error"],
        reflection_error_victor_case=vic["B_reflection"]["mean_relative_complex_error"],
        anechoic_residual_junting_case=jun["R_anechoic"]["mean_abs_R_in_band"],
        anechoic_residual_mach=mn["anechoic_outlet"]["mean_abs_R_in_band"],
        headtohead_correlation_victor_t20=vic["C_headtohead"]["corrected_b0_equals_dsdt"]["correlation"],
        victor_usable_until=vic["E_full_window"]["victor_usable_until"],
        victor_energy_slope=vic["E_full_window"]["victor_log_energy_slope"],
        ours_final_energy_victor_case_t200=vic["E_full_window"]["ours_final_energy"],
        growth_rate_victor=stab["victor_inlet"]["max_growth_rate"],
        growth_rate_victor_unstable_modes=stab["victor_inlet"]["n_unstable_modes"],
        growth_rate_victor_modes=stab["victor_inlet"]["n_modes"],
        growth_rate_victor_sat_inlet=stab["victor_sat_inlet"]["max_growth_rate"],
        growth_rate_ours_M0=stab["this_solver_M0"]["max_growth_rate"],
        growth_rate_ours_M015=stab["this_solver_M0.15"]["max_growth_rate"])


def headline(solver, filters, studies):
    bw = studies["bandwidth_sweep"]["files"]["bias_aware_ekf/bandwidth_sweep/summary.json"]["groups"]
    off = bw["He2.33_prior1_0_off"]["mse_ab"]["median"]
    on = bw["He2.33_prior1_0_on"]["mse_ab"]["median"]
    s1 = filters["parameter_ekf/stage1_baseline/t20"]["summary"]
    return dict(
        solver={k: solver[k] for k in ("collapse_junting_rel_rms_p_anechoic",
                                       "collapse_junting_rel_rms_p_impedance",
                                       "convergence_order_junting_case",
                                       "reflection_error_junting_case", "reflection_error_victor_case",
                                       "growth_rate_victor", "growth_rate_victor_unstable_modes",
                                       "growth_rate_ours_M0", "growth_rate_ours_M015")},
        stage1_t20=dict(a_err_pct=s1["a_err_pct"], b_err_pct=s1["b_err_pct"], mse_c=s1["mse_c"]),
        stage2a_mismatch={m: {k: filters["parameter_ekf/bias_stage2a_mismatch/mis_M%s" % m]["summary"][k]
                              for k in ("a_err_pct", "b_err_pct", "innov_rms_over_sigma")}
                          for m in ("0.1", "0.2", "0.3")},
        bandwidth_he233_mse_ab=dict(bias_off=off, bias_on=on, ratio_off_over_on=off / on,
                                    derived_at_harvest=["ratio_off_over_on"]))


def published():
    """The published numbers of Yao et al., verbatim from references/reference_values.json; each
    entry's text must appear in references/README.md, section "Reference values"."""
    ref = json.loads((ROOT / "references/reference_values.json").read_text(encoding="utf-8"))
    md = (ROOT / "references/README.md").read_text(encoding="utf-8")
    for k, e in ref["junting"].items():
        if e["text"] not in md:
            raise ValueError("reference_values.json junting/%s text %r is not in references/README.md"
                             % (k, e["text"]))
    return dict(source="references/reference_values.json", junting=ref["junting"])


def build():
    src, index, filters, studies, solver_files, models_files, other = harvest()
    models = {mid: dict(model_meta(mid, m["files"]), files=m["files"]) for mid, m in sorted(models_files.items())}
    solver = dict(solver_numbers(solver_files), files=solver_files)
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    keys = sorted({k for run in filters.values() if run["summary"].get("forcing_key")
                   for k in [run["summary"]["forcing_key"]]})
    reg = json.loads((ROOT / "references/forcing/forcing_registry.json").read_text(encoding="utf-8"))
    doc = dict(
        about=dict(
            what="Every number of the thesis project in one file. See results/README.md.",
            harvested_by="env/tools/harvest_results.py",
            harvested_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            git_sha=git("rev-parse", "HEAD"), python=platform.python_version(), numpy=np.__version__,
            n_source_files=len(src),
            paths="keys of filters/studies/solver/models are paths relative to results/ as they were "
                  "at harvest time (after the 2026-10-12 rename); the command of each run is quoted "
                  "verbatim from its PROVENANCE.json and may name older folders",
            not_harvested="filter-level comparisons with Victor's code (README.md, 'Not pursued')"),
        provenance=dict(note="each run's PROVENANCE.json is under filters/<run>/files/PROVENANCE; "
                             "study, solver and model provenance next to their files"),
        forcing=dict(keys_used_by_filter_runs=keys, registry=reg),
        published=published(),
        solver=solver,
        filters=filters,
        studies=studies,
        models=models,
        other=other,
        deliverables=old.get("deliverables", {}),
        headline=headline(solver, filters, studies),
        index=index)
    return doc, src


def resolve(doc, pointer):
    d = doc
    for part in pointer.strip("/").split("/"):
        d = d[part.replace("~1", "/")]
    return d


def add_study(name, folder, replace=False):
    """File one study run folder into results.json the way the harvest filed every study: its
    summary JSON files verbatim under studies/<name>/files/<path>, its PROVENANCE.json under
    studies/<name>/provenance, each path indexed. Nothing else in results.json changes."""
    folder = (ROOT / folder).resolve()
    doc = json.loads(OUT.read_text(encoding="utf-8"))
    st = dict(runs=[], files={})
    entries = {}
    for f in sorted(folder.glob("*.json")):
        r = rel(f)
        if f.name == "PROVENANCE.json":
            st["provenance"] = load(f, r)
            entries[r] = "/studies/%s/provenance" % name
        else:
            st["files"][r] = load(f, r)
            entries[r] = "/studies/%s/files/%s" % (name, r.replace("/", "~1"))
    if not st["files"] or "provenance" not in st:
        raise FileNotFoundError("%s needs a summary JSON and a PROVENANCE.json" % folder)
    old = doc["studies"].get(name)
    if old is not None and old != st and not replace:
        raise ValueError("studies/%s exists and differs; --replace to refile it" % name)
    for r in [k for k, v in doc["index"].items() if v.startswith("/studies/%s/" % name)]:
        del doc["index"][r]
    doc["studies"][name] = st
    doc["index"].update(entries)
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print("filed studies/%s: %d files" % (name, len(entries)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--add-study", nargs=2, metavar=("NAME", "FOLDER"),
                    help="file one study run folder into results.json (studies/NAME)")
    ap.add_argument("--replace", action="store_true", help="with --add-study: refile an existing study")
    args = ap.parse_args()
    if args.add_study:
        add_study(*args.add_study, replace=args.replace)
        return
    if args.check:
        doc = json.loads(OUT.read_text(encoding="utf-8"))
        src = sources()
        missing = [r for r in src if r not in doc["index"]]
        changed = [r for r in src if r in doc["index"]
                   and resolve(doc, doc["index"][r]) != load(src[r], r)]
        print("%d source files, %d missing from results.json, %d differ"
              % (len(src), len(missing), len(changed)))
        for r in missing + changed:
            print("  ", r)
        sys.exit(1 if missing or changed else 0)
    if OUT.exists() and len(sources()) < len(json.loads(OUT.read_text(encoding="utf-8"))["index"]):
        # the per-run folders no longer exist: a full harvest now would drop most of results.json
        raise SystemExit("fewer source files than results.json indexes: the harvested tree is gone; "
                         "file new studies with --add-study")
    doc, src = build()
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    n = sum(1 for _ in leaves(doc))
    print("wrote results/results.json: %d source files, %d numbers" % (len(src), n))


def leaves(d):
    """Every number in a JSON tree (bools excluded)."""
    if isinstance(d, dict):
        for v in d.values():
            yield from leaves(v)
    elif isinstance(d, list):
        for v in d:
            yield from leaves(v)
    elif isinstance(d, (int, float)) and not isinstance(d, bool):
        yield d


if __name__ == "__main__":
    main()
