# ===============================
# EKF: train ESN bias WITHOUT a permanent ensemble  (LEE version, with explicit washout)
# ===============================
import importlib
import numpy as np

# Reload helpers to pick up any edits
import src.create as _create_mod
importlib.reload(_create_mod)
from src.create import create_ensemble, create_bias_model

import src.models_physical as _phys_mod
importlib.reload(_phys_mod)
from src.models_physical import LEE

import src.bias as _bias_mod
importlib.reload(_bias_mod)
from src.bias import ESN

# 1) Temporary "ensemble" just for ESN training (same as you had)
_tmp_bias_ens_params = dict(
    model=LEE,
    m=1,
    dt=dt_t,
    filter='BA_EKF_stub',
    est_a=None,
    std_psi=0.0,
    alpha_distr='uniform',
    inflation=1.0,
    regularization_factor=0.0,
    # LEE wrapper kwargs (match your truth setup)
    convective=False,      # EKF model is non-convective
    cfg=cfg_truth,
    forcing=forcing,
    Nq=Nq,
    mic_idx=mic_idx,
    psi0=None
)
_tmp_ens = create_ensemble(**_tmp_bias_ens_params)

# 2) Bias/ESN training params
train_params = dict(
    bias_model=ESN,
    upsample=3,
    N_units=50,
    N_wash=10,
    t_train=_tmp_ens.t_CR * 10,
    t_val=_tmp_ens.t_CR * 1,
    t_test=_tmp_ens.t_CR * 1,
    augment_data=True,
    biased_observations=True,
    correlation_based_training=True,
    L=10,
    rho_range=(0.4, .9),
    sigma_in_range=(np.log10(1e-7), np.log10(1e-3)),
    tikh_range=[1e-16],
    plot_train_dataset=False
)

# 3) Build an explicit washout segment from your truth data
t_all   = np.asarray(truth['t'], float)
y_raw   = np.asarray(truth['y_raw'], float)
t_obs0  = float(np.asarray(truth['t_obs'], float)[0])

# Number of pre-history samples: upsample * N_wash, at least 1
n_pre   = max(1, int(train_params.get('upsample', 1)) * int(train_params.get('N_wash', 0)))
idx0    = int(np.searchsorted(t_all, t_obs0, side='left'))
i0      = max(0, idx0 - n_pre)
i1      = max(0, idx0) + 1     # include the sample at (or just before) t_obs0

wash_t   = t_all[i0:i1]
wash_obs = y_raw[i0:i1]

# Safety: if something weird made it empty, fallback to the very first sample
if wash_t.size == 0:
    wash_t   = t_all[:1]
    wash_obs = y_raw[:1]

# 3b) Ensure 'truth' dict has all expected fields and correct types
truth.setdefault('noise_type', 'gauss,additive')
truth.setdefault('std_obs', 0.02)
truth['y_obs'] = np.asarray(truth.get('y_obs', truth['y_true']), float)
truth['t_obs'] = np.asarray(truth.get('t_obs', truth['t']), float)
truth['y_true'] = np.asarray(truth['y_true'], float)
truth['t'] = np.asarray(truth['t'], float)

# Update training params with same noise settings
train_params = {**train_params, 'noise_type': truth['noise_type'], 'std_obs': truth['std_obs']}

# 4) Train ESN using the existing pipeline, passing explicit washout
bias_model, _wash_obs_out, _wash_t_out = create_bias_model(
    _tmp_ens,
    bias_params=train_params,
    training_dataset=truth,
    wash_t=wash_t,
    wash_obs=wash_obs,
)

# 5) Discard the temporary ensemble; keep only the trained bias and the washout (prefer returned values)
try:
    _tmp_ens.close()
except Exception:
    pass

ekf_bias          = bias_model.copy()
ekf_bias_wash_t   = _wash_t_out if _wash_t_out is not None and len(_wash_t_out) else wash_t
ekf_bias_wash_obs = _wash_obs_out if _wash_obs_out is not None and len(_wash_obs_out) else wash_obs

print("Bias model ready for EKF.",
      f" wash_len={len(ekf_bias_wash_t)} from t={ekf_bias_wash_t[0]:.6f} to {ekf_bias_wash_t[-1]:.6f}")

# 6) Optional quick sanity check: verify ESN produces nonzero output
try:
    sample_pred = bias_model.predict(ekf_bias_wash_obs[:5]) if hasattr(bias_model, 'predict') else None
    if sample_pred is not None:
        sample_pred = np.asarray(sample_pred, float).reshape(len(sample_pred), -1)
        print("ESN sanity check: bias min/max =", np.min(sample_pred), np.max(sample_pred))
except Exception as e:
    print("ESN sanity check skipped:", e)
