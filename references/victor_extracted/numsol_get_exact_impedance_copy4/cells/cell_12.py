# %% Post-processing: build fields for the last 5 simulation units

last_units = 20
assert num_files >= last_units, "Not enough simulation units to take last 5."

start_unit = num_files - last_units + 1  # first file index to include (e.g. 46 if 50 total)

# Time vector corresponding to the last 5 units
start_idx = (start_unit - 1) * dimT
end_idx = num_files * dimT
t_last5 = t_total[start_idx:end_idx]

# Load and concatenate P and U for the last 5 units
P_list = []
U_list = []

for i in range(start_unit, num_files + 1):
    dataP = np.load(f"{base_filename}P_{i}.npz")
    P_i = dataP["P"]

    dataU = np.load(f"{base_filename}U_{i}.npz")
    U_i = dataU["U"]

    P_list.append(P_i)
    U_list.append(U_i)


# Shape: (dimX, last_units * dimT)
P_last5 = np.concatenate(P_list, axis=1)
U_last5 = np.concatenate(U_list, axis=1)

print("P_last5 shape:", P_last5.shape)
print("U_last5 shape:", U_last5.shape)
print("t_last5 length:", t_last5.shape)
