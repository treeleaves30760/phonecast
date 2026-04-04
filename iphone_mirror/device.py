"""Device discovery for USB-connected iPhones."""

import re
import shutil
import subprocess


def list_devices() -> list[dict[str, str]]:
    """List available AVFoundation video devices.

    Returns a list of dicts with 'index' and 'name' keys.
    """
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found. Install with: brew install ffmpeg")

    result = subprocess.run(
        ["ffmpeg", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
        capture_output=True,
        text=True,
    )

    # ffmpeg prints device list to stderr
    output = result.stderr
    devices: list[dict[str, str]] = []

    # Parse video devices section
    in_video_section = False
    for line in output.splitlines():
        if "AVFoundation video devices:" in line:
            in_video_section = True
            continue
        if "AVFoundation audio devices:" in line:
            break
        if in_video_section:
            # Match lines like: [AVFoundation ...] [0] iPhone
            match = re.search(r"\[(\d+)]\s+(.+)", line)
            if match:
                devices.append({
                    "index": match.group(1),
                    "name": match.group(2).strip(),
                })

    return devices


def find_iphone_device() -> int | None:
    """Find the first iPhone device index, or None if not found."""
    devices = list_devices()
    for dev in devices:
        if "iphone" in dev["name"].lower():
            return int(dev["index"])
    return None


def print_devices() -> None:
    """Print available devices to stdout."""
    devices = list_devices()
    if not devices:
        print("No video devices found.")
        return

    print("Available video capture devices:")
    for dev in devices:
        print(f"  [{dev['index']}] {dev['name']}")
