

# --- ESN input conditioning (innovation smoother + decimation) ---
alpha_ia = 0.15   # EWMA coefficient for innovation (0.05–0.30; smaller = smoother)
m_decim  = 1      # only feed the ESN every m steps (1 = every step)
ia_ewma  = None   # will be initialized on first iteration

print("Starting BaEKF loop over observations...")

print("Starting BaEKF loop over observations (chunked)...")

t_prev = float(t_obs[0])
ia_ewma  = None   # EWMA innovation state; persists across chunks

global_step = 0

print(f"Progress: {100.0 * global_step / K_total:.1f}% "
        f"(step {global_step}/{K_total}) |")
print(f"z_1p = {ekf.x[i_z1p,0]:.4f}, z_1p_target = {getattr(cfg_truth, 'z_1p', np.nan):.4f}, z_1p0 = {x0[i_z1p,0]:.4f}")
print(f"z_2p = {ekf.x[i_z2p,0]:.4f}, z_2p_target = {getattr(cfg_truth, 'z_2p', np.nan):.4f}, z_2p0 = {x0[i_z2p,0]:.4f}")
print(f"z_1u = {ekf.x[i_z1u,0]:.4f}, z_1u_target = {getattr(cfg_truth, 'z_1u', np.nan):.4f}, z_1u0 = {x0[i_z1u,0]:.4f}")
print(f"z_2u = {ekf.x[i_z2u,0]:.4f}, z_2u_target = {getattr(cfg_truth, 'z_2u', np.nan):.4f}, z_2u0 = {x0[i_z2u,0]:.4f}")
print(f"a    = {ekf.x[i_a,0]:.4f}, a_target    = {getattr(cfg_truth, 'c_a', np.nan):.4f}, a0    = {x0[i_a,0]:.4f}")
print(f"b    = {ekf.x[i_b,0]:.4f}, b_target    = {getattr(cfg_truth, 'c_b', np.nan):.4f}, b0    = {x0[i_b,0]:.4f}")


for ichunk in range(n_chunks):
    k0 = ichunk * steps_per_chunk
    k1 = min((ichunk + 1) * steps_per_chunk, K_total)

    print(f"\n--- Chunk {ichunk+1}/{n_chunks}: steps [{k0}, {k1}) ---")

    # chunk-local storage (will be saved to disk and then discarded)
    xs_post_chunk = []
    innovs_chunk  = []
    biases_chunk  = []
    times_chunk   = []

    for local_k in range(k0, k1):
        tk = float(t_obs[local_k])
        zk = y_obs[local_k]
        z_col = np.asarray(zk, float).reshape(Nq, 1)

        # --- number of substeps since last time ---
        if global_step == 0:
            Nt = 1
        else:
            Nt = max(1, int(round((tk - t_prev) / dt)))

        # ---- refresh A with *current* parameter estimates
        z1p, z2p, z1u, z2u = ekf.x[i_z1p,0], ekf.x[i_z2p,0], ekf.x[i_z1u,0], ekf.x[i_z2u,0]

        A_k = build_A_from_state_impedance(
            ekf.x.reshape(-1), dimX, x_s, D2X, dx, gamma, VarZin, Coeff_Ce_1
        )
        params_lee_step = dict(params_lee, A=A_k)

        # prediction map used by the EKF
        def filter_dynamics_rk(X):
            return f_one_step_from_X(X, tk)

        # Jacobian of the SAME map
        Phi = numerical_Phi(lambda xx: f_one_step_from_X(xx, tk), ekf.x.reshape(-1))
        ekf.Phi = Phi

        # process / obs covariances (same as before)
        ekf.Q = _ensure_finite(Nt * Q)
        ekf.R = _ensure_finite(R0 + eps_jitter * np.eye(Nq))
        ekf.T = _ensure_finite(T0 + eps_jitter * np.eye(Nq))
        ekf.P = _ensure_finite(ekf.P)
        ekf.x = _ensure_finite(ekf.x)

        # --- Bias predictions MUST be (Nq,1). Add defensive wrapper:
        def _predict_bias_vec(true_x, x):
            b = predict_bias_fn(true_x, x)
            b = np.asarray(b, float).reshape(-1)
            if b.size == 1:
                b = np.full(Nq, float(b[0]))
            assert b.size == Nq, f"predict_bias must output {Nq} elements, got {b.size}"
            return b.reshape(Nq, 1)

        ekf.predict_update_baekf(
            z=z_col,
            H=H,   # extended H
            filter_dynamics=filter_dynamics_rk,
            predict_bias=_predict_bias_vec,
            compute_bias_jacobian=lambda x: compute_bias_jacobian_fn(x),
            true_x=None,
            u=0.0
        )

        ekf.x[:] = _project_params_inplace(ekf.x.reshape(-1)).reshape(-1,1)

        # --- Innovation and ESN update (same logic as before) ---
        y_post = (H @ ekf.x).reshape(-1, 1)
        ia     = (z_col - y_post)

        # smooth innovations
        if ia_ewma is None:
            ia_ewma = ia.copy()
        else:
            ia_ewma = (1.0 - alpha_ia) * ia_ewma + alpha_ia * ia

        do_esn_update = (global_step % m_decim) == 0

        try:
            if do_esn_update:
                if getattr(ekf_bias, 'bayesian_update', False):
                    u_hat, r_hat = ekf_bias.reconstruct_state(
                        ia_ewma, Cdd=R0, inflation=getattr(ekf_bias, 'inflation', 1.0), update_reservoir=False
                    )
                    if getattr(ekf_bias, 'update_reservoir', False):
                        ekf_bias.update_history(b=u_hat, r=r_hat, update_last_state=True)
                    else:
                        ekf_bias.update_history(b=u_hat, update_last_state=True)
                else:
                    push_innovation_to_esn(ekf_bias, ia=ia_ewma, t_k=tk)
        except Exception:
            if do_esn_update:
                push_innovation_to_esn(ekf_bias, ia=ia_ewma, t_k=tk)

        # --- Logs into *chunk* lists ---
        xs_post_chunk.append(_ensure_finite(ekf.x.copy()))
        innovs_chunk.append(_ensure_finite(ekf.y.copy()))
        b_k = np.asarray(ekf.b, float).reshape(-1)
        if b_k.size == 1:
            b_k = np.full(Nq, float(b_k[0]))
        biases_chunk.append(_ensure_finite(b_k))
        times_chunk.append(tk)

        t_prev = tk
        global_step += 1

        if (global_step % 2500) == 0:
            print(f"Progress: {100.0 * global_step / K_total:.1f}% "
                  f"(step {global_step}/{K_total}) |")
            print(f"z_1p = {ekf.x[i_z1p,0]:.4f}, z_1p_target = {getattr(cfg_truth, 'z_1p', np.nan):.4f}, z_1p0 = {x0[i_z1p,0]:.4f}")
            print(f"z_2p = {ekf.x[i_z2p,0]:.4f}, z_2p_target = {getattr(cfg_truth, 'z_2p', np.nan):.4f}, z_2p0 = {x0[i_z2p,0]:.4f}")
            print(f"z_1u = {ekf.x[i_z1u,0]:.4f}, z_1u_target = {getattr(cfg_truth, 'z_1u', np.nan):.4f}, z_1u0 = {x0[i_z1u,0]:.4f}")
            print(f"z_2u = {ekf.x[i_z2u,0]:.4f}, z_2u_target = {getattr(cfg_truth, 'z_2u', np.nan):.4f}, z_2u0 = {x0[i_z2u,0]:.4f}")
            print(f"a    = {ekf.x[i_a,0]:.4f}, a_target    = {getattr(cfg_truth, 'c_a', np.nan):.4f}, a0    = {x0[i_a,0]:.4f}")
            print(f"b    = {ekf.x[i_b,0]:.4f}, b_target    = {getattr(cfg_truth, 'c_b', np.nan):.4f}, b0    = {x0[i_b,0]:.4f}")

    # --- end inner loop; save this chunk to disk ---
    xs_post_chunk = np.asarray(xs_post_chunk, float)
    innovs_chunk  = np.asarray(innovs_chunk, float)
    biases_chunk  = np.asarray(biases_chunk, float)
    times_chunk   = np.asarray(times_chunk, float)

    fname = outdir / f"baekf_chunk_{ichunk:04d}.npz"
    np.savez(
        fname,
        xs_post=xs_post_chunk,
        innovs=innovs_chunk,
        biases=biases_chunk,
        times=times_chunk
    )
    print(f"Saved chunk {ichunk+1}/{n_chunks} to {fname}")

    # Free memory of this chunk
    del xs_post_chunk, innovs_chunk, biases_chunk, times_chunk

print("BaEKF run complete (chunked).")


                          # (K, Nq)