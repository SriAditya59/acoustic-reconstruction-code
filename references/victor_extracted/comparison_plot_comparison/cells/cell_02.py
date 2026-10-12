# ============================================================
# Cell 2: User configuration
# ============================================================

# --- Paths (ADJUST THESE!) ---

# Folder with numerical *convective* reference (num_P_*.npz, num_U_*.npz)
# e.g. "../output/num_convective/M0p15/..." or whatever you used
num_folder = Path("../output/num/convective")  

# EKF outputs (non-convective internal model)
ekf_folder = Path("../output/EKF/non-convective")

# BaEKF outputs (non-convective internal model, bias-aware)
baekf_folder = Path("../BaEKF/output/only_a_b_test")

# File naming conventions (adjust if needed). Here I assume:
#   num_P_*.npz, num_U_*.npz for reference
#   kf_P_*.npz,  kf_U_*.npz  for both filters
num_P_pattern = "num_P_*.npz"
num_U_pattern = "num_U_*.npz"
ekf_P_pattern = "kf_P_*.npz"
ekf_U_pattern = "kf_U_*.npz"
baekf_pattern = "baekf_chunk_*.npz"

# --- Time window & downsampling ---



# Downsampling for plotting
STRIDE_T = 1000   # plot every STRIDE_T-th time step
STRIDE_X = 1      # keep every spatial node (set >1 to thin in space)
# Load only 1 every X samples from each file
LOAD_EVERY = 100      # keep only 1 point out of each 100


# --- Discretization / positions (you already know these) ---

dimX = 51
dim_z = 10
MIC_INDICES = np.linspace(1, dimX-2, dim_z, dtype=int)   # interior sensor indices

# Physical / model parameters
GAMMA = 1.4
L = 1.0       # nondimensional duct length
T_UNIT = 1.0  # duration of one simulation unit (consistent with your codes)

# Max time you want to use in the comparison
T_MAX = 20.0   # only use data up to t = 20
N_LAST_UNITS = 20


print("num_folder:", num_folder)
print("ekf_folder:", ekf_folder)
print("baekf_folder:", baekf_folder)
print("Using last", N_LAST_UNITS, "simulation units.")
