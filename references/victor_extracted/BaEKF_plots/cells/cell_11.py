import numpy as np

def compute_state_residuals(xs_post, times, model):
    """
    Compute discrete-time residuals for the PDE state Q = [p, u, chi]
    of the given LEEConvectiveTruth 'model'.

    Residual at step k:
        R_k = Q_{k+1} - Q_k - dt_k * ( b_k - A @ Q_k )

    where:
        - dt_k = times[k+1] - times[k]
        - b_k[0] = forcing(t_k), others zero
        - A is model.A (size n_base x n_base)

    Parameters
    ----------
    xs_post : array, shape (K, n_ext) or (K, n_ext, 1)
        EKF posterior states, including parameters. We only use the
        first n_base components corresponding to [p, u, chi].
    times : array, shape (K,)
        Time stamps (same as those saved in the BaEKF output files).
    model : LEEConvectiveTruth
        Model instance providing A, forcing series, t_total, dimX.

    Returns
    -------
    t_res : array, shape (K-1,)
        Time stamps for residuals (midpoints between times[k], times[k+1]).
    R : array, shape (K-1, n_base)
        Residuals for each time step and each state component.
    """
    # --- basic objects from the model ---
    A = np.asarray(model.A, float)
    dimX = model.dimX
    n_base = 2*dimX + 1  # [p(0..dimX-1), u(0..dimX-1), chi]

    t_grid = np.asarray(model.t_total, float)   # full time grid used to build forcing
    f_series = np.asarray(model.forcing, float) # forcing(t) on t_grid

    # --- extract EKF states on base subspace ---
    xs = np.asarray(xs_post, float).squeeze()
    if xs.ndim == 1:
        xs = xs.reshape(-1, xs.shape[0])
    Q_est = xs[:, :n_base]   # only [p,u,chi]

    times = np.asarray(times, float).reshape(-1)
    K = Q_est.shape[0]
    if times.shape[0] != K:
        raise ValueError(f"times length {times.shape[0]} != xs_post length {K}")

    # --- allocate residuals ---
    R = np.zeros((K-1, n_base), dtype=float)
    t_res = np.zeros(K-1, dtype=float)

    # --- loop over time steps ---
    for k in range(K-1):
        t_k    = times[k]
        t_kp1  = times[k+1]
        dt_k   = t_kp1 - t_k

        Q_k    = Q_est[k]
        Q_kp1  = Q_est[k+1]

        # Forcing at time t_k (interpolate from full forcing series)
        f_k = np.interp(t_k, t_grid, f_series)
        b_k = np.zeros(n_base, dtype=float)
        b_k[0] = f_k

        # Discrete equation: Q_{k+1} = Q_k + dt_k * (b_k - A @ Q_k)
        # Residual = LHS - RHS
        R[k] = Q_kp1 - (Q_k + dt_k * (b_k - A @ Q_k))
        t_res[k] = 0.5*(t_k + t_kp1)

    return t_res, R
