# ============================================================
# Cell 8: Spatially averaged MSE vs time (global)
# ============================================================

# Pressure
MSE_p_t_ekf = np.mean(P_err_sq_ekf, axis=0)
MSE_p_t_ba  = np.mean(P_err_sq_ba,  axis=0)

# Velocity
MSE_u_t_ekf = np.mean(U_err_sq_ekf, axis=0)
MSE_u_t_ba  = np.mean(U_err_sq_ba,  axis=0)

plt.figure(figsize=(7, 4))
plt.plot(t_plot, MSE_p_t_ekf, label="MSE$_p$ EKF")
plt.plot(t_plot, MSE_p_t_ba,  label="MSE$_p$ BaEKF")
plt.plot(t_plot, MSE_u_t_ekf, label="MSE$_u$ EKF", linestyle="--")
plt.plot(t_plot, MSE_u_t_ba,  label="MSE$_u$ BaEKF", linestyle="--")
plt.yscale("log")
plt.xlabel("t [-]")
plt.ylabel("Spatially averaged MSE")
plt.title(f"MSE of pressure and velocity vs time")
plt.grid(True, which="both", alpha=0.4)
plt.legend()
plt.tight_layout()
plt.show()

# Overall averages (space+time)
MSE_p_ekf = float(np.mean(MSE_p_t_ekf))
MSE_p_ba  = float(np.mean(MSE_p_t_ba))
MSE_u_ekf = float(np.mean(MSE_u_t_ekf))
MSE_u_ba  = float(np.mean(MSE_u_t_ba))

print(f"Overall mean MSE_p (EKF)   = {MSE_p_ekf:.3e}")
print(f"Overall mean MSE_p (BaEKF) = {MSE_p_ba:.3e}")
print(f"Overall mean MSE_u (EKF)   = {MSE_u_ekf:.3e}")
print(f"Overall mean MSE_u (BaEKF) = {MSE_u_ba:.3e}")
