# Plot S_kf and S_num along time


plt.figure()
plt.plot(range(1,num_files+1),initial_A[0,:])
plt.plot(range(1,num_files+1),np.tile(a,(num_files,1)))
plt.title("Prediction of A")
plt.xlabel("Divisions [-]")
plt.ylabel("A_kf [-]")
plt.grid()

plt.figure()
plt.plot(range(1,num_files+1),initial_B[0,:])
plt.plot(range(1,num_files+1),np.tile(b,(num_files,1)))
plt.title("Prediction of B")
plt.xlabel("Divisions [-]")
plt.ylabel("B_kf [-]")
plt.grid()

plt.show()

