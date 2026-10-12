# ============================================================
# Cell 11: Spatial snapshot at mid-time (for figures like 1D cuts)
# ============================================================

mid_idx = P_num_plot.shape[1] // 2
t_mid = t_plot[mid_idx]

plt.figure(figsize=(7, 3.5))
plt.plot(x_plot, P_num_plot[:, mid_idx], label="num", lw=1.5)
plt.plot(x_plot, P_ekf_plot[:, mid_idx], "--", label="EKF", lw=1.2)
plt.plot(x_plot, P_ba_plot[:, mid_idx],  ":", label="BaEKF", lw=1.2)
plt.title(f"Pressure spatial profile at t = {t_mid:.2f}")
plt.xlabel("x [-]")
plt.ylabel("p [-]")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()

plt.figure(figsize=(7, 3.5))
plt.plot(x_plot, (P_ekf_plot[:, mid_idx] - P_num_plot[:, mid_idx])**2,
         label="EKF")
plt.plot(x_plot, (P_ba_plot[:, mid_idx] - P_num_plot[:, mid_idx])**2,
         label="BaEKF")
plt.title(f"Pressure squared error at t = {t_mid:.2f}")
plt.xlabel("x [-]")
plt.ylabel("$(p_{\\text{filter}} - p_{\\text{num}})^2$")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()

# You can repeat similarly for velocity if useful:
plt.figure(figsize=(7, 3.5))
plt.plot(x_plot, U_num_plot[:, mid_idx], label="num", lw=1.5)
plt.plot(x_plot, U_ekf_plot[:, mid_idx], "--", label="EKF", lw=1.2)
plt.plot(x_plot, U_ba_plot[:, mid_idx],  ":", label="BaEKF", lw=1.2)
plt.title(f"Velocity spatial profile at t = {t_mid:.2f}")
plt.xlabel("x [-]")
plt.ylabel("u [-]")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()
