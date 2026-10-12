# ========= RELOAD EKF OUTPUT FROM DISK AND PLOT =========

# 1) Load everything from 'output'
times, xs_post, biases, innovs = load_baekf_chunks("output")

# 2) Build bias-corrected dense series on the truth grid

# non-conv open loop and true bias were set earlier:
#   y_nonconv_openloop = Y_non
#   b_true = Y_conv - Y_non
truth['y_nonconv'] = y_nonconv_openloop
truth['b']         = b_true

# EKF model estimate on EKF grid
y_est_ekf  = (H @ xs_post.squeeze(-1).T).T          # (K_total, Nq)
biases_arr = np.asarray(biases, float).reshape(len(times), -1)

def _interp2d(t_src, Ysrc, t_dst):
    t_src = np.asarray(t_src, float)
    t_dst = np.asarray(t_dst, float)
    Ysrc  = np.asarray(Ysrc, float)
    out = np.empty((t_dst.size, Ysrc.shape[1]), float)
    for j in range(Ysrc.shape[1]):
        out[:, j] = np.interp(t_dst, t_src, Ysrc[:, j])
    return out

t_truth     = np.asarray(truth['t'], float)
y_est_on_t  = _interp2d(times, y_est_ekf,  t_truth)
b_on_t      = _interp2d(times, biases_arr, t_truth)
y_corr_full = y_est_on_t + b_on_t

# 3) Call your existing mic-level plots
plot_lee_results(
    truth=truth, times=times, xs_post=xs_post, H=H, biases=biases,
    t_dense=t_truth, y_model_dense=y_nonconv_openloop, y_corr_dense=y_corr_full
)

plot_lee_bias(
    truth=truth, times=times, biases=biases,
    t_dense=t_truth, y_model_dense=y_nonconv_openloop, y_corr_dense=y_corr_full
)

print("shapes:", Y_conv.shape, y_nonconv_openloop.shape, y_corr_full.shape)
print("nonconv RMSE vs truth:",
      np.sqrt(np.mean((Y_conv - y_nonconv_openloop)**2)))
print("bias-corr  RMSE vs truth:",
      np.sqrt(np.mean((Y_conv - y_corr_full)**2)))
