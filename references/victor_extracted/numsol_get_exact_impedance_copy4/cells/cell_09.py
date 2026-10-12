x_index = 30
t_index = dimT//2
if downsample:
    t_index = t_index // downDimT

#2d plot
plt.figure()
plt.plot(t,P_num[x_index,:])
plt.title("Pressure Field at x = "+str(x[x_index]))
plt.xlabel("t [-]")
plt.ylabel("p [-]")
plt.show()

plt.figure()
plt.plot(x,P_num[:,t_index])
plt.title("Pressure Field at t = "+str(t[t_index]))
plt.xlabel("x [-]")
plt.ylabel("p [-]")
plt.show()
plt.figure()