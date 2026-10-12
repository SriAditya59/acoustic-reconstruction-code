
save_stride = 1000  # save every 1000 EKF iterations

hist_iter = []
hist_A   = []
hist_B   = []



n_i = num_files # This is used for memrory efficiency   
    
for i in range(num_files):  
    # Re-initialize
    P_kf[:,0] = acousticKF.x[0:dimX]
    U_kf[:,0] = acousticKF.x[dimX:2*dimX]
    initial_A[:,i] = acousticKF.x[-2]
    initial_B[:,i] = acousticKF.x[-1]
    
    print(f"a_s_kf: {acousticKF.x[-2]}", f" a_s: {a}")
    print(f"b_s_kf: {acousticKF.x[-1]}", f" b_s: {b}")


    # Measurement
    filename_num = f"{base_filename_P_num}{i + 1}.npz"
    dataP = np.load(filename_num)
    P_num = dataP["P"]


    # if i+1 < n_i:
    #     os.remove(filename_num) # Deletes file for memory efficiency
    measure_acoustic = P_num + sigma_measurement**2 
    z = P_num[measure_index,:] #measure_acoustic[measure_index,:] 
    #z = add_noise(P_num[measure_index,:], sigma_measurement)
    
    # Predict and correct
    for t_idx in range(1,dim_t):
        
        acousticKF.Phi = update_Phi_matrix(acousticKF.Phi, acousticKF.x)
        acousticKF.F = update_F_matrix(acousticKF.x)      
                
        acousticKF.predict_update(z[:,t_idx-1], H)

        P_kf[:,t_idx] = acousticKF.x[0:dimX]
        U_kf[:,t_idx] = acousticKF.x[dimX:2*dimX]

        # --- New: save impedances and coefficients every 1000 iterations ---
        if t_idx % save_stride == 0:
            # Global iteration index (optional but useful for plotting vs time)
            global_iter = i*dim_t + t_idx

            hist_iter.append(global_iter)
            hist_A.append(acousticKF.x[-2])
            hist_B.append(acousticKF.x[-1])


    # Write data
    
    P_to_save = P_kf.astype(np.float32)
    np.savez_compressed(f"{base_filename_P_kf}{i+1}.npz", P=P_to_save)

    U_to_save = U_kf.astype(np.float32)
    np.savez_compressed(f"{base_filename_U_kf}{i+1}.npz", U=U_to_save)

    

    print(f'{i+1}/{num_files}')
    
print("Successfully get solution from KF")



