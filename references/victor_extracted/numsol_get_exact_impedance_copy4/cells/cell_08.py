
t = (t_total[0:dimT] + (num_files-1)*T)

if downsample:
    t = t[::downDimT]  # Adjust t to match the downsampled data if downsample is True    
    x = x[::downDimX]  # Adjust x to match the downsampled data if downsample is True
    

plt.figure(1)
plt.contourf(x,t,P_num.T)
plt.title("Numerical Solution "+ c_str+" c: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()



plt.figure(3)
plt.contourf(x,t,U_num.T)
plt.title("Numerical Solution "+ c_str+" c: Velocity Field")
plt.colorbar().set_label('u [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()




