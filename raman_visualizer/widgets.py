"""Small reusable Tkinter building blocks shared across modes."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class FigurePanel(ttk.Frame):
    """A matplotlib Figure embedded in a Tk frame, with lifecycle helpers.

    Owns exactly one Figure + canvas. Modes draw into ``self.figure`` via the
    plotting layer and then call :meth:`refresh`.
    """

    def __init__(self, parent, figsize=(10, 6)):
        super().__init__(parent)
        self.figure = plt.figure(figsize=figsize)
        self.canvas = FigureCanvasTkAgg(self.figure, self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def show_placeholder(self, text: str) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_title(text)
        ax.axis("off")
        self.refresh()

    def refresh(self) -> None:
        self.canvas.draw()

    def destroy(self) -> None:  # ensure the figure is freed with the widget
        plt.close(self.figure)
        super().destroy()


def labeled_entry(parent, label, default, row, col, width=10):
    """Place a label + entry on a grid and return the bound StringVar."""
    ttk.Label(parent, text=label).grid(row=row, column=col, sticky=tk.W, padx=5, pady=5)
    var = tk.StringVar(value=str(default))
    ttk.Entry(parent, textvariable=var, width=width).grid(
        row=row, column=col + 1, padx=5, pady=5
    )
    return var