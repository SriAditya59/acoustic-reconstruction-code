x_index = 30

plt.figure()
plt.plot(t,f_num)
plt.title("f wave at x = "+str(x[x_index]))
plt.xlabel("t [-]")
plt.ylabel("f [-]")
plt.show()

plt.figure()
plt.plot(t,g_num)
plt.title("g wave at x = "+str(x[x_index]))
plt.xlabel("t [-]")
plt.ylabel("g [-]")
plt.show()
