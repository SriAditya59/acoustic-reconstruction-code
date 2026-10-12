
# Visualize numerical solution and kf

t = (t_total[0:dimT] + (num_files-1)*T)



print("MSE of pressure in visualized area") 
mse_pressure = np.mean((P_num-P_kf)**2)
print(mse_pressure)

plt.figure(1)
plt.contourf(x,t,P_num.T)
plt.title("Numerical Solution "+ c_str +" c: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")

plt.figure(2)
plt.contourf(x,t,P_kf.T)
plt.title("Kalman Filter "+ c_str +" c: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()



print("MSE of velocity in visualized area") 
mse_velocity = np.mean((U_num-U_kf)**2)
print(mse_velocity)

plt.figure(3)
plt.contourf(x,t[:],U_num.T)
plt.title("Numerical Solution "+ c_str +" c: Velocity Field")
plt.colorbar().set_label('u [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")

plt.figure(4)
plt.contourf(x,t,U_kf.T)
plt.title("Kalman Filter "+ c_str +" c: Velocity Field")
plt.colorbar().set_label('u [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()




