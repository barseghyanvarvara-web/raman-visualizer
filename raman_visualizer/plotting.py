"""
Plotting layer.

Every function here takes a matplotlib ``Figure`` (supplied by the GUI, which
owns the Tkinter canvas) plus a :class:`~raman_visualizer.core.RamanDataset`, and
draws into the figure. There is no Tkinter here, so these can be unit-tested or
reused headlessly (e.g. for batch PNG export).
"""

from __future__ import annotations

import random

import numpy as np
from matplotlib.colors import (
    BoundaryNorm,
    LinearSegmentedColormap,
    ListedColormap,
    Normalize,
)
from matplotlib.transforms import Affine2D

from .core import RamanDataset

# Shared "thermal" colormap used by the heatmap mode.
_HEATMAP_COLORS = ["#000015", "blue", "cyan", "lime", "yellow", "red", "fuchsia", "white"]
HEATMAP_CMAP = LinearSegmentedColormap.from_list(
    "raman_thermal", list(zip(np.linspace(0, 1, len(_HEATMAP_COLORS)), _HEATMAP_COLORS))
)


def _layers_to_draw(data: RamanDataset, layer_choice: str, specific_layer: int):
    """Yield (axis_position, layer_index) pairs for the requested layer selection."""
    if layer_choice == "specific" and data.n_layers > 1:
        if specific_layer < 1 or specific_layer > data.n_layers:
            raise ValueError(f"Layer number must be between 1 and {data.n_layers}.")
        return [(0, specific_layer - 1)]
    return [(i, i) for i in range(data.n_layers)]


# --------------------------------------------------------------------------- #
# Heatmap / interpolation
# --------------------------------------------------------------------------- #
def draw_heatmap(
    fig,
    data: RamanDataset,
    start: float,
    end: float,
    aspect_ratio: float,
    layer_choice: str = "all",
    specific_layer: int = 1,
    clip_negative: bool = False,
):
    """Smooth interpolated heatmap of integrated intensity per spatial point."""
    result = data.integrate(start, end, normalize=False)
    if clip_negative:
        result = np.clip(result, 0, None)

    fig.clear()
    panels = _layers_to_draw(data, layer_choice, specific_layer)
    axes = fig.subplots(1, len(panels), squeeze=False)[0]

    for ax, (_, layer_index) in zip(axes, panels):
        layer = result[layer_index]
        interp = "bicubic" if data.n_layers == 1 else "gaussian"
        im = ax.imshow(
            layer,
            interpolation=interp,
            origin="lower",
            aspect=1 / aspect_ratio,
            cmap=HEATMAP_CMAP,
            norm=Normalize(vmin=np.min(layer), vmax=np.max(layer)),
        )
        ax.axis("off")
        fig.colorbar(im, ax=ax, orientation="vertical", fraction=0.02, pad=0.04)

    fig.tight_layout()


# --------------------------------------------------------------------------- #
# Red-cap binary threshold map
# --------------------------------------------------------------------------- #
def draw_red_cap(
    fig,
    data: RamanDataset,
    start: float,
    end: float,
    aspect_ratio: float,
    method: str,
    threshold_value: float,
):
    """Two-colour map splitting points below/above a threshold (blue/red)."""
    normalized = data.integrate(start, end, normalize=True)

    if method == "percent":
        cut = threshold_value
    else:  # absolute intensity -> convert to a 0-100 position
        raw = data.integrate(start, end, normalize=False)
        lo, hi = float(np.min(raw)), float(np.max(raw))
        cut = ((threshold_value - lo) / (hi - lo)) * 100 if hi != lo else 50.0
    cut = min(max(cut, 0.0), 100.0)

    cmap = ListedColormap(["blue", "red"])
    norm = BoundaryNorm([0, cut / 100, 1], cmap.N)

    fig.clear()
    axes = fig.subplots(1, data.n_layers, squeeze=False)[0]
    for ax, layer in zip(axes, normalized):
        ax.imshow(
            layer, interpolation="gaussian", origin="lower",
            aspect=1 / aspect_ratio, cmap=cmap, norm=norm,
        )
        ax.axis("off")
    fig.tight_layout()


# --------------------------------------------------------------------------- #
# Spline overlay graphs
# --------------------------------------------------------------------------- #
def _style_spectrum_axis(ax):
    ax.minorticks_on()
    ax.grid(which="major", linestyle="--", linewidth=0.6, color="grey")
    ax.grid(which="minor", linestyle="--", linewidth=0.4)
    ax.invert_xaxis()


# Cap total rendered points so big datasets don't peg the CPU. When many curves
# overlap, fine per-curve resolution is invisible anyway, so we scale it down.
_MAX_TOTAL_POINTS = 2_000_000


def _adaptive_resolution(n_curves: int, hi_res: int = 10000, lo_res: int = 800) -> int:
    """Pick a per-curve sample count that keeps total points under the cap."""
    if n_curves <= 0:
        return hi_res
    budget = max(lo_res, _MAX_TOTAL_POINTS // n_curves)
    return min(hi_res, budget)


def draw_spline_graphs(
    fig,
    data: RamanDataset,
    layer_choice: str = "all",
    specific_layer: int = 1,
    x_min: float | None = None,
    x_max: float | None = None,
):
    """Overlay every spectrum's spline curve, per layer or for one layer.

    Per-curve sample resolution is reduced automatically as the number of curves
    grows, so rendering thousands of overlapping spectra stays responsive instead
    of spiking the CPU. Visually identical when curves overlap heavily.
    """
    if x_min is None:
        x_min = data.x_min + 10
    if x_max is None:
        x_max = data.x_max - 50

    fig.clear()
    panels = _layers_to_draw(data, layer_choice, specific_layer)
    single = layer_choice == "specific" or data.n_layers == 1
    axes = fig.subplots(1, len(panels), squeeze=False)[0]

    for ax, (_, layer_index) in zip(axes, panels):
        _style_spectrum_axis(ax)
        splines = data.splines_for_layer(layer_index)
        res = _adaptive_resolution(len(splines))
        sample_x = np.linspace(x_min, x_max, res)
        width = 0.3 if single else 0.1
        for spline in splines:
            ax.plot(sample_x, spline(sample_x), linewidth=width)
    fig.tight_layout()


# --------------------------------------------------------------------------- #
# Diamonds (rotated/sheared threshold map)
# --------------------------------------------------------------------------- #
def draw_diamonds(
    fig,
    data: RamanDataset,
    start: float,
    end: float,
    threshold: float,
):
    """Rotated, vertically-compressed binary map (the 'diamond' projection)."""
    result = data.integrate(start, end, normalize=False)
    lo, hi = float(np.min(result)), float(np.max(result))
    if threshold < lo or threshold > hi:
        raise ValueError("Threshold value is outside the integrated-value range.")

    cmap = ListedColormap(["black", "red"])
    norm = BoundaryNorm([lo, threshold, hi], cmap.N)
    transform = Affine2D().rotate(-np.pi / 4).scale(1, 0.3)
    width = data.dims[1]

    fig.clear()
    axes = fig.subplots(data.n_layers, 1, squeeze=False)[:, 0]
    for ax, layer in zip(axes, result):
        ax.imshow(
            layer, transform=transform + ax.transData,
            interpolation="gaussian", cmap=cmap, norm=norm,
        )
        ax.axis("off")
        ax.set_xlim(-0.7 * width / 5, 7.8 * width / 5)
        ax.set_ylim(-1.06 * width / 5, 1.1 * width / 5)
    fig.tight_layout(pad=0)


# --------------------------------------------------------------------------- #
# Intensity-group spline plots (one figure per bin) and histogram
# --------------------------------------------------------------------------- #
def draw_intensity_group(
    fig,
    data: RamanDataset,
    lo: float,
    hi: float,
    x_min: float,
    x_max: float,
    overview: bool = False,
    overview_num: int = 25,
):
    """Draw the splines whose peak height falls in [lo, hi] into one figure."""
    splines = data.splines_in_intensity_range(lo, hi)

    if overview and len(splines) > overview_num:
        idx = random.sample(range(len(splines)), overview_num)
        splines = splines[idx]

    res = _adaptive_resolution(len(splines), hi_res=5000)
    sample_x = np.linspace(x_min, x_max, res)
    fig.clear()
    ax = fig.add_subplot(111)
    ax.set_title(f"{len(splines)} curves")
    _style_spectrum_axis(ax)
    for spline in splines:
        ax.plot(sample_x, spline(sample_x), linewidth=0.5, alpha=0.7)


def draw_histogram(
    fig,
    data: RamanDataset,
    start: float,
    end: float,
    bins: int,
    color: str,
):
    """Histogram of every spectrum's integrated value."""
    values = data.integrate(start, end, normalize=False).flatten()
    fig.clear()
    ax = fig.add_subplot(111)
    ax.hist(values, bins=bins, color=color, edgecolor="black", alpha=0.7)
    ax.set_xlabel("Value")
    ax.set_ylabel("Frequency")


# --------------------------------------------------------------------------- #
# Peak-count spatial map
# --------------------------------------------------------------------------- #
def draw_peak_map(
    fig,
    data: RamanDataset,
    min_height: float | None,
    min_prominence: float | None,
    aspect_ratio: float,
    x_min: float | None = None,
    x_max: float | None = None,
):
    """Spatial map of how many peaks each spectrum contains.

    Uses a discrete integer colormap so each distinct peak count gets its own
    colour, with a colorbar tick per count.
    """
    counts = data.count_peaks(min_height, min_prominence, x_min, x_max)
    max_count = int(np.max(counts)) if counts.size else 0

    fig.clear()
    axes = fig.subplots(1, data.n_layers, squeeze=False)[0]
    for ax, layer in zip(axes, counts):
        # Discrete normalization: one colour band per integer count 0..max_count.
        im = ax.imshow(
            layer,
            origin="lower",
            aspect=1 / aspect_ratio,
            cmap="viridis",
            vmin=0,
            vmax=max(max_count, 1),
            interpolation="nearest",  # do NOT smooth integer counts
        )
        ax.axis("off")
        cbar = fig.colorbar(im, ax=ax, orientation="vertical",
                            fraction=0.02, pad=0.04)
        if max_count <= 12:  # readable tick per count only when not too many
            cbar.set_ticks(range(max_count + 1))
        cbar.set_label("peaks per spectrum")
    fig.tight_layout()