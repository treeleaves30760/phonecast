"""WiFi capture via UxPlay AirPlay receiver.

UxPlay receives AirPlay screen mirroring — iPhone remains fully usable
(unlike Apple's native iPhone Mirroring which locks the phone).
GStreamer handles video and audio output with jitter buffering.
OBS captures via "macOS Screen Capture" source (window + audio).
"""

import os
import shutil
import subprocess
import sys
import threading
from collections.abc import Iterator
from types import TracebackType

import numpy as np

from iphone_mirror.capture.base import CaptureSource
from iphone_mirror.config import (
    AIRPLAY_DEFAULT_NAME,
    DEFAULT_FPS,
)


class WiFiCapture(CaptureSource):
    """Capture iPhone screen via UxPlay AirPlay receiver.

    iPhone stays fully usable during mirroring (for gaming, etc.).

    Architecture:
        iPhone → WiFi AirPlay H.264 → UxPlay decode (vtdec_hw)
        → GStreamer queue (jitter buffer, ~1s) → osxvideosink (sync=true)

    The jitter buffer absorbs WiFi network jitter so that the video
    sink can render at steady timestamps without stalling or rushing.
    """

    def __init__(
        self,
        name: str = AIRPLAY_DEFAULT_NAME,
        fps: int = DEFAULT_FPS,
        resolution: str = "1920x1080",
        buffer_ms: int = 3000,
    ):
        self.name = name
        self.fps = fps
        self.resolution = resolution
        self.buffer_ms = buffer_ms
        self._uxplay_proc: subprocess.Popen | None = None
        self._stopped = threading.Event()
        self._monitor_thread: threading.Thread | None = None

    def __enter__(self) -> "WiFiCapture":
        uxplay_bin = shutil.which("uxplay") or "/tmp/UxPlay/build/uxplay"
        if not shutil.which("uxplay") and not os.path.isfile(uxplay_bin):
            raise RuntimeError(
                "uxplay not found. Build from source:\n"
                "  git clone https://github.com/FDH2/UxPlay.git /tmp/UxPlay\n"
                "  cd /tmp/UxPlay && mkdir build && cd build && cmake .. && make"
            )

        buf_ns = self.buffer_ms * 1_000_000          # min-threshold: start rendering after this much is buffered
        max_ns = self.buffer_ms * 1_000_000 * 2       # max-size: total buffer capacity (2x threshold)

        # Video pipeline: jitter buffer → OpenGL renderer
        # - queue acts as jitter buffer: accumulates min-threshold before rendering
        # - glimagesink: handles dynamic resolution changes (orientation rotation)
        #   without crashing, and preserves aspect ratio during window resize.
        #   osxvideosink crashes (SIGSEGV in showFrame:) on resolution changes.
        video_sink = (
            f"queue max-size-time={max_ns} min-threshold-time={buf_ns} ! "
            "glimagesink sync=true"
        )

        # Audio pipeline: matching jitter buffer → native macOS audio
        # Same buffer depth as video to maintain A/V sync
        audio_sink = (
            f"queue max-size-time={max_ns} min-threshold-time={buf_ns} ! "
            "osxaudiosink sync=true"
        )

        # Key: do NOT use -vsync no. We WANT timestamp sync now because
        # the jitter buffer gives frames time to arrive before their
        # render deadline. Without buffer, sync caused frame drops.
        # With buffer, sync gives smooth steady-rate rendering.
        uxplay_cmd = [
            uxplay_bin,
            "-n", self.name,
            "-vd", "vtdec_hw",
            "-vs", video_sink,
            "-as", audio_sink,
            "-s", self.resolution,
            "-fps", str(self.fps),
            "-reset", "0",
        ]

        self._uxplay_proc = subprocess.Popen(
            uxplay_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

        self._stopped.clear()

        self._monitor_thread = threading.Thread(
            target=self._monitor_uxplay, daemon=True
        )
        self._monitor_thread.start()

        delay_sec = self.buffer_ms / 1000
        print(
            f'AirPlay receiver "{self.name}" started.\n'
            f"Jitter buffer: {self.buffer_ms}ms (delay ≈{delay_sec:.1f}s)\n"
            f"\n"
            f"On iPhone: Control Center → Screen Mirroring → "
            f'"{self.name}"\n'
            f"(iPhone stays fully usable during mirroring)\n"
            f"\n"
            f"OBS setup (video + audio in one source):\n"
            f"  1. Add Source → macOS Screen Capture (macOS 螢幕擷取)\n"
            f"  2. Method → Window Capture (視窗擷取)\n"
            f"  3. Select the UxPlay video window\n"
            f"  4. Check \"Capture Audio\" (擷取音訊)\n"
            f"\n"
            f"Press Ctrl+C to stop.",
            file=sys.stderr,
        )

        return self

    def _monitor_uxplay(self) -> None:
        """Print UxPlay status messages."""
        if self._uxplay_proc is None or self._uxplay_proc.stdout is None:
            return
        for raw_line in self._uxplay_proc.stdout:
            if self._stopped.is_set():
                break
            line = raw_line.decode(errors="replace").strip()
            if not line:
                continue
            if any(kw in line.lower() for kw in [
                "client", "connect", "disconnect", "error", "warning",
                "airplay", "mirror", "raop",
            ]):
                print(f"[uxplay] {line}", file=sys.stderr)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._stopped.set()

        if self._uxplay_proc is not None:
            self._uxplay_proc.terminate()
            try:
                self._uxplay_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._uxplay_proc.kill()
                self._uxplay_proc.wait()
            self._uxplay_proc = None

    def frames(self) -> Iterator[np.ndarray]:
        """Block until stopped. GStreamer handles all media output."""
        while not self._stopped.is_set():
            if self._uxplay_proc and self._uxplay_proc.poll() is not None:
                print("UxPlay process ended.", file=sys.stderr)
                break
            self._stopped.wait(timeout=1.0)
        # Keep the wait lazy and satisfy CaptureSource without emitting a frame.
        yield from ()
