# base_filename_P = foldername + "kf_P_"
# dfP = open(f"{base_filename_P}{num_files}.csv")
# P_num = np.loadtxt(dfP, delimiter=",")
# dfP.close()
# base_filename_U = foldername + "kf_U_"
# dfU = open(f"{base_filename_U}{num_files}.csv")
# U_num = np.loadtxt(dfU, delimiter=",")
# dfU.close()

f_num = np.zeros((1,dimT))
f_num = 0.5 * (1/gamma  * P_num[-1,:] + U_num[-1,:])
g_num = np.zeros((1,dimT))
g_num = 0.5 * (1/gamma * P_num[-1,:] - U_num[-1,:])

np.savez_compressed(os.path.join(foldername, "kf_fg.npz"),
                    f=f_num.astype(np.float32),
                    g=g_num.astype(np.float32))



print("successfully generate f and g wave")