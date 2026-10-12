# ============================================================
# Cell 9: Boundary time series (inlet and outlet)
# ============================================================

i_inlet  = 0      # x = 0
i_outlet = -1     # x = 1

# ----- Inlet -----
p_num_in   = P_num_plot[i_inlet, :]
p_ekf_in   = P_ekf_plot[i_inlet, :]
p_ba_in    = P_ba_plot[i_inlet, :]

u_num_in   = U_num_plot[i_inlet, :]
u_ekf_in   = U_ekf_plot[i_inlet, :]
u_ba_in    = U_ba_plot[i_inlet, :]

p_err_in_ekf = (p_ekf_in - p_num_in)**2
p_err_in_ba  = (p_ba_in  - p_num_in)**2
u_err_in_ekf = (u_ekf_in - u_num_in)**2
u_err_in_ba  = (u_ba_in  - u_num_in)**2

fig_in, axes_in = plt.subplots(2, 2, figsize=(11, 6), layout="constrained", sharex=True)

x_in = x_plot[i_inlet]

# Pressure: Num vs EKF vs BaEKF
axes_in[0, 0].plot(t_plot, p_num_in, label="num", lw=1.5)
axes_in[0, 0].plot(t_plot, p_ekf_in, label="EKF", lw=1.2, ls="--")
axes_in[0, 0].plot(t_plot, p_ba_in,  label="BaEKF", lw=1.2, ls=":")
axes_in[0, 0].set_title(f"Pressure at inlet (x = {x_in:.2f})")
axes_in[0, 0].set_ylabel("p [-]")
axes_in[0, 0].legend(fontsize=8)
axes_in[0, 0].grid(alpha=0.3)

# Pressure squared error
axes_in[0, 1].plot(t_plot, p_err_in_ekf, label="EKF", lw=1.2)
axes_in[0, 1].plot(t_plot, p_err_in_ba,  label="BaEKF", lw=1.2)
axes_in[0, 1].set_title("Pressure squared error at inlet")
axes_in[0, 1].set_ylabel("$(p_{\\text{filter}} - p_{\\text{num}})^2$")
axes_in[0, 1].legend(fontsize=8)
axes_in[0, 1].grid(alpha=0.3)

# Velocity: Num vs EKF vs BaEKF
axes_in[1, 0].plot(t_plot, u_num_in, label="num", lw=1.5)
axes_in[1, 0].plot(t_plot, u_ekf_in, label="EKF", lw=1.2, ls="--")
axes_in[1, 0].plot(t_plot, u_ba_in,  label="BaEKF", lw=1.2, ls=":")
axes_in[1, 0].set_title(f"Velocity at inlet (x = {x_in:.2f})")
axes_in[1, 0].set_xlabel("t [-]")
axes_in[1, 0].set_ylabel("u [-]")
axes_in[1, 0].legend(fontsize=8)
axes_in[1, 0].grid(alpha=0.3)

# Velocity squared error
axes_in[1, 1].plot(t_plot, u_err_in_ekf, label="EKF", lw=1.2)
axes_in[1, 1].plot(t_plot, u_err_in_ba,  label="BaEKF", lw=1.2)
axes_in[1, 1].set_title("Velocity squared error at inlet")
axes_in[1, 1].set_xlabel("t [-]")
axes_in[1, 1].set_ylabel("$(u_{\\text{filter}} - u_{\\text{num}})^2$")
axes_in[1, 1].legend(fontsize=8)
axes_in[1, 1].grid(alpha=0.3)

plt.show()

MSE_p_in_ekf = float(np.mean(p_err_in_ekf))
MSE_p_in_ba  = float(np.mean(p_err_in_ba))
MSE_u_in_ekf = float(np.mean(u_err_in_ekf))
MSE_u_in_ba  = float(np.mean(u_err_in_ba))

print(f"Inlet MSE_p (EKF)   = {MSE_p_in_ekf:.3e}")
print(f"Inlet MSE_p (BaEKF) = {MSE_p_in_ba:.3e}")
print(f"Inlet MSE_u (EKF)   = {MSE_u_in_ekf:.3e}")
print(f"Inlet MSE_u (BaEKF) = {MSE_u_in_ba:.3e}")
