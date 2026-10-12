# Function to create necessary directories
def create_directory(path):
    if not os.path.exists(path):
        os.makedirs(path)

# Setting files
T_total_str = str(T_total)
T_str = str(T)
foldername = "../output/num/convective"
print(foldername)
create_directory(foldername)
base_filename = foldername + "/num_"