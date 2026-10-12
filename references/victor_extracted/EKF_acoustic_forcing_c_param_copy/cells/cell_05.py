
# Define measurement function, H matrix selects part of the measurements and compares it with the model

measure_index=  np.linspace(1, dimX-2, dim_z, dtype=int)

print(x[measure_index])

def H_matrix(measure_index, dim_x, dim_z):
    H = np.zeros((dim_z, dim_x))
    for i in range(dim_z):
        H[i,measure_index[i]] = 1
    return H

C_me = dt/gamma
C_inlet = dt/dx*VarZin



def update_Phi_matrix(Phi, x):
    
    p = x[0:dimX]
        
    a = x[-2] 
    b = x[-1]
    
    c = a + b*x_s

    
    # Momentum equation    
    Phi[dimX:2*dimX,:] = np.zeros((dimX,dim_x))
    Phi[dimX:2*dimX,dimX:2*dimX] =  np.eye(dimX)
    Phi[dimX:2*dimX,0:dimX] = -C_me*np.tile(c,(dimX,1))**2 * D2X
    Phi[dimX:2*dimX,-2] = -2*C_me * c * D2X @ p
    Phi[dimX:2*dimX,-1] = -2*C_me * c * x_s * D2X @ p
    
    
    # BC inlet
    Phi[0,:] = np.zeros((1,dim_x))
    Phi[0,0] = 1 + C_inlet*c[0]
    Phi[0,1] = -C_inlet*c[1]
    Phi[0,-2] = -C_inlet*(-p[0] + p[1])
    Phi[0,-1] = -C_inlet*(-p[0]*x_s[0] + p[1]*x_s[0])
    
    
    
    # BC outlet
    Phi[2*dimX,:] = np.zeros((1,dim_x))
    Phi[2*dimX,dimX-2] = dt/dx* z_1u*c[-2]**2 
    Phi[2*dimX,dimX-1] = -dt/dx*z_1u*c[-1]**2 -dt*z_2p
    Phi[2*dimX,2*dimX-1] = dt*gamma*z_2u
    Phi[2*dimX,2*dimX] = 1 - dt*z_1p
    Phi[2*dimX,-2] = 2*dt/dx*z_1u*(p[dimX-2]*c[-2] - p[dimX-1]*c[-1])
    Phi[2*dimX,-1] = 2*dt/dx* z_1u*(p[dimX-2]*c[-2]*x_s[-2] - p[dimX-1]*c[-1]*x_s[-1])
              
           
    return Phi




def add_noise(measurements, sigma):
    # Define the desired SNR (in dB)
    desiredSNR = 20  # Example: 20 dB
    # Calculate the power of the original signal
    signal_power = np.mean(measurements**2, axis=1)
    # Calculate the noise power based on the desired SNR
    noise_power = signal_power / (10**(desiredSNR / 10))
    # Generate white noise with the calculated noise power
    noise = np.array([np.sqrt(noise_power[i]) * np.random.randn(dim_t) for i in range(dim_z)])
    # Add the white noise to the signal
    z = measurements + noise + sigma**2 * np.random.randn(dim_z,dim_t)
    
    return z


def build_A_tot_from_state(x):
    """
    Build the continuous-time operator A_tot(x) for the extended state,
    given the current state x = [P, U, chi, ..., a, b].

    Returns:
        A_tot : (dim_x, dim_x) ndarray
    """
    a = x[-2]
    b = x[-1]

    # Speed of sound from coefficients
    c = a + b * x_s  # x_s is the spatial grid normalized as in your code

    # ---- Build acoustic operator A exactly as before ----
    A = np.zeros((2*dimX + 1, 2*dimX + 1))

    # Interior
    A[dimX:2*dimX, 0:dimX]      = (1/gamma * np.tile(c, (dimX, 1))**2) * D2X
    A[0:dimX, 0:dimX]           = M * D2X
    A[0:dimX, dimX:2*dimX]      = gamma * D2X
    A[dimX:2*dimX, dimX:2*dimX] = M * D2X

    # Zero rows for BCs first
    A[0,      :] = 0.0
    A[dimX-1, :] = 0.0

    # Inlet BC (same structure you already had)
    A[0, 0:2]         = c[0:2] * VarZin * Coeff_Ce_1 / dx

    # Outlet / impedance BC (same as your existing code)
    A[dimX-1, -1]       = -1.0
    A[-1, dimX-2]       = z_1u * c[-2]**2 * Coeff_Ce_1[0, 0] / dx
    A[-1, dimX-1]       = z_1u * c[-1]**2 * Coeff_Ce_1[0, 1] / dx + z_2p
    A[-1, 2*dimX-1]     = -gamma * z_2u
    A[-1, -1]           = z_1p

    # ---- Embed A into the full (dim_x x dim_x) operator ----
    A_tot = np.zeros((dim_x, dim_x))
    A_tot[0:2*dimX+1, 0:2*dimX+1] = A

    return A_tot

def update_F_matrix(x):
    """
    Build discrete-time transition matrix F corresponding to
    one RK4 step on the continuous system:

        dx/dt = -A_tot(x) x

    with A_tot built from the current state x (through a,b).
    """
    # Continuous operator at current state
    A_tot = build_A_tot_from_state(x)

    # For convenience, define M = -A_tot (since dx/dt = M x)
    M = -A_tot

    I = np.eye(dim_x)

    # Powers of M needed for RK4 polynomial
    M2 = M @ M
    M3 = M2 @ M
    M4 = M3 @ M

    # RK4 stability function:
    # F = I + dt*M + (dt^2/2) M^2 + (dt^3/6) M^3 + (dt^4/24) M^4
    F = (
        I
        + dt * M
        + 0.5       * dt**2 * M2
        + (1.0/6.0) * dt**3 * M3
        + (1.0/24.0)* dt**4 * M4
    )

    return F


