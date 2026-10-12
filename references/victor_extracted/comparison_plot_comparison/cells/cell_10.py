# ============================================================
# Cell 7: Space–time comparison for VELOCITY
# ============================================================

# Squared errors vs numerical reference
U_err_sq_ekf = (U_ekf_plot - U_num_plot)**2
U_err_sq_ba  = (U_ba_plot  - U_num_plot)**2

# ---- Figure 1: numerical vs EKF vs BaEKF ----
fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True, layout="constrained")

vmin_u = min(U_num_plot.min(), U_ekf_plot.min(), U_ba_plot.min())
vmax_u = max(U_num_plot.max(), U_ekf_plot.max(), U_ba_plot.max())

im0 = axes[0].contourf(x_plot, t_plot, U_num_plot.T, vmin=vmin_u, vmax=vmax_u)
axes[0].set_title(f"Numerical velocity")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")
fig.colorbar(im0, ax=axes[0], label="u [-]")

im1 = axes[1].contourf(x_plot, t_plot, U_ekf_plot.T, vmin=vmin_u, vmax=vmax_u)
axes[1].set_title("EKF velocity")
axes[1].set_xlabel("x [-]")
fig.colorbar(im1, ax=axes[1], label="u [-]")

im2 = axes[2].contourf(x_plot, t_plot, U_ba_plot.T, vmin=vmin_u, vmax=vmax_u)
axes[2].set_title("BaEKF velocity")
axes[2].set_xlabel("x [-]")
fig.colorbar(im2, ax=axes[2], label="u [-]")

plt.show()

# ---- Figure 2: squared error fields (EKF vs BaEKF) ----
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

im3 = axes[0].contourf(x_plot, t_plot, U_err_sq_ekf.T)
axes[0].set_title("Velocity squared error (EKF)")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")
fig.colorbar(im3, ax=axes[0], label="$(u_{\\text{EKF}} - u_{\\text{num}})^2$")

im4 = axes[1].contourf(x_plot, t_plot, U_err_sq_ba.T)
axes[1].set_title("Velocity squared error (BaEKF)")
axes[1].set_xlabel("x [-]")
fig.colorbar(im4, ax=axes[1], label="$(u_{\\text{BaEKF}} - u_{\\text{num}})^2$")

plt.show()


# ---- Figure 2: squared error fields (EKF vs BaEKF) ----
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

# Common color scale for both EKF and BaEKF
vmin_u = 0.0
vmax_u = max(U_err_sq_ekf.max(), U_err_sq_ba.max())
print(f"Velocity error color scale: vmin={vmin_u}, vmax={vmax_u}")

# EKF subplot
im3 = axes[0].contourf(
    x_plot, t_plot, U_err_sq_ekf.T,
    vmin=vmin_u, vmax=vmax_u
)
axes[0].set_title("Velocity squared error (EKF)")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")

# BaEKF subplot
im4 = axes[1].contourf(
    x_plot, t_plot, U_err_sq_ba.T,
    vmin=vmin_u, vmax=vmax_u
)
axes[1].set_title("Velocity squared error (BaEKF)")
axes[1].set_xlabel("x [-]")

# ---- Shared colorbar across BOTH subplots ----
cbar = fig.colorbar(
    im3, ax=axes,
    label=r"$(u_{\text{filter}} - u_{\text{num}})^2$"
)

plt.show()




