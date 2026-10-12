# Define geometry
L = 1
dimX = 51
x,dx = np.linspace(0,L,dimX,retstep=True)

# Define time space
T = 1       # period time
T_total = 20
num_files = int(T_total/T)
dimT = 100_000  # number of time steps
dimT_total = num_files * dimT 
t_total,dt = np.linspace(0,T_total,dimT_total,retstep=True)
t,dt = np.linspace(0,T,dimT,retstep=True)

downsample = False

downDimT = 10
downDimX = 1