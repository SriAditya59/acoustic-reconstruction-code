# ========= Error analysis =========
import numpy as np
import matplotlib.pyplot as plt

def _ensure_2d(Z, t_len):
    Z = np.asarray(Z, float).squeeze()
    if Z.ndim == 3:
        Z = Z[:, :, 0]
    # If time is on the wrong axis, transpose
    if Z.shape[0] != t_len and Z.shape[1] == t_len:
        Z = Z.T
    return Z


def _interp_to(t_src, Y_src, t_dst):
    """
    Interpolate 2D field Y_src(t_src, x) onto new time grid t_dst.
    """
    t_src = np.asarray(t_src, float).reshape(-1)
    t_dst = np.asarray(t_dst, float).reshape(-1)
    Y_src = np.asarray(Y_src, float)

    if Y_src.shape[0] != t_src.size and Y_src.shape[1] == t_src.size:
        Y_src = Y_src.T  # time is second axis → transpose

    out = np.empty((t_dst.size, Y_src.shape[1]), float)
    for j in range(Y_src.shape[1]):
        out[:, j] = np.interp(t_dst, t_src, Y_src[:, j])
    return out


# -----------------------------
# 1) Pressure: numerical, wrong, BaEKF
# -----------------------------

# Numerical ("truth") and wrong model on full time grid
P_num_full   = _ensure_2d(P_conv, len(t_num))
P_wrong_full = _ensure_2d(P_non,  len(t_num))

# BaEKF on its own (downsampled) time grid
P_baekf = _ensure_2d(xs_post[:, :cfg_truth.dimX], len(t_baekf))

# Interpolate truth and wrong fields onto BaEKF time grid
P_num_on_baekf   = _interp_to(t_num, P_num_full,   t_baekf)
P_wrong_on_baekf = _interp_to(t_num, P_wrong_full, t_baekf)

# -----------------------------
# 2) Velocity: numerical, wrong, BaEKF
# -----------------------------
# Assuming standard ordering in xs_post: [P(0:dimX), U(dimX:2*dimX), ...]

U_num_full   = _ensure_2d(U_conv, len(t_num))
U_wrong_full = _ensure_2d(U_non,  len(t_num))

U_baekf = _ensure_2d(
    xs_post[:, cfg_truth.dimX:2*cfg_truth.dimX],
    len(t_baekf)
)

U_num_on_baekf   = _interp_to(t_num, U_num_full,   t_baekf)
U_wrong_on_baekf = _interp_to(t_num, U_wrong_full, t_baekf)

# -----------------------------
# 3) Squared errors
# -----------------------------

# BaEKF vs Numerical
P_err_sq_baekf = (P_baekf       - P_num_on_baekf)**2
U_err_sq_baekf = (U_baekf       - U_num_on_baekf)**2

# Wrong vs Numerical
P_err_sq_wrong = (P_wrong_on_baekf - P_num_on_baekf)**2
U_err_sq_wrong = (U_wrong_on_baekf - U_num_on_baekf)**2

# Global MSE (space-time)
MSE_P_baekf = float(np.mean(P_err_sq_baekf))
MSE_P_wrong = float(np.mean(P_err_sq_wrong))
print(f"[MSE P] BaEKF vs Numerical: {MSE_P_baekf:.6e}")
print(f"[MSE P] Wrong vs Numerical: {MSE_P_wrong:.6e}")

if MSE_P_wrong > 0:
    improv_P = 100.0 * (1.0 - MSE_P_baekf / MSE_P_wrong)
    print(f"Relative improvement in P (BaEKF over Wrong): {improv_P:.2f}%")

MSE_U_baekf = float(np.mean(U_err_sq_baekf))
MSE_U_wrong = float(np.mean(U_err_sq_wrong))
print(f"[MSE U] BaEKF vs Numerical: {MSE_U_baekf:.6e}")
print(f"[MSE U] Wrong vs Numerical: {MSE_U_wrong:.6e}")

if MSE_U_wrong > 0:
    improv_U = 100.0 * (1.0 - MSE_U_baekf / MSE_U_wrong)
    print(f"Relative improvement in U (BaEKF over Wrong): {improv_U:.2f}%")


# -----------------------------
# 4) Figure: Squared errors (BaEKF vs Numerical) for P and U
# -----------------------------
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

# Pressure squared error
im0 = axes[0].contourf(x, t_baekf, P_err_sq_baekf)
axes[0].set_title("Pressure squared error (BaEKF vs Num)")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")
fig.colorbar(im0, ax=axes[0], label="$(p_{\\mathrm{num}} - p_{\\mathrm{BaEKF}})^2$")

# Velocity squared error
im1 = axes[1].contourf(x, t_baekf, U_err_sq_baekf)
axes[1].set_title("Velocity squared error (BaEKF vs Num)")
axes[1].set_xlabel("x [-]")
fig.colorbar(im1, ax=axes[1], label="$(u_{\\mathrm{num}} - u_{\\mathrm{BaEKF}})^2$")

plt.show()


# -----------------------------
# 5) Figure: Squared errors (Wrong vs Numerical) for P and U
# -----------------------------
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

# Pressure squared error (wrong model)
im0 = axes[0].contourf(x, t_baekf, P_err_sq_wrong)
axes[0].set_title("Pressure squared error (Wrong vs Num)")
axes[0].set_xlabel("x [-]")
axes[0].set_ylabel("t [-]")
fig.colorbar(im0, ax=axes[0], label="$(p_{\\mathrm{num}} - p_{\\mathrm{wrong}})^2$")

# Velocity squared error (wrong model)
im1 = axes[1].contourf(x, t_baekf, U_err_sq_wrong)
axes[1].set_title("Velocity squared error (Wrong vs Num)")
axes[1].set_xlabel("x [-]")
fig.colorbar(im1, ax=axes[1], label="$(u_{\\mathrm{num}} - u_{\\mathrm{wrong}})^2$")

plt.show()


# -----------------------------
# MSE over time (space-averaged) for Pressure AND Velocity (log scale)
# Skip first N_skip iterations
# -----------------------------

N_skip = 200    # <--- choose how many initial iterations to skip

# space-average along x (axis=1)
mse_t_P = np.mean(P_err_sq_baekf, axis=1)
mse_t_U = np.mean(U_err_sq_baekf, axis=1)

# skip first N_skip samples
t_plot  = t_baekf[N_skip:]
mse_P_p = mse_t_P[N_skip:]
mse_U_p = mse_t_U[N_skip:]

plt.figure(figsize=(7,4))
plt.semilogy(t_plot, mse_P_p, label='Pressure MSE(t)', linewidth=1.5)
plt.semilogy(t_plot, mse_U_p, label='Velocity MSE(t)', linewidth=1.5)

plt.title(f"MSE over time ")
plt.xlabel("t [-]")
plt.ylabel("MSE(t)")
plt.grid(alpha=0.3, which="both")
plt.legend()
plt.tight_layout()
plt.show()



