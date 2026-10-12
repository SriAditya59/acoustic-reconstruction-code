# %% ========= Pressure field comparison =========
import numpy as np
import matplotlib.pyplot as plt

# --- Grids ---
x = np.linspace(0.0, cfg_truth.L, cfg_truth.dimX)
t = np.asarray(truth['t'], float)
c_str = f"(a={getattr(cfg_truth,'c_a','–')}, b={getattr(cfg_truth,'c_b','–')})"

# --- Ensure all arrays are 2D (Nt, Nx) ---
P_num   = np.asarray(P_conv, float).squeeze()                  # convective truth
P_baekf = np.asarray(xs_post[:, :cfg_truth.dimX], float).squeeze()  # BaEKF pressure
P_wrong = np.asarray(P_non, float).squeeze()                   # non-convective model

# --- Check and reshape if needed ---
def _ensure_2d(Z):
    Z = np.asarray(Z, float)
    if Z.ndim == 3:
        Z = Z[:, :, 0]
    if Z.shape[0] != len(t) and Z.shape[1] == len(t):
        Z = Z.T
    return Z

P_num   = _ensure_2d(P_num)
P_baekf = _ensure_2d(P_baekf)
P_wrong = _ensure_2d(P_wrong)

# --- 1) Numerical (convective) solution ---
plt.figure(1)
plt.contourf(x, t, P_num)
plt.title("Numerical Solution " + c_str + " c: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.tight_layout()
plt.show()

# --- 2) BaEKF solution ---
plt.figure(2)
plt.contourf(x, t, P_baekf)
plt.title("BaEKF Solution " + c_str + " c: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.tight_layout()
plt.show()

# --- 3) Wrong model (non-convective) solution ---
plt.figure(3)
plt.contourf(x, t, P_wrong)
plt.title("Wrong Model (Non-Convective) Solution " + c_str + " c: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.tight_layout()
plt.show()
