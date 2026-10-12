"""Build references/forcing_registry.json and FORCING_REGISTRY.md: every forcing record.

    python references/code/forcing_registry.py

One entry per record: what it is, file or generator, SHA-256 of its samples, n samples,
dt, t-span, amplitude, excited band (Helmholtz number) and which results belong to it.
Generated records are realised at the horizon a run uses (filtfilt and the max-normalisation
act on the whole record), so their statistics are given at the horizons in use and a run
records its key together with its T.
"""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from common.src.forcing_plotting import broadband_forcing
from common.src import core_tools as tools

CSV = ROOT / "references" / "forcing" / "wave_forcing600_1.csv"


def stats(t, s):
    dt = float(np.median(np.diff(t)))
    lo, hi = tools.forcing_band(s, dt)
    # frequency below which 99 % of the forcing power lies
    f = np.fft.rfftfreq(s.size, dt)
    p = np.abs(np.fft.rfft(s - s.mean())) ** 2
    he99 = float(f[np.searchsorted(np.cumsum(p) / p.sum(), 0.99)])
    return dict(n=int(s.size), dt=dt, t_span=[float(t[0]), float(t[-1])],
                max_abs=float(np.max(np.abs(s))), rms=float(np.sqrt(np.mean(s ** 2))),
                band_he_5pct_of_peak=[float(lo), float(hi)], he_99pct_power=he99,
                sha256_samples=hashlib.sha256(np.ascontiguousarray(s, dtype=np.float64)
                                              .tobytes()).hexdigest())


def main():
    reg = {}
    d = np.genfromtxt(CSV, delimiter=",", skip_header=1, usecols=(0, 1))
    reg["victor_wave600"] = dict(
        kind="file", file="references/forcing/wave_forcing600_1.csv",
        sha256_file=hashlib.sha256(CSV.read_bytes()).hexdigest(),
        source="Victor's handover; his notebooks load it as ../data_forcing/wave_forcing600 1.csv "
               "(same sha256); columns t, f",
        how_used="truth: his b[0] = f(t) (np.interp); ours: SAT inlet target f(0,t) = f(t) "
                 "(compare_victor_reference.py; his scheme driven with 2 (gamma/c0) df/dt there)",
        **stats(d[:, 0], d[:, 1]),
        belongs_to=["Victor 6.2 BaEKF and 6.3 EKF + BaEKF (his code: references/victor_extracted)",
                    "solver_new/comparisons/vs_victor (victor_case, field_plots Victor panel)",
                    "ekf/comparisons/vs_mmm case V",
                    "Phase 4 runs on his conditions (baekf_sbp_sat/comparisons/vs_victor_baekf, "
                    "ekf/comparisons/vs_victor_ekf)"])
    gens = {
        "bb_s2026_r5": dict(seed=2026, t_ramp=5.0, horizons=[20.0, 200.0],
                            belongs_to=["solver_new/comparisons/vs_junting (junting_case, collapse): "
                                        "LABELLED synthetic-equivalent of Junting's record",
                                        "solver_new/results/self_verification (v3, main_new_case)",
                                        "solver_new/comparisons/vs_victor/results/victor_case/field_plots "
                                        "(Junting and new-case panels)",
                                        "ekf/comparisons/vs_mmm case J (synthetic-equivalent)"]),
        "bb_s2026_r0.2": dict(seed=2026, t_ramp=0.2, horizons=[20.0, 100.0, 200.0],
                              belongs_to=["ekf/results/* (Stage 1, sweeps, ablation, Stage 2A)",
                                          "baekf_sbp_sat/results/bias_stage2b_esn/*",
                                          "baekf_sbp_sat/comparisons/vs_victor_baekf/results/prose_settings/*",
                                          "ekf/comparisons/vs_mmm cases S1, V63"]),
    }
    for key, g in gens.items():
        entry = dict(kind="generated",
                     generator="common/src/forcing_plotting.py::broadband_forcing(T, he_cut=2.33, "
                               "dt_gen=0.01, amplitude=0.1, order=4, t_ramp=%g, seed=%d): white "
                               "noise, 4th-order Butterworth low-pass at He 2.33 (filtfilt), "
                               "mean removed, max-normalised, x0.1, smooth ramp" % (g["t_ramp"], g["seed"]),
                     seed=g["seed"], t_ramp=g["t_ramp"], belongs_to=g["belongs_to"], at_horizon={})
        for T in g["horizons"]:
            t, s = broadband_forcing(T, t_ramp=g["t_ramp"], seed=g["seed"])
            entry["at_horizon"]["T=%g" % T] = stats(t, s)
        reg[key] = entry
    reg["bb_s101-216_r0.2"] = dict(
        kind="generated family",
        generator="as bb_s2026_r0.2 with seed = the training duct's seed (101-105, 201-216), T = 20",
        belongs_to=["baekf_sbp_sat/results/bias_esn_training/data (ESN training and validation ducts)"])
    reg["junting_forcing_intense1"] = dict(
        kind="NOT AVAILABLE",
        source="Junting's original solver loads '.\\data\\forcing_intense1.csv' and normalises it to "
               "max|f| = 1 (Mayneed/.../reference/junting_original_SBPSAT.py:101-103). The file was "
               "never handed over; a search of C:\\Projects and C:\\Users\\DELL found no copy.",
        published_description="low-pass filtered white noise, He in [0, 2.33] <-> [0, 800] Hz at "
                              "c_ref = 343 m/s ([J] section 4.1, p. 15); Fig. 4 shows it",
        consequence="every Junting comparison here uses bb_s2026_r5 and is synthetic-equivalent: "
                    "same class (low-pass white noise, He <= 2.33), not her realisation; amplitude "
                    "0.1 vs her max|f| = 1 (a linear problem, so relative metrics are unaffected)")
    reg["victor_6_1_unconfirmed"] = dict(
        kind="NOT CONFIRMED",
        source="Victor's 6.1 EKF reads ../output/num_impedance/num_broadband/c_variable/50/1/; the "
               "notebook that wrote it is not in his drop, so its forcing cannot be read from code. "
               "Prose: 'broadband, non-periodic', Fig. 6.3. Most likely victor_wave600 (every other "
               "truth of his loads it), but this is not established.")
    (ROOT / "references" / "forcing_registry.json").write_text(json.dumps(reg, indent=2), encoding="utf-8")

    md = ["# Forcing registry", "",
          "Every forcing record used or referred to in this repo. Machine-readable twin:",
          "`forcing_registry.json` (written with this file by `references/code/forcing_registry.py`).",
          "A run records the key it used (`forcing_key` in its report JSON and PROVENANCE.json).",
          "**No run may use a forcing that is not in this table.**", "",
          "| key | kind | file / generator | SHA-256 | n | dt | t-span | max\\|f\\| | rms | band (He, PSD > 5 % of peak) | He for 99 % power | belongs to |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    def row(key, e, st, label):
        md.append("| `%s` | %s | %s | `%s…` | %d | %.4g | %.4g–%.4g | %.4g | %.4g | %.2f–%.2f | %.2f | %s |"
                  % (key, e["kind"] + label, e.get("file") or "`broadband_forcing`, seed %d, ramp %g"
                     % (e["seed"], e["t_ramp"]), st["sha256_samples"][:12], st["n"], st["dt"],
                     st["t_span"][0], st["t_span"][1], st["max_abs"], st["rms"],
                     st["band_he_5pct_of_peak"][0], st["band_he_5pct_of_peak"][1],
                     st["he_99pct_power"], "; ".join(e["belongs_to"])))
    row("victor_wave600", reg["victor_wave600"], reg["victor_wave600"], "")
    for key in gens:
        for h, st in reg[key]["at_horizon"].items():
            row(key, reg[key], st, " (%s)" % h)
    md += ["", "Not usable as a record:", "",
           "| key | status | detail |", "|---|---|---|",
           "| `bb_s101-216_r0.2` | generated family | %s; %s |" % (reg["bb_s101-216_r0.2"]["generator"],
                                                              reg["bb_s101-216_r0.2"]["belongs_to"][0]),
           "| `junting_forcing_intense1` | **NOT AVAILABLE** | %s %s |" % (reg["junting_forcing_intense1"]["source"],
                                                                     reg["junting_forcing_intense1"]["consequence"]),
           "| `victor_6_1_unconfirmed` | **NOT CONFIRMED** | %s |" % reg["victor_6_1_unconfirmed"]["source"],
           "", "## Did Victor use one forcing across 6.1 / 6.2 / 6.3?", "",
           "6.2 and 6.3: **yes, one record**, `victor_wave600`. Every truth and BaEKF notebook of his loads",
           "`wave_forcing600 1.csv` (`references/victor_extracted/victor_settings_extracted.json`), whose",
           "SHA-256 equals `references/forcing/wave_forcing600_1.csv`. His EKF notebooks load no forcing:",
           "their filter forecast is unforced, and their truth comes from the 6.3 truth notebook.",
           "6.1: **not established from code** (`victor_6_1_unconfirmed`).",
           "",
           "Junting: her record (`forcing_intense1.csv`) was never handed over. All Junting comparisons",
           "use `bb_s2026_r5` and are **synthetic-equivalent**, in this repo and in the thesis."]
    (ROOT / "references" / "FORCING_REGISTRY.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[6:6 + 2 + 1 + 2 + 3]))


if __name__ == "__main__":
    main()
