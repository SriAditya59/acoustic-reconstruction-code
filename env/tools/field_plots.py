"""The one style for every thesis figure, and the x-t field map in it.

Promoted from predecessor_benchmarks/solver_vs_victor/compare_field_plots.py. A field map is
x horizontal, t vertical, colour the quantity:

    compare_maps   reference | comparison | difference. Diverging colormap symmetric about
                   zero, one colour scale shared by the first two (amplitude differences stay
                   visible); the difference has its own symmetric scale, exponent shown.
    pair_maps      p and u of one run, each on its own symmetric scale.
    error_maps     squared errors, sequential colormap, log scale, limits passed in so two
                   figures can share them.

Every figure has the same size (FIGSIZE) and font size, and is saved as a vector PDF (the
colour meshes rasterised inside it) and a PNG of the same size.
"""

import numpy as np

FIGSIZE = (6.3, 2.8)          # inches: the text width of the thesis, one height for all
FONT = 9
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
DIVERGING, DIFFERENCE, SEQUENTIAL = "RdBu_r", "PuOr_r", "magma"


def style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": FONT, "axes.titlesize": FONT, "axes.labelsize": FONT, "legend.fontsize": FONT - 1,
        "xtick.labelsize": FONT - 1, "ytick.labelsize": FONT - 1, "font.family": "serif",
        "mathtext.fontset": "cm", "lines.linewidth": 1.0, "axes.linewidth": 0.6,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "pdf.fonttype": 42, "figure.figsize": FIGSIZE, "savefig.bbox": "standard"})
    return plt


def figure(plt, ncols, nrows=1, **kw):
    return plt.subplots(nrows, ncols, figsize=FIGSIZE, layout="constrained", squeeze=False, **kw)


# tick spacing by the number of panels side by side: (x major, x minor, t major, t minor).
# A three-panel figure leaves about 2 in per panel at text width, two panels about 3 in.
TICKS = {3: (0.5, 0.1, 5.0, 1.0), 2: (0.2, 0.1, 2.5, 0.5)}


def ticks(ax, n_panels):
    """Field-panel ticks: fixed spacing for the panel width, x running exactly over the duct."""
    from matplotlib.ticker import MultipleLocator
    xM, xm, tM, tm = TICKS[n_panels]
    ax.set_xlim(0.0, 1.0)
    ax.xaxis.set_major_locator(MultipleLocator(xM))
    ax.xaxis.set_minor_locator(MultipleLocator(xm))
    ax.yaxis.set_major_locator(MultipleLocator(tM))
    ax.yaxis.set_minor_locator(MultipleLocator(tm))


def line_x_ticks(ax):
    """Line plots over x: a major tick every 0.2."""
    from matplotlib.ticker import MultipleLocator
    ax.xaxis.set_major_locator(MultipleLocator(0.2))


def _map(fig, ax, x, t, F, cmap, norm, n_panels, sci=False, bar=True):
    """One x-t map. Its colour bar carries no side label: next to a neighbouring panel the label
    would read as that panel's axis label. The quantity goes in the panel title instead."""
    im = ax.pcolormesh(x, t, F.T, cmap=cmap, norm=norm, shading="auto", rasterized=True)
    ax.grid(False)
    ax.set_xlabel(r"$x$ [-]")
    ticks(ax, n_panels)
    if not bar:
        return im
    cb = fig.colorbar(im, ax=ax, fraction=0.08, pad=0.02)
    if sci:
        # the difference can be 1e-15: show the exponent once, on top of the colour bar
        from matplotlib.ticker import ScalarFormatter
        f = ScalarFormatter(useMathText=True)
        f.set_powerlimits((0, 0))
        cb.formatter = f
        cb.update_ticks()
    return im


def compare_maps(plt, x, t, ref, new, labels, q):
    """reference | comparison | difference (comparison - reference) of the quantity q ('p' or 'u')."""
    from matplotlib.colors import Normalize
    vm = float(max(np.max(np.abs(ref)), np.max(np.abs(new)))) or 1.0
    diff = new - ref
    dm = float(np.max(np.abs(diff))) or 1.0
    fig, ax = figure(plt, 3, sharey=True)
    for a, F, lab in ((ax[0, 0], ref, labels[0]), (ax[0, 1], new, labels[1])):
        im = _map(fig, a, x, t, F, DIVERGING, Normalize(-vm, vm), 3, bar=False)
        a.set_title("%s\n$%s$ [-]" % (lab, q))
    # the two fields share one scale, so they share one colour bar
    fig.colorbar(im, ax=[ax[0, 0], ax[0, 1]], fraction=0.05, pad=0.02)
    _map(fig, ax[0, 2], x, t, diff, DIFFERENCE, Normalize(-dm, dm), 3, sci=True)
    ax[0, 2].set_title("difference\n" + r"$\Delta %s$ [-]" % q)
    ax[0, 0].set_ylabel(r"$t$ [-]")
    return fig, dict(max_abs=vm, max_abs_diff=dm,
                     rel_rms_diff=float(np.sqrt(np.mean(diff ** 2)) / np.sqrt(np.mean(ref ** 2))))


def pair_maps(plt, x, t, p, u):
    """p and u of one run."""
    from matplotlib.colors import Normalize
    fig, ax = figure(plt, 2, sharey=True)
    for a, F, q, lab in ((ax[0, 0], p, "p", "pressure"), (ax[0, 1], u, "u", "velocity")):
        vm = float(np.max(np.abs(F))) or 1.0
        _map(fig, a, x, t, F, DIVERGING, Normalize(-vm, vm), 2)
        a.set_title("%s $%s$ [-]" % (lab, q))
    ax[0, 0].set_ylabel(r"$t$ [-]")
    return fig


def error_maps(plt, x, t, ep, eu, lims):
    """(p_f - p_t)^2 and (u_f - u_t)^2 on a log scale; lims = (vmin, vmax) shared by the caller."""
    from matplotlib.colors import LogNorm
    fig, ax = figure(plt, 2, sharey=True)
    for a, F, q in ((ax[0, 0], ep, "p"), (ax[0, 1], eu, "u")):
        _map(fig, a, x, t, np.clip(F, lims[0], None), SEQUENTIAL, LogNorm(*lims), 2)
        a.set_title(r"squared error $(%s_f - %s_t)^2$ [-]" % (q, q))
    ax[0, 0].set_ylabel(r"$t$ [-]")
    return fig


def save(fig, stem):
    """stem.pdf (vector, meshes rasterised) and stem.png, both at FIGSIZE."""
    fig.savefig(stem.with_suffix(".pdf"), dpi=200)
    fig.savefig(stem.with_suffix(".png"), dpi=200)
