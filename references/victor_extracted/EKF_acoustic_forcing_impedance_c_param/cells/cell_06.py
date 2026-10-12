H = H_matrix(measure_index, dim_x, dim_z)


# Initialization
acousticKF = EKF(dim_x=dim_x, dim_z=dim_z, dim_u=0)

sigma_model = 5e-2 #P
sigma_process = 2e-7 #Q
sigma_measurement = 5e-7 #R

n_imp = 4
sigma_process_imp = 2e-7

n_coef = 2
sigma_process_coef = 2e-8

Q_main = sigma_process**2 * np.eye(dim_x-n_imp-n_coef)
Q_imp = sigma_process_imp**2 * np.eye(n_imp)
Q_coef = sigma_process_coef**2 * np.eye(n_coef)

acousticKF.P = sigma_model**2 * np.eye(dim_x) # covariance matrix
acousticKF.Q = np.block([
    [Q_main,              np.zeros((Q_main.shape[0], Q_imp.shape[0])),  np.zeros((Q_main.shape[0], Q_coef.shape[0]))],
    [np.zeros((Q_imp.shape[0], Q_main.shape[0])),  Q_imp,              np.zeros((Q_imp.shape[0], Q_coef.shape[0]))],
    [np.zeros((Q_coef.shape[0], Q_main.shape[0])), np.zeros((Q_coef.shape[0], Q_imp.shape[0])),  Q_coef]
])
Q = acousticKF.Q 

acousticKF.R = sigma_measurement**2 * np.eye(dim_z) # measurement noise


# Initial guess
acousticKF.x = np.zeros((dim_x,))
acousticKF.x[-6] = z_1p*0.8
acousticKF.x[-5] = z_2p*0.8
acousticKF.x[-4] = z_1u*0.8
acousticKF.x[-3] = z_2u*0.8
acousticKF.x[-2] = 7
acousticKF.x[-1] = -3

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
initial_z_1p = np.zeros((1,num_files))
initial_z_2p = np.zeros((1,num_files))
initial_z_1u = np.zeros((1,num_files))
initial_z_2u = np.zeros((1,num_files))
initial_A = np.zeros((1,num_files))
initial_B = np.zeros((1,num_files))


print("Successfully set KF")
