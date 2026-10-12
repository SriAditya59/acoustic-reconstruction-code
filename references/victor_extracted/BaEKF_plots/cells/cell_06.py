import numpy as np
import matplotlib.pyplot as plt

# ========= Pressure & Velocity field comparison (last T_last time units) =========

c_str = f"(a={getattr(cfg_truth,'c_a','–')}, b={getattr(cfg_truth,'c_b','–')})"

x       = np.linspace(0.0, cfg_truth.L, cfg_truth.dimX)
t_num   = np.asarray(truth['t'], float)   # full truth time grid
t_baekf = np.asarray(times, float)        # BaEKF time grid (downsampled)

def _ensure_2d(Z, t_len):
    Z = np.asarray(Z, float)
    if Z.ndim == 3:
        Z = Z[:, :, 0]
    # transpose if time is on the wrong axis
    if Z.shape[0] != t_len and Z.shape[1] == t_len:
        Z = Z.T
    return Z

def interp_field_in_time(t_src, Y_src, t_dst):
    """
    Interpolate 2D field Y_src(t_src, x) onto new time grid t_dst.

    Y_src is assumed to be (nt, nx). If it's (nx, nt), it will be transposed.
    """
    t_src = np.asarray(t_src, float).reshape(-1)
    t_dst = np.asarray(t_dst, float).reshape(-1)
    Y_src = np.asarray(Y_src, float)

    # If time is along axis 1, transpose to (nt, nx)
    if Y_src.shape[0] != t_src.size and Y_src.shape[1] == t_src.size:
        Y_src = Y_src.T

    out = np.empty((t_dst.size, Y_src.shape[1]), float)
    for j in range(Y_src.shape[1]):
        out[:, j] = np.interp(t_dst, t_src, Y_src[:, j])

    return out

# --- Build pressure & velocity fields on their native grids ---

# Pressure fields
P_num   = _ensure_2d(P_conv,  len(t_num))     # numerical / convective
P_wrong = _ensure_2d(P_non,   len(t_num))     # wrong model (if needed)
P_baekf = _ensure_2d(xs_post[:, :cfg_truth.dimX], len(t_baekf))  # BaEKF

# Velocity fields (standard ordering: [P(0:dimX), U(dimX:2*dimX), ...])
U_num   = _ensure_2d(U_conv,  len(t_num))
U_wrong = _ensure_2d(U_non,   len(t_num))
U_baekf = _ensure_2d(xs_post[:, cfg_truth.dimX:2*cfg_truth.dimX], len(t_baekf))

# --- Interpolate numerical fields onto BaEKF time grid ---

P_num_on_baekf = interp_field_in_time(t_num, P_num, t_baekf)
U_num_on_baekf = interp_field_in_time(t_num, U_num, t_baekf)

# ========= Select last T_last units =========

T_last = 20.0   # <--- change this to whatever "last X time units" you want

t_end = t_baekf[-1]
mask = t_baekf >= (t_end - T_last)

t_sel         = t_baekf[mask]
P_num_sel     = P_num_on_baekf[mask]
P_baekf_sel   = P_baekf[mask]
U_num_sel     = U_num_on_baekf[mask]
U_baekf_sel   = U_baekf[mask]

# ========= MSE on the selected interval =========

mse_p_sel = np.mean((P_num_sel - P_baekf_sel)**2)
mse_u_sel = np.mean((U_num_sel - U_baekf_sel)**2)
print(f"MSE (pressure, last {T_last} units) = {mse_p_sel:.6e}")
print(f"MSE (velocity, last {T_last} units) = {mse_u_sel:.6e}")

# ========= 1) PRESSURE FIELD (last T_last units) =========

fig_p, axes_p = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

vmin_p = min(P_num_sel.min(), P_baekf_sel.min())
vmax_p = max(P_num_sel.max(), P_baekf_sel.max())

im0 = axes_p[0].contourf(x, t_sel, P_num_sel, vmin=vmin_p, vmax=vmax_p)
axes_p[0].set_title(f"Numerical pressure")
axes_p[0].set_xlabel("x [-]")
axes_p[0].set_ylabel("t [-]")
fig_p.colorbar(im0, ax=axes_p[0], label="p [-]")

im1 = axes_p[1].contourf(x, t_sel, P_baekf_sel, vmin=vmin_p, vmax=vmax_p)
axes_p[1].set_title("BaEKF pressure")
axes_p[1].set_xlabel("x [-]")
fig_p.colorbar(im1, ax=axes_p[1], label="p [-]")

plt.show()

# ========= 2) VELOCITY FIELD (last T_last units) =========

fig_u, axes_u = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")

vmin_u = min(U_num_sel.min(), U_baekf_sel.min())
vmax_u = max(U_num_sel.max(), U_baekf_sel.max())

im0 = axes_u[0].contourf(x, t_sel, U_num_sel, vmin=vmin_u, vmax=vmax_u)
axes_u[0].set_title(f"Numerical velocity")
axes_u[0].set_xlabel("x [-]")
axes_u[0].set_ylabel("t [-]")
fig_u.colorbar(im0, ax=axes_u[0], label="u [-]")

im1 = axes_u[1].contourf(x, t_sel, U_baekf_sel, vmin=vmin_u, vmax=vmax_u)
axes_u[1].set_title("BaEKF velocity")
axes_u[1].set_xlabel("x [-]")
fig_u.colorbar(im1, ax=axes_u[1], label="u [-]")

plt.show()

# ========= 3) Velocity trace at x = 0.25 (last T_last units) =========

x_target = 0.25
x_idx = np.argmin(np.abs(x - x_target))

U_num_at_x_sel   = U_num_sel[:, x_idx]
U_baekf_at_x_sel = U_baekf_sel[:, x_idx]

plt.figure(figsize=(8, 4))
plt.plot(t_sel, U_num_at_x_sel,   label="Numerical velocity", linewidth=1.5)
plt.plot(t_sel, U_baekf_at_x_sel, "--", label="BaEKF velocity", linewidth=1.5)
plt.title(f"Velocity at x = {x_target} (last {T_last} units)")
plt.xlabel("t [-]")
plt.ylabel("u [-]")
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
plt.show()
