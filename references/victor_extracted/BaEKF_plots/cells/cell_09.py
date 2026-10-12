import matplotlib.ticker as mticker

# Parameter indices (same logic as in current.py)
i_z1p  = n_ext - 6
i_z2p  = n_ext - 5
i_z1u  = n_ext - 4
i_z2u  = n_ext - 3
i_a    = n_ext - 2
i_b    = n_ext - 1

def _format_y_axis(ax, unit="", use_eng=False, no_offset=True, fmt="%.2f"):
    """
    use_eng=False  -> plain numbers like -0.60, 0.25, ...
    use_eng=True   -> engineering notation with prefixes (k, m, µ, ...)
    """

    if no_offset:
        ax.ticklabel_format(style="plain", axis="y", useOffset=False)
        ax.yaxis.get_major_formatter().set_scientific(False)
        ax.yaxis.get_major_formatter().set_useOffset(False)
        ax.yaxis.offsetText.set_visible(False)

    if use_eng:
        # keep this for other plots where you DO want engineering units
        ax.yaxis.set_major_formatter(mticker.EngFormatter(unit=unit))
    else:
        # simple fixed-format tick labels
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter(fmt))

    ax.yaxis.set_major_locator(
        mticker.MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10])
    )



def plot_impedance_series(
    t, y, name=r'$z$', unit='', scale=None,
    subtract_baseline=False, smooth=None,
    true=None, true_t=None, true_label='true'
):
    y_plot = np.asarray(y, float).copy()
    t = np.asarray(t, float).reshape(-1)

    if y_plot.ndim > 1:
        y_plot = y_plot.reshape(-1)

    if t.shape[0] != y_plot.shape[0]:
        t_use = np.linspace(t.min(), t.max(), y_plot.shape[0])
    else:
        t_use = t

    if subtract_baseline:
        base = np.nanmean(y_plot[:max(3, min(20, len(y_plot)//50))])
        y_plot = y_plot - base
        y_label = rf'$\Delta {name}$'
    else:
        y_label = name

    unit_text = unit
    if scale is not None:
        y_plot = y_plot / float(scale)
        if unit:
            unit_text = f"{unit} × {scale:g}"
        else:
            unit_text = f"× {scale:g}"

    if smooth and smooth > 1:
        k = int(smooth) | 1
        w = np.ones(k)/k
        y_plot = np.convolve(y_plot, w, mode='same')

    fig, ax = plt.subplots(figsize=(8.2, 3.0))
    ax.plot(t_use, y_plot, lw=1.6, label='estimate')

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
    _format_y_axis(ax, unit=unit_text, use_eng=False, no_offset=True, fmt="%.2f")
    plt.tight_layout()
    plt.show()


# Time vector from EKF
t_plot = times
X_all  = xs_post.squeeze(-1)

z_1p_series = X_all[:, i_z1p]
z_2p_series = X_all[:, i_z2p]
z_1u_series = X_all[:, i_z1u]
z_2u_series = X_all[:, i_z2u]
a_series    = X_all[:, i_a]
b_series    = X_all[:, i_b]

# ================== Parameter evolution during filtering (from xs_post) ==================

# True values from cfg_truth
z1p_true = getattr(cfg_truth, 'z_1p', 3.464)
z2p_true = getattr(cfg_truth, 'z_2p', 32.78)
z1u_true = getattr(cfg_truth, 'z_1u', 7.588)
z2u_true = getattr(cfg_truth, 'z_2u', -0.5931)
a_true   = getattr(cfg_truth, 'c_a',  1.2)
b_true   = getattr(cfg_truth, 'c_b', -0.4)

# Time axis
t_hist = np.asarray(times, float)   # or resampled if you want fewer points

# Extract series from xs_post (already done above)
# z_1p_series = X_all[:, i_z1p]
# z_2p_series = X_all[:, i_z2p]
# z_1u_series = X_all[:, i_z1u]
# z_2u_series = X_all[:, i_z2u]
# a_series    = X_all[:, i_a]
# b_series    = X_all[:, i_b]

true_kwargs = dict(color="tab:red", linestyle=":", linewidth=1.2, label="true")

# ---- Impedances individually (4×1 figure) ----
fig, axes = plt.subplots(4, 1, figsize=(8, 8),
                         sharex=True, layout="constrained")

# z1p
axes[0].plot(t_hist, z_1p_series, label=r"$z_{1p}$")
axes[0].axhline(z1p_true, **true_kwargs)
axes[0].set_ylabel(r"$z_{1p}$")
axes[0].set_title("Impedance evolution during filtering")
axes[0].grid(True)
axes[0].legend(fontsize=8)
_format_y_axis(axes[0], fmt="%.2f")

# z2p
axes[1].plot(t_hist, z_2p_series, label=r"$z_{2p}$")
axes[1].axhline(z2p_true, **true_kwargs)
axes[1].set_ylabel(r"$z_{2p}$")
axes[1].grid(True)
axes[1].legend(fontsize=8)
_format_y_axis(axes[1], fmt="%.2f")

# z1u
axes[2].plot(t_hist, z_1u_series, label=r"$z_{1u}$")
axes[2].axhline(z1u_true, **true_kwargs)
axes[2].set_ylabel(r"$z_{1u}$")
axes[2].grid(True)
axes[2].legend(fontsize=8)
_format_y_axis(axes[2], fmt="%.2f")

# z2u
axes[3].plot(t_hist, z_2u_series, label=r"$z_{2u}$")
axes[3].axhline(z2u_true, **true_kwargs)
axes[3].set_ylabel(r"$z_{2u}$")
axes[3].set_xlabel("t [s]")  # or "t [-]" if dimensionless
axes[3].grid(True)
axes[3].legend(fontsize=8)
_format_y_axis(axes[3], fmt="%.2f")

plt.show()


# ---- Speed-of-sound coefficients (2×1 figure) ----
fig_ab, axes_ab = plt.subplots(2, 1, figsize=(8, 5),
                               sharex=True, layout="constrained")

# a
axes_ab[0].plot(t_hist, a_series, label=r"$a$")
axes_ab[0].axhline(a_true, **true_kwargs)
axes_ab[0].set_ylabel(r"$a$")
axes_ab[0].set_title("Speed-of-sound coefficient evolution during filtering")
axes_ab[0].grid(True)
axes_ab[0].legend(fontsize=8)
_format_y_axis(axes_ab[0], fmt="%.3f")

# b
axes_ab[1].plot(t_hist, b_series, label=r"$b$")
axes_ab[1].axhline(b_true, **true_kwargs)
axes_ab[1].set_ylabel(r"$b$")
axes_ab[1].set_xlabel("t [s]")  # or "t [-]"
axes_ab[1].grid(True)
axes_ab[1].legend(fontsize=8)
_format_y_axis(axes_ab[1], fmt="%.3f")

plt.show()

