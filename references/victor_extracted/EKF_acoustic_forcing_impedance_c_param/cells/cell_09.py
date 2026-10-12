# %% Save parameter histories for post-processing (impedances and c(x) coefficients)

hist_folder = foldername  # same folder as KF output

# store everything in one compressed npz file, in float32 to save space
init_hist_path = os.path.join(hist_folder, "kf_hist_initial_params.npz")
np.savez_compressed(
    init_hist_path,
    z_1p=np.asarray(initial_z_1p, dtype=np.float32),
    z_2p=np.asarray(initial_z_2p, dtype=np.float32),
    z_1u=np.asarray(initial_z_1u, dtype=np.float32),
    z_2u=np.asarray(initial_z_2u, dtype=np.float32),
    A=np.asarray(initial_A, dtype=np.float32),
    B=np.asarray(initial_B, dtype=np.float32),
)
print("Saved initial parameter histories to:", init_hist_path)



# %% Save impedance / coefficient history sampled every 1000 iterations
if len(hist_iter) > 0:
    hist_array = np.column_stack([
        np.array(hist_iter, dtype=np.int64),
        np.array(hist_z1p, dtype=np.float32),
        np.array(hist_z2p, dtype=np.float32),
        np.array(hist_z1u, dtype=np.float32),
        np.array(hist_z2u, dtype=np.float32),
        np.array(hist_A,  dtype=np.float32),
        np.array(hist_B,  dtype=np.float32),
    ])

    hist_path = os.path.join(foldername, "kf_hist_imp_stride1000.npz")
    np.savez_compressed(
        hist_path,
        hist=hist_array,
        columns=np.array(["iter", "z1p", "z2p", "z1u", "z2u", "a", "b"])
    )
    print("Saved impedance / coefficient history to:", hist_path)
else:
    print("Warning: no impedance history saved (check save_stride / dim_t).")