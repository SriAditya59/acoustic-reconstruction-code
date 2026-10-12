# ============================================================
# Cell 6: Space–time comparison for PRESSURE
# ============================================================

# Squared errors vs numerical reference
P_err_sq_ekf = (P_ekf_plot - P_num_plot)**2
P_err_sq_ba  = (P_ba_plot  - P_num_plot)**2

# ---- Figure 1: numerical vs EKF vs BaEKF ----
fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True, layout="constrained")

vmin = min(P_num_plot.min(), P_ekf_plot.min(), P_ba_plot.min())
vmax = max(P_num_plot.max(), P_ekf_plot.max(), P_ba_plot.max())

im0 = axes[0].contourf(x_plot, t_plot, P_num_plot.T, vmin=vmin, vmax=vmax)
axes[0].set_title(f"Numerical pressure")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")
fig.colorbar(im0, ax=axes[0], label="p [-]")

im1 = axes[1].contourf(x_plot, t_plot, P_ekf_plot.T, vmin=vmin, vmax=vmax)
axes[1].set_title("EKF pressure")
axes[1].set_xlabel("x [-]")
fig.colorbar(im1, ax=axes[1], label="p [-]")

im2 = axes[2].contourf(x_plot, t_plot, P_ba_plot.T, vmin=vmin, vmax=vmax)
axes[2].set_title("BaEKF pressure")
axes[2].set_xlabel("x [-]")
fig.colorbar(im2, ax=axes[2], label="p [-]")

plt.show()

# ---- Figure 2: squared error fields (EKF vs BaEKF) ----
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

im3 = axes[0].contourf(x_plot, t_plot, P_err_sq_ekf.T)
axes[0].set_title("Pressure squared error (EKF)")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")
fig.colorbar(im3, ax=axes[0], label="$(p_{\\text{EKF}} - p_{\\text{num}})^2$")

im4 = axes[1].contourf(x_plot, t_plot, P_err_sq_ba.T)
axes[1].set_title("Pressure squared error (BaEKF)")
axes[1].set_xlabel("x [-]")
fig.colorbar(im4, ax=axes[1], label="$(p_{\\text{BaEKF}} - p_{\\text{num}})^2$")

plt.show()



vmin_e = 0.0
vmax_e = max(P_err_sq_ekf.max(), P_err_sq_ba.max())
print(f"Error color scale: vmin={vmin_e}, vmax={vmax_e}")

# ---- Figure 2: squared error fields (EKF vs BaEKF) ----
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

# Common color scale – use the full range across both filters
vmin_e = 0.0
vmax_e = max(P_err_sq_ekf.max(), P_err_sq_ba.max())

# EKF subplot
im3 = axes[0].contourf(
    x_plot, t_plot, P_err_sq_ekf.T,
    vmin=vmin_e, vmax=vmax_e
)
axes[0].set_title("Pressure squared error (EKF)")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")

# BaEKF subplot
im4 = axes[1].contourf(
    x_plot, t_plot, P_err_sq_ba.T,
    vmin=vmin_e, vmax=vmax_e
)
axes[1].set_title("Pressure squared error (BaEKF)")
axes[1].set_xlabel("x [-]")

# Shared colorbar using FULL scale
cbar = fig.colorbar(
    im3, ax=axes,
    label=r"$(p_{\text{filter}} - p_{\text{num}})^2$"
)

plt.show()

