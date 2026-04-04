"""Device picker widget with dropdown, refresh, and auto-detect."""

import threading
import tkinter as tk
from tkinter import ttk


class DevicePicker(ttk.Frame):
    """Composite widget: device dropdown + Refresh + Auto-detect buttons."""

    def __init__(self, parent: tk.Widget, **kwargs: object) -> None:
        super().__init__(parent, **kwargs)

        self._devices: list[dict[str, str]] = []

        ttk.Label(self, text="Device:").pack(side="left", padx=(0, 4))

        self._combo = ttk.Combobox(self, state="readonly", width=30)
        self._combo.set("(click Refresh)")
        self._combo.pack(side="left", padx=(0, 4))

        ttk.Button(self, text="Refresh", command=self.refresh, width=8).pack(
            side="left", padx=(0, 2)
        )
        ttk.Button(self, text="Auto-detect", command=self.auto_detect, width=10).pack(
            side="left"
        )

    def refresh(self) -> None:
        """Scan devices in a background thread."""
        self._combo.set("Scanning...")
        self._combo.configure(values=[])
        threading.Thread(target=self._do_refresh, daemon=True).start()

    def _do_refresh(self) -> None:
        try:
            from iphone_mirror.device import list_devices

            devices = list_devices()
        except Exception:
            devices = []
        self.winfo_toplevel().after(0, self._update_list, devices)

    def _update_list(self, devices: list[dict[str, str]]) -> None:
        self._devices = devices
        if not devices:
            self._combo.configure(values=["(no devices found)"])
            self._combo.set("(no devices found)")
            return
        display = [f"[{d['index']}] {d['name']}" for d in devices]
        self._combo.configure(values=display)
        self._combo.current(0)

    def auto_detect(self) -> None:
        """Refresh and auto-select iPhone."""
        self._combo.set("Detecting...")
        threading.Thread(target=self._do_auto_detect, daemon=True).start()

    def _do_auto_detect(self) -> None:
        try:
            from iphone_mirror.device import find_iphone_device, list_devices

            devices = list_devices()
            iphone_idx = find_iphone_device()
        except Exception:
            devices = []
            iphone_idx = None
        self.winfo_toplevel().after(0, self._apply_auto_detect, devices, iphone_idx)

    def _apply_auto_detect(
        self, devices: list[dict[str, str]], iphone_idx: int | None
    ) -> None:
        self._update_list(devices)
        if iphone_idx is not None:
            for i, d in enumerate(self._devices):
                if int(d["index"]) == iphone_idx:
                    self._combo.current(i)
                    return

    def get_device_index(self) -> int | None:
        """Return selected device index, or None."""
        if not self._devices:
            return None
        idx = self._combo.current()
        if idx < 0 or idx >= len(self._devices):
            return None
        return int(self._devices[idx]["index"])

    def set_device_index(self, index: int | None) -> None:
        """Pre-select a device by index."""
        if index is None or not self._devices:
            return
        for i, d in enumerate(self._devices):
            if int(d["index"]) == index:
                self._combo.current(i)
                return
