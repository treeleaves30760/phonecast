"""Local MJPEG HTTP stream output for OBS Media Source."""

import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import TracebackType

import cv2
import numpy as np

from iphone_mirror.capture.base import Output

# Shared state between StreamOutput (producer) and HTTP handlers (consumers)
_latest_jpeg: bytes = b""
_frame_condition = threading.Condition()
_frame_id: int = 0


class _MJPEGHandler(BaseHTTPRequestHandler):
    """HTTP handler that serves MJPEG stream."""

    def do_GET(self) -> None:
        if self.path != "/":
            self.send_error(404)
            return

        self.send_response(200)
        self.send_header(
            "Content-Type", "multipart/x-mixed-replace; boundary=frame"
        )
        self.end_headers()

        last_seen_id = -1
        try:
            while True:
                with _frame_condition:
                    # Wait for a NEW frame — skip any we've already seen
                    while _frame_id == last_seen_id:
                        _frame_condition.wait(timeout=1.0)
                    jpeg_data = _latest_jpeg
                    last_seen_id = _frame_id

                if not jpeg_data:
                    continue

                # Write MJPEG multipart frame
                header = (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Content-Length: " + str(len(jpeg_data)).encode() + b"\r\n"
                    b"\r\n"
                )
                self.wfile.write(header)
                self.wfile.write(jpeg_data)
                self.wfile.write(b"\r\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def log_message(self, format: str, *args: object) -> None:
        pass


class StreamOutput(Output):
    """Serve frames as MJPEG HTTP stream for OBS Media Source."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8888, quality: int = 70):
        self.host = host
        self.port = port
        self.quality = quality
        self._server: HTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]

    def __enter__(self) -> "StreamOutput":
        global _latest_jpeg, _frame_id
        with _frame_condition:
            _latest_jpeg = b""
            _frame_id = 0

        self._server = HTTPServer((self.host, self.port), _MJPEGHandler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

        url = f"http://{self.host}:{self.port}/"
        print(
            f"MJPEG stream started at {url}\n"
            f"In OBS: Add Source → Media Source → uncheck 'Local File' → "
            f"paste URL: {url}",
            file=sys.stderr,
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server = None

    def send(self, frame: np.ndarray) -> bool:
        global _latest_jpeg, _frame_id
        _, jpeg = cv2.imencode(".jpg", frame, self._encode_params)
        with _frame_condition:
            _latest_jpeg = jpeg.tobytes()
            _frame_id += 1
            _frame_condition.notify_all()
        return True
