# Define geometry
L = 1
dimX = 51  
x,dx = np.linspace(0,L,dimX,retstep=True)
x_s = x # x_s is the spatial variable will be used later

# Define time space
T = 1       # period time
T_total = 50
num_files = int(T_total/T)
dimT = 1_000_000   # number of time steps
dimT_total = num_files * dimT  
t_total,dt = np.linspace(0,T_total,dimT_total,retstep=True)
t,dt = np.linspace(0,T,dimT,retstep=True)
        
filter = 'broadband' # band-pass or broadband

# Boundary condition
Rin = 0         # reflection coefficient at inlet (left) 
# Rout = 0 #-0.5       # reflection coefficient at outlet (right)
VarZin = ((-Rin)+1)/((-Rin)-1)
# VarZout = (1-(-Rout))/(1+(-Rout))


# Outlet
z_1p = 3.464
z_2p = 32.78
z_1u = 7.588
z_2u = -0.5931


