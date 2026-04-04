"""User settings persistence (JSON)."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from iphone_mirror.config import (
    AIRPLAY_DEFAULT_NAME,
    DEFAULT_FPS,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    OBS_STREAM_PORT,
)

from .constants import SETTINGS_DIR, SETTINGS_FILE


def _settings_path() -> Path:
    return Path(SETTINGS_DIR).expanduser() / SETTINGS_FILE


@dataclass
class Settings:
    """All user-configurable GUI settings."""

    mode: str = "usb"

    # USB
    usb_device_index: int | None = None
    usb_width: int = DEFAULT_WIDTH
    usb_height: int = DEFAULT_HEIGHT
    usb_fps: int = DEFAULT_FPS
    usb_output_type: str = "stream"  # "stream" | "virtualcam" | "none"
    usb_stream_port: int = OBS_STREAM_PORT
    usb_stream_quality: int = 70

    # WiFi
    wifi_name: str = AIRPLAY_DEFAULT_NAME
    wifi_fps: int = DEFAULT_FPS
    wifi_resolution: str = "1920x1080"
    wifi_buffer_ms: int = 3000

    @classmethod
    def defaults(cls) -> "Settings":
        return cls()

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        path = path or _settings_path()
        if not path.exists():
            return cls.defaults()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            defaults = asdict(cls.defaults())
            defaults.update(data)
            return cls(**{k: v for k, v in defaults.items() if k in cls.__dataclass_fields__})
        except (json.JSONDecodeError, TypeError, KeyError):
            return cls.defaults()

    def save(self, path: Path | None = None) -> None:
        path = path or _settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(asdict(self), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
