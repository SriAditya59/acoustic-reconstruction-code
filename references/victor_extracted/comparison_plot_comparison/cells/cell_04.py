# ============================================================
# Cell 4: Load numerical solution (convective) in order
# ============================================================

# P and U files, numerically sorted
num_P_files = sorted(num_folder.glob(num_P_pattern), key=numeric_key)
num_U_files = sorted(num_folder.glob(num_U_pattern), key=numeric_key)

if not num_P_files:
    raise FileNotFoundError(f"No files matching {num_P_pattern} in {num_folder}")
if not num_U_files:
    raise FileNotFoundError(f"No files matching {num_U_pattern} in {num_folder}")

num_files = len(num_P_files)
print(f"[NUM] Found {num_files} simulation units.")

# Read one file to get dimX and dimT (per unit)
sample_P = np.load(num_P_files[0])["P"]   # shape (dimX, dimT)
dimX, dimT = sample_P.shape
x_num = np.linspace(0.0, L, dimX)

dt = T_UNIT / dimT
print(f"[NUM] dimX = {dimX}, dimT = {dimT}, dt = {dt:.3e}")

# How many units we actually use
last_units = min(N_LAST_UNITS, num_files)
start_unit = num_files - last_units + 1            # 1-based
start_unit_idx = start_unit - 1                    # 0-based
end_unit_idx = num_files                           # exclusive

print(f"[NUM] Using units {start_unit} to {num_files} (1-based indexing).")

# Build full time vector and corresponding window for last_units
t_total_num = np.arange(num_files * dimT) * dt
start_idx = start_unit_idx * dimT
end_idx = num_files * dimT
t_num = t_total_num[start_idx:end_idx:LOAD_EVERY]
t_num = t_num - t_num[0]   # rebase to start at 0

# Concatenate P and U for the last_units
P_list_num = []
U_list_num = []
for P_file, U_file in zip(num_P_files[start_unit_idx:end_unit_idx],
                          num_U_files[start_unit_idx:end_unit_idx]):
    P_i = np.load(P_file)["P"]   # (dimX, dimT)
    U_i = np.load(U_file)["U"]
    # Downsample in time while loading
    P_list_num.append(P_i[:, ::LOAD_EVERY])
    U_list_num.append(U_i[:, ::LOAD_EVERY])


P_num = np.concatenate(P_list_num, axis=1)   # (dimX, last_units * dimT)
U_num = np.concatenate(U_list_num, axis=1)

print(f"[NUM] P_num shape: {P_num.shape}")
print(f"[NUM] U_num shape: {U_num.shape}")
print(f"[NUM] t_num length: {t_num.shape}")
