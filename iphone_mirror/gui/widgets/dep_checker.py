"""System dependency checker widget."""

import os
import shutil
import tkinter as tk
from tkinter import ttk


_DEPS = [
    ("ffmpeg", "brew install ffmpeg"),
    ("uxplay", "See setup.sh or: git clone https://github.com/FDH2/UxPlay.git && cd UxPlay && mkdir build && cd build && cmake .. && make && sudo make install"),
]


def _check_obs() -> bool:
    """Check if OBS Studio is installed (macOS)."""
    if shutil.which("obs"):
        return True
    return os.path.isdir("/Applications/OBS.app")


def _check_ffmpeg_gstreamer_link() -> bool:
    """Check if GStreamer can find ffmpeg libraries.

    If ffmpeg-full is installed instead of ffmpeg, GStreamer's libav
    plugin will fail because it looks for /opt/homebrew/opt/ffmpeg/.
    """
    ffmpeg_opt = "/opt/homebrew/opt/ffmpeg"
    if os.path.exists(ffmpeg_opt):
        return True
    # ffmpeg-full installed but no symlink
    if os.path.exists("/opt/homebrew/opt/ffmpeg-full"):
        return False
    # Neither installed — separate check handles that
    return True


def _fix_ffmpeg_gstreamer_link() -> bool:
    """Create symlink from ffmpeg-full to ffmpeg for GStreamer."""
    try:
        os.symlink("/opt/homebrew/opt/ffmpeg-full", "/opt/homebrew/opt/ffmpeg")
        return True
    except OSError:
        return False


class DepChecker(ttk.LabelFrame):
    """Shows green/red indicators for system dependencies."""

    def __init__(self, parent: tk.Widget, **kwargs: object) -> None:
        super().__init__(parent, text="System Dependencies", **kwargs)
        self._rows: list[tuple[ttk.Label, ttk.Label]] = []
        self._all_ok = False
        self._build_ui()
        self.check()

    def _build_ui(self) -> None:
        for i, (name, _) in enumerate(_DEPS):
            icon = ttk.Label(self, text="...", width=3, anchor="center")
            label = ttk.Label(self, text=name, anchor="w")
            icon.grid(row=i, column=0, padx=(8, 2), pady=2)
            label.grid(row=i, column=1, sticky="w", pady=2)
            self._rows.append((icon, label))

        # OBS row
        icon = ttk.Label(self, text="...", width=3, anchor="center")
        label = ttk.Label(self, text="OBS Studio", anchor="w")
        icon.grid(row=len(_DEPS), column=0, padx=(8, 2), pady=2)
        label.grid(row=len(_DEPS), column=1, sticky="w", pady=2)
        self._rows.append((icon, label))

        # GStreamer + ffmpeg compatibility row
        icon = ttk.Label(self, text="...", width=3, anchor="center")
        label = ttk.Label(self, text="GStreamer-ffmpeg link", anchor="w")
        r = len(_DEPS) + 1
        icon.grid(row=r, column=0, padx=(8, 2), pady=2)
        label.grid(row=r, column=1, sticky="w", pady=2)
        self._rows.append((icon, label))

        btn = ttk.Button(self, text="Re-check", command=self.check)
        btn.grid(row=r + 1, column=0, columnspan=2, pady=(4, 6), padx=8, sticky="w")

    def check(self) -> None:
        """Run dependency checks and update indicators."""
        all_ok = True

        for i, (name, install_hint) in enumerate(_DEPS):
            found = shutil.which(name) is not None
            icon_label, text_label = self._rows[i]
            if found:
                icon_label.configure(text="OK", foreground="green")
                text_label.configure(text=name)
            else:
                icon_label.configure(text="X", foreground="red")
                text_label.configure(text=f"{name}  ({install_hint})")
                all_ok = False

        # OBS check
        obs_found = _check_obs()
        icon_label, text_label = self._rows[len(_DEPS)]
        if obs_found:
            icon_label.configure(text="OK", foreground="green")
            text_label.configure(text="OBS Studio")
        else:
            icon_label.configure(text="X", foreground="red")
            text_label.configure(text="OBS Studio  (brew install --cask obs)")
            all_ok = False

        # GStreamer-ffmpeg link check
        gst_row = len(_DEPS) + 1
        icon_label, text_label = self._rows[gst_row]
        if _check_ffmpeg_gstreamer_link():
            icon_label.configure(text="OK", foreground="green")
            text_label.configure(text="GStreamer-ffmpeg link")
        else:
            if _fix_ffmpeg_gstreamer_link():
                icon_label.configure(text="OK", foreground="green")
                text_label.configure(text="GStreamer-ffmpeg link (auto-fixed)")
            else:
                icon_label.configure(text="X", foreground="red")
                text_label.configure(
                    text="GStreamer-ffmpeg link  (run: ln -sf /opt/homebrew/opt/ffmpeg-full /opt/homebrew/opt/ffmpeg)"
                )
                all_ok = False

        self._all_ok = all_ok

    @property
    def all_ok(self) -> bool:
        return self._all_ok
