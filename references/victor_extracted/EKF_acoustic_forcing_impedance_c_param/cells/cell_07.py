# Function to create necessary directories
def create_directory(path):
    if not os.path.exists(path):
        os.makedirs(path)
    


foldername = "../output/num_impedance/num_"+filter+"/c_"+c_str+"/"+T_total_str+"/"+T_str+"/"
print(foldername)
create_directory(foldername)
base_filename_P = foldername + "/kf_P_"
base_filename_U = foldername + "/kf_U_"
base_filename_S = foldername + "/kf_S_"
