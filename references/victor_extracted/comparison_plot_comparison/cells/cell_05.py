# ============================================================
# Cell 5: Load EKF solution (non-convective) in order
# ============================================================

ekf_P_files = sorted(ekf_folder.glob(ekf_P_pattern), key=numeric_key)
ekf_U_files = sorted(ekf_folder.glob(ekf_U_pattern), key=numeric_key)

if not ekf_P_files:
    raise FileNotFoundError(f"No files matching {ekf_P_pattern} in {ekf_folder}")
if not ekf_U_files:
    raise FileNotFoundError(f"No files matching {ekf_U_pattern} in {ekf_folder}")

num_files_ekf = len(ekf_P_files)
print(f"[EKF] Found {num_files_ekf} simulation units.")

# We assume same dimX, dimT as numerical (you can check if you like)
sample_P_ekf = np.load(ekf_P_files[0])["P"]
dimX_ekf, dimT_ekf = sample_P_ekf.shape
print(f"[EKF] dimX = {dimX_ekf}, dimT = {dimT_ekf}")

# Use same number of last_units as numerical, but clamp if needed
last_units_ekf = min(last_units, num_files_ekf)
if last_units_ekf < last_units:
    print(f"[EKF] WARNING: EKF has fewer units; using last_units = {last_units_ekf}")
    last_units = last_units_ekf

start_unit_ekf = num_files_ekf - last_units + 1
start_unit_idx_ekf = start_unit_ekf - 1
end_unit_idx_ekf = num_files_ekf

print(f"[EKF] Using units {start_unit_ekf} to {num_files_ekf} (1-based indexing).")
t_ekf_full = t_num.copy()   # they share the same grid now

P_list_ekf = []
U_list_ekf = []
for P_file, U_file in zip(ekf_P_files[start_unit_idx_ekf:end_unit_idx_ekf],
                          ekf_U_files[start_unit_idx_ekf:end_unit_idx_ekf]):
    P_i = np.load(P_file)["P"]
    U_i = np.load(U_file)["U"]
    P_list_ekf.append(P_i[:, ::LOAD_EVERY])
    U_list_ekf.append(U_i[:, ::LOAD_EVERY])


P_ekf = np.concatenate(P_list_ekf, axis=1)   # (dimX, last_units * dimT)
U_ekf = np.concatenate(U_list_ekf, axis=1)

# Load extra EKF history / parameters (one-off files)
kf_fg              = np.load(ekf_folder / "kf_fg.npz")
kf_hist_imp        = np.load(ekf_folder / "kf_hist_imp_stride1000.npz")
kf_hist_initial    = np.load(ekf_folder / "kf_hist_initial_params.npz")

print(f"[EKF] P_ekf shape: {P_ekf.shape}")
print(f"[EKF] U_ekf shape: {U_ekf.shape}")
print("[EKF] Extra files loaded: kf_fg, kf_hist_imp_stride1000, kf_hist_initial_params")
