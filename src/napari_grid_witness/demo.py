"""Generate a known, deliberately non-planar example with no external data."""
import numpy as np


def demo():
    y, x = np.indices((321, 321))
    warp = 6 * np.sin((x - 32) * np.pi / 256)
    frame = (x >= 32) & (x <= 288) & (y - warp >= 32) & (y - warp <= 288)
    tiles = ((x - 32) // 32 + np.floor((y - warp - 32) / 32)) % 2
    im = np.where(frame, 68 + 130 * tiles, 25).astype(np.uint8)
    corners = np.array([[32., 32], [32, 288], [288, 288], [288, 32]])
    observed = 32 + 32 * np.array([[1., 1], [1, 7], [4, 4], [7, 1], [7, 7]])
    observed[:, 0] += 6 * np.sin((observed[:, 1] - 32) * np.pi / 256)
    return [
        (im, {"name": "Bent checkerboard", "colormap": "gray", "contrast_limits": [0, 255]}, "image"),
        (corners, {"name": "Four controls", "size": 6, "face_color": "yellow"}, "points"),
        (observed, {"name": "Five checks", "size": 5, "face_color": "magenta"}, "points"),
    ]
