# %%
rng = np.random.default_rng(0)


# -------------------- timing & grid --------------------
dt_t   = 1e-5                   # target base dt (like VdP)
t_start = 0.0                 # choose your window
t_stop  = 20.0
t_max   = t_stop

# Build an LEE time grid consistent with dt_t
T_total      = float(t_max)               # simulate from 0 → t_max
dimT_total   = int(np.round(T_total / dt_t)) + 1
dt_eff       = T_total / (dimT_total - 1) # actual dt used by models_LEE

a_fix = 1.2    # impedance param a (fixed)
b_fix = -0.4   # impedance param b (fixed)

# -------------------- LEE config & forcing --------------------
cfg_truth = LEEConvectiveTruthConfig(
    L=1.0, dimX=51, T_total=T_total, dimT_total=dimT_total,
    gamma=1.4, M=0.15,  # convective truth
    c_a=a_fix, c_b=b_fix,
    Rin=0.0, Rout=0.0,
    z_1p=3.464, z_2p=32.78, z_1u=7.588, z_2u=-0.5931
)

# simple example forcing: short Gaussian-modulated pulse near t=0.1 s
t_total = np.linspace(0.0, T_total, dimT_total)

data = pd.read_csv('../data_forcing/wave_forcing600 1.csv')
df = pd.DataFrame(data, columns=['t','f'])
forcing = np.interp(t_total, df.t, df.f)

plt.figure()
plt.plot(t_total,forcing)
plt.title("Forcing Function")
plt.xlabel("t [-]")
plt.ylabel("f [-]")
plt.show()

# -------------------- microphones (indices on the p-grid) --------------------
Nq = 10
mic_idx = np.linspace(1, cfg_truth.dimX-1, Nq, dtype=int)
print(f"Microphone indices: {mic_idx}")

# -------------------- precompute (conv − nonconv) to use as manual bias --------------------
# Use your native low-level models to ensure PERFECT alignment (same grid, dt)
truth_engine, filt_engine = make_truth_and_filter(cfg_truth, forcing)  # conv vs nonconv

filter_engine = filt_engine
# integrate both up to t_max
P_conv = np.zeros((dimT_total, cfg_truth.dimX))
P_non  = np.zeros_like(P_conv)

truth_engine.reset(); filt_engine.reset()
for k in range(dimT_total):
    # save current pressures, then step
    P_conv[k] = truth_engine.split_state()[0]
    P_non[k]  = filt_engine.split_state()[0]
    truth_engine.step()
    filt_engine.step()

# project to microphone space
Y_conv = P_conv[:, mic_idx]     # shape (Nt, Nq)
Y_non  = P_non[:, mic_idx]
B_conv_minus_non = (Y_conv - Y_non)  # (Nt, Nq) → this is the desired manual bias



# -------------------- call your standard create_truth (NO manual bias) --------------------
true_params = dict(
    model=LEE,                      # wrapper
    t_start=t_start,
    t_stop=t_stop,
    t_max=t_max,
    Nt_obs=400,                     # keep sparse obs markers if you want
    # LEE wrapper kwargs (convective system)
    convective=True,
    cfg=cfg_truth,
    forcing=forcing,
    Nq=Nq,
    mic_idx=mic_idx,
    psi0=None,
    # noise only; DO NOT add model bias to the data
    std_obs=0.02,
    noise_type='gauss,additive',
    manual_bias=None                # <--- IMPORTANT
)

# --- manually build the truth dictionary; skip create_truth() ---
truth = dict(
    t=t_total,                # time vector
    dt=dt_eff,
    y_true=Y_conv,            # convective truth
    y_raw=Y_conv + rng.normal(scale=0.02*np.abs(Y_conv).max(), size=Y_conv.shape),  # add small noise
    t_obs=t_total,
    y_obs=Y_conv,             # same grid for now
    std_obs=0.02,
    model='LEEConvective',
)
print(f"Manual truth ready. shape={truth['y_true'].shape}, dt={dt_eff:.3e}")

import os
import math
from pathlib import Path

# --- Chunking parameters for memory management ---
chunk_duration = 1.0   # [s] length of one simulation chunk
steps_per_chunk = int(round(chunk_duration / dt_t))
outdir = Path("output/only_a_b_test")
outdir.mkdir(exist_ok=True)

print(f"Chunk duration: {chunk_duration} s → {steps_per_chunk} steps per chunk")

# Total number of observation steps
t_obs = np.asarray(truth['t'], float)      # EVERY step (you already had this)
y_obs = np.asarray(truth['y_raw'], float)
K_total = len(t_obs)
n_chunks = math.ceil(K_total / steps_per_chunk)
print(f"Total steps: {K_total} → {n_chunks} chunks")