"""CLI entry point for iphone-mirror."""

import argparse
import signal
import sys

from iphone_mirror.config import (
    AIRPLAY_DEFAULT_NAME,
    DEFAULT_FPS,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    OBS_STREAM_PORT,
)


def _parse_resolution(value: str) -> tuple[int, int]:
    """Parse 'WIDTHxHEIGHT' string."""
    try:
        w, h = value.lower().split("x")
        return int(w), int(h)
    except (ValueError, AttributeError):
        raise argparse.ArgumentTypeError(
            f"Invalid resolution: {value!r}. Use format WIDTHxHEIGHT (e.g. 2560x1440)"
        )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="iphone-mirror",
        description="Mirror iPhone screen to OBS",
    )
    subparsers = parser.add_subparsers(dest="command")

    # --- devices ---
    subparsers.add_parser("devices", help="List available video capture devices")

    # --- usb ---
    usb_parser = subparsers.add_parser("usb", help="USB capture mode")
    usb_parser.add_argument(
        "--device", type=int, default=None,
        help="Device index (auto-detect iPhone if omitted)",
    )
    usb_parser.add_argument(
        "--resolution", type=_parse_resolution,
        default=f"{DEFAULT_WIDTH}x{DEFAULT_HEIGHT}",
        help=f"Output resolution (default: {DEFAULT_WIDTH}x{DEFAULT_HEIGHT})",
    )
    usb_parser.add_argument(
        "--fps", type=int, default=DEFAULT_FPS,
        help=f"Frame rate (default: {DEFAULT_FPS})",
    )
    usb_parser.add_argument(
        "--no-preview", action="store_true",
        help="Disable preview window",
    )
    output_group = usb_parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--virtualcam", action="store_true",
        help="Use OBS Virtual Camera output (requires OBS VCam extension)",
    )
    output_group.add_argument(
        "--no-stream", action="store_true",
        help="Disable MJPEG stream output",
    )
    usb_parser.add_argument(
        "--stream-port", type=int, default=OBS_STREAM_PORT,
        help=f"MJPEG stream port (default: {OBS_STREAM_PORT})",
    )

    # --- gui ---
    subparsers.add_parser("gui", help="Launch graphical interface")

    # --- wifi ---
    wifi_parser = subparsers.add_parser(
        "wifi", help="WiFi AirPlay capture (iPhone stays usable for gaming)",
    )
    wifi_parser.add_argument(
        "--name", default=AIRPLAY_DEFAULT_NAME,
        help=f"AirPlay receiver name (default: {AIRPLAY_DEFAULT_NAME})",
    )
    wifi_parser.add_argument(
        "--fps", type=int, default=DEFAULT_FPS,
        help=f"Frame rate (default: {DEFAULT_FPS})",
    )
    wifi_parser.add_argument(
        "--resolution", default="1920x1080",
        help="Request resolution from iPhone (default: 1920x1080, lower = smoother)",
    )
    wifi_parser.add_argument(
        "--buffer", type=int, default=3000, metavar="MS",
        help="Jitter buffer in milliseconds (default: 1000, increase if stuttery)",
    )

    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "gui":
        from iphone_mirror.gui import launch_gui
        launch_gui()
    elif args.command == "devices":
        from iphone_mirror.device import print_devices
        print_devices()
    elif args.command == "usb":
        _cmd_usb(args)
    elif args.command == "wifi":
        _cmd_wifi(args)


def _cmd_usb(args: argparse.Namespace) -> None:
    from iphone_mirror.capture.usb import USBCapture
    from iphone_mirror.device import find_iphone_device

    width, height = args.resolution if isinstance(args.resolution, tuple) else _parse_resolution(args.resolution)

    device_index = args.device
    if device_index is None:
        device_index = find_iphone_device()
        if device_index is None:
            print(
                "No iPhone found. Connect via USB and trust this computer.\n"
                "Use 'iphone-mirror devices' to list available devices.",
                file=sys.stderr,
            )
            sys.exit(1)
        print(f"Auto-detected iPhone at device index {device_index}", file=sys.stderr)

    source = USBCapture(
        device_index=device_index, width=width, height=height, fps=args.fps,
    )

    from iphone_mirror.capture.base import Output
    outputs: list[Output] = []

    if args.virtualcam:
        from iphone_mirror.output.virtual_camera import VirtualCameraOutput
        outputs.append(VirtualCameraOutput(width=width, height=height, fps=args.fps))
    elif not args.no_stream:
        from iphone_mirror.output.stream import StreamOutput
        outputs.append(StreamOutput(port=args.stream_port))

    if not args.no_preview:
        from iphone_mirror.output.preview import PreviewOutput
        outputs.append(PreviewOutput())

    if not outputs:
        print("Error: all outputs disabled.", file=sys.stderr)
        sys.exit(1)

    from iphone_mirror.pipeline import MirrorPipeline
    pipeline = MirrorPipeline(source=source, outputs=outputs)  # type: ignore[arg-type]
    pipeline.run()


def _cmd_wifi(args: argparse.Namespace) -> None:
    """WiFi mode — UxPlay AirPlay receiver (iPhone stays usable)."""
    from iphone_mirror.capture.wifi import WiFiCapture

    source = WiFiCapture(
        name=args.name, fps=args.fps,
        resolution=args.resolution, buffer_ms=args.buffer,
    )

    signal.signal(signal.SIGINT, lambda *_: print("\nStopping...", file=sys.stderr))

    with source:
        for _ in source.frames():
            pass
