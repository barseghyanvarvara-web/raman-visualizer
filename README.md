# Raman Data Visualizer

A desktop app for exploring Raman spectroscopy datasets. It loads a raw numeric
export, fits a cubic spline to every spectrum, and renders spatial and
statistical views of baseline-corrected peak intensity.

## Features

- **Heatmap** — thermal map of integrated intensity per point.
- **Red Cap** — two-colour threshold map.
- **Spline Graphs** — overlays every spectrum's fitted curve.
- **Diamonds** — rotated binary projection of the map.
- **Peak Detection Map** — counts peaks per spectrum (height + prominence filters), shown as a spatial map.
- **Intensity Statistics** — groups spectra by peak height.
- **Histogram** — distribution of integrated values.

## Run from source

Run from the project root (the folder with `main.py`).

## Build a standalone .exe
The result is `dist/RamanVisualizer.exe` — runs with no Python install needed.

## Data format

A text file of numbers (space/tab/comma/newline separated): one row per
wavenumber, each row being the wavenumber value followed by one intensity per
spectrum. On the Load Data screen, set the grid dimensions a1 (layers),
a2 (width), a3 (height); total spectra = a1 × a2 × a3.

## License

MIT — see [LICENSE](LICENSE).