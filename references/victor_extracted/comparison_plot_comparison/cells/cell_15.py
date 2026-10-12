# %%
# ============================================================
# Cell X: Speed-of-sound coefficients a(t), b(t) for EKF vs BaEKF
# ============================================================

# -------- EKF: load (iter, a, b) history --------
hist_imp_path = ekf_folder / "kf_hist_imp_stride1000.npz"
if hist_imp_path.exists():
    data_hist = np.load(hist_imp_path)
    hist_imp = np.asarray(data_hist["hist"], float)  # shape (N_hist, 3) expected

    if hist_imp.shape[1] != 3:
        raise ValueError(
            f"Expected hist_imp with 3 columns (iter, a, b), "
            f"got {hist_imp.shape} instead."
        )

    # interpret columns as: [ iteration_index, a, b ]
    iter_ekf_all = hist_imp[:, 0]
    a_ekf_all    = hist_imp[:, 1]
    b_ekf_all    = hist_imp[:, 2]

    # build a time axis for EKF history over the *global* assimilation time
    # we map linearly over [t_num[0], t_num[-1]]
    t_ekf_hist_all = np.linspace(t_num[0], t_num[-1], len(iter_ekf_all))

    # optionally downsample for plotting (history can be long)
    stride_hist = 100   # take every 100th point, adjust if needed

    t_ekf_hist = t_ekf_hist_all[::stride_hist]
    a_ekf      = a_ekf_all[::stride_hist]
    b_ekf      = b_ekf_all[::stride_hist]

else:
    print("EKF history file kf_hist_imp_stride1000.npz not found.")
    t_ekf_hist = None
    a_ekf = None
    b_ekf = None


# -------- BaEKF: extract a(t), b(t) from the full state XS --------
# We already built:
#   XS               → shape (Nt_ba, n_ext)   (time-first full state)
#   t_ba_time_first  → shape (Nt_ba,)
#   dimX             → number of spatial points
#
# For the 'only_a_b' case the state layout is:
#   P:  indices 0 .. dimX-1
#   U:  indices dimX .. 2*dimX-1
#   ξ:  index  2*dimX
#   a:  index  2*dimX + 1
#   b:  index  2*dimX + 2

n_ext = XS.shape[1]
idx_xi = 2 * dimX
idx_a  = idx_xi + 1
idx_b  = idx_xi + 2

if n_ext <= idx_b:
    raise ValueError(
        f"[BaEKF] Not enough state components in XS: n_ext={n_ext}, "
        f"expected at least {idx_b+1} for (P,U,xi,a,b)."
    )

# full-resolution BaEKF histories
t_ba_hist_all = t_ba_time_first.copy()
a_ba_all      = XS[:, idx_a]
b_ba_all      = XS[:, idx_b]

# downsample to keep plots light
stride_hist_ba = 100  # same logic as above
t_ba_hist = t_ba_hist_all[::stride_hist_ba]
a_ba      = a_ba_all[::stride_hist_ba]
b_ba      = b_ba_all[::stride_hist_ba]


# -------- True values for comparison --------
a_true = 1.2
b_true = -0.4


# -------- Plots: a(t) and b(t) comparison --------
fig, axes = plt.subplots(2, 1, figsize=(8, 5), sharex=True, layout="constrained")

# common kwargs for true lines
true_kwargs = dict(color="tab:red", linestyle=":", linewidth=1.2, label="true")

# ---- a(t) ----
if t_ekf_hist is not None:
    axes[0].plot(t_ekf_hist, a_ekf, label="EKF", alpha=0.9)
axes[0].plot(t_ba_hist, a_ba, label="BaEKF", alpha=0.9)
axes[0].axhline(a_true, **true_kwargs)
axes[0].set_ylabel("$a$")
axes[0].set_title("Speed-of-sound coefficient $a$ during filtering")
axes[0].grid(True)
axes[0].legend(fontsize=8)

# ---- b(t) ----
if t_ekf_hist is not None:
    axes[1].plot(t_ekf_hist, b_ekf, label="EKF", alpha=0.9)
axes[1].plot(t_ba_hist, b_ba, label="BaEKF", alpha=0.9)
axes[1].axhline(b_true, **true_kwargs)
axes[1].set_ylabel("$b$")
axes[1].set_xlabel("t [-]")
axes[1].set_title("Speed-of-sound coefficient $b$ during filtering")
axes[1].grid(True)
axes[1].legend(fontsize=8)

plt.show()


# -------- Optional: final c(x) profile comparison (EKF vs BaEKF) --------
x = x_plot  # spatial grid

# EKF: final a,b from history (if available)
if t_ekf_hist is not None:
    a_last_ekf = a_ekf_all[-1]
    b_last_ekf = b_ekf_all[-1]
else:
    a_last_ekf = None
    b_last_ekf = None

# BaEKF: final a,b from full history
a_last_ba = a_ba_all[-1]
b_last_ba = b_ba_all[-1]

c_true = a_true + b_true * x
c_ba   = a_last_ba + b_last_ba * x
if a_last_ekf is not None:
    c_ekf = a_last_ekf + b_last_ekf * x
else:
    c_ekf = None

plt.figure(figsize=(6, 4))
plt.plot(x, c_true, label=r"$c_{\mathrm{true}}(x)$", lw=1.8)
if c_ekf is not None:
    plt.plot(x, c_ekf, label=r"$c_{\mathrm{EKF}}(x)$", lw=1.2, linestyle="--")
plt.plot(x, c_ba, label=r"$c_{\mathrm{BaEKF}}(x)$", lw=1.2, linestyle="-.")
plt.xlabel("x [-]")
plt.ylabel("c [-]")
plt.title("Speed of sound: true vs EKF vs BaEKF (final profiles)")
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
plt.show()
