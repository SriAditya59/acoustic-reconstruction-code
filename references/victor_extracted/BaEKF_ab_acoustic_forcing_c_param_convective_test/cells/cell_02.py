# --- plots (same API as in VdP) ---
import importlib
import src.plot_results as plot_results
importlib.reload(plot_results)
from src.plot_results import plot_truth

# Quick look: raw vs post-processed vs noise (with PSDs) + obs markers
plot_truth(f_max=300, window=1, **truth)


# Plot Pressure field

t_plot = np.linspace(0,T_total,dimT_total)
x_plot = np.linspace(0,cfg_truth.L,cfg_truth.dimX)

plt.figure(1)
plt.contourf(x_plot,t_plot,P_conv)
plt.title("Numerical Solution: Pressure Field")
plt.colorbar().set_label('p [-]', rotation=270)
plt.xlabel("x [-]")
plt.ylabel("t [-]")
plt.show()  