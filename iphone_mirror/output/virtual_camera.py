"""Virtual camera output via pyvirtualcam (OBS backend)."""

import sys
from types import TracebackType

import cv2
import numpy as np
import pyvirtualcam

from iphone_mirror.capture.base import Output
from iphone_mirror.config import DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH


class VirtualCameraOutput(Output):
    """Send frames to OBS Virtual Camera via pyvirtualcam."""

    def __init__(
        self,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        fps: int = DEFAULT_FPS,
    ):
        self.width = width
        self.height = height
        self.fps = fps
        self._cam: pyvirtualcam.Camera | None = None

    def __enter__(self) -> "VirtualCameraOutput":
        try:
            self._cam = pyvirtualcam.Camera(
                width=self.width,
                height=self.height,
                fps=self.fps,
            )
        except RuntimeError as e:
            print(
                f"Failed to create virtual camera: {e}\n"
                "Make sure OBS Studio is installed (provides the virtual camera backend).\n"
                "Install OBS: brew install --cask obs",
                file=sys.stderr,
            )
            raise
        print(
            f"Virtual camera started: {self._cam.device} "
            f"({self.width}x{self.height} @ {self.fps}fps)",
            file=sys.stderr,
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._cam is not None:
            self._cam.close()
            self._cam = None

    def send(self, frame: np.ndarray) -> bool:
        if self._cam is None:
            return False

        # pyvirtualcam expects RGB, OpenCV/ffmpeg gives BGR
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Resize if frame doesn't match camera dimensions
        h, w = rgb_frame.shape[:2]
        if w != self.width or h != self.height:
            rgb_frame = cv2.resize(rgb_frame, (self.width, self.height))

        self._cam.send(rgb_frame)
        self._cam.sleep_until_next_frame()
        return True
