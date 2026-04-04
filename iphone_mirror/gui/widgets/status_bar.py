"""Status bar widget with status label and FPS counter."""

import tkinter as tk
from tkinter import ttk

from iphone_mirror.gui.constants import STATUS_IDLE


class StatusBar(ttk.Frame):
    """Bottom bar showing running status and FPS."""

    def __init__(self, parent: tk.Widget, **kwargs: object) -> None:
        super().__init__(parent, **kwargs)

        self._status_var = tk.StringVar(value=STATUS_IDLE)
        self._fps_var = tk.StringVar(value="FPS: --")

        status_label = ttk.Label(self, textvariable=self._status_var, anchor="w")
        fps_label = ttk.Label(self, textvariable=self._fps_var, anchor="e")

        status_label.pack(side="left", padx=8)
        ttk.Separator(self, orient="vertical").pack(side="left", fill="y", pady=2)
        fps_label.pack(side="right", padx=8)

    def set_status(self, status: str) -> None:
        self._status_var.set(f"Status: {status}")

    def set_fps(self, fps: float | None) -> None:
        if fps is None:
            self._fps_var.set("FPS: N/A")
        else:
            self._fps_var.set(f"FPS: {fps:.1f}")

    def reset(self) -> None:
        self._status_var.set(f"Status: {STATUS_IDLE}")
        self._fps_var.set("FPS: --")
