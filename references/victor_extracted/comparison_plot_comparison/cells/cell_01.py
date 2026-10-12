def ensure_time_first(Z, dimX_expected):
    """
    Ensure Z has shape (Nt, Nx) with Nx = dimX_expected.

    Accepts input in shape (Nx, Nt) or (Nt, Nx), and squeezes a
    trailing singleton if present.
    """
    Z = np.asarray(Z, float)

    # Drop a trailing singleton dimension, e.g., (Nx, Nt, 1)
    if Z.ndim == 3 and Z.shape[-1] == 1:
        Z = Z[..., 0]

    if Z.ndim != 2:
        raise ValueError(f"Expected 2D array for field, got shape {Z.shape}")

    # Case 1: Z is (Nt, Nx)
    if Z.shape[1] == dimX_expected:
        return Z  # already time-first

    # Case 2: Z is (Nx, Nt)
    if Z.shape[0] == dimX_expected:
        return Z.T  # transpose to (Nt, Nx)

    raise ValueError(
        f"Cannot interpret field shape {Z.shape} with dimX_expected={dimX_expected}.\n"
        "One dimension must match dimX."
    )


def load_baekf_chunks(
    outdir=None,
    n_last=None,
    down_factor=10     # keep 1/N time steps
):
    """
    Load BaEKF chunk files but downsample time.

    - Keep ALL state columns (full dimension, e.g. 109).
    - Keep only 1/down_factor of the rows.
    - Still respects n_last if provided.
    """

    outdir = Path(outdir)
    files = sorted(outdir.glob("baekf_chunk_*.npz"))
    if not files:
        raise FileNotFoundError(f"No baekf_chunk_*.npz found in {outdir}")

    # Determine full dimension from last file
    last = np.load(files[-1])
    xs_last = last["xs_post"]
    full_dim = xs_last.shape[1]
    print(f"Full state dimension = {full_dim}")

    xs_list_rev, b_list_rev, t_list_rev, ia_list_rev = [], [], [], []
    total_loaded = 0

    for npz_path in reversed(files):
        data = np.load(npz_path)

        xs    = data["xs_post"]
        biases = data["biases"]
        times  = data["times"]
        innovs = data["innovs"]

        if xs.shape[1] != full_dim:
            print(f"Skipping {npz_path.name} (dim mismatch).")
            continue

        # ---- ↓↓↓ DOWNSAMPLE ROWS ↓↓↓ ----
        step = down_factor
        xs_small     = xs[::step]
        biases_small = biases[::step]
        times_small  = times[::step]
        innovs_small = innovs[::step]
        # ----------------------------------

        xs_list_rev.append(xs_small)
        b_list_rev.append(biases_small)
        t_list_rev.append(times_small)
        ia_list_rev.append(innovs_small)

        total_loaded += xs_small.shape[0]
        print(f"{npz_path.name}: kept {xs_small.shape[0]} (every {step} steps), total={total_loaded}")

        if n_last is not None and total_loaded >= n_last:
            break

    # if no chunks usable
    if not xs_list_rev:
        raise RuntimeError("No valid chunks found.")

    # Chronological order
    xs_list = list(reversed(xs_list_rev))
    b_list  = list(reversed(b_list_rev))
    t_list  = list(reversed(t_list_rev))
    ia_list = list(reversed(ia_list_rev))

    # Concatenate
    xs_post_all = np.concatenate(xs_list, axis=0)
    biases_all  = np.concatenate(b_list,  axis=0)
    times_all   = np.concatenate(t_list,  axis=0)
    innovs_all  = np.concatenate(ia_list, axis=0)

    # Trim last entries if required
    if n_last is not None and xs_post_all.shape[0] > n_last:
        xs_post_all = xs_post_all[-n_last:]
        biases_all  = biases_all[-n_last:]
        times_all   = times_all[-n_last:]
        innovs_all  = innovs_all[-n_last:]
        print(f"Trimmed to last {n_last} time steps.")

    print("Loaded (after downsampling):")
    print(f"   xs_post_all: {xs_post_all.shape}")   # (K/down_factor, 109)
    print(f"   biases_all:  {biases_all.shape}")
    print(f"   times_all:   {times_all.shape}")
    print(f"   innovs_all:  {innovs_all.shape}")

    return times_all, xs_post_all, biases_all, innovs_all