# ============================================================
# Cell 5.5: Build aligned fields for plotting
# ============================================================

# Numerical solution (reference)
# -----------------------------
# from previous cells:
# x_num     → shape (dimX,)
# t_num     → shape (Nt_num,)
# P_num     → shape (dimX, Nt_num)
# P_ekf     → shape (dimX, Nt_num)
# P_ba      → shape (dimX, Nt_ba)
# t_ba_time_first → shape (Nt_ba,)

# Select a common visualization time axis.
# Option 1: use numerical time (= EKF time)
t_plot = t_num.copy()             # shape (Nt_num,)
x_plot = x_num.copy()             # shape (dimX,)

# Interpolate BaEKF onto t_plot
P_ba_plot = np.zeros((dimX, len(t_plot)))
U_ba_plot = np.zeros((dimX, len(t_plot)))

for i in range(dimX):
    P_ba_plot[i, :] = np.interp(t_plot, t_ba_time_first, P_ba[i, :])

# Numerical and EKF already on this grid
P_num_plot = P_num.copy()         # (dimX, Nt_num)
P_ekf_plot = P_ekf.copy()         # (dimX, Nt_num)

print("Aligned arrays for plotting:")
print("  x_plot:", x_plot.shape)
print("  t_plot:", t_plot.shape)
print("  P_num_plot:", P_num_plot.shape)
print("  P_ekf_plot:", P_ekf_plot.shape)
print("  P_ba_plot:", P_ba_plot.shape)


# ============================================================
# Cell 5.6: Build aligned velocity fields for plotting
# ============================================================

# U_num and U_ekf already live on t_num (same grid as pressure)
U_num_plot = U_num.copy()     # (dimX, Nt_num)
U_ekf_plot = U_ekf.copy()     # (dimX, Nt_num)

# Interpolate BaEKF velocity onto the numerical time grid t_num
U_ba_plot = np.zeros((dimX, len(t_plot)))

for i in range(dimX):
    U_ba_plot[i, :] = np.interp(t_plot, t_ba_time_first, U_ba[i, :])

print("Aligned arrays for VELOCITY:")
print("  U_num_plot:", U_num_plot.shape)
print("  U_ekf_plot:", U_ekf_plot.shape)
print("  U_ba_plot :", U_ba_plot.shape)

