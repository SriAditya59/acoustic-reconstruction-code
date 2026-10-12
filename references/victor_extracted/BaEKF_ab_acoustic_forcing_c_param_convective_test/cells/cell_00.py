# %% LEE truth creation with manual bias = (convective − non-convective)
import numpy as np
import sys, os, importlib
import matplotlib.pyplot as plt
import pandas as pd

# Ensure project root is in path
sys.path.append(os.path.abspath("././"))

# --- reload your model class ---
import src.models_physical
importlib.reload(src.models_physical)
from src.models_physical import LEE   # the wrapper class we created

# --- reload auxiliary modules ---
import src.create
importlib.reload(src.create)
from src.create import create_truth

import models_LEE
importlib.reload(models_LEE)
from models_LEE import LEEConvectiveTruthConfig, make_truth_and_filter

# --- later, when needed ---
import EKF_adaptive_bias_aware_VdP
importlib.reload(EKF_adaptive_bias_aware_VdP)
from EKF_adaptive_bias_aware_VdP import BaEKF
