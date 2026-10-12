# Random generator
rng = np.random.default_rng(0)

# --- timing & grid ---
dt_t   = 1e-5
t_start = 0.0
t_stop  = 20.0
t_max   = t_stop

T_total      = float(t_max)
dimT_total   = int(np.round(T_total / dt_t)) + 1
dt_eff       = T_total / (dimT_total - 1)  # effective dt

# Impedance parameters (true)
a_fix = 1.2
b_fix = -0.4

# --- Convective truth config ---
cfg_truth = LEEConvectiveTruthConfig(
    L=1.0, dimX=51, T_total=T_total, dimT_total=dimT_total,
    gamma=1.4, M=0.15,
    c_a=a_fix, c_b=b_fix,
    Rin=0.0, Rout=0.0,
    z_1p=3.464, z_2p=32.78, z_1u=7.588, z_2u=-0.5931
)

# time grid
t_total = np.linspace(0.0, T_total, dimT_total)

# Forcing (same CSV as in current.py)
data = pd.read_csv('../data_forcing/wave_forcing600 1.csv')
df = pd.DataFrame(data, columns=['t', 'f'])
forcing = np.interp(t_total, df.t, df.f)

forcing_path = r"../data_forcing/wave_forcing600 1.csv"
if os.path.exists(forcing_path):
    data_forcing = pd.read_csv(forcing_path)
    t_forcing = data_forcing["t"].values
    f_forcing = data_forcing["f"].values

    mask_25 = t_forcing <= 25.0
    t_forcing_25 = t_forcing[mask_25]
    f_forcing_25 = f_forcing[mask_25]

    plt.figure(figsize=(6, 3))
    plt.plot(t_forcing_25, f_forcing_25, linewidth=1.0)
    plt.title("Broadband forcing function applied at the inlet")
    plt.xlabel("t [-]")
    plt.ylabel("f [-]")
    plt.grid(True)
    plt.xlim(0, 25)
    plt.tight_layout()
    plt.show()
else:
    print("Forcing file not found at", forcing_path)

# Microphones (pressure grid indices)
Nq = 10
mic_idx = np.linspace(1, cfg_truth.dimX-1, Nq, dtype=int)
print("Microphone indices:", mic_idx)
