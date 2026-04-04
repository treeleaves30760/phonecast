"""USB capture via ffmpeg + avfoundation."""

import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from types import TracebackType

import numpy as np

from iphone_mirror.capture.base import CaptureSource
from iphone_mirror.config import DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH
from iphone_mirror.resize import letterbox_resize


class USBCapture(CaptureSource):
    """Capture iPhone screen over USB using ffmpeg avfoundation."""

    def __init__(
        self,
        device_index: int = 0,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        fps: int = DEFAULT_FPS,
    ):
        self.device_index = device_index
        self.width = width
        self.height = height
        self.fps = fps
        self._process: subprocess.Popen | None = None

    def __enter__(self) -> "USBCapture":
        # Don't force video_size — let ffmpeg capture at iPhone's native resolution.
        # Use ffmpeg's scale filter to resize while preserving aspect ratio,
        # then pad with black bars to fill the target dimensions.
        scale_pad = (
            f"scale={self.width}:{self.height}"
            f":force_original_aspect_ratio=decrease,"
            f"pad={self.width}:{self.height}:(ow-iw)/2:(oh-ih)/2:color=black"
        )
        cmd = [
            "ffmpeg",
            "-f", "avfoundation",
            "-framerate", str(self.fps),
            "-capture_cursor", "0",
            "-i", str(self.device_index),
            "-vf", scale_pad,
            "-f", "rawvideo",
            "-pix_fmt", "bgr24",
            "-an",
            "-sn",
            "-v", "error",
            "pipe:1",
        ]
        self._process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._process is not None:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait()
            self._process = None

    def frames(self) -> Iterator[np.ndarray]:
        if self._process is None or self._process.stdout is None:
            raise RuntimeError("USBCapture not started. Use as context manager.")

        frame_size = self.width * self.height * 3

        while True:
            raw = self._process.stdout.read(frame_size)
            if len(raw) != frame_size:
                stderr_out = ""
                if self._process.stderr:
                    stderr_out = self._process.stderr.read().decode(errors="replace")
                if stderr_out:
                    print(f"ffmpeg error: {stderr_out}", file=sys.stderr)
                break

            frame = np.frombuffer(raw, dtype=np.uint8).reshape(
                (self.height, self.width, 3)
            )
            yield frame
