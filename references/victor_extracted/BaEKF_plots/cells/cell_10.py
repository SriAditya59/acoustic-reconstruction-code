# ================== Speed-of-sound reconstruction from EKF parameters ==================

# True coefficients
a_true = getattr(cfg_truth, "c_a", 1.2)
b_true = getattr(cfg_truth, "c_b", -0.4)

# True speed-of-sound distribution: c_true(x) = a_true + b_true * x
c_true = a_true + b_true * x

# --- Final estimate: use last values of a and b from EKF ---
a_last = a_series[-1]
b_last = b_series[-1]
c_est_final = a_last + b_last * x  # reconstructed c(x) from final estimate

# MSE for the final estimate (space-averaged)
mse_final = np.mean((c_est_final - c_true)**2)
print(f"Final MSE between c_est(x) and c_true(x): {mse_final:.3e}")

# Plot true vs reconstructed speed of sound (final estimate)
plt.figure(figsize=(6, 4))
plt.plot(x, c_true,       label=r"$c_{\mathrm{true}}(x)$", lw=1.8)
plt.plot(x, c_est_final,  label=r"$c_{\mathrm{BaEKF, final}}(x)$",
         lw=1.4, linestyle="--")
plt.xlabel("x [-]")
plt.ylabel("c [-]")  # or 'c [m/s]' if dimensional
plt.title("Speed of sound: true vs final reconstructed profile")
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
plt.show()

print(f"Overall MSE for speed-of-sound reconstruction: {mse_final:.3e}")


# ================== MSE over time for c(x) reconstruction ==================

# Vectorized computation of c_est(x, t) and MSE(t)
# Shapes:
#   a_series: (Nt,)
#   b_series: (Nt,)
#   x:        (Nx,)
# Result: c_est_all: (Nt, Nx)
c_est_all = a_series[:, None] + b_series[:, None] * x[None, :]
c_true_2d = c_true[None, :]  # broadcast to (1, Nx)

# MSE for each time/history point (over space)
mse_vs_time = np.mean((c_est_all - c_true_2d)**2, axis=1)

# Time axis (already have t_plot = times)
t_hist = np.asarray(t_plot, float)

# Plot MSE(t) with logarithmic y-axis
plt.figure(figsize=(6, 4))
plt.semilogy(t_hist, mse_vs_time, lw=1.5)
plt.xlabel("t [-]")  # or "t [s]" if dimensional
plt.ylabel(r"MSE$(c_{\mathrm{est}}, c_{\mathrm{true}})$")
plt.title("MSE of speed-of-sound reconstruction vs time")
plt.grid(alpha=0.3, which="both")
plt.tight_layout()
plt.show()
