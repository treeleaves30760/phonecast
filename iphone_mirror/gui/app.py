"""Main application window."""

import tkinter as tk
from tkinter import messagebox, ttk

from iphone_mirror.gui.constants import (
    PAD_SECTION,
    PAD_X,
    PAD_Y,
    STATUS_ERROR,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
    WINDOW_TITLE,
)
from iphone_mirror.gui.frames.usb_frame import USBFrame
from iphone_mirror.gui.frames.wifi_frame import WiFiFrame
from iphone_mirror.gui.settings import Settings
from iphone_mirror.gui.threading_bridge import PipelineRunner
from iphone_mirror.gui.widgets.dep_checker import DepChecker
from iphone_mirror.gui.widgets.log_viewer import LogViewer
from iphone_mirror.gui.widgets.status_bar import StatusBar


class MirrorApp(tk.Tk):
    """iPhone Mirror OBS main window."""

    def __init__(self) -> None:
        super().__init__()

        self.title(WINDOW_TITLE)
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._settings = Settings.load()
        self._build_ui()
        self._load_settings()

    def _build_ui(self) -> None:
        # Make log viewer expand with window
        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)  # log viewer row

        row = 0

        # --- Dependency checker ---
        self._dep_checker = DepChecker(self)
        self._dep_checker.grid(row=row, column=0, sticky="ew", padx=PAD_SECTION, pady=(PAD_SECTION, PAD_Y))
        row += 1

        # --- Mode selector ---
        mode_frame = ttk.LabelFrame(self, text="Mode")
        mode_frame.grid(row=row, column=0, sticky="ew", padx=PAD_SECTION, pady=PAD_Y)
        self._mode_var = tk.StringVar(value="usb")
        ttk.Radiobutton(mode_frame, text="USB", variable=self._mode_var,
                        value="usb", command=self._on_mode_change).pack(side="left", padx=PAD_X, pady=PAD_Y)
        ttk.Radiobutton(mode_frame, text="WiFi (AirPlay)", variable=self._mode_var,
                        value="wifi", command=self._on_mode_change).pack(side="left", padx=PAD_X, pady=PAD_Y)
        row += 1

        # --- USB frame ---
        self._usb_frame = USBFrame(self)
        self._usb_frame.grid(row=row, column=0, sticky="ew", padx=PAD_SECTION, pady=PAD_Y)

        # --- WiFi frame (same grid cell, hidden initially) ---
        self._wifi_frame = WiFiFrame(self)
        self._wifi_frame.grid(row=row, column=0, sticky="ew", padx=PAD_SECTION, pady=PAD_Y)
        self._wifi_frame.grid_remove()
        row += 1

        # --- Control buttons ---
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=row, column=0, sticky="ew", padx=PAD_SECTION, pady=PAD_Y)

        self._start_btn = ttk.Button(btn_frame, text="Start", command=self._on_start)
        self._start_btn.pack(side="left", padx=(0, 4))
        self._stop_btn = ttk.Button(btn_frame, text="Stop", command=self._on_stop, state="disabled")
        self._stop_btn.pack(side="left", padx=(0, 12))
        ttk.Button(btn_frame, text="Save Settings", command=self._save_settings).pack(side="left")
        row += 1

        # --- Log viewer ---
        self._log_viewer = LogViewer(self)
        self._log_viewer.grid(row=row, column=0, sticky="nsew", padx=PAD_SECTION, pady=PAD_Y)
        row += 1

        # --- Status bar ---
        self._status_bar = StatusBar(self)
        self._status_bar.grid(row=row, column=0, sticky="ew", padx=PAD_SECTION, pady=(0, PAD_SECTION))

        # --- Pipeline runner ---
        self._runner = PipelineRunner(
            root=self,
            log_viewer=self._log_viewer,
            status_bar=self._status_bar,
        )

    def _load_settings(self) -> None:
        s = self._settings
        self._mode_var.set(s.mode)
        self._usb_frame.set_config(s)
        self._wifi_frame.set_config(s)
        self._on_mode_change()

    def _on_mode_change(self) -> None:
        if self._mode_var.get() == "usb":
            self._wifi_frame.grid_remove()
            self._usb_frame.grid()
        else:
            self._usb_frame.grid_remove()
            self._wifi_frame.grid()

    def _on_start(self) -> None:
        mode = self._mode_var.get()

        if mode == "usb":
            cfg = self._usb_frame.get_config()
            # Validate
            if cfg["device_index"] is None:
                messagebox.showerror("Error", "No device selected. Click 'Refresh' or 'Auto-detect' first.")
                return
            if cfg["width"] <= 0 or cfg["height"] <= 0:
                messagebox.showerror("Error", "Resolution must be positive.")
                return
            if cfg["fps"] < 1 or cfg["fps"] > 120:
                messagebox.showerror("Error", "FPS must be between 1 and 120.")
                return
            if cfg["output_type"] == "none":
                messagebox.showerror("Error", "At least one output must be selected.")
                return
            if cfg["output_type"] == "stream" and not (1024 <= cfg["stream_port"] <= 65535):
                messagebox.showerror("Error", "Stream port must be between 1024 and 65535.")
                return

            self._set_controls_enabled(False)
            self._runner.start_usb(
                device_index=cfg["device_index"],
                width=cfg["width"],
                height=cfg["height"],
                fps=cfg["fps"],
                output_type=cfg["output_type"],
                stream_port=cfg["stream_port"],
                stream_quality=cfg["stream_quality"],
            )

        elif mode == "wifi":
            cfg = self._wifi_frame.get_config()
            if not cfg["name"].strip():
                messagebox.showerror("Error", "AirPlay name cannot be empty.")
                return

            self._set_controls_enabled(False)
            self._runner.start_wifi(
                name=cfg["name"],
                fps=cfg["fps"],
                resolution=cfg["resolution"],
                buffer_ms=cfg["buffer_ms"],
            )

    def _on_stop(self) -> None:
        self._runner.stop()

    def _on_pipeline_stopped(self) -> None:
        """Called by PipelineRunner when the pipeline thread exits."""
        self._set_controls_enabled(True)

    def _set_controls_enabled(self, enabled: bool) -> None:
        if enabled:
            self._start_btn.configure(state="normal")
            self._stop_btn.configure(state="disabled")
        else:
            self._start_btn.configure(state="disabled")
            self._stop_btn.configure(state="normal")
        self._usb_frame.set_controls_enabled(enabled)
        self._wifi_frame.set_controls_enabled(enabled)

    def _save_settings(self) -> None:
        usb_cfg = self._usb_frame.get_config()
        wifi_cfg = self._wifi_frame.get_config()
        s = Settings(
            mode=self._mode_var.get(),
            usb_device_index=usb_cfg["device_index"],
            usb_width=usb_cfg["width"],
            usb_height=usb_cfg["height"],
            usb_fps=usb_cfg["fps"],
            usb_output_type=usb_cfg["output_type"],
            usb_stream_port=usb_cfg["stream_port"],
            usb_stream_quality=usb_cfg["stream_quality"],
            wifi_name=wifi_cfg["name"],
            wifi_fps=wifi_cfg["fps"],
            wifi_resolution=wifi_cfg["resolution"],
            wifi_buffer_ms=wifi_cfg["buffer_ms"],
        )
        s.save()
        self._log_viewer.append("Settings saved.")

    def _on_close(self) -> None:
        if self._runner.is_running:
            self._runner.stop()
            # Give the thread a moment to clean up
            self.after(500, self.destroy)
        else:
            self.destroy()
