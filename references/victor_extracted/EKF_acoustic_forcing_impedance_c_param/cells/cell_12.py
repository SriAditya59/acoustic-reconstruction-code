# Pressure at x_i

x_i = 12

print("MSE of pressure")
mse_pressure = np.mean((P_num[x_i,:]-P_kf[x_i,:])**2)
print(mse_pressure)


fig4, (ax4,ax5) = plt.subplots(2,1,layout='constrained')
ax4.plot(t,P_num[x_i,:]) 
ax4.plot(t,P_kf[x_i,:])
ax4.set_title("Pressure at x_i")
ax4.legend(['num','kf'])
ax4.set_xlabel("t [-]")
ax4.set_ylabel("P [-]")
ax5.plot(t, (P_num[x_i,:] - P_kf[x_i,:])**2)
ax5.set_title("Squared error of pressure at x_i")
ax5.set_xlabel("t [-]")
ax5.set_ylabel("P [-]")
plt.show()

# Velocity at x_i

print("MSE of velocity")
mse_velocity = np.mean((U_num[x_i,:]-U_kf[x_i,:])**2)
print(mse_velocity)

fig5, (ax6, ax7) = plt.subplots(2,1,layout='constrained')
ax6.plot(t, U_num[x_i,:])
ax6.plot(t, U_kf[x_i,:])
ax6.set_title("Velocity at x_i")
ax6.legend(['num','kf'])
ax6.set_xlabel("t [-]")
ax6.set_ylabel("U [-]")
ax7.plot(t, (U_num[x_i,:] - U_kf[x_i,:])**2)
ax7.set_title("Squared error of velocity at x_i")
ax7.set_xlabel("t [-]")
ax7.set_ylabel("U [-]")
plt.show()


t_i = 50*len(t)//100

print("t_i", t[t_i])


print("MSE of pressure at t_i")
mse_pressure = np.mean((P_num[:,t_i]-P_kf[:,t_i])**2)
print(mse_pressure)

fig6, (ax8, ax9) = plt.subplots(2,1,layout='constrained')
ax8.plot(x, P_num[:,t_i])
ax8.plot(x, P_kf[:,t_i])
ax8.set_title("Pressure at t_i = "+str(t[t_i]))
ax8.legend(['num','kf'])
ax8.set_xlabel("x [-]")
ax8.set_ylabel("P [-]")
ax9.plot(x, (P_num[:,t_i] - P_kf[:,t_i])**2)
ax9.set_title("Squared error of pressure at t_i")
ax9.set_xlabel("x [-]")
ax9.set_ylabel("P [-]")
plt.show()


