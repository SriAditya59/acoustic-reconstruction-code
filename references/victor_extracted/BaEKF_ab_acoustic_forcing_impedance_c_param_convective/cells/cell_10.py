# %% ========= Error analysis: BaEKF vs Numerical, Wrong vs Numerical =========
import numpy as np
import matplotlib.pyplot as plt

# Grids
x = np.linspace(0.0, cfg_truth.L, cfg_truth.dimX)
t = np.asarray(truth['t'], float)
c_str = f"(a={getattr(cfg_truth,'c_a','–')}, b={getattr(cfg_truth,'c_b','–')})"

# Ensure arrays are 2D (Nt, Nx)
def _ensure_2d(Z):
    Z = np.asarray(Z, float).squeeze()
    if Z.ndim == 3:               # (Nt, Nx, 1)
        Z = Z[:, :, 0]
    if Z.shape[0] != len(t) and Z.shape[1] == len(t):
        Z = Z.T
    return Z

P_num   = _ensure_2d(P_conv)                    # numerical (convective) truth
P_baekf = _ensure_2d(xs_post[:, :cfg_truth.dimX])  # BaEKF estimate
P_wrong = _ensure_2d(P_non)                     # wrong (non-convective) model

# --- Squared-error fields ---
E_baekf = (P_baekf - P_num)**2                  # (Nt, Nx)
E_wrong = (P_wrong - P_num)**2

# --- Scalar MSEs (space-time average) ---
MSE_baekf = float(np.mean(E_baekf))
MSE_wrong = float(np.mean(E_wrong))

print(f"[MSE] BaEKF vs Numerical: {MSE_baekf:.6e}")
print(f"[MSE] Wrong vs Numerical: {MSE_wrong:.6e}")
if MSE_wrong > 0:
    improv = 100.0 * (1.0 - MSE_baekf / MSE_wrong)
    print(f"Relative improvement of BaEKF over Wrong: {improv:.2f}%")

# --- 1) Squared-error contour fields (no 'levels' argument) ---
plt.figure()
plt.contourf(x, t, E_baekf)
plt.title("Squared Error: BaEKF vs Numerical " + c_str)
plt.colorbar().set_label('$(\\Delta p)^2$ [-]^2', rotation=270)
plt.xlabel("x [-]"); plt.ylabel("t [-]")
plt.tight_layout()
plt.show()

plt.figure()
plt.contourf(x, t, E_wrong)
plt.title("Squared Error: Wrong (Non-Conv) vs Numerical " + c_str)
plt.colorbar().set_label('$(\\Delta p)^2$ [-]^2', rotation=270)
plt.xlabel("x [-]"); plt.ylabel("t [-]")
plt.tight_layout()
plt.show()

# --- 2) (Optional) Time-evolution of MSE (averaged over space) ---
mse_t_baekf = np.mean(E_baekf, axis=1)  # (Nt,)
mse_t_wrong = np.mean(E_wrong, axis=1)  # (Nt,)

plt.figure()
plt.plot(t, mse_t_baekf, label='BaEKF vs Numerical')
plt.plot(t, mse_t_wrong, label='Wrong vs Numerical')
plt.title("MSE over time (space-averaged)")
plt.xlabel("t [s]"); plt.ylabel("MSE(t)")
plt.legend(); plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()

