# Setup of the spatial discretization scheme (centered, 6th order of accuracy)
Coeff_Ce_1 = np.array([[-1,1]])
Coeff_Ce_2 = np.array([[-1/2,0,1/2]])
Coeff_Ce_4 = np.array([[1/12,-2/3,0,2/3,-1/12]])
Coeff_Ce_6 = np.array([[-1/60,3/20,-3/4,0,3/4,-3/20,1/60]])

# Setup of the matrix system of equations
D2X = np.zeros((dimX,dimX))
ZM = np.zeros((dimX,dimX))

D2X[0,0:2] = Coeff_Ce_1/dx
D2X[1,0:3] = Coeff_Ce_2/dx
D2X[2,0:5] = Coeff_Ce_4/dx
D2X[3,0:7] = Coeff_Ce_6/dx
for i in range(4,dimX-3):
    D2X[i,i-3:i+4] = Coeff_Ce_6/dx

D2X[dimX-3,dimX-5:dimX] = Coeff_Ce_4/dx
D2X[dimX-2,dimX-3:dimX] = Coeff_Ce_2/dx
D2X[dimX-1,dimX-2:dimX] = Coeff_Ce_1/dx

# A is the System Matrix
gamma = 1.4 


a = 1.2 # 1.2251704163809096  
b = -0.4 #-0.4502895008247546


c = a + b*x


print("a: ", a)
print("b: ", b)


# Speed of sound select if constant or variable

if b == 0:
    c_str = 'constant'
else:
    c_str = 'variable'
  

courantNumber = np.mean(c) * dt/dx    # Approx. Courant number

print('Courant number: ',courantNumber)


M = 0.15 # Mach number

A = np.zeros((2*dimX+1,2*dimX+1))
A[dimX:2*dimX, 0:dimX] = (1/gamma*np.tile(c,(dimX,1))**2)*D2X
A[0:dimX, 0:dimX] = M*D2X
A[0:dimX, dimX:2*dimX] = gamma*D2X
A[dimX:2*dimX, dimX:2*dimX] = M*D2X

A[0,:] = np.zeros((1,2*dimX+1))
A[dimX-1,:] = np.zeros((1,2*dimX+1))

A[0,0:2] = c[0:2]*VarZin*Coeff_Ce_1/dx
A[dimX-1,-1] = -1
A[-1,dimX-2] = z_1u * c[-2]**2 * Coeff_Ce_1[0,0]/dx
A[-1,dimX-1] = z_1u * c[-1]**2 * Coeff_Ce_1[0,1]/dx + z_2p
A[-1,2*dimX-1] = - gamma * z_2u
A[-1,-1] = z_1p



# Forcing term
b = np.zeros((2*dimX+1,))



plt.figure()
plt.plot(x,c)
plt.title("Speed of sound")
plt.xlabel("x [-]")
plt.ylabel("c [-]")
plt.show()


print("System of equations is set up")
