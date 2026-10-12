base_filename_P = foldername + "/num_P_"
dataP = np.load(f"{base_filename_P}{num_files}.npz")
P_num = dataP["P"]

base_filename_U = foldername + "/num_U_"
dataU = np.load(f"{base_filename_U}{num_files}.npz")
U_num = dataU["U"]
