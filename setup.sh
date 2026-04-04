#!/usr/bin/env bash
set -euo pipefail

echo "=== iPhone Mirror OBS - System Dependencies Setup ==="

# Check for Homebrew
if ! command -v brew &>/dev/null; then
    echo "Error: Homebrew is required. Install from https://brew.sh"
    exit 1
fi

echo "Installing system dependencies via Homebrew..."

# ffmpeg - USB capture via avfoundation
brew install ffmpeg

# GStreamer (single formula, includes plugins) - required by UxPlay
brew install pkg-config gstreamer

# cmake + libplist - needed to build UxPlay from source
brew install cmake libplist

# Build and install UxPlay from source (not available as a Homebrew formula)
if command -v uxplay &>/dev/null; then
    echo "uxplay is already installed, skipping build."
else
    echo "Building UxPlay from source..."
    UXPLAY_BUILD_DIR="$(mktemp -d)"
    git clone https://github.com/FDH2/UxPlay.git "$UXPLAY_BUILD_DIR/UxPlay"
    cd "$UXPLAY_BUILD_DIR/UxPlay"
    mkdir build && cd build
    cmake ..
    make
    sudo make install
    cd /
    rm -rf "$UXPLAY_BUILD_DIR"
    echo "UxPlay installed successfully."
fi

echo ""
echo "=== System dependencies installed ==="
echo ""
echo "NOTE: OBS Studio is required for virtual camera output."
echo "  Install from: https://obsproject.com or 'brew install --cask obs'"
echo ""
echo "To install Python dependencies:"
echo "  uv sync"
echo ""
echo "To run:"
echo "  uv run iphone-mirror --help"
