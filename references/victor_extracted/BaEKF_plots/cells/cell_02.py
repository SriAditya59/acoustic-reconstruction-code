# Use low-level engines to build convective vs non-convective solution
truth_engine, filt_engine = make_truth_and_filter(cfg_truth, forcing)
filter_engine = filt_engine

P_conv = np.zeros((dimT_total, cfg_truth.dimX))
P_non  = np.zeros_like(P_conv)

U_conv = np.zeros_like(P_conv)
U_non  = np.zeros_like(P_conv)

truth_engine.reset()
filt_engine.reset()
for k in range(dimT_total):
    # Truth
    p_t, u_t, _ = truth_engine.split_state()
    # Wrong / non-convective model
    p_w, u_w, _ = filt_engine.split_state()

    P_conv[k] = p_t
    U_conv[k] = u_t

    P_non[k]  = p_w
    U_non[k]  = u_w

    truth_engine.step()
    filt_engine.step()


# Microphone projections
Y_conv = P_conv[:, mic_idx]     # convective truth at mics
Y_non  = P_non[:, mic_idx]      # non-convective model at mics
B_conv_minus_non = Y_conv - Y_non

# Truth dictionary in same form as current.py
truth = dict(
    t=t_total,
    dt=dt_eff,
    y_true=Y_conv,
    y_raw=Y_conv + rng.normal(scale=0.02*np.abs(Y_conv).max(), size=Y_conv.shape),
    t_obs=t_total,
    y_obs=Y_conv,
    std_obs=0.02,
    model='LEEConvective',
    noise_type='gauss,additive'
)



print(f"Manual truth ready. shape={truth['y_true'].shape}, dt={dt_eff:.3e}")

# Optional: reuse your truth plotting utility (PSD + time traces)
plot_truth(f_max=300, window=1, **truth)
