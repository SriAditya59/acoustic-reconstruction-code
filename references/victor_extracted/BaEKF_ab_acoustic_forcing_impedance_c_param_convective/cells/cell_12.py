import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

def _format_y_axis(ax, unit="", use_eng=True, no_offset=True):
    if no_offset:
        ax.ticklabel_format(style='plain', axis='y', useOffset=False)
        ax.yaxis.get_major_formatter().set_scientific(False)
        ax.yaxis.get_major_formatter().set_useOffset(False)
        ax.yaxis.offsetText.set_visible(False)
    if use_eng:
        ax.yaxis.set_major_formatter(mticker.EngFormatter(unit=unit))
    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=6, steps=[1,2,2.5,5,10]))

def plot_impedance_series(
    t, y, name=r'$z$', unit='', scale=None,
    subtract_baseline=False, smooth=None,
    true=None, true_t=None, true_label='true'
):
    y_plot = np.asarray(y, float).copy()
    t = np.asarray(t, float).reshape(-1)

    # ----- make t and y the same length -----
    if y_plot.ndim > 1:
        y_plot = y_plot.reshape(-1)

    if t.shape[0] != y_plot.shape[0]:
        # build a time vector that matches y length, spanning the same interval
        t_use = np.linspace(t.min(), t.max(), y_plot.shape[0])
    else:
        t_use = t

    # ----- baseline subtraction -----
    if subtract_baseline:
        base = np.nanmean(y_plot[:max(3, min(20, len(y_plot)//50))])
        y_plot = y_plot - base
        y_label = rf'$\Delta {name}$'
    else:
        y_label = name

    # ----- scaling -----
    unit_text = unit
    if scale is not None:
        y_plot = y_plot / float(scale)
        if unit:
            unit_text = f"{unit} × {scale:g}"
        else:
            unit_text = f"× {scale:g}"

    # ----- optional smoothing (for display only) -----
    if smooth and smooth > 1:
        k = int(smooth) | 1  # force odd
        w = np.ones(k)/k
        y_plot = np.convolve(y_plot, w, mode='same')

    # ----- plotting -----
    fig, ax = plt.subplots(figsize=(8.2, 3.0))
    ax.plot(t_use, y_plot, lw=1.6, label='estimate')

    # True value (constant or time series)
    if true is not None:
        if np.ndim(true) == 0:
            ax.axhline(float(true), color='C1', ls='--', lw=1.4, label=true_label)
        else:
            true_arr = np.asarray(true, float).reshape(-1)
            if true_t is None or true_t.shape[0] != true_arr.shape[0]:
                true_t_use = np.linspace(t_use.min(), t_use.max(), true_arr.shape[0])
            else:
                true_t_use = true_t
            ax.plot(true_t_use, true_arr, color='C1', ls='--', lw=1.4, label=true_label)

    ax.set_title(f"Impedance {name} vs time")
    ax.set_xlabel("t [s]")
    ax.set_ylabel(y_label + (f" [{unit_text}]" if unit_text else ""))
    ax.grid(alpha=0.3)
    ax.legend()
    _format_y_axis(ax, unit="", use_eng=True, no_offset=True)
    plt.tight_layout()
    plt.show()



# Time vector for impedance plots
t_plot = times  # or t_truth if you prefer to interpolate, but times is fine

# xs_post: (K_total, n_ext, 1) -> (K_total, n_ext)
X_all = xs_post.squeeze(-1)

# Extract parameter trajectories
z_1p_series = X_all[:, i_z1p]
z_2p_series = X_all[:, i_z2p]
z_1u_series = X_all[:, i_z1u]
z_2u_series = X_all[:, i_z2u]
a_series = X_all[:, i_a]
b_series = X_all[:, i_b]


plot_impedance_series(
    t_plot, z_1p_series, name=r'$z_{1p}$',
    true=getattr(cfg_truth, 'z_1p', None), true_label='true'
)

plot_impedance_series(
    t_plot, z_2p_series, name=r'$z_{2p}$',
    true=getattr(cfg_truth, 'z_2p', None), true_label='true'
)

plot_impedance_series(
    t_plot, z_1u_series, name=r'$z_{1u}$',
    true=getattr(cfg_truth, 'z_1u', None), true_label='true'
)

plot_impedance_series(
    t_plot, z_2u_series, name=r'$z_{2u}$',
    true=getattr(cfg_truth, 'z_2u', None), true_label='true',
    scale=1e-1  # optional
)

plot_impedance_series(
    t_plot, a_series, name=r'$a$',
    true=getattr(cfg_truth, 'c_a', None), true_label='true'
)

plot_impedance_series(
    t_plot, b_series, name=r'$b$',
    true=getattr(cfg_truth, 'c_b', None), true_label='true'
)

