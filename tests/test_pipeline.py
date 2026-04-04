"""Tests for the MirrorPipeline orchestrator."""

from collections.abc import Iterator
from types import TracebackType

import numpy as np

from iphone_mirror.capture.base import CaptureSource, Output
from iphone_mirror.pipeline import MirrorPipeline


class FakeCapture(CaptureSource):
    """Yields a fixed number of dummy frames."""

    def __init__(self, count: int = 5, width: int = 320, height: int = 240):
        self.count = count
        self.width = width
        self.height = height

    def __enter__(self) -> "FakeCapture":
        return self

    def __exit__(self, *args: object) -> None:
        pass

    def frames(self) -> Iterator[np.ndarray]:
        for _ in range(self.count):
            yield np.zeros((self.height, self.width, 3), dtype=np.uint8)


class FakeOutput(Output):
    """Collects frames sent to it."""

    def __init__(self, stop_after: int | None = None):
        self.received: list[np.ndarray] = []
        self.stop_after = stop_after

    def __enter__(self) -> "FakeOutput":
        return self

    def __exit__(self, *args: object) -> None:
        pass

    def send(self, frame: np.ndarray) -> bool:
        self.received.append(frame)
        if self.stop_after is not None and len(self.received) >= self.stop_after:
            return False
        return True


def test_pipeline_delivers_all_frames():
    source = FakeCapture(count=10)
    output = FakeOutput()
    pipeline = MirrorPipeline(source=source, outputs=[output])
    pipeline.run()
    assert len(output.received) == 10


def test_pipeline_stops_on_output_signal():
    source = FakeCapture(count=100)
    output = FakeOutput(stop_after=3)
    pipeline = MirrorPipeline(source=source, outputs=[output])
    pipeline.run()
    assert len(output.received) == 3


def test_pipeline_multiple_outputs():
    source = FakeCapture(count=5)
    out1 = FakeOutput()
    out2 = FakeOutput()
    pipeline = MirrorPipeline(source=source, outputs=[out1, out2])
    pipeline.run()
    assert len(out1.received) == 5
    assert len(out2.received) == 5


def test_frame_shape():
    source = FakeCapture(count=1, width=640, height=480)
    output = FakeOutput()
    pipeline = MirrorPipeline(source=source, outputs=[output])
    pipeline.run()
    assert output.received[0].shape == (480, 640, 3)
