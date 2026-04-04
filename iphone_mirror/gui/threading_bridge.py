"""Thread management, log redirection, and pipeline control."""

import io
import queue
import sys
import threading
import time
from types import TracebackType

import numpy as np

from iphone_mirror.capture.base import Output


class LogRedirector(io.TextIOBase):
    """File-like object that captures writes and routes them to a queue.

    Used to replace sys.stderr so all print() output from capture/output
    modules is forwarded to the GUI log viewer.
    """

    def __init__(self, log_queue: queue.Queue[str]) -> None:
        self._queue = log_queue

    def write(self, text: str) -> int:
        if text and text.strip():
            self._queue.put(text)
        return len(text)

    def flush(self) -> None:
        pass


class _FPSCounterOutput(Output):
    """Thin wrapper output that counts frames for FPS measurement."""

    def __init__(self) -> None:
        self._count = 0
        self._lock = threading.Lock()

    def __enter__(self) -> "_FPSCounterOutput":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        pass

    def send(self, frame: np.ndarray) -> bool:
        with self._lock:
            self._count += 1
        return True

    def get_and_reset(self) -> int:
        with self._lock:
            count = self._count
            self._count = 0
            return count


class PipelineRunner:
    """Manages background pipeline thread and GUI communication.

    All GUI updates happen through root.after() — never touch widgets
    from the pipeline thread.
    """

    def __init__(
        self,
        root: object,  # tk.Tk
        log_viewer: object,
        status_bar: object,
    ) -> None:
        self._root = root
        self._log_viewer = log_viewer
        self._status_bar = status_bar
        self._log_queue: queue.Queue[str] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._poll_id: str | None = None
        self._original_stderr = sys.stderr
        self._pipeline = None
        self._source = None
        self._fps_counter: _FPSCounterOutput | None = None
        self._last_fps_time: float = 0.0
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def start_usb(
        self,
        device_index: int,
        width: int,
        height: int,
        fps: int,
        output_type: str,
        stream_port: int,
        stream_quality: int,
    ) -> None:
        """Start USB capture pipeline in a background thread."""
        self._running = True
        self._status_bar.set_status("Starting...")
        self._log_viewer.clear()

        def _run() -> None:
            redirector = LogRedirector(self._log_queue)
            old_stderr = sys.stderr
            sys.stderr = redirector
            try:
                from iphone_mirror.capture.usb import USBCapture
                from iphone_mirror.output.stream import StreamOutput
                from iphone_mirror.output.virtual_camera import VirtualCameraOutput
                from iphone_mirror.pipeline import MirrorPipeline

                source = USBCapture(
                    device_index=device_index,
                    width=width,
                    height=height,
                    fps=fps,
                )

                outputs: list[Output] = []
                self._fps_counter = _FPSCounterOutput()
                outputs.append(self._fps_counter)

                if output_type == "stream":
                    outputs.append(StreamOutput(port=stream_port, quality=stream_quality))
                elif output_type == "virtualcam":
                    outputs.append(VirtualCameraOutput(width=width, height=height, fps=fps))

                pipeline = MirrorPipeline(source=source, outputs=outputs)
                self._pipeline = pipeline
                self._source = source

                self._log_queue.put(
                    f"USB capture: device={device_index}, {width}x{height} @ {fps}fps"
                )
                self._root.after(0, self._status_bar.set_status, "Running")

                pipeline.run()
            except Exception as e:
                self._log_queue.put(f"Error: {e}")
                self._root.after(0, self._status_bar.set_status, "Error")
            finally:
                sys.stderr = old_stderr
                self._running = False
                self._root.after(0, self._on_pipeline_ended)

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
        self._last_fps_time = time.monotonic()
        self._start_poll()

    def start_wifi(
        self,
        name: str,
        fps: int,
        resolution: str,
        buffer_ms: int,
    ) -> None:
        """Start WiFi (UxPlay) capture in a background thread."""
        self._running = True
        self._status_bar.set_status("Starting...")
        self._log_viewer.clear()
        self._fps_counter = None  # WiFi mode has no frame-level FPS

        def _run() -> None:
            redirector = LogRedirector(self._log_queue)
            old_stderr = sys.stderr
            sys.stderr = redirector
            try:
                from iphone_mirror.capture.wifi import WiFiCapture

                source = WiFiCapture(
                    name=name,
                    fps=fps,
                    resolution=resolution,
                    buffer_ms=buffer_ms,
                )
                self._source = source

                self._root.after(0, self._status_bar.set_status, "Running")
                self._root.after(0, self._status_bar.set_fps, None)  # N/A for WiFi

                with source:
                    for _ in source.frames():
                        pass
            except Exception as e:
                self._log_queue.put(f"Error: {e}")
                self._root.after(0, self._status_bar.set_status, "Error")
            finally:
                sys.stderr = old_stderr
                self._running = False
                self._root.after(0, self._on_pipeline_ended)

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
        self._start_poll()

    def stop(self) -> None:
        """Signal the pipeline to stop gracefully."""
        if not self._running:
            return

        self._status_bar.set_status("Stopping...")

        # USB mode: set pipeline._running = False
        if self._pipeline is not None:
            self._pipeline._running = False

        # WiFi mode: set source._stopped event
        if self._source is not None and hasattr(self._source, "_stopped"):
            self._source._stopped.set()

        # Wait for thread (non-blocking from GUI perspective — poll handles cleanup)

    def _start_poll(self) -> None:
        self._last_fps_time = time.monotonic()
        self._poll()

    def _poll(self) -> None:
        """Drain log queue and update FPS. Runs on main thread via after()."""
        # Drain log queue
        try:
            while True:
                line = self._log_queue.get_nowait()
                self._log_viewer.append(line)
        except queue.Empty:
            pass

        # Update FPS (USB mode only)
        if self._fps_counter is not None:
            now = time.monotonic()
            elapsed = now - self._last_fps_time
            if elapsed >= 1.0:
                count = self._fps_counter.get_and_reset()
                fps = count / elapsed
                self._status_bar.set_fps(fps)
                self._last_fps_time = now

        # Check if thread died
        if self._thread is not None and not self._thread.is_alive():
            self._on_pipeline_ended()
            return

        # Schedule next poll
        if self._running:
            self._poll_id = self._root.after(100, self._poll)

    def _on_pipeline_ended(self) -> None:
        """Clean up after pipeline thread exits."""
        self._running = False
        self._pipeline = None
        self._source = None
        self._fps_counter = None
        self._thread = None

        if self._poll_id is not None:
            self._root.after_cancel(self._poll_id)
            self._poll_id = None

        # Drain remaining log messages
        try:
            while True:
                line = self._log_queue.get_nowait()
                self._log_viewer.append(line)
        except queue.Empty:
            pass

        self._status_bar.set_status("Idle")
        self._status_bar.set_fps(None)
        self._log_viewer.append("-- Pipeline stopped --")

        # Re-enable controls (app.py hooks into this)
        if hasattr(self._root, "_on_pipeline_stopped"):
            self._root._on_pipeline_stopped()
