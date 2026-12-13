"""The AirPlay receiver displays frames itself, not through the pipeline."""

from unittest.mock import Mock

from iphone_mirror.capture.wifi import WiFiCapture


def test_frames_waits_only_when_iterated_and_emits_nothing():
    capture = WiFiCapture()
    capture._uxplay_proc = Mock()
    capture._uxplay_proc.poll.return_value = 0
    frames = capture.frames()
    capture._uxplay_proc.poll.assert_not_called()
    assert list(frames) == []
    capture._uxplay_proc.poll.assert_called_once()


def test_stopped_capture_returns_without_polling():
    capture = WiFiCapture()
    capture._stopped.set()
    capture._uxplay_proc = Mock()
    assert list(capture.frames()) == []
    capture._uxplay_proc.poll.assert_not_called()
