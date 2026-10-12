

plt.figure()
plt.contourf(x,t,f_num.T)
plt.title("Numerical Solution "+ c_str+" c: f wave")
plt.colorbar().set_label('f [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()
plt.figure()

plt.contourf(x,t,g_num.T)
plt.title("Numerical Solution "+ c_str+" c: g wave")
plt.colorbar().set_label('g [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()

