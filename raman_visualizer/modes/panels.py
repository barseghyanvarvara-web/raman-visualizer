"""Concrete visualization mode panels.

Each class is a self-contained screen. They read parameters from their own
widgets, call into the plotting layer, and render into a FigurePanel. None of
them contain numerical or file logic -- that all lives in ``core`` and
``plotting``.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import plotting as P
from ..widgets import FigurePanel, labeled_entry
from .base import ModePanel


# --------------------------------------------------------------------------- #
class HeatmapMode(ModePanel):
    title = "Interpolation + Heatmap"

    def build(self):
        c = self.controls
        self.start = labeled_entry(c, "Start (cm⁻¹):", 50, 0, 0)
        self.end = labeled_entry(c, "End (cm⁻¹):", 3600, 0, 2)
        self.aspect = labeled_entry(c, "X/Y Ratio:", 2.1, 0, 4)

        ttk.Label(c, text="Layer:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.layer_choice = tk.StringVar(value="all")
        ttk.Radiobutton(c, text="All Layers", variable=self.layer_choice,
                        value="all").grid(row=1, column=1, sticky=tk.W)
        ttk.Radiobutton(c, text="Specific", variable=self.layer_choice,
                        value="specific").grid(row=1, column=2, sticky=tk.W)
        self.specific = labeled_entry(c, "Layer #:", 1, 1, 3, width=5)

        self.clip = tk.BooleanVar(value=False)
        ttk.Checkbutton(c, text="Replace negatives with 0", variable=self.clip).grid(
            row=2, column=0, columnspan=3, sticky=tk.W, padx=5, pady=5)
        ttk.Button(c, text="Process and Show", command=self.run).grid(
            row=2, column=4, columnspan=2, pady=10)

        self.add_figure()

    def run(self):
        if not self.require_data():
            return
        try:
            P.draw_heatmap(
                self.figure_panel.figure, self.data,
                float(self.start.get()), float(self.end.get()),
                float(self.aspect.get()), self.layer_choice.get(),
                int(self.specific.get()), self.clip.get(),
            )
            self.figure_panel.refresh()
        except Exception as exc:
            self.report_error(exc)


# --------------------------------------------------------------------------- #
class RedCapMode(ModePanel):
    title = "Red Cap"

    def build(self):
        c = self.controls
        self.start = labeled_entry(c, "Start (cm⁻¹):", 50, 0, 0)
        self.end = labeled_entry(c, "End (cm⁻¹):", 3600, 0, 2)
        self.info = ttk.Label(c, text="Min: -, Max: -")
        self.info.grid(row=0, column=4, sticky=tk.W, padx=5, pady=5)
        ttk.Button(c, text="Update", command=self.update_info).grid(row=0, column=5, padx=5)

        ttk.Label(c, text="Threshold Method:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.method = tk.StringVar(value="percent")
        ttk.Radiobutton(c, text="Percent", variable=self.method,
                        value="percent").grid(row=1, column=1, sticky=tk.W)
        ttk.Radiobutton(c, text="Intensity", variable=self.method,
                        value="intensity").grid(row=1, column=2, sticky=tk.W)
        self.threshold = labeled_entry(c, "Threshold:", 50, 2, 0)
        self.aspect = labeled_entry(c, "X/Y Ratio:", 2.1, 2, 2)
        ttk.Button(c, text="Process and Show", command=self.run).grid(
            row=3, column=0, columnspan=4, pady=10)
        self.add_figure()

    def update_info(self):
        if not self.require_data():
            return
        try:
            import numpy as np
            res = self.data.integrate(float(self.start.get()), float(self.end.get()),
                                      normalize=False)
            self.info.config(text=f"Min: {np.min(res):.4f}, Max: {np.max(res):.4f}")
        except Exception as exc:
            self.info.config(text=f"Error: {str(exc)[:20]}")

    def run(self):
        if not self.require_data():
            return
        try:
            P.draw_red_cap(
                self.figure_panel.figure, self.data,
                float(self.start.get()), float(self.end.get()),
                float(self.aspect.get()), self.method.get(),
                float(self.threshold.get()),
            )
            self.figure_panel.refresh()
            self.update_info()
        except Exception as exc:
            self.report_error(exc)


# --------------------------------------------------------------------------- #
class SplineGraphsMode(ModePanel):
    title = "Spline Graphs"

    def build(self):
        c = self.controls
        ttk.Label(c, text="Layer:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.layer_choice = tk.StringVar(value="all")
        ttk.Radiobutton(c, text="All", variable=self.layer_choice,
                        value="all").grid(row=0, column=1, sticky=tk.W)
        ttk.Radiobutton(c, text="Specific", variable=self.layer_choice,
                        value="specific").grid(row=0, column=2, sticky=tk.W)
        self.specific = labeled_entry(c, "Layer #:", 1, 0, 3, width=5)

        ttk.Label(c, text="X Range:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.range_choice = tk.StringVar(value="full")
        ttk.Radiobutton(c, text="Full", variable=self.range_choice,
                        value="full").grid(row=1, column=1, sticky=tk.W)
        ttk.Radiobutton(c, text="Specific", variable=self.range_choice,
                        value="specific").grid(row=1, column=2, sticky=tk.W)
        self.x_min = labeled_entry(c, "From:", 50, 1, 3)
        self.x_max = labeled_entry(c, "To:", 3600, 1, 5)
        ttk.Button(c, text="Plot Graphs", command=self.run).grid(
            row=2, column=0, columnspan=7, pady=10)
        self.add_figure(figsize=(12, 6))

    def run(self):
        if not self.require_data():
            return
        try:
            if self.range_choice.get() == "full":
                xmin = xmax = None
            else:
                xmin, xmax = float(self.x_min.get()), float(self.x_max.get())
            P.draw_spline_graphs(
                self.figure_panel.figure, self.data,
                self.layer_choice.get(), int(self.specific.get()), xmin, xmax,
            )
            self.figure_panel.refresh()
        except Exception as exc:
            self.report_error(exc)


# --------------------------------------------------------------------------- #
class DiamondsMode(ModePanel):
    title = "Diamonds"

    def build(self):
        import numpy as np
        self._np = np
        c = self.controls
        self.start = labeled_entry(c, "Start (cm⁻¹):", 50, 0, 0)
        self.end = labeled_entry(c, "End (cm⁻¹):", 3600, 0, 2)
        ttk.Button(c, text="Update Range", command=self.update_range).grid(
            row=0, column=4, padx=5, pady=5)

        self.threshold_frame = ttk.LabelFrame(self, text="Threshold")
        self.threshold_var = tk.DoubleVar(value=0.0)
        self.value_label = None
        self._lo = self._hi = None

        self.plot_btn = ttk.Button(self, text="Plot Diamonds", command=self.run)
        self.add_figure(placeholder="Enter range and click 'Update Range'.")

    def update_range(self):
        if not self.require_data():
            return
        try:
            res = self.data.integrate(float(self.start.get()), float(self.end.get()),
                                      normalize=False)
            self._lo, self._hi = float(self._np.min(res)), float(self._np.max(res))

            for w in self.threshold_frame.winfo_children():
                w.destroy()
            self.threshold_frame.pack(after=self.controls, pady=10, padx=20, fill=tk.X)
            ttk.Label(self.threshold_frame,
                      text=f"Range: {self._lo:.4f} to {self._hi:.4f}").pack(pady=5)
            self.threshold_var.set((self._lo + self._hi) / 2)
            scale = ttk.Scale(self.threshold_frame, from_=self._lo, to=self._hi,
                              variable=self.threshold_var, orient=tk.HORIZONTAL, length=300)
            scale.pack(pady=5, padx=20, fill=tk.X)
            self.value_label = ttk.Label(
                self.threshold_frame, text=f"Current: {self.threshold_var.get():.4f}")
            self.value_label.pack(pady=5)
            scale.config(command=lambda v: self.value_label.config(
                text=f"Current: {float(v):.4f}"))
            self.plot_btn.pack(before=self.figure_panel, pady=10)
        except Exception as exc:
            self.report_error(exc)

    def run(self):
        if not self.require_data() or self._lo is None:
            return
        try:
            P.draw_diamonds(
                self.figure_panel.figure, self.data,
                float(self.start.get()), float(self.end.get()),
                self.threshold_var.get(),
            )
            self.figure_panel.refresh()
        except Exception as exc:
            self.report_error(exc)


# --------------------------------------------------------------------------- #
class HistogramMode(ModePanel):
    title = "Histogram of Integrated Values"

    def build(self):
        c = self.controls
        self.start = labeled_entry(c, "Start (cm⁻¹):", 50, 0, 0)
        self.end = labeled_entry(c, "End (cm⁻¹):", 3600, 0, 2)
        self.bins = labeled_entry(c, "Bins:", 50, 1, 0)
        ttk.Label(c, text="Color:").grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        self.color = tk.StringVar(value="blue")
        ttk.Combobox(c, textvariable=self.color, width=10,
                     values=["blue", "red", "green", "cyan", "magenta",
                             "yellow", "black", "gray"]).grid(row=1, column=3, padx=5, pady=5)
        ttk.Button(c, text="Plot Histogram", command=self.run).grid(
            row=2, column=0, columnspan=4, pady=10)
        self.add_figure()

    def run(self):
        if not self.require_data():
            return
        try:
            P.draw_histogram(
                self.figure_panel.figure, self.data,
                float(self.start.get()), float(self.end.get()),
                int(self.bins.get()), self.color.get(),
            )
            self.figure_panel.refresh()
        except Exception as exc:
            self.report_error(exc)


# --------------------------------------------------------------------------- #
class IntensityStatsMode(ModePanel):
    title = "Intensity Statistics"

    def build(self):
        c = self.controls
        self.x_min = labeled_entry(c, "X From:", 50, 0, 0)
        self.x_max = labeled_entry(c, "X To:", 3600, 0, 2)
        self.i_min = labeled_entry(c, "Intensity From:", 0, 1, 0)
        self.i_max = labeled_entry(c, "Intensity To:", 10000000, 1, 2)
        self.intervals = labeled_entry(c, "Intervals:", 5, 2, 0, width=6)

        ttk.Label(c, text="Mode:").grid(row=2, column=2, sticky=tk.W, padx=5, pady=5)
        self.mode = tk.StringVar(value="stats")
        ttk.Radiobutton(c, text="Statistics", variable=self.mode,
                        value="stats").grid(row=2, column=3, sticky=tk.W)
        ttk.Radiobutton(c, text="Graphs", variable=self.mode,
                        value="plots").grid(row=2, column=4, sticky=tk.W)

        self.overview = tk.BooleanVar(value=False)
        ttk.Checkbutton(c, text="Overview (random curves)",
                        variable=self.overview).grid(row=3, column=0, columnspan=2, sticky=tk.W)
        self.overview_num = labeled_entry(c, "Overview #:", 25, 3, 2)
        ttk.Button(c, text="Perform Analysis", command=self.run).grid(
            row=4, column=0, columnspan=5, pady=10)

        # Results area: text (stats) and a scrollable plot region (graphs).
        self.text = tk.Text(self, height=12)
        self.scroll_host = ttk.Frame(self)
        self.plot_figures: list[FigurePanel] = []

    def _show_text(self):
        self.scroll_host.pack_forget()
        self.text.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    def _show_plots(self):
        self.text.pack_forget()
        for fp in self.plot_figures:
            fp.destroy()
        self.plot_figures.clear()
        for w in self.scroll_host.winfo_children():
            w.destroy()
        self.scroll_host.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    def run(self):
        if not self.require_data():
            return
        try:
            xmin, xmax = float(self.x_min.get()), float(self.x_max.get())
            imin, imax = float(self.i_min.get()), float(self.i_max.get())
            n = int(self.intervals.get())
            edges = self.data.intensity_bins(imin, imax, n)

            if self.mode.get() == "stats":
                self._show_text()
                counts = self.data.intensity_group_counts(edges)
                lines = ["=== Intensity Statistics ===",
                         f"{'Interval':<28}Curves", "-" * 36]
                for i, ct in enumerate(counts):
                    lines.append(f"[{edges[i]:.2f} - {edges[i+1]:.2f}]{'':<6}{ct}")
                self.text.delete("1.0", tk.END)
                self.text.insert(tk.END, "\n".join(lines))
            else:
                self._show_plots()
                canvas = tk.Canvas(self.scroll_host, highlightthickness=0)
                bar = ttk.Scrollbar(self.scroll_host, orient=tk.VERTICAL,
                                    command=canvas.yview)
                canvas.configure(yscrollcommand=bar.set)
                bar.pack(side=tk.RIGHT, fill=tk.Y)
                canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                inner = ttk.Frame(canvas)
                win = canvas.create_window((0, 0), window=inner, anchor="nw")
                inner.bind("<Configure>",
                           lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
                canvas.bind("<Configure>",
                            lambda e: canvas.itemconfig(win, width=e.width))

                for j in range(n):
                    frame = ttk.LabelFrame(
                        inner, text=f"[{edges[j]:.2f} - {edges[j+1]:.2f}]")
                    frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)
                    fp = FigurePanel(frame, figsize=(12, 6))
                    fp.pack(fill=tk.BOTH, expand=True)
                    P.draw_intensity_group(
                        fp.figure, self.data, edges[j], edges[j + 1],
                        xmin, xmax, self.overview.get(), int(self.overview_num.get()))
                    fp.refresh()
                    self.plot_figures.append(fp)
        except Exception as exc:
            self.report_error(exc)


# --------------------------------------------------------------------------- #
class PeakDetectionMode(ModePanel):
    title = "Peak Detection Map"

    def build(self):
        c = self.controls
        self.min_height = labeled_entry(c, "Min height:", 50, 0, 0)
        self.min_prominence = labeled_entry(c, "Min prominence:", 30, 0, 2)
        self.aspect = labeled_entry(c, "X/Y Ratio:", 2.1, 0, 4)

        ttk.Label(c, text="X Range:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.range_choice = tk.StringVar(value="full")
        ttk.Radiobutton(c, text="Full", variable=self.range_choice,
                        value="full").grid(row=1, column=1, sticky=tk.W)
        ttk.Radiobutton(c, text="Specific", variable=self.range_choice,
                        value="specific").grid(row=1, column=2, sticky=tk.W)
        self.x_min = labeled_entry(c, "From:", 50, 2, 0)
        self.x_max = labeled_entry(c, "To:", 3600, 2, 2)

        ttk.Button(c, text="Detect and Show", command=self.run).grid(
            row=3, column=0, columnspan=4, pady=10)
        self.add_figure(placeholder="Set height & prominence, then detect.")

    @staticmethod
    def _optional_float(value):
        """Empty field -> None (disables that filter); otherwise parse float."""
        value = value.strip()
        return float(value) if value else None

    def run(self):
        if not self.require_data():
            return
        try:
            if self.range_choice.get() == "full":
                xmin = xmax = None
            else:
                xmin, xmax = float(self.x_min.get()), float(self.x_max.get())
            P.draw_peak_map(
                self.figure_panel.figure, self.data,
                self._optional_float(self.min_height.get()),
                self._optional_float(self.min_prominence.get()),
                float(self.aspect.get()), xmin, xmax,
            )
            self.figure_panel.refresh()
        except Exception as exc:
            self.report_error(exc)


# Ordered registry used to build the menu.
ALL_MODES = [
    HeatmapMode,
    RedCapMode,
    SplineGraphsMode,
    DiamondsMode,
    PeakDetectionMode,
    IntensityStatsMode,
    HistogramMode,
]