"""Base class shared by every visualization mode panel."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..widgets import FigurePanel


class ModePanel(ttk.Frame):
    """A self-contained screen for one visualization mode.

    Subclasses implement :meth:`build` to lay out their controls and call
    :meth:`add_figure` to attach a plot area. The shared :attr:`data` reference
    is the loaded :class:`~raman_visualizer.core.RamanDataset` (or ``None``).
    """

    title = "Mode"

    def __init__(self, parent, get_data):
        super().__init__(parent)
        self._get_data = get_data
        self.figure_panel: FigurePanel | None = None

        ttk.Label(self, text=self.title, font=("Arial", 16, "bold")).pack(pady=10)
        self.controls = ttk.LabelFrame(self, text="Parameters")
        self.controls.pack(pady=10, padx=20, fill=tk.X)
        self.build()

    @property
    def data(self):
        return self._get_data()

    # --- helpers for subclasses ---------------------------------------------
    def add_figure(self, figsize=(10, 6), placeholder="Set parameters, then run."):
        self.figure_panel = FigurePanel(self, figsize=figsize)
        self.figure_panel.pack(fill=tk.BOTH, expand=True, pady=10)
        self.figure_panel.show_placeholder(placeholder)
        return self.figure_panel

    def require_data(self) -> bool:
        if self.data is None:
            messagebox.showwarning("Warning", "Please load data first!")
            return False
        return True

    def report_error(self, exc: Exception) -> None:
        messagebox.showerror("Error", str(exc))

    # --- to be overridden ----------------------------------------------------
    def build(self) -> None:  # pragma: no cover - overridden
        raise NotImplementedError