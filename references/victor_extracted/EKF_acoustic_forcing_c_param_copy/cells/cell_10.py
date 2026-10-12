# Load data

base_filename_P_kf = foldername + "/kf_P_"
base_filename_U_kf = foldername + "/kf_U_"

# numerical (num_P_ from get_exact_impedance.py)
dataP_num = np.load(f"{base_filename_P_num}{num_files}.npz")
P_num = dataP_num["P"]
dataU_num = np.load(f"{base_filename_U_num}{num_files}.npz")
U_num = dataU_num["U"]

# KF (downsampled)
dataP_kf = np.load(f"{base_filename_P_kf}{num_files}.npz")
P_kf = dataP_kf["P"]
dataU_kf = np.load(f"{base_filename_U_kf}{num_files}.npz")
U_kf = dataU_kf["U"]




# # kf
# dfP_kf = open(f"{base_filename_P}{num_files}.csv")
# P_kf = np.loadtxt(dfP_kf, delimiter=",")
# dfP_kf.close()

# dfU_kf = open(f"{base_filename_U}{num_files}.csv")
# U_kf = np.loadtxt(dfU_kf, delimiter=",")
# dfU_kf.close()

