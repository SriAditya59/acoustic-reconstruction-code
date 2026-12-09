"""MMM cross-check: run mmm.py (unchanged) on the cases behind the two recorded MMM numbers.

    python predecessor_benchmarks/mmm_cross_check/mmm_cross_check.py            # ~10 min
    python predecessor_benchmarks/mmm_cross_check/mmm_cross_check.py --quick    # T = 50, smoke only

Two MMM reflection errors had been recorded earlier in the project: 21 % for the duct
of Yao et al. and 48-51 % for Barrero's c(x) duct. This scores MMM on:

  J    the duct of Yao et al.: c = 1, M = 0, orifice outlet, broadband forcing, T = 200,
       their 10 mics (0.02 .. 0.92). The "21 %" case.
  V    Barrero's duct at M = 0: c = 1.2 - 0.4x, his forcing record, T = 200,
       baekf mics, 10 / 5 / 3 mics. The "51.5 / 48.1 %" case.
  S1   the setting of the exact-model EKF runs (c = 1.2 - 0.4x, M = 0, broadband
       seed 2026, baekf mics), at T = 200.
  V63  Barrero's section 6.3 setting (same c, M = 0.15, thesis mics), at T = 200.
  S1_T20, V63_T20   MMM on the T = 20 truth files the EKF actually used, to
       show whether a 20-unit record can be scored at all.

Metrics, for each case:
  R error    mean |R_MMM - R_ref| / mean |R_ref| over the excited band, R_ref the
             orifice model (Yao & Silva eq. 28): the metric of both 21 % and 51.5 %.
             The same metric for R from the full field at the outlet is the anchor:
             it says how well R can be measured at all on that record.
  accuracy   the eta = 1 - RMSE / RMS_ref of Yao et al. for the MMM-reconstructed p
             and u fields over the last 12.5 % of the record (t = 175-200 at T = 200,
             their window), noise-free and with 10 dB SNR white noise on the mics.
  MSE_c, RMS_c, a/b error: not defined. MMM takes c as a given constant (here
             the duct mean) and estimates no c(x); there is nothing to score.

MMM uses c = mean c and no mean flow in every case, as in the earlier benchmark.
Writes results/mmm_cross_check/mmm_cross_check/{mmm_cross_check.json, PROVENANCE.json}.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

_T0 = time.time()
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from env.tools.provenance import git_state, write_provenance
from acoustic_solver.src.acoustic_solver_variable_c_mach import MachConfig, solve_mach, waves_mach
from predecessor_benchmarks.solver_vs_junting.junting_reference import SolverConfig, solve
from acoustic_solver.src.forcing_plotting import ForcingInterpolator, broadband_forcing
from predecessor_benchmarks.mmm_cross_check.mmm import mmm_decompose, mmm_reflection, mmm_reconstruct_fields
from acoustic_solver.src import core_tools as tools
from parameter_ekf.src import ekf as E

OUT = ROOT / "results" / "mmm_cross_check" / "mmm_cross_check"
GAMMA = 1.4
MICS_JUNTING = (0.02, 0.12, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.92)
MICS_BAEKF = (0.02, 0.12, 0.22, 0.34, 0.44, 0.56, 0.66, 0.78, 0.88, 1.0)
MICS_THESIS = (0.02, 0.12, 0.22, 0.34, 0.44, 0.54, 0.66, 0.76, 0.86, 0.98)
SUBSETS = {10: list(range(10)), 5: [0, 2, 4, 7, 9], 3: [0, 4, 9]}   # as in the earlier benchmark


def rel_complex_error(R, R_ref, m):
    return float(np.mean(np.abs(R[m] - R_ref[m])) / np.mean(np.abs(R_ref[m])))


def snr_noise(p_mics, snr_db, seed):
    """White Gaussian noise at the given SNR, per mic (Yao et al., section 4.1)."""
    rng = np.random.default_rng(seed)
    power = np.mean(p_mics ** 2, axis=1, keepdims=True)
    return rng.normal(size=p_mics.shape) * np.sqrt(power / 10 ** (snr_db / 10))


def accuracy(p_true, u_true, p_rec, u_rec):
    def eta(a, b):
        return float(1.0 - np.sqrt(np.mean((b - a) ** 2)) / np.sqrt(np.mean(a ** 2)))
    return dict(p=eta(p_true, p_rec), u=eta(u_true, u_rec))


def score(name, x, t, p, u, c_x, mics, k0, band, he_max=3.0, subsets=(10,),
          window_frac=0.125):
    """MMM on the mic rows of a full (nx, nt) field from sample k0 on."""
    dt = float(t[1] - t[0])
    idx = np.array([int(np.argmin(np.abs(x - xm))) for xm in mics])
    if np.max(np.abs(x[idx] - np.asarray(mics))) > 1e-9:
        raise ValueError("%s: mics %r are not grid nodes" % (name, mics))
    c_mmm = float(np.mean(c_x))
    L = float(x[-1])
    # full-field anchor: R from f, g at the outlet node
    f, g = waves_mach(p[-1:, k0:], u[-1:, k0:], c_x[-1:], gamma=GAMMA)
    he, R_full, coh = tools.reflection_from_waves(f[0], g[0], dt)
    m_full = band(he)
    rec = dict(case=name, t_end=float(t[-1]), window_from=float(t[k0]), dt=dt,
               c_mmm=c_mmm, n_freq_full=int(m_full.sum()),
               R_err_full_field=rel_complex_error(R_full, tools.reflection(he), m_full),
               coherence_full_field=float(np.mean(coh[m_full])) if m_full.any() else None,
               mmm={})
    for n in subsets:
        sel = idx[SUBSETS[n]]
        he_m, R_m, cond = mmm_reflection(p[sel, k0:], x[sel], dt, L=L, gamma=GAMMA,
                                         c=c_mmm, he_max=he_max)
        mm = band(he_m)
        rec["mmm"][n] = dict(mics=[float(v) for v in x[sel]],
                             R_err=rel_complex_error(R_m, tools.reflection(he_m), mm),
                             cond_median=float(np.median(cond[mm])), n_freq=int(mm.sum()))
    # field accuracy as defined by Yao et al., 10 mics, scored over the last window_frac of the record
    tw = t[k0:] - t[k0]
    ks = t[k0:] >= t[-1] * (1.0 - window_frac) - 1e-9
    for tag, pm in (("no_noise", p[idx, k0:]),
                    ("snr10dB", p[idx, k0:] + snr_noise(p[idx, k0:], 10.0, seed=0))):
        he_d, f0, g0, _ = mmm_decompose(pm, x[idx], dt, gamma=GAMMA, c=c_mmm, he_max=he_max)
        p_rec, u_rec = mmm_reconstruct_fields(he_d, f0, g0, x, tw[ks], gamma=GAMMA, c=c_mmm)
        rec["accuracy_" + tag] = accuracy(p[:, k0:][:, ks], u[:, k0:][:, ks], p_rec, u_rec)
        if tag == "snr10dB":
            he_m, R_m, _ = mmm_reflection(pm, x[idx], dt, L=L, gamma=GAMMA, c=c_mmm,
                                          he_max=he_max)
            rec["mmm"]["10_snr10dB"] = dict(R_err=rel_complex_error(
                R_m, tools.reflection(he_m), band(he_m)))
    rec["accuracy_window"] = [float(t[k0:][ks][0]), float(t[-1])]
    return rec


def case_junting(T):
    cfg = SolverConfig(nx=51, T=T, cfl=0.2, save_dt=0.005, outlet="impedance",
                       amplitude=0.1)
    tg, sg = broadband_forcing(cfg.T, he_cut=cfg.he_cut, amplitude=cfg.amplitude,
                               seed=cfg.seed)
    res = solve(cfg, forcing_fn=ForcingInterpolator(tg, sg))
    k0 = int(np.searchsorted(res.t, 5.0 + 4.0 * cfg.L / cfg.c))  # as compare_junting_reference
    return score("J", res.x, res.t, res.p, res.u, np.full(res.x.size, cfg.c),
                 MICS_JUNTING, k0, tools.band_mask)


def case_cx(name, T, mach, mics, forcing, subsets=(10,)):
    """c(x) = 1.2 - 0.4x duct on this solver, T long enough to score spectra."""
    cfg = MachConfig(nx=51, T=T, gamma=GAMMA, c_profile="linear", c_a=1.2, c_b=-0.4,
                     mach=mach, outlet="impedance", cfl=0.2, save_dt=0.005)
    res = solve_mach(cfg, forcing_fn=forcing, verbose=False)
    k0 = int(np.searchsorted(res.t, tools.default_skip(c_min=float(res.c.min()), L=1.0)))
    lo, hi = tools.forcing_band(forcing(res.t[k0:]), res.dt_save)
    rec = score(name, res.x, res.t, res.p, res.u, res.c, mics, k0,
                lambda he: tools.band_mask(he, lo, hi), subsets=subsets)
    rec.update(mach=mach, band=[float(lo), float(hi)])
    return rec


def filter_truth(mach):
    """The T = 20 truth of the filter runs (51 nodes, orifice outlet, bb_s2026_r0.2), made by
    run_ekf.py's own truth function: the exact-model runs at M = 0, figures 30-51 at M = 0.15. Kept in OUT."""
    from argparse import Namespace
    from parameter_ekf.runs import run_ekf
    path = OUT / ("truth_M%g_T20.npz" % mach)
    run_ekf.make_or_load_truth(Namespace(a_true=1.2, b_true=-0.4, mach=mach, truth_nx=51,
                                         outlet="impedance", t_stop=20.0, forcing="broadband",
                                         forcing_seed=2026, t_ramp=0.2, he_cut=None, mic_x=None), path)
    return path


def case_truth_file(name, path, mics):
    """The T = 20 truth the EKF used, scored the same way."""
    d = np.load(path)
    cfgj = json.loads(str(d["config_json"]))
    x, t = d["x"], d["t"]
    c_x = cfgj["c_a"] + cfgj["c_b"] * x
    k0 = int(np.searchsorted(t, tools.default_skip(c_min=float(c_x.min()), L=1.0)))
    forcing = ForcingInterpolator(d["forcing_t"], d["forcing_s"])
    lo, hi = tools.forcing_band(forcing(t[k0:]), float(d["dt"]))
    rec = score(name, x, t, d["p"], d["u"], c_x, mics, k0,
                lambda he: tools.band_mask(he, lo, hi))
    rec.update(mach=cfgj["mach"], band=[float(lo), float(hi)], truth=Path(path).name)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    git0 = git_state()
    T = 50.0 if args.quick else 200.0
    OUT.mkdir(parents=True, exist_ok=True)

    csv = np.genfromtxt(ROOT / "references" / "forcing" / "wave_forcing600_1.csv", delimiter=",",
                        skip_header=1, usecols=(0, 1))
    victor_forcing = lambda tq: np.interp(np.asarray(tq, float), csv[:, 0], csv[:, 1])
    tg, sg = E.default_forcing(T)                 # the EKF runs' forcing, seed 2026
    stage_forcing = ForcingInterpolator(tg, sg)

    cases = [case_junting(T),
             case_cx("V", T, 0.0, MICS_BAEKF, victor_forcing, subsets=(10, 5, 3)),
             case_cx("S1", T, 0.0, MICS_BAEKF, stage_forcing),
             case_cx("V63", T, 0.15, MICS_THESIS, stage_forcing),
             case_truth_file("S1_T20", filter_truth(0.0), MICS_BAEKF),
             case_truth_file("V63_T20", filter_truth(0.15), MICS_THESIS)]
    out = dict(quick=args.quick, T=T, cases=cases,
               not_defined_for_mmm=["mse_c", "rms_c", "a_err_pct", "b_err_pct"],
               why="MMM takes c as a given constant and estimates no c(x)")
    (OUT / "mmm_cross_check.json").write_text(json.dumps(out, indent=2))
    print("| case | T | mics | R err MMM | R err MMM 10 dB | R err full field | eta_p | eta_u | eta_p 10 dB | eta_u 10 dB |")
    for r in cases:
        print("| %s | %g | %s | %s | %.3f | %.4f | %.3f | %.3f | %.3f | %.3f |"
              % (r["case"], r["t_end"], ",".join(str(k) for k in r["mmm"] if k != "10_snr10dB"),
                 " / ".join("%.3f" % r["mmm"][k]["R_err"] for k in r["mmm"] if k != "10_snr10dB"),
                 r["mmm"]["10_snr10dB"]["R_err"], r["R_err_full_field"],
                 r["accuracy_no_noise"]["p"], r["accuracy_no_noise"]["u"],
                 r["accuracy_snr10dB"]["p"], r["accuracy_snr10dB"]["u"]))
    write_provenance(OUT, sys.argv, t_start=_T0, git=git0)


if __name__ == "__main__":
    main()
