# Boundary conditions

# Inlet
Rin = 0        # reflection coefficient at inlet (left)
Rout = 0       # reflection coefficient at outlet (right)
VarZin = ((-Rin)+1)/((-Rin)-1)
VarZout = (1-(-Rout))/(1+(-Rout))

# Outlet
z_1p = 3.464
z_2p = 32.78
z_1u = 7.588
z_2u = -0.5931
