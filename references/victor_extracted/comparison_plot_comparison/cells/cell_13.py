# ============================================================
# Cell 10: Outlet time series (similar to inlet)
# ============================================================

p_num_out   = P_num_plot[i_outlet, :]
p_ekf_out   = P_ekf_plot[i_outlet, :]
p_ba_out    = P_ba_plot[i_outlet, :]

u_num_out   = U_num_plot[i_outlet, :]
u_ekf_out   = U_ekf_plot[i_outlet, :]
u_ba_out    = U_ba_plot[i_outlet, :]

p_err_out_ekf = (p_ekf_out - p_num_out)**2
p_err_out_ba  = (p_ba_out  - p_num_out)**2
u_err_out_ekf = (u_ekf_out - u_num_out)**2
u_err_out_ba  = (u_ba_out  - u_num_out)**2

fig_out, axes_out = plt.subplots(2, 2, figsize=(11, 6), layout="constrained", sharex=True)

x_out = x_plot[i_outlet]

# Pressure: Num vs EKF vs BaEKF
axes_out[0, 0].plot(t_plot, p_num_out, label="num", lw=1.5)
axes_out[0, 0].plot(t_plot, p_ekf_out, label="EKF", lw=1.2, ls="--")
axes_out[0, 0].plot(t_plot, p_ba_out,  label="BaEKF", lw=1.2, ls=":")
axes_out[0, 0].set_title(f"Pressure at outlet (x = {x_out:.2f})")
axes_out[0, 0].set_ylabel("p [-]")
axes_out[0, 0].legend(fontsize=8)
axes_out[0, 0].grid(alpha=0.3)

# Pressure squared error
axes_out[0, 1].plot(t_plot, p_err_out_ekf, label="EKF", lw=1.2)
axes_out[0, 1].plot(t_plot, p_err_out_ba,  label="BaEKF", lw=1.2)
axes_out[0, 1].set_title("Pressure squared error at outlet")
axes_out[0, 1].set_ylabel("$(p_{\\text{filter}} - p_{\\text{num}})^2$")
axes_out[0, 1].legend(fontsize=8)
axes_out[0, 1].grid(alpha=0.3)

# Velocity: Num vs EKF vs BaEKF
axes_out[1, 0].plot(t_plot, u_num_out, label="num", lw=1.5)
axes_out[1, 0].plot(t_plot, u_ekf_out, label="EKF", lw=1.2, ls="--")
axes_out[1, 0].plot(t_plot, u_ba_out,  label="BaEKF", lw=1.2, ls=":")
axes_out[1, 0].set_title(f"Velocity at outlet (x = {x_out:.2f})")
axes_out[1, 0].set_xlabel("t [-]")
axes_out[1, 0].set_ylabel("u [-]")
axes_out[1, 0].legend(fontsize=8)
axes_out[1, 0].grid(alpha=0.3)

# Velocity squared error
axes_out[1, 1].plot(t_plot, u_err_out_ekf, label="EKF", lw=1.2)
axes_out[1, 1].plot(t_plot, u_err_out_ba,  label="BaEKF", lw=1.2)
axes_out[1, 1].set_title("Velocity squared error at outlet")
axes_out[1, 1].set_xlabel("t [-]")
axes_out[1, 1].set_ylabel("$(u_{\\text{filter}} - u_{\\text{num}})^2$")
axes_out[1, 1].legend(fontsize=8)
axes_out[1, 1].grid(alpha=0.3)

plt.show()

MSE_p_out_ekf = float(np.mean(p_err_out_ekf))
MSE_p_out_ba  = float(np.mean(p_err_out_ba))
MSE_u_out_ekf = float(np.mean(u_err_out_ekf))
MSE_u_out_ba  = float(np.mean(u_err_out_ba))

print(f"Outlet MSE_p (EKF)   = {MSE_p_out_ekf:.3e}")
print(f"Outlet MSE_p (BaEKF) = {MSE_p_out_ba:.3e}")
print(f"Outlet MSE_u (EKF)   = {MSE_u_out_ekf:.3e}")
print(f"Outlet MSE_u (BaEKF) = {MSE_u_out_ba:.3e}")
