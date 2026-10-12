# Numerical solution

Q = np.zeros(2*dimX+1) #  State vector

n_i = num_files-1 # This is used for memory efficiency

for i in range(num_files):
    P_num = np.zeros((dimX, dimT))
    P_num[:,0] = Q[0:dimX]
    U_num = np.zeros((dimX, dimT))
    U_num[:,0] = Q[dimX:2*dimX]
    chi_num = np.zeros((1, dimT))
    chi_num[0,0] = Q[-1]
    
    
    # b[0] = -gamma/(c[0]*(Rin-1))*dForcing[i*dimT]
    

    
    # # Update
    # for n in range(1,dimT):
    #     Q  = Q + dt*(b - A@Q) 
    #     b[0] = -gamma/(c[0]*(Rin-1))*dForcing[i*dimT+n]
    #     P_num[:,n] = Q[0:dimX]
    #     U_num[:,n] = Q[dimX:2*dimX]
    #     chi_num[0,n] = Q[-1]

        
    b[0] = forcing[i*dimT]
    

    
    # Update
    for n in range(1,dimT):
        Q  = Q + dt*(b - A@Q) 
        b[0] = forcing[i*dimT+n]
        P_num[:,n] = Q[0:dimX]
        U_num[:,n] = Q[dimX:2*dimX]
        

    # Write data
    
    # --- Write data as compressed NumPy, in float32 and possibly downsampled ---
    P_to_save = P_num.astype(np.float32)
    U_to_save = U_num.astype(np.float32)

    if downsample:
        P_to_save = P_to_save[::downDimX, ::downDimT]
        U_to_save = U_to_save[::downDimX, ::downDimT]

    np.savez_compressed(f"{base_filename}P_{i+1}.npz", P=P_to_save)
    np.savez_compressed(f"{base_filename}U_{i+1}.npz", U=U_to_save)


            
    

    print(f'{i+1}/{num_files}')