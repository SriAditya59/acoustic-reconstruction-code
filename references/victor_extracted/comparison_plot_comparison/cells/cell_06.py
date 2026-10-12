# ============================================================
# Cell X: Robust BaEKF loader (handles 1D or 3D xs_post)
# ============================================================

ba_files = sorted(baekf_folder.glob(baekf_pattern), key=numeric_key)
if not ba_files:
    raise FileNotFoundError(f"No files matching {baekf_pattern} in {baekf_folder}")

print(f"[BaEKF] Found {len(ba_files)} files.")

t_ba_list = []
xs_list   = []

for f in ba_files:
    data = np.load(f)

    xs_raw = np.asarray(data["xs_post"], float)
    t_raw  = np.asarray(data["times"],   float)

    # --- Normalize xs_post to shape (Nt_file, n_ext) ---
    if xs_raw.ndim == 1:
        # single state vector
        xs_file = xs_raw.reshape(1, -1)           # (1, n_ext)
    elif xs_raw.ndim == 2:
        # either (Nt, n_ext) or (n_ext, Nt) or (1, n_ext)
        if xs_raw.shape[1] >= 2*dimX:
            xs_file = xs_raw                      # (Nt, n_ext)
        elif xs_raw.shape[0] >= 2*dimX:
            xs_file = xs_raw.T                    # (Nt, n_ext)
        else:
            raise ValueError(f"[BaEKF] Cannot interpret xs_post shape {xs_raw.shape} in {f.name}")
    elif xs_raw.ndim == 3:
        # typical case: (Nt, n_ext, 1) or (1, n_ext, 1)
        Nt_file, n_ext, last = xs_raw.shape
        if last != 1:
            raise ValueError(f"[BaEKF] Unexpected 3D xs_post shape {xs_raw.shape} in {f.name}")
        xs_file = xs_raw.reshape(Nt_file, n_ext)  # (Nt, n_ext)
    else:
        raise ValueError(f"[BaEKF] Unsupported xs_post.ndim={xs_raw.ndim} in {f.name}")

    # --- Normalize times to shape (Nt_file,) ---
    if t_raw.ndim == 0:          # scalar
        t_file = t_raw.reshape(1)
    elif t_raw.ndim == 1:
        t_file = t_raw
    else:
        t_file = t_raw.reshape(-1)

    if xs_file.shape[0] != t_file.size:
        raise ValueError(
            f"[BaEKF] Time/state length mismatch in {f.name}: "
            f"xs_file.shape[0]={xs_file.shape[0]}, len(t_file)={t_file.size}"
        )

    t_ba_list.append(t_file)
    xs_list.append(xs_file)

# --- Concatenate all files along time axis ---
t_ba_time_first = np.concatenate(t_ba_list, axis=0)   # (Nt_ba,)
XS               = np.concatenate(xs_list,   axis=0)   # (Nt_ba, n_ext)

print(f"[BaEKF] t_ba_time_first shape: {t_ba_time_first.shape}")
print(f"[BaEKF] XS shape (time-first, full state): {XS.shape}")

# --- Extract P, U from the full state ---
n_ext = XS.shape[1]
if n_ext < 2*dimX:
    raise ValueError(f"[BaEKF] n_ext={n_ext} is too small for 2*dimX={2*dimX}")

P_ba_time_first = XS[:, :dimX]                 # (Nt_ba, dimX)
U_ba_time_first = XS[:, dimX:2*dimX]           # (Nt_ba, dimX)

# Convert to space-first (dimX, Nt) like P_num / P_ekf
P_ba = P_ba_time_first.T
U_ba = U_ba_time_first.T

print(f"[BaEKF] P_ba shape (space-first): {P_ba.shape}")
print(f"[BaEKF] U_ba shape (space-first): {U_ba.shape}")
