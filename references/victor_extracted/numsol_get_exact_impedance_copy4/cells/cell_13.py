# %% Optional downsampling for plotting (strongly recommended)

stride_t = 1000   # plot every 1000th time step; adjust as you like
stride_x = 1      # keep every spatial node (you can set >1 to thin in space)

P_plot = P_last5[::stride_x, ::stride_t]
U_plot = U_last5[::stride_x, ::stride_t]
t_plot = t_last5[::stride_t]
x_plot = x[::stride_x]

print("P_plot shape:", P_plot.shape)
print("U_plot shape:", U_plot.shape)
print("t_plot length:", t_plot.shape)
