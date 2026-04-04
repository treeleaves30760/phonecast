"""Frame resizing with aspect ratio preservation."""

import cv2
import numpy as np


def letterbox_resize(
    frame: np.ndarray, target_w: int, target_h: int
) -> np.ndarray:
    """Resize frame to fit target dimensions, preserving aspect ratio.

    Adds black bars (letterbox/pillarbox) to fill the remaining space.
    """
    src_h, src_w = frame.shape[:2]

    if src_w == target_w and src_h == target_h:
        return frame

    # Calculate scale to fit within target while preserving aspect ratio
    scale = min(target_w / src_w, target_h / src_h)
    new_w = int(src_w * scale)
    new_h = int(src_h * scale)

    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

    # Create black canvas and center the resized frame
    canvas = np.zeros((target_h, target_w, 3), dtype=np.uint8)
    x_offset = (target_w - new_w) // 2
    y_offset = (target_h - new_h) // 2
    canvas[y_offset : y_offset + new_h, x_offset : x_offset + new_w] = resized

    return canvas
