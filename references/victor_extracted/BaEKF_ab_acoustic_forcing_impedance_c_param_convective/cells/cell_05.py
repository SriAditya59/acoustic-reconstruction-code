# --- 3) EKF dimensions & covariances (EXTENDED) ---
x0 = np.zeros((n_ext, 1), float)

# seed the z's (use your heuristics)
x0[i_z1p, 0] = getattr(cfg_truth, 'z_1p', 3.464)*1.1
x0[i_z2p, 0] = getattr(cfg_truth, 'z_2p', 32.78)*0.9
x0[i_z1u, 0] = getattr(cfg_truth, 'z_1u', 7.588)*1.1
x0[i_z2u, 0] = getattr(cfg_truth, 'z_2u', -0.5931)*0.9
x0[i_a, 0] = 4
x0[i_b, 0] = -2


# Priors: base block modest variance; parameters a bit looser
P0_state = (5e-3) * np.eye(n_base)
Q_state  = (5e-6) * np.eye(n_base)

# params: much looser prior + more process noise
P0_parm = np.diag([
    (0.5)**2,   # z1p
    (5.0)**2,   # z2p
    (0.8)**2,   # z1u
    (0.2)**2,   # z2u
    (0.2)**2,   # a   (stdev ~0.2 around 1.2)
    (0.1)**2,   # b   (stdev ~0.1 around -0.4)
])

Q_parm = np.diag([
    1e-3,   # z1p
    5e-2,   # z2p
    1e-2,   # z1u
    5e-5,   # z2u
    5e-6,   # a
    5e-6,   # b
])



P0 = np.block([
    [P0_state,              np.zeros((n_base, 6))],
    [np.zeros((6, n_base)), P0_parm]
])
Q = np.block([
    [Q_state,               np.zeros((n_base, 6))],
    [np.zeros((6, n_base)), Q_parm]
])

B = np.zeros((n_ext, 1), float)


y_obs   = truth['y_obs']
std_obs = float(truth.get('std_obs', 0.02))
amps    = np.maximum(1.0, np.max(np.abs(y_obs), axis=0))
Cdd     = np.diag((std_obs * amps)**2)
R0      = Cdd.copy()*100
T0      = Cdd.copy()
k_reg   = 1.0
eps_jitter = 1e-12

print("R = ", (std_obs * amps)**2)

# --- 4) Instantiate BaEKF with extended dims ---
ekf = BaEKF(dim_x=n_ext, dim_z=Nq, dim_b=Nq)
ekf.x, ekf.P = x0.copy(), P0.copy()
ekf.Q, ekf.R, ekf.T, ekf.B, ekf.k = Q.copy(), R0.copy(), T0.copy(), B.copy(), float(k_reg)


# --- 5) LEE dynamics params for time_derivative (UNCHANGED) ---
params_lee = dict(
    A=LEE(convective=False, cfg=cfg_truth, forcing=forcing, Nq=Nq, mic_idx=mic_idx).A,
    dimX=dimX,
    dt=dt,
    t_grid=np.asarray(truth['t'], float),
    mic_idx=np.asarray(mic_idx, int),
    # forcing=forcing,
)

print("LEE dynamics parameters set.")
# --- 5b) Non-conv OPEN-LOOP baseline on the truth grid (NEW) ---
# This is the blue curve you want: non-convective model without filtering.
params_nc_for_ol = dict(params_lee)  # already non-conv A
t_truth = np.asarray(truth['t'], float)
y_nonconv_openloop = simulate_nonconv_openloop_y(
    params_lee_nc=params_nc_for_ol,
    H=H_base,                       # <-- base H (n_base columns)
    t_grid=t_truth,
    x0_state=x0[:n_base],           # <-- base x0 (length n_base)
    forcing=forcing
)

print("Non-convective open-loop simulation done.")
# Also store true convective mic signals
y_conv_true = np.asarray(truth['y_true'], float)
# “true bias” reference
b_true = y_conv_true - y_nonconv_openloop

# --- 6) Bias closures (UNCHANGED API, with shape checks) ---
ekf_bias = ekf_bias
predict_bias_fn          = make_predict_bias(ekf_bias)
compute_bias_jacobian_fn = make_compute_bias_jacobian_safe(ekf_bias, dim_z=Nq)

# Optional ESN warmup (as you had)
try:
    if (ekf_bias_wash_t is not None) and (ekf_bias_wash_obs is not None) and len(ekf_bias_wash_t) > 0:
        _ = ekf_bias.time_integrate(
            t=ekf_bias_wash_t, y=ekf_bias_wash_obs,
            wash_t=ekf_bias_wash_t, wash_obs=ekf_bias_wash_obs
        )
except Exception:
    pass

# --- 7) Run BaEKF at EVERY BASE STEP (with robust bias logging) ---


t_obs = np.asarray(truth['t'], float)      # EVERY step
y_obs = np.asarray(truth['y_raw'], float)

t_prev = float(t_obs[0])

def _ensure_finite(a, fill=0.0, clip_inf_norm=None):
    a = np.nan_to_num(a, nan=fill, posinf=fill, neginf=fill)
    if clip_inf_norm is not None:
        if np.linalg.norm(a, ord=np.inf) > clip_inf_norm:
            if a.ndim == 2 and a.shape[0] == a.shape[1]:
                return np.eye(a.shape[0])
            return np.zeros_like(a)
    return a
