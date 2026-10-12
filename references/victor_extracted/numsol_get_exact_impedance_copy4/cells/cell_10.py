# generate f and g wave

f_num = 0.5 * (1/gamma  * P_num + U_num)
g_num = 0.5 * (1/gamma * P_num - U_num)

np.savez_compressed(os.path.join(foldername, "num_fg.npz"),
                    f=f_num.astype(np.float32),
                    g=g_num.astype(np.float32))


print("successfully generate f and g wave")