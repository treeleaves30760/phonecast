"""USB mode options panel."""

import tkinter as tk
from tkinter import ttk

from iphone_mirror.config import DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH, OBS_STREAM_PORT
from iphone_mirror.gui.constants import PAD_X, PAD_Y
from iphone_mirror.gui.widgets.device_picker import DevicePicker


class USBFrame(ttk.LabelFrame):
    """All USB-mode configurable options."""

    def __init__(self, parent: tk.Widget, **kwargs: object) -> None:
        super().__init__(parent, text="USB Mode Options", **kwargs)

        row = 0

        # Device picker
        self.device_picker = DevicePicker(self)
        self.device_picker.grid(row=row, column=0, columnspan=4, sticky="w", padx=PAD_X, pady=PAD_Y)
        row += 1

        # Resolution
        ttk.Label(self, text="Resolution:").grid(row=row, column=0, sticky="w", padx=(PAD_X, 2), pady=PAD_Y)
        self._width_var = tk.IntVar(value=DEFAULT_WIDTH)
        self._height_var = tk.IntVar(value=DEFAULT_HEIGHT)
        w_entry = ttk.Entry(self, textvariable=self._width_var, width=6)
        w_entry.grid(row=row, column=1, sticky="w", pady=PAD_Y)
        ttk.Label(self, text="x").grid(row=row, column=2, pady=PAD_Y)
        h_entry = ttk.Entry(self, textvariable=self._height_var, width=6)
        h_entry.grid(row=row, column=3, sticky="w", pady=PAD_Y, padx=(0, PAD_X))
        row += 1

        # FPS
        ttk.Label(self, text="FPS:").grid(row=row, column=0, sticky="w", padx=(PAD_X, 2), pady=PAD_Y)
        self._fps_var = tk.IntVar(value=DEFAULT_FPS)
        ttk.Entry(self, textvariable=self._fps_var, width=6).grid(row=row, column=1, sticky="w", pady=PAD_Y)
        ttk.Label(self, text="fps").grid(row=row, column=2, sticky="w", pady=PAD_Y)
        row += 1

        # Output type
        ttk.Label(self, text="Output:").grid(row=row, column=0, sticky="w", padx=(PAD_X, 2), pady=PAD_Y)
        self._output_var = tk.StringVar(value="stream")
        output_frame = ttk.Frame(self)
        output_frame.grid(row=row, column=1, columnspan=3, sticky="w", pady=PAD_Y)
        ttk.Radiobutton(output_frame, text="MJPEG Stream", variable=self._output_var,
                        value="stream", command=self._on_output_change).pack(side="left")
        ttk.Radiobutton(output_frame, text="Virtual Camera", variable=self._output_var,
                        value="virtualcam", command=self._on_output_change).pack(side="left", padx=(8, 0))
        ttk.Radiobutton(output_frame, text="None", variable=self._output_var,
                        value="none", command=self._on_output_change).pack(side="left", padx=(8, 0))
        row += 1

        # Stream port + quality (visible only when stream selected)
        self._stream_frame = ttk.Frame(self)
        self._stream_frame.grid(row=row, column=0, columnspan=4, sticky="w", padx=PAD_X, pady=PAD_Y)
        ttk.Label(self._stream_frame, text="Stream port:").pack(side="left")
        self._port_var = tk.IntVar(value=OBS_STREAM_PORT)
        ttk.Entry(self._stream_frame, textvariable=self._port_var, width=6).pack(side="left", padx=(4, 12))
        ttk.Label(self._stream_frame, text="Quality:").pack(side="left")
        self._quality_var = tk.IntVar(value=70)
        ttk.Entry(self._stream_frame, textvariable=self._quality_var, width=4).pack(side="left", padx=(4, 0))
        ttk.Label(self._stream_frame, text="(1-100)").pack(side="left", padx=(4, 0))

        self._all_inputs = [w_entry, h_entry]

    def _on_output_change(self) -> None:
        if self._output_var.get() == "stream":
            self._stream_frame.grid()
        else:
            self._stream_frame.grid_remove()

    def get_config(self) -> dict:
        return {
            "device_index": self.device_picker.get_device_index(),
            "width": self._width_var.get(),
            "height": self._height_var.get(),
            "fps": self._fps_var.get(),
            "output_type": self._output_var.get(),
            "stream_port": self._port_var.get(),
            "stream_quality": self._quality_var.get(),
        }

    def set_config(self, settings: object) -> None:
        """Populate from a Settings object."""
        self._width_var.set(getattr(settings, "usb_width", DEFAULT_WIDTH))
        self._height_var.set(getattr(settings, "usb_height", DEFAULT_HEIGHT))
        self._fps_var.set(getattr(settings, "usb_fps", DEFAULT_FPS))
        self._output_var.set(getattr(settings, "usb_output_type", "stream"))
        self._port_var.set(getattr(settings, "usb_stream_port", OBS_STREAM_PORT))
        self._quality_var.set(getattr(settings, "usb_stream_quality", 70))
        self._on_output_change()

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
