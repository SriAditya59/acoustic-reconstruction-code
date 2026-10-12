def _interp2d_simple(t_src, Ysrc, t_dst):
    t_src = np.asarray(t_src, float)
    t_dst = np.asarray(t_dst, float)
    Ysrc  = np.asarray(Ysrc, float)
    out = np.empty((t_dst.size, Ysrc.shape[1]), float)
    for j in range(Ysrc.shape[1]):
        out[:, j] = np.interp(t_dst, t_src, Ysrc[:, j])
    return out

# --- Build bias-corrected series on a DOWN-SAMPLED truth grid ---

t_truth     = np.asarray(truth['t'], float)

# choose how much to downsample (e.g. keep every 100th point)
step_truth  = down_factor
t_truth_ds  = t_truth[::step_truth]
y_nonconv_openloop_ds = y_nonconv_openloop[::step_truth]

y_est_ekf   = (H @ xs_post.squeeze(-1).T).T                # (K, Nq)
biases_arr  = np.asarray(biases, float).reshape(len(times), -1)

# interpolate onto the down-sampled truth grid
y_est_on_t  = _interp2d_simple(times, y_est_ekf,  t_truth_ds)
b_on_t      = _interp2d_simple(times, biases_arr, t_truth_ds)
y_corr_full = y_est_on_t + b_on_t



# ---- plotting functions (copied from current.py) ----

def plot_lee_results(
    truth, times, xs_post, H, biases=None,
    reference_y=1., reference_t=1., max_time=None, dims='all',
    t_dense=None, y_model_dense=None, y_corr_dense=None,
    **_ignore_kwargs,
):
    import matplotlib.pyplot as plt

    def _interp2d(t_src, Ysrc, t_dst):
        t_src = np.asarray(t_src, dtype=float).reshape(-1)
        t_dst = np.asarray(t_dst, dtype=float).reshape(-1)
        Ysrc  = np.asarray(Ysrc, dtype=float)
        if Ysrc.ndim == 1:
            Ysrc = Ysrc.reshape(-1, 1)
        out = np.empty((t_dst.size, Ysrc.shape[1]), dtype=float)
        for j in range(Ysrc.shape[1]):
            out[:, j] = np.interp(t_dst, t_src, Ysrc[:, j])
        return out

    xs_post = np.asarray(xs_post, float).squeeze(-1)
    H   = np.asarray(H, float)
    Nq  = H.shape[0]

    # --- seleccionar qué mics/outputs queremos ---
    if dims == 'all':
        dims = list(range(Nq))
    else:
        # asegúrate de que dims es iterable de índices
        if np.isscalar(dims):
            dims = [int(dims)]
        else:
            dims = list(dims)
    nrows = len(dims)

    t_true = np.asarray(truth['t'], float).reshape(-1)
    y_true = np.asarray(truth['y_true'], float)
    times  = np.asarray(times, float).reshape(-1)
    y_est  = (H @ xs_post.T).T

    if (t_dense is not None) and (y_model_dense is not None):
        t_line = np.asarray(t_dense, float).reshape(-1)
        y_line = np.asarray(y_model_dense, float)
        if y_corr_dense is not None:
            y_corr = np.asarray(y_corr_dense, float)
            if y_corr.shape[0] != t_line.shape[0]:
                y_corr = _interp2d(times, (y_est + np.asarray(biases).squeeze()), t_line)
        else:
            y_corr = None
    else:
        t_line = times
        y_line = y_est
        y_corr = None if biases is None else (y_est + np.asarray(biases).squeeze())

    ref_t = float(reference_t)
    t_true_p = t_true/ref_t if ref_t!=1 else t_true
    t_line_p = t_line/ref_t if ref_t!=1 else t_line
    y_true_p = y_true/float(reference_y)
    y_line_p = y_line/float(reference_y)
    y_corr_p = None if y_corr is None else y_corr/float(reference_y)

    t_obs = np.asarray(truth.get('t_obs', t_true), float)
    t_CR  = (times[-1]-times[0])/5.0
    if max_time is None:
        max_time = min(t_obs[-1] + t_CR, t_line[-1])
    max_time_p = max_time/ref_t if ref_t!=1 else max_time
    x_lims = [
        [ (t_obs[0]-0.25*t_CR)/ref_t if ref_t!=1 else t_obs[0]-0.25*t_CR,
          (t_obs[0]+t_CR)/ref_t      if ref_t!=1 else t_obs[0]+t_CR ],
        [ (t_obs[-1]-t_CR)/ref_t     if ref_t!=1 else t_obs[-1]-t_CR, max_time_p ],
        [ t_line_p[0], max_time_p ],
    ]

    def _interp2d_times(Y):
        return _interp2d(t_true, Y, times)
    margin = 0.15*np.mean(np.abs(_interp2d_times(y_true)/float(reference_y)), axis=0)
    y_min  = np.min(y_true_p, axis=0) - margin
    y_max  = np.max(y_true_p, axis=0) + margin

    fig = plt.figure(figsize=(10, 5*nrows), layout="constrained")
    sfs = fig.subfigures(2,1)

    # --- construir ejes siempre como arrays, aunque solo haya 1 fila ---
    ax_all  = sfs[0].subplots(nrows, 1, sharex='col', sharey='row')
    ax_zoom = sfs[1].subplots(nrows, 2, sharex='col', sharey='row')
    if nrows == 1:
        ax_all  = np.array([ax_all])
        ax_zoom = np.array([ax_zoom])

    true_props   = dict(color='tab:green',  lw=1.5, zorder=3)
    model_props  = dict(color='tab:blue',   lw=1.5, zorder=2)
    unbias_props = dict(color='tab:orange', lw=1.5, ls='--', zorder=1)

    for row, qi in enumerate(dims):
        cells = [ax_zoom[row,0], ax_zoom[row,1], ax_all[row]]
        for ax, xl in zip(cells, x_lims):
            ax.plot(t_true_p, y_true_p[:,qi], label='truth', **true_props)
            ax.plot(t_line_p, y_line_p[:,qi], label='model estimate (non-conv)', **model_props)
            if y_corr_p is not None:
                ax.plot(t_line_p, y_corr_p[:,qi], label='bias-corrected estimate', **unbias_props)
            ax.set(xlim=xl, ylim=[y_min[qi], y_max[qi]])
        ax_zoom[row,0].set(ylabel=rf'$y_{qi}$')

    t_label = '$t$ [s]' if reference_t == 1 else '$t/T$'
    # etiquetas de tiempo en la última fila
    for ax in [ax_zoom[-1,0], ax_zoom[-1,1], ax_all[-1]]:
        ax.set(xlabel=t_label)
    ax_all[0].legend(loc='lower left', bbox_to_anchor=(0.1,1.05), ncol=3, fontsize='small')
    plt.show()


def plot_lee_bias(
    truth, times, biases,
    reference_y=1., reference_t=1., max_time=None, dims='all',
    t_dense=None, y_model_dense=None, y_corr_dense=None,
    **_ignore_kwargs,
):
    import matplotlib.pyplot as plt

    def _interp2d(t_src, Ysrc, t_dst):
        t_src = np.asarray(t_src, float).reshape(-1)
        t_dst = np.asarray(t_dst, float).reshape(-1)
        Ysrc  = np.asarray(Ysrc, float)
        keep = np.ones_like(t_src, dtype=bool)
        keep[1:] = (np.diff(t_src) != 0.0)
        t_src = t_src[keep]
        Ysrc  = Ysrc[keep]
        out = np.empty((len(t_dst), Ysrc.shape[1]), float)
        for j in range(Ysrc.shape[1]):
            out[:, j] = np.interp(t_dst, t_src, Ysrc[:, j])
        return out

    t_true = np.asarray(truth['t'], float)
    b_true = np.asarray(truth['b'], float) if 'b' in truth else None

    times  = np.asarray(times, float).reshape(-1)
    biases = np.asarray(biases, float).squeeze()
    if biases.ndim == 1:
        Nq = b_true.shape[1] if b_true is not None else 1
        biases = np.repeat(biases[:,None], Nq, axis=1)
    Nq = biases.shape[1]

    # --- seleccionar mics/salidas ---
    if dims == 'all':
        dims = list(range(Nq))
    else:
        if np.isscalar(dims):
            dims = [int(dims)]
        else:
            dims = list(dims)
    nrows = len(dims)

    if (t_dense is not None) and (y_model_dense is not None) and (y_corr_dense is not None):
        t_line = np.asarray(t_dense, float).reshape(-1)
        b_line = np.asarray(y_corr_dense, float) - np.asarray(y_model_dense, float)
        if b_line.shape[0] != t_line.shape[0]:
            b_line = _interp2d(times, biases, t_line)
    else:
        t_line = times
        b_line = biases

    ref_t = float(reference_t)
    t_line_p = t_line/ref_t if ref_t!=1 else t_line
    t_true_p = t_true/ref_t if ref_t!=1 else t_true
    b_line_p = b_line/float(reference_y)
    b_true_p = None if b_true is None else b_true/float(reference_y)

    t_obs = np.asarray(truth.get('t_obs', t_true), float)
    t_CR  = (times[-1]-times[0])/5.0
    if max_time is None:
        max_time = min(t_obs[-1] + t_CR, t_line[-1])
    max_time_p = max_time/ref_t if ref_t!=1 else max_time
    x_lims = [
        [ (t_obs[0]-0.25*t_CR)/ref_t if ref_t!=1 else t_obs[0]-0.25*t_CR,
          (t_obs[0]+t_CR)/ref_t      if ref_t!=1 else t_obs[0]+t_CR ],
        [ (t_obs[-1]-t_CR)/ref_t     if ref_t!=1 else t_obs[-1]-t_CR, max_time_p ],
        [ t_line_p[0], max_time_p ],
    ]

    margin = 0.15*np.mean(np.abs(b_line_p), axis=0)
    y_min  = np.min(b_line_p, axis=0) - margin
    y_max  = np.max(b_line_p, axis=0) + margin

    fig = plt.figure(figsize=(10, 4.5*nrows), layout="constrained")
    sfs = fig.subfigures(2,1)
    ax_all  = sfs[0].subplots(nrows, 1, sharex='col', sharey='row')
    ax_zoom = sfs[1].subplots(nrows, 2, sharex='col', sharey='row')
    if nrows == 1:
        ax_all  = np.array([ax_all])
        ax_zoom = np.array([ax_zoom])

    bias_true_props = dict(color='tab:purple', lw=1.2, zorder=3)
    bias_esn_props  = dict(color='tab:orange', lw=1.5, zorder=1)

    for row, qi in enumerate(dims):
        cells = [ax_zoom[row,0], ax_zoom[row,1], ax_all[row]]
        for ax, xl in zip(cells, x_lims):
            if b_true_p is not None:
                ax.plot(t_true_p, b_true_p[:,qi], label='true bias (conv − nonconv)', **bias_true_props)
            ax.plot(t_line_p, b_line_p[:,qi], label='ESN prediction', **bias_esn_props)
            ax.set(xlim=xl, ylim=[y_min[qi], y_max[qi]])
        ax_zoom[row,0].set(ylabel=rf'$b_{qi}$')

    t_label = '$t$ [s]' if reference_t == 1 else '$t/T$'
    for ax in [ax_zoom[-1,0], ax_zoom[-1,1], ax_all[-1]]:
        ax.set(xlabel=t_label)
    ax_all[0].legend(loc='lower left', bbox_to_anchor=(0.0,1.05), ncol=2, fontsize='small')
    plt.show()


# --- Now call them (mic-level + bias plots) ---

mic_idx = 2  

plot_lee_results(
    truth=truth, times=times, xs_post=xs_post, H=H, biases=biases,
    t_dense=t_truth_ds,
    y_model_dense=y_nonconv_openloop_ds,
    y_corr_dense=y_corr_full,
    dims=[mic_idx],
)

plot_lee_bias(
    truth=truth, times=times, biases=biases,
    t_dense=t_truth_ds,
    y_model_dense=y_nonconv_openloop_ds,
    y_corr_dense=y_corr_full,
    dims=[mic_idx],
)



# Downsample truth to match the grids used above
Y_conv_ds = Y_conv[::step_truth]

print("shapes:", Y_conv_ds.shape, y_nonconv_openloop_ds.shape, y_corr_full.shape)

rmse_nonconv = np.sqrt(np.mean((Y_conv_ds - y_nonconv_openloop_ds)**2))
rmse_corr    = np.sqrt(np.mean((Y_conv_ds - y_corr_full)**2))

print("nonconv RMSE vs truth:", rmse_nonconv)
print("bias-corr  RMSE vs truth:", rmse_corr)

