# Input data pre-processing

# A_forcing = 0.1  
# f = 1/T_total*num_files  
# omega = 2 * np.pi * f  
# phi = 0  

# forcing = A_forcing * np.sin(omega* t_total + phi)

# dForcing = A_forcing * omega * np.cos(omega* t_total + phi)

# # visualize the forcing
# plt.figure()
# plt.plot(t_total,forcing)
# plt.title("Forcing Function")
# plt.xlabel("t [-]")
# plt.ylabel("f [-]")
# plt.show()

filter = 'broadband' # 'broadband', 'band-pass'

# plt.figure()
# plt.plot(t_total,dForcing)
# plt.title("Derivative of Forcing Function")
# plt.xlabel("t [-]")
# plt.ylabel("df/dt [-]")
# plt.show()



data = pd.read_csv('../data_forcing/wave_forcing600 1.csv') 
df = pd.DataFrame(data, columns=['t','f'])
forcing = np.interp(t_total, df.t, df.f)

plt.figure()
plt.plot(t_total,forcing)
plt.title("Forcing Function")
plt.xlabel("t [-]")
plt.ylabel("f [-]")
plt.show()

