# Basic dimensions
dimX = cfg_truth.dimX
n_base = 2*dimX + 1
n_ext  = n_base + 2  # extended state: [p,u,chi,z1p,z2p,z1u,z2u,a,b]

# H for base (pressure at microphone indices)
H_base = np.zeros((Nq, n_base), dtype=float)
for i, idx in enumerate(mic_idx):
    H_base[i, idx] = 1.0

# Extended H (params not directly observed)
H = np.zeros((Nq, n_ext), dtype=float)
H[:, :n_base] = H_base

# Non-conv open loop baseline: we can take Y_non from the truth engine
y_nonconv_openloop = Y_non.copy()
y_conv_true        = Y_conv.copy()
b_true             = y_conv_true - y_nonconv_openloop

truth['y_nonconv'] = y_nonconv_openloop
truth['b']         = b_true
