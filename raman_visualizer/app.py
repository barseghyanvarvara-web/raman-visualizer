"""Main application window."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import matplotlib
import matplotlib.pyplot as plt

from .core import DataFormatError, RamanDataset
from .modes.panels import ALL_MODES
from .widgets import labeled_entry

matplotlib.use("TkAgg")


class DataVisualizerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.dataset: RamanDataset | None = None
        self.dims_default = (1, 50, 50)
        self.active_panel = None  # currently displayed mode panel (for saving)

        root.title("Raman Data Visualizer")
        root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self._maximize()

        self._build_menu()
        self.content = ttk.Frame(root)
        self.content.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.show_welcome()

    # ----- window / shutdown -------------------------------------------------
    def _maximize(self):
        try:
            self.root.state("zoomed")  # Windows
        except tk.TclError:
            try:
                self.root.attributes("-zoomed", True)  # some Linux WMs
            except tk.TclError:
                self.root.geometry("1200x800")

    def on_closing(self):
        try:
            plt.close("all")
        finally:
            self.root.destroy()

    # ----- menu --------------------------------------------------------------
    def _build_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        modes = tk.Menu(menubar, tearoff=0)
        modes.add_command(label="Load Data", command=self.show_load_data)
        modes.add_separator()
        for mode_cls in ALL_MODES:
            modes.add_command(
                label=mode_cls.title,
                command=lambda c=mode_cls: self.show_mode(c),
            )
        menubar.add_cascade(label="Modes", menu=modes)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Save Plot As...", command=self.save_plot)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        menubar.add_cascade(label="File", menu=file_menu)

    # ----- screen switching --------------------------------------------------
    def _clear(self):
        self.active_panel = None
        for w in self.content.winfo_children():
            w.destroy()

    def show_welcome(self):
        self._clear()
        tk.Label(
            self.content,
            text="Welcome to the Raman Data Visualizer!\n\n"
                 "Select 'Load Data' from the Modes menu to begin.",
            font=("Arial", 14),
        ).pack(expand=True)

    def show_mode(self, mode_cls):
        if self.dataset is None:
            messagebox.showwarning("Warning", "Please load data first!")
            return
        self._clear()
        panel = mode_cls(self.content, get_data=lambda: self.dataset)
        panel.pack(fill=tk.BOTH, expand=True)
        self.active_panel = panel

    # ----- data loading ------------------------------------------------------
    def show_load_data(self):
        self._clear()
        ttk.Label(self.content, text="Load Data",
                  font=("Arial", 16, "bold")).pack(pady=10)
        ttk.Button(self.content, text="Select Data File",
                   command=self.load_file).pack(pady=10)

        dims = ttk.LabelFrame(self.content, text="Data Dimensions")
        dims.pack(pady=10, padx=20, fill=tk.X)
        self.a1 = labeled_entry(dims, "a1 (layers):", self.dims_default[0], 0, 0)
        self.a2 = labeled_entry(dims, "a2 (width):", self.dims_default[1], 0, 2)
        self.a3 = labeled_entry(dims, "a3 (height):", self.dims_default[2], 0, 4)

        self.info = tk.Text(self.content, height=15, width=90)
        self.info.pack(pady=10, fill=tk.BOTH, expand=True)

    def load_file(self):
        path = filedialog.askopenfilename(
            title="Select Data File",
            filetypes=[("DPT files", "*.dpt"), ("Text files", "*.txt"),
                       ("All files", "*.*")],
        )
        if not path:
            return
        try:
            dims = (int(self.a1.get()), int(self.a2.get()), int(self.a3.get()))
        except ValueError:
            messagebox.showerror("Error", "Dimensions must be whole numbers.")
            return
        try:
            self.dataset = RamanDataset.from_file(path, dims)
        except DataFormatError as exc:
            messagebox.showerror("Could not load file", str(exc))
            return
        except Exception as exc:  # noqa: BLE001 - surface anything unexpected
            messagebox.showerror("Error", f"Failed to load file:\n{exc}")
            return

        ds = self.dataset
        import numpy as np
        self.info.delete("1.0", tk.END)
        self.info.insert(tk.END,
            f"=== File Information ===\n"
            f"File: {ds.source_path}\n"
            f"Dimensions: a1={ds.dims[0]}, a2={ds.dims[1]}, a3={ds.dims[2]}\n"
            f"Number of X points: {len(ds.x)}\n"
            f"Number of curves: {ds.n_spectra}\n"
            f"X range: {ds.x_min} to {ds.x_max}\n"
            f"Peak-height range: {np.min(ds.peak_heights):.4f} "
            f"to {np.max(ds.peak_heights):.4f}\n")
        messagebox.showinfo("Success", f"Data loaded from:\n{path}")

    # ----- saving ------------------------------------------------------------
    def save_plot(self):
        panel = self.active_panel
        if panel is None or panel.figure_panel is None:
            messagebox.showwarning("Warning", "No active plot to save!")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"),
                       ("PDF", "*.pdf"), ("All files", "*.*")],
            title="Save Plot As...",
        )
        if not path:
            return
        try:
            panel.figure_panel.figure.savefig(path, dpi=300, bbox_inches="tight")
            messagebox.showinfo("Success", f"Plot saved to:\n{path}")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to save plot:\n{exc}")


def main():
    root = tk.Tk()
    DataVisualizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()