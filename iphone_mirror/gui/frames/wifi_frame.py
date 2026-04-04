"""WiFi (AirPlay) mode options panel."""

import tkinter as tk
from tkinter import ttk

from iphone_mirror.config import AIRPLAY_DEFAULT_NAME, DEFAULT_FPS
from iphone_mirror.gui.constants import PAD_X, PAD_Y


_RESOLUTION_PRESETS = ["1920x1080", "1280x720", "2560x1440", "3840x2160"]


class WiFiFrame(ttk.LabelFrame):
    """All WiFi-mode configurable options."""

    def __init__(self, parent: tk.Widget, **kwargs: object) -> None:
        super().__init__(parent, text="WiFi Mode Options (AirPlay)", **kwargs)

        row = 0

        # AirPlay name
        ttk.Label(self, text="AirPlay name:").grid(row=row, column=0, sticky="w", padx=(PAD_X, 2), pady=PAD_Y)
        self._name_var = tk.StringVar(value=AIRPLAY_DEFAULT_NAME)
        ttk.Entry(self, textvariable=self._name_var, width=20).grid(row=row, column=1, sticky="w", pady=PAD_Y)
        row += 1

        # Resolution
        ttk.Label(self, text="Resolution:").grid(row=row, column=0, sticky="w", padx=(PAD_X, 2), pady=PAD_Y)
        self._resolution_var = tk.StringVar(value="1920x1080")
        combo = ttk.Combobox(self, textvariable=self._resolution_var, values=_RESOLUTION_PRESETS, width=14)
        combo.grid(row=row, column=1, sticky="w", pady=PAD_Y)
        row += 1

        # FPS
        ttk.Label(self, text="FPS:").grid(row=row, column=0, sticky="w", padx=(PAD_X, 2), pady=PAD_Y)
        self._fps_var = tk.IntVar(value=DEFAULT_FPS)
        fps_frame = ttk.Frame(self)
        fps_frame.grid(row=row, column=1, sticky="w", pady=PAD_Y)
        ttk.Entry(fps_frame, textvariable=self._fps_var, width=6).pack(side="left")
        ttk.Label(fps_frame, text="fps").pack(side="left", padx=(4, 0))
        row += 1

        # Jitter buffer
        ttk.Label(self, text="Jitter buffer:").grid(row=row, column=0, sticky="w", padx=(PAD_X, 2), pady=PAD_Y)
        self._buffer_var = tk.IntVar(value=3000)
        buf_frame = ttk.Frame(self)
        buf_frame.grid(row=row, column=1, sticky="w", pady=PAD_Y)
        self._buffer_scale = ttk.Scale(
            buf_frame, from_=500, to=10000, orient="horizontal",
            variable=self._buffer_var, length=200,
            command=self._on_buffer_change,
        )
        self._buffer_scale.pack(side="left")
        self._buffer_label = ttk.Label(buf_frame, text="3000 ms")
        self._buffer_label.pack(side="left", padx=(8, 0))
        row += 1

        # Hint
        ttk.Label(
            self,
            text="iPhone: Control Center -> Screen Mirroring -> select the name above",
            foreground="gray",
        ).grid(row=row, column=0, columnspan=2, sticky="w", padx=PAD_X, pady=(2, 6))

    def _on_buffer_change(self, _value: str) -> None:
        ms = self._buffer_var.get()
        self._buffer_label.configure(text=f"{ms} ms")

    def get_config(self) -> dict:
        return {
            "name": self._name_var.get(),
            "fps": self._fps_var.get(),
            "resolution": self._resolution_var.get(),
            "buffer_ms": self._buffer_var.get(),
        }

    def set_config(self, settings: object) -> None:
        """Populate from a Settings object."""
        self._name_var.set(getattr(settings, "wifi_name", AIRPLAY_DEFAULT_NAME))
        self._fps_var.set(getattr(settings, "wifi_fps", DEFAULT_FPS))
        self._resolution_var.set(getattr(settings, "wifi_resolution", "1920x1080"))
        self._buffer_var.set(getattr(settings, "wifi_buffer_ms", 3000))
        self._on_buffer_change("")

    def set_controls_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for child in self.winfo_children():
            try:
                child.configure(state=state)
            except tk.TclError:
                pass
            if isinstance(child, ttk.Frame):
                for grandchild in child.winfo_children():
                    try:
                        grandchild.configure(state=state)
                    except tk.TclError:
                        pass
