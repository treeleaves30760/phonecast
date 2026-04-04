"""OpenCV preview window output."""

from types import TracebackType

import cv2
import numpy as np

from iphone_mirror.capture.base import Output


class PreviewOutput(Output):
    """Display frames in an OpenCV window."""

    WINDOW_NAME = "iPhone Mirror"

    def __init__(self) -> None:
        self._running = True

    def __enter__(self) -> "PreviewOutput":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        cv2.destroyAllWindows()

    def send(self, frame: np.ndarray) -> bool:
        if not self._running:
            return False

        cv2.imshow(self.WINDOW_NAME, frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            self._running = False
            return False

        return True
