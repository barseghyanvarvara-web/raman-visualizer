"""
Core data model for Raman spectroscopy visualization.

This module is deliberately free of any GUI (Tkinter) or plotting (matplotlib)
code. It handles loading a spectra file, fitting one cubic spline per spectrum,
and computing baseline-corrected integrated peak areas. All heavy numerical work
lives here, and the expensive integration step is cached.

Data model
----------
A dataset is a 3-D grid of spectra with dimensions ``(a1, a2, a3)``:
    a1 = number of layers (depth / z slices)
    a2 = width  of each layer's spatial map
    a3 = height of each layer's spatial map
giving ``n_spectra = a1 * a2 * a3`` individual spectra, each sharing a common
wavenumber axis ``x``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import find_peaks


class DataFormatError(Exception):
    """Raised when a file's contents do not match the requested dimensions."""


# Number of leading points used to estimate each spectrum's peak height.
# (Historically hard-coded as 3500; named here so it is discoverable.)
PEAK_HEIGHT_SAMPLE_POINTS = 3500


@dataclass
class RamanDataset:
    """Holds loaded spectra and provides cached integration.

    Attributes
    ----------
    dims : tuple[int, int, int]
        The (a1, a2, a3) layer/width/height grid dimensions.
    x : np.ndarray
        Shared wavenumber axis, shape (n_x,).
    y : np.ndarray
        Intensity matrix, shape (n_spectra, n_x).
    functions : np.ndarray
        Object array of CubicSpline callables, one per spectrum, length n_spectra.
    peak_heights : np.ndarray
        Per-spectrum max intensity over the first PEAK_HEIGHT_SAMPLE_POINTS, used
        for the intensity-statistics grouping. Shape (n_spectra,).
    source_path : str | None
        Path the data was loaded from, for display purposes.
    """

    dims: tuple[int, int, int]
    x: np.ndarray
    y: np.ndarray
    functions: np.ndarray
    peak_heights: np.ndarray
    source_path: str | None = None

    # Cache of integration results keyed by (start, end, normalized).
    _integral_cache: dict = field(default_factory=dict, repr=False, compare=False)

    # Cache of peak-count results keyed by (height, prominence, x_min, x_max).
    _peak_cache: dict = field(default_factory=dict, repr=False, compare=False)

    # ----- convenience properties -------------------------------------------
    @property
    def n_layers(self) -> int:
        return self.dims[0]

    @property
    def n_spectra(self) -> int:
        return self.dims[0] * self.dims[1] * self.dims[2]

    @property
    def x_min(self) -> float:
        return float(np.min(self.x))

    @property
    def x_max(self) -> float:
        return float(np.max(self.x))

    # ----- construction ------------------------------------------------------
    @classmethod
    def from_file(cls, file_path: str, dims: tuple[int, int, int]) -> "RamanDataset":
        """Load a dataset from a whitespace/comma/tab-separated numeric file.

        The file is expected to contain ``n_x`` rows, each row holding one shared
        wavenumber value followed by ``n_spectra`` intensity values (one per
        spectrum). Delimiters may be spaces, tabs, commas, or newlines in any mix.

        Raises
        ------
        DataFormatError
            If the file is empty, contains non-numeric tokens, or its token count
            is incompatible with the requested dimensions.
        """
        a1, a2, a3 = (int(d) for d in dims)
        if a1 < 1 or a2 < 1 or a3 < 1:
            raise DataFormatError("All dimensions must be >= 1.")

        n_spectra = a1 * a2 * a3
        stride = n_spectra + 1  # one shared-x column per row + one value per spectrum

        with open(file_path, "r") as f:
            raw = f.read()

        tokens = raw.replace("\n", " ").replace(",", " ").replace("\t", " ").split()
        if not tokens:
            raise DataFormatError("File is empty or contains no numeric data.")

        try:
            values = np.asarray(tokens, dtype=float)
        except ValueError as exc:
            raise DataFormatError(
                "File contains a value that could not be read as a number. "
                "Check that the file is a numeric export and not a header/metadata file."
            ) from exc

        if values.size % stride != 0:
            n_x_guess = values.size / stride
            raise DataFormatError(
                f"File has {values.size} numbers, which is not a whole number of "
                f"rows for dimensions {a1}x{a2}x{a3} (expected a multiple of "
                f"{stride}, got {n_x_guess:.2f} rows). The dimensions probably do "
                f"not match this file."
            )

        n_x = values.size // stride
        grid = values.reshape(n_x, stride)

        x = grid[:, 0].copy()
        y = grid[:, 1:].T.copy()  # shape (n_spectra, n_x)

        sample = min(PEAK_HEIGHT_SAMPLE_POINTS, n_x)
        peak_heights = y[:, :sample].max(axis=1)

        functions = np.empty(n_spectra, dtype=object)
        for i in range(n_spectra):
            functions[i] = CubicSpline(x, y[i])

        return cls(
            dims=(a1, a2, a3),
            x=x,
            y=y,
            functions=functions,
            peak_heights=peak_heights,
            source_path=file_path,
        )

    # ----- integration -------------------------------------------------------
    def integrate(self, start: float, end: float, normalize: bool = True) -> np.ndarray:
        """Baseline-corrected integrated area for every spectrum.

        For each spectrum the spline is integrated over ``[start, end]`` and the
        area of the straight line connecting the spline's endpoints over the same
        window is subtracted (a simple linear baseline correction).

        Parameters
        ----------
        start, end : float
            Integration limits in wavenumber units.
        normalize : bool
            If True, each layer is independently scaled so its maximum is 1.

        Returns
        -------
        np.ndarray
            Shape ``(a1, a2, a3)``. For multi-layer data the spatial axis is
            flipped (axis 1) to match the original display orientation.

        Notes
        -----
        Results are cached per ``(start, end, normalize)``. Because spline shapes
        never change after load, repeated calls (e.g. redrawing a heatmap or
        nudging a threshold) are effectively free after the first computation.
        """
        key = (float(start), float(end), bool(normalize))
        cached = self._integral_cache.get(key)
        if cached is not None:
            return cached

        # Compute the *unnormalized* areas once and cache them too, since the
        # normalized and intensity-threshold paths both need the raw values.
        raw_key = (float(start), float(end), False)
        raw = self._integral_cache.get(raw_key)
        if raw is None:
            areas = np.empty(self.n_spectra, dtype=float)
            for i, spline in enumerate(self.functions):
                baseline = CubicSpline(
                    [start, end], [spline(start), spline(end)]
                ).integrate(start, end)
                areas[i] = spline.integrate(start, end) - baseline
            raw = areas.reshape(self.dims)
            if self.n_layers > 1:
                raw = np.flip(raw, 1)
            self._integral_cache[raw_key] = raw

        if not normalize:
            return raw

        result = raw.copy()
        for layer in range(self.n_layers):
            layer_max = np.max(result[layer])
            if layer_max != 0:
                result[layer] = result[layer] / layer_max
            else:
                result[layer] = 0.0
        self._integral_cache[key] = result
        return result

    def clear_cache(self) -> None:
        """Drop all cached integration results (e.g. after loading new data)."""
        self._integral_cache.clear()
        self._peak_cache.clear()

    # ----- peak detection ----------------------------------------------------
    def count_peaks(
        self,
        min_height: float | None = None,
        min_prominence: float | None = None,
        x_min: float | None = None,
        x_max: float | None = None,
    ) -> np.ndarray:
        """Count detected peaks in each spectrum, as a spatial grid.

        Peaks are found on the raw measured intensities (not the spline, which can
        introduce spurious wiggles). A point counts as a peak only if it reaches
        ``min_height`` in absolute intensity *and* stands out from its surrounding
        baseline by at least ``min_prominence``.

        Parameters
        ----------
        min_height : float, optional
            Minimum absolute intensity a peak must reach. None disables the check.
        min_prominence : float, optional
            Minimum prominence (how far the peak rises above the local baseline).
            None disables the check. This is the main noise filter.
        x_min, x_max : float, optional
            Restrict counting to this wavenumber window. Defaults to the full range.

        Returns
        -------
        np.ndarray
            Integer peak counts, shape ``(a1, a2, a3)``. Multi-layer data has its
            spatial axis flipped (axis 1) to match the other map views.
        """
        key = (
            None if min_height is None else float(min_height),
            None if min_prominence is None else float(min_prominence),
            None if x_min is None else float(x_min),
            None if x_max is None else float(x_max),
        )
        cached = self._peak_cache.get(key)
        if cached is not None:
            return cached

        # Restrict to the requested wavenumber window.
        if x_min is None and x_max is None:
            window = slice(None)
        else:
            lo = self.x_min if x_min is None else x_min
            hi = self.x_max if x_max is None else x_max
            mask = (self.x >= lo) & (self.x <= hi)
            window = mask

        counts = np.empty(self.n_spectra, dtype=int)
        for i in range(self.n_spectra):
            signal = self.y[i][window]
            peaks, _ = find_peaks(
                signal, height=min_height, prominence=min_prominence
            )
            counts[i] = peaks.size

        result = counts.reshape(self.dims)
        if self.n_layers > 1:
            result = np.flip(result, 1)
        self._peak_cache[key] = result
        return result

    def detect_peaks_one(
        self,
        spectrum_index: int,
        min_height: float | None = None,
        min_prominence: float | None = None,
    ):
        """Return (x_positions, y_heights) of peaks in a single spectrum.

        Useful for inspecting/plotting one spectrum's peaks; not used by the map
        view but handy for debugging or a future per-spectrum overlay.
        """
        signal = self.y[spectrum_index]
        peaks, props = find_peaks(
            signal, height=min_height, prominence=min_prominence
        )
        return self.x[peaks], signal[peaks]

    # ----- intensity-group statistics ---------------------------------------
    def intensity_bins(
        self, intensity_min: float, intensity_max: float, num_intervals: int
    ) -> np.ndarray:
        """Return the bin edges used to group spectra by peak height."""
        lo = max(float(np.min(self.peak_heights)), intensity_min)
        hi = min(float(np.max(self.peak_heights)), intensity_max)
        return np.linspace(lo, hi, num_intervals + 1, endpoint=True)

    def intensity_group_counts(self, edges: np.ndarray) -> list[int]:
        """Count how many spectra fall in each peak-height bin defined by edges."""
        counts = []
        for i in range(len(edges) - 1):
            in_bin = np.count_nonzero(
                (self.peak_heights >= edges[i]) & (self.peak_heights <= edges[i + 1])
            )
            counts.append(int(in_bin))
        return counts

    def splines_in_intensity_range(self, lo: float, hi: float) -> np.ndarray:
        """Return the spline objects whose peak height is within [lo, hi]."""
        mask = (self.peak_heights >= lo) & (self.peak_heights <= hi)
        return self.functions[mask]

    def splines_for_layer(self, layer_index: int) -> np.ndarray:
        """Return the splines belonging to a single layer (0-based index)."""
        per_layer = self.dims[1] * self.dims[2]
        start = layer_index * per_layer
        return self.functions[start : start + per_layer]