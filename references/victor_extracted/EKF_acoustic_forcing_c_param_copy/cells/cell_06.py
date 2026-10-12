H = H_matrix(measure_index, dim_x, dim_z)


# Initialization
acousticKF = EKF(dim_x=dim_x, dim_z=dim_z, dim_u=0)

sigma_model = 5e-1 #P
sigma_process = 5e-6 #Q
sigma_measurement = 5e-2 #R


n_coef = 2
sigma_process_coef = 5e-6

Q_main = sigma_process**2 * np.eye(dim_x-n_coef)
Q_coef = sigma_process_coef**2 * np.eye(n_coef)

acousticKF.P = sigma_model**2 * np.eye(dim_x) # covariance matrix
acousticKF.Q = np.block([
    [Q_main,              np.zeros((Q_main.shape[0], 0)),  np.zeros((Q_main.shape[0], Q_coef.shape[0]))],
    [np.zeros((Q_coef.shape[0], Q_main.shape[0])), np.zeros((Q_coef.shape[0], 0)),  Q_coef]
])
Q = acousticKF.Q 

acousticKF.R = sigma_measurement**2 * np.eye(dim_z) # measurement noise


# Initial guess
acousticKF.x = np.zeros((dim_x,))
acousticKF.x[-2] = 4
acousticKF.x[-1] = -2

# System matrix


acousticKF.Phi = np.zeros((dim_x,dim_x))
acousticKF.Phi[0:2*dimX+1,0:2*dimX+1] = -dt * A
acousticKF.Phi = acousticKF.Phi + np.eye(dim_x)

acousticKF.F = np.zeros((dim_x,dim_x))
acousticKF.F[0:2*dimX+1,0:2*dimX+1] = -dt * A
acousticKF.F = acousticKF.F + np.eye(dim_x)


z = np.zeros((dim_z,dim_t))


P_kf = np.zeros((dimX,dim_t))
U_kf = np.zeros((dimX,dim_t))
initial_A = np.zeros((1,num_files))
initial_B = np.zeros((1,num_files))


print("Successfully set KF")
