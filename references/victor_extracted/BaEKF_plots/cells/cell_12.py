from dataclasses import replace
from models_LEE import LEEConvectiveTruth

# cfg_truth has the convective Mach (e.g. M = 0.05)
# Build an explicit NON-CONVECTIVE config and model
cfg_nonconv = replace(cfg_truth, M=0.0)
nonconv_model = LEEConvectiveTruth(cfg_nonconv, forcing)

# Now compute residuals for the NON-CONVECTIVE equations
t_res, R = compute_state_residuals(xs_post, times, nonconv_model)

print("Residuals shape:", R.shape)   # (K-1, 2*dimX+1)


import matplotlib.pyplot as plt

dimX = nonconv_model.dimX
n_base = 2*dimX + 1

# Split residuals
R_p   = R[:, :dimX]
R_u   = R[:, dimX:2*dimX]
R_chi = R[:, -1]

# RMS in space as function of time
rms_p   = np.sqrt(np.mean(R_p**2, axis=1))
rms_u   = np.sqrt(np.mean(R_u**2, axis=1))
rms_chi = np.abs(R_chi)  # single scalar per time step

plt.figure(figsize=(7, 4))
plt.semilogy(t_res, rms_p,   label='RMS residual p(x,t)')
plt.semilogy(t_res, rms_u,   label='RMS residual u(x,t)')
plt.xlabel("t [s]")
plt.ylabel("RMS residual")
plt.title("Model residuals along EKF trajectory")
plt.grid(True, which='both', alpha=0.3)
plt.legend()
plt.tight_layout()
plt.show()
