plt.figure(1)
plt.contourf(x_plot,t_plot,P_plot.T)
plt.title("Numerical Solution "+ c_str+" c: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()



plt.figure(3)
plt.contourf(x_plot,t_plot,U_plot.T)
plt.title("Numerical Solution "+ c_str+" c: Velocity Field")
plt.colorbar().set_label('u [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()