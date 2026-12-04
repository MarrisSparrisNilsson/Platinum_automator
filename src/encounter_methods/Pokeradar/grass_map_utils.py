import cv2
import numpy as np
from matplotlib.streamplot import Grid

# ---------------------------------------------------------------------------
# Colour thresholds (OpenCV HSV: H 0-179, S/V 0-255)
# ---------------------------------------------------------------------------
GRASS_HUE = (45, 75)  # Angle interval for "green" on HSV scale: (MIN, MAX)
GRASS_MIN_SAT = 100

# ---------------------------------------------------------------------------
# 1. colour segmentation
# ---------------------------------------------------------------------------


def grass_mask(frame, hue=GRASS_HUE, min_sat=GRASS_MIN_SAT):
    """Boolean pixel mask of grass-green."""
    h, s, _ = cv2.split(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV))
    return (h >= hue[0]) & (h <= hue[1]) & (s >= min_sat)


def learn_grass_color(
    frame,
    grid: Grid,
    sample_tile=(0, 1),
    spread=10,
):
    """
    Adaptive thresholds for strongly tinted lighting (e.g. orange evening):
    take a tile you KNOW is grass (default: the one just below the player),
    find its dominant hue, and accept hues within +/- spread of it.
    Returns (hue_range, min_sat).
    """
    x0, y0, x1, y1 = [int(round(v)) for v in grid.rect(*sample_tile)]
    hsv = cv2.cvtColor(frame[max(y0, 0) : y1, max(x0, 0) : x1], cv2.COLOR_BGR2HSV).reshape(-1, 3)
    hsv = hsv[hsv[:, 1] > 60]  # coloured pixels only
    hist = np.bincount(hsv[:, 0], minlength=180).astype(float)
    hist = np.convolve(hist, np.ones(5) / 5, mode="same")  # smooth
    centre = int(np.argmax(hist))  # dominant hue = the clumps
    near = hsv[np.abs(hsv[:, 0].astype(int) - centre) <= spread]
    min_sat = max(60, int(0.6 * np.median(near[:, 1])))
    return (centre - spread, centre + spread), min_sat
