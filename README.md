# iPhone Mirror OBS

Mirror your iPhone screen to OBS Studio for streaming or recording. Supports both USB and WiFi (AirPlay) capture modes.

## Features

- **USB mode** -- Capture iPhone screen via ffmpeg (avfoundation), low latency
- **WiFi mode** -- Capture via AirPlay (UxPlay), iPhone stays fully usable (great for gaming)
- **Multiple outputs** -- Preview window, MJPEG HTTP stream, or OBS Virtual Camera
- **Aspect ratio preservation** -- Automatic letterbox/pillarbox scaling
- **GUI interface** -- Graphical interface for non-technical users, with device auto-detection, dependency checking, and settings persistence

## Architecture

```
iPhone
  ├── USB ──→ ffmpeg (avfoundation) ──→ raw frames ──→ Pipeline ──→ Output
  └── WiFi ─→ AirPlay H.264 ──→ UxPlay (GStreamer) ──→ OBS Window Capture
```

### USB Mode Pipeline

```
iPhone ──USB──→ ffmpeg ──rawvideo──→ Pipeline ──→ Preview Window
                                              ──→ MJPEG Stream (for OBS Media Source)
                                              ──→ Virtual Camera (pyvirtualcam)
```

### WiFi Mode

```
iPhone ──WiFi AirPlay──→ UxPlay (vtdec_hw + GStreamer jitter buffer)
                            ├── Video → osxvideosink (window)
                            └── Audio → osxaudiosink
OBS captures the UxPlay window via "macOS Screen Capture" source
```

## Requirements

- macOS (uses AVFoundation and macOS-specific GStreamer sinks)
- Python 3.13+
- [Homebrew](https://brew.sh)
- OBS Studio (for virtual camera or stream capture)

## Installation

### 1. Install system dependencies

```bash
./setup.sh
```

This installs:
- `ffmpeg` -- USB capture via avfoundation
- `gstreamer` -- Video/audio pipeline for UxPlay
- `UxPlay` -- AirPlay receiver (built from source)

### 2. Install Python dependencies

```bash
uv sync
```

## Usage

### GUI Mode (Recommended for beginners)

```bash
uv run iphone-mirror gui
```

The GUI provides:
- Mode selection (USB / WiFi) with all options
- Device auto-detection for USB mode
- System dependency checker (ffmpeg, uxplay, OBS)
- Real-time log and FPS display
- Settings save/load

### List available capture devices

```bash
uv run iphone-mirror devices
```

### USB Mode

Connect your iPhone via USB cable and trust the computer.

```bash
# Auto-detect iPhone, default 2560x1440 @ 30fps
uv run iphone-mirror usb

# Custom resolution and frame rate
uv run iphone-mirror usb --resolution 1920x1080 --fps 60

# Specify device index manually
uv run iphone-mirror usb --device 0

# Output to OBS Virtual Camera (instead of MJPEG stream)
uv run iphone-mirror usb --virtualcam

# Disable preview window
uv run iphone-mirror usb --no-preview

# Change MJPEG stream port
uv run iphone-mirror usb --stream-port 9999
```

**OBS Setup (USB + MJPEG stream):**
1. Add Source -> Media Source
2. Uncheck "Local File"
3. Paste URL: `http://127.0.0.1:8888/`

### WiFi Mode (AirPlay)

iPhone stays fully usable during mirroring -- ideal for mobile gaming.

```bash
# Start AirPlay receiver with default settings
uv run iphone-mirror wifi

# Custom AirPlay name and resolution
uv run iphone-mirror wifi --name "MyReceiver" --resolution 1280x720

# Adjust jitter buffer (increase if video is stuttery)
uv run iphone-mirror wifi --buffer 5000
```

**Connect from iPhone:**
1. Open Control Center
2. Tap Screen Mirroring
3. Select "iPhone-Mirror" (or your custom name)

**OBS Setup (WiFi mode):**
1. Add Source -> macOS Screen Capture
2. Method -> Window Capture
3. Select the UxPlay video window
4. Check "Capture Audio" for audio passthrough

## Project Structure

```
iphone_mirror/
  capture/
    base.py            # Abstract CaptureSource and Output interfaces
    usb.py             # USB capture via ffmpeg avfoundation
    wifi.py            # WiFi capture via UxPlay AirPlay
  output/
    preview.py         # OpenCV preview window
    stream.py          # MJPEG HTTP stream server
    virtual_camera.py  # OBS Virtual Camera via pyvirtualcam
  gui/
    app.py             # Main GUI window (tkinter)
    settings.py        # User settings persistence (JSON)
    threading_bridge.py # Pipeline thread management
    frames/            # USB / WiFi option panels
    widgets/           # Reusable widgets (log, status, device picker, dep checker)
  cli.py               # CLI entry point (argparse)
  config.py            # Default configuration constants
  device.py            # AVFoundation device discovery
  pipeline.py          # Capture -> Output pipeline orchestrator
  resize.py            # Letterbox resize utility
tests/
  test_pipeline.py     # Pipeline unit tests
setup.sh               # System dependency installer
```

## Development

```bash
# Run tests
uv run pytest

# Run with verbose output
uv run pytest -v
```

## License

MIT
