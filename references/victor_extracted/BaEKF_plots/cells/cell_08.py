# ================== Boundary time series: inlet & outlet ==================

# Indices for inlet (x=0) and outlet (x=1)
i_inlet  = 0           # x = 0
i_outlet = -1          # x = 1 (last grid point)

# Time axis (BaEKF grid)
t_plot = t_baekf       # or t_sel if you're using a truncated window

# ---- Extract time series at inlet (x = 0) ----
x_in = x[i_inlet]

p_num_in = P_num_on_baekf[:, i_inlet]
p_bae_in = P_baekf[:,        i_inlet]
u_num_in = U_num_on_baekf[:, i_inlet]
u_bae_in = U_baekf[:,        i_inlet]

p_err_in = (p_num_in - p_bae_in)**2
u_err_in = (u_num_in - u_bae_in)**2

# ---- Extract time series at outlet (x = 1) ----
x_out = x[i_outlet]

p_num_out = P_num_on_baekf[:, i_outlet]
p_bae_out = P_baekf[:,        i_outlet]
u_num_out = U_num_on_baekf[:, i_outlet]
u_bae_out = U_baekf[:,        i_outlet]

p_err_out = (p_num_out - p_bae_out)**2
u_err_out = (u_num_out - u_bae_out)**2


# ================== Figure 1: Inlet (x = 0) ==================
fig_in, axes_in = plt.subplots(2, 2, figsize=(10, 6),
                               layout="constrained", sharex=True)

# Pressure: Num vs BaEKF
axes_in[0, 0].plot(t_plot, p_num_in, label="Numerical", lw=1.5)
axes_in[0, 0].plot(t_plot, p_bae_in, label="BaEKF", lw=1.2, ls="--")
axes_in[0, 0].set_title(f"Pressure at inlet (x = {x_in:.2f})")
axes_in[0, 0].set_ylabel("p [-]")
axes_in[0, 0].legend()
axes_in[0, 0].grid(alpha=0.3)

# Pressure squared error
axes_in[0, 1].plot(t_plot, p_err_in, lw=1.2)
axes_in[0, 1].set_title("Pressure squared error at inlet")
axes_in[0, 1].set_ylabel("$(p_{\\mathrm{num}} - p_{\\mathrm{BaEKF}})^2$")
axes_in[0, 1].grid(alpha=0.3)

# Velocity: Num vs BaEKF
axes_in[1, 0].plot(t_plot, u_num_in, label="Numerical", lw=1.5)
axes_in[1, 0].plot(t_plot, u_bae_in, label="BaEKF", lw=1.2, ls="--")
axes_in[1, 0].set_title(f"Velocity at inlet (x = {x_in:.2f})")
axes_in[1, 0].set_xlabel("t [-]")
axes_in[1, 0].set_ylabel("u [-]")
axes_in[1, 0].legend()
axes_in[1, 0].grid(alpha=0.3)

# Velocity squared error
axes_in[1, 1].plot(t_plot, u_err_in, lw=1.2)
axes_in[1, 1].set_title("Velocity squared error at inlet")
axes_in[1, 1].set_xlabel("t [-]")
axes_in[1, 1].set_ylabel("$(u_{\\mathrm{num}} - u_{\\mathrm{BaEKF}})^2$")
axes_in[1, 1].grid(alpha=0.3)

plt.show()


# ================== Figure 2: Outlet (x = 1) ==================
fig_out, axes_out = plt.subplots(2, 2, figsize=(10, 6),
                                 layout="constrained", sharex=True)

# Pressure: Num vs BaEKF
axes_out[0, 0].plot(t_plot, p_num_out, label="Numerical", lw=1.5)
axes_out[0, 0].plot(t_plot, p_bae_out, label="BaEKF", lw=1.2, ls="--")
axes_out[0, 0].set_title(f"Pressure at outlet (x = {x_out:.2f})")
axes_out[0, 0].set_ylabel("p [-]")
axes_out[0, 0].legend()
axes_out[0, 0].grid(alpha=0.3)

# Pressure squared error
axes_out[0, 1].plot(t_plot, p_err_out, lw=1.2)
axes_out[0, 1].set_title("Pressure squared error at outlet")
axes_out[0, 1].set_ylabel("$(p_{\\mathrm{num}} - p_{\\mathrm{BaEKF}})^2$")
axes_out[0, 1].grid(alpha=0.3)

# Velocity: Num vs BaEKF
axes_out[1, 0].plot(t_plot, u_num_out, label="Numerical", lw=1.5)
axes_out[1, 0].plot(t_plot, u_bae_out, label="BaEKF", lw=1.2, ls="--")
axes_out[1, 0].set_title(f"Velocity at outlet (x = {x_out:.2f})")
axes_out[1, 0].set_xlabel("t [-]")
axes_out[1, 0].set_ylabel("u [-]")
axes_out[1, 0].legend()
axes_out[1, 0].grid(alpha=0.3)

# Velocity squared error
axes_out[1, 1].plot(t_plot, u_err_out, lw=1.2)
axes_out[1, 1].set_title("Velocity squared error at outlet")
axes_out[1, 1].set_xlabel("t [-]")
axes_out[1, 1].set_ylabel("$(u_{\\mathrm{num}} - u_{\\mathrm{BaEKF}})^2$")
axes_out[1, 1].grid(alpha=0.3)

plt.show()


# ================== Overall MSEs ==================
MSE_p_in   = float(np.mean(p_err_in))
MSE_u_in   = float(np.mean(u_err_in))
MSE_p_out  = float(np.mean(p_err_out))
MSE_u_out  = float(np.mean(u_err_out))

print(f"Overall MSE for pressure at inlet:  {MSE_p_in:.6e}")
print(f"Overall MSE for velocity at inlet:  {MSE_u_in:.6e}")
print(f"Overall MSE for pressure at outlet: {MSE_p_out:.6e}")
print(f"Overall MSE for velocity at outlet: {MSE_u_out:.6e}")
