# %% ========= Pressure time-series at a specific location =========
import numpy as np
import matplotlib.pyplot as plt



# --- Choose the location index ---
x_i = 45 # e.g. one-third of the duct
# (you can change to a microphone index or a specific position)
print(f"Selected location x_i = {x_i}  (x = {x[x_i]:.3f})")

# --- Extract local pressure signals ---
p_num_i   = P_num[:, x_i]
p_baekf_i = P_baekf[:, x_i]
p_wrong_i = P_wrong[:, x_i]

# --- Compute local MSEs ---
mse_baekf_i = np.mean((p_baekf_i - p_num_i)**2)
mse_wrong_i = np.mean((p_wrong_i - p_num_i)**2)
print(f"[Local MSE @ x={x[x_i]:.3f}] BaEKF vs Num: {mse_baekf_i:.3e},  Wrong vs Num: {mse_wrong_i:.3e}")

# --- Plot time evolution of pressure at this location ---
plt.figure()
plt.plot(t, p_num_i,   label='Numerical (Convective)', lw=1.5)
plt.plot(t, p_baekf_i, label='BaEKF', lw=1.2)
plt.plot(t, p_wrong_i, label='Wrong (Non-Convective)', lw=1.2)
plt.title(f"Pressure at x = {x[x_i]:.3f}  " + c_str)
plt.xlabel("t [s]"); plt.ylabel("p [-]")
plt.legend(); plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()
