# %%
# ============================================================
# Cell Y: MSE of speed-of-sound parameters (a,b) – evolution and final values
# ============================================================

# --- 1) Compute per-time-step MSE for a,b relative to truth ---

# BaEKF: on its own time grid
mse_ab_ba_all = 0.5 * (
    (a_ba_all - a_true)**2 +
    (b_ba_all - b_true)**2
)   # shape (Nt_ba,)

# EKF: only if history file was available
if 'a_ekf_all' in globals() and a_ekf_all is not None:
    mse_ab_ekf_all = 0.5 * (
        (a_ekf_all - a_true)**2 +
        (b_ekf_all - b_true)**2
    )   # shape (N_hist,)
else:
    mse_ab_ekf_all = None


# --- 2) Interpolate both onto a common time grid for a clean comparison ---

# use a common parameter-time grid spanning [0, T_total] with moderate resolution
T_start = 0.0
T_end   = max(t_ba_hist_all[-1], t_num[-1])   # just to be safe
N_param_plot = 400

t_param_plot = np.linspace(T_start, T_end, N_param_plot)

# interpolate BaEKF MSE onto common grid
mse_ab_ba = np.interp(t_param_plot, t_ba_hist_all, mse_ab_ba_all)

# interpolate EKF MSE onto same grid if available
if mse_ab_ekf_all is not None:
    mse_ab_ekf = np.interp(t_param_plot, t_ekf_hist_all, mse_ab_ekf_all)
else:
    mse_ab_ekf = None


# --- 3) Final MSE values (last parameter estimates) ---

# BaEKF final
a_last_ba = a_ba_all[-1]
b_last_ba = b_ba_all[-1]
mse_last_ba = 0.5 * (
    (a_last_ba - a_true)**2 +
    (b_last_ba - b_true)**2
)

# EKF final (if available)
if mse_ab_ekf_all is not None:
    a_last_ekf = a_ekf_all[-1]
    b_last_ekf = b_ekf_all[-1]
    mse_last_ekf = 0.5 * (
        (a_last_ekf - a_true)**2 +
        (b_last_ekf - b_true)**2
    )
else:
    mse_last_ekf = None

print("Final parameter MSEs:")
print(f"  BaEKF: MSE_last(a,b) = {mse_last_ba:.3e}")
if mse_last_ekf is not None:
    print(f"  EKF  : MSE_last(a,b) = {mse_last_ekf:.3e}")
else:
    print("  EKF history not available → no EKF MSE_last computed.")


# --- 4) Plot: MSE evolution over time ---

plt.figure(figsize=(7, 4))
if mse_ab_ekf is not None:
    plt.plot(t_param_plot, mse_ab_ekf, label="EKF", lw=1.4)
plt.plot(t_param_plot, mse_ab_ba, label="BaEKF", lw=1.4, linestyle="--")

plt.yscale("log")  # often helpful; comment out if you prefer linear
plt.xlabel("t [-]")
plt.ylabel(r"MSE$(a,b)$")
plt.title("MSE evolution of speed-of-sound parameters")
plt.grid(True, which="both", alpha=0.3)
plt.legend()
plt.tight_layout()
plt.show()


# --- 5) Plot: final MSE comparison (bar plot) ---

labels = []
mse_vals = []

if mse_last_ekf is not None:
    labels.append("EKF")
    mse_vals.append(mse_last_ekf)

labels.append("BaEKF")
mse_vals.append(mse_last_ba)


