"""Pipeline orchestrator: capture → output(s)."""

import signal
import sys

from iphone_mirror.capture.base import CaptureSource, Output


class MirrorPipeline:
    """Connect a capture source to one or more output destinations."""

    def __init__(self, source: CaptureSource, outputs: list[Output]):
        self.source = source
        self.outputs = outputs
        self._running = True

    def run(self) -> None:
        # Handle Ctrl+C gracefully
        def _signal_handler(sig: int, frame: object) -> None:
            self._running = False
            print("\nStopping...", file=sys.stderr)

        signal.signal(signal.SIGINT, _signal_handler)

        # Start outputs first (e.g. MJPEG server) before source blocks waiting
        with _multi_context(self.outputs):
            with self.source:
                for frame in self.source.frames():
                    if not self._running:
                        break

                    # Send frame to all outputs; stop if any returns False
                    for output in self.outputs:
                        if not output.send(frame):
                            self._running = False
                            break


class _multi_context:
    """Context manager that enters/exits multiple context managers."""

    def __init__(self, managers: list[Output]):
        self._managers = managers
        self._entered: list[Output] = []

    def __enter__(self) -> list[Output]:
        for m in self._managers:
            m.__enter__()
            self._entered.append(m)
        return self._entered

    def __exit__(self, *exc_info: object) -> None:
        for m in reversed(self._entered):
            m.__exit__(None, None, None)
