# Function to create necessary directories
def create_directory(path):
    if not os.path.exists(path):
        os.makedirs(path)
    


foldername = "../output/EKF/non-convective"
print(foldername)
create_directory(foldername)

base_filename_P_num = base_filename + "/num_P_"
base_filename_U_num = base_filename + "/num_U_"

base_filename_P_kf = foldername + "/kf_P_"
base_filename_U_kf = foldername + "/kf_U_"
