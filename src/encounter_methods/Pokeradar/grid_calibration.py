"""
grid_calibrate.py
=================
Measure the tile grid of a capture automatically and return a ready-to-use
`grass_outline.Grid`.

What it measures:
1. GAP LINES   Between grass patches there is a thin teal line (background grass)
                on every tile boundary. Teal is the only thing with a high BLUE
                channel inside the grass area, so averaging blue along a row (or column)
                gives a profile whose peaks are the tile boundaries. Blue also
                works on tinted / darkened frames, unlike a fixed hue.
2. ROWS        The row boundaries are fitted with a quadratic y(k) = r0 + r1 * k+r2 * k^2
                (rows get taller toward the bottom because of perspective).
3. COLUMNS     Column lines are measured in a band near the bottom and a band near
                the top. The bottom band gives c0 and pitch. How much the top lines
                are squeezed toward the middle gives the perspective (cx, m).
4. ANCHOR      One pixel inside the player's tile (e.g. just above the feet).
                It decides which tile is (0, 0).

Use a frame where the player stands inside a LARGE grass area, so there are
several full rows and columns of grass to measure.
"""

import cv2
import numpy as np
from scipy.signal import find_peaks

import src.encounter_methods.Pokeradar.grass_map_utils as grass_utils
from src.definitions import SRC_DIR
from src.encounter_methods.Pokeradar.grid import Grid


def _regular_run(lines, tol=0.3):
    """Longest stretch of lines whose spacing is regular (drops edge artifacts)."""
    lines = np.asarray(lines, float)
    if len(lines) < 3:
        return lines
    d = np.diff(lines)
    med = np.median(d)
    ok = (d > (1 - tol) * med) & (d < (1 + tol) * med)
    best, start = (0, 0, 0), None
    for i, v in enumerate(list(ok) + [False]):
        if v and start is None:
            start = i
        if not v and start is not None:
            if i - start > best[0]:
                best = (i - start, start, i)
            start = None
    _, s, e = best
    return lines[s : e + 1]


def _gap_lines(profile, min_dist, rel_prom=0.25):
    ok = ~np.isnan(profile)
    if ok.sum() < 3 * min_dist:
        return np.array([])
    span = np.percentile(profile[ok], 95) - np.percentile(profile[ok], 5)
    filled = np.where(ok, profile, np.nanmin(profile))
    idx, _ = find_peaks(filled, distance=min_dist, prominence=rel_prom * span)
    return _regular_run(idx)


def auto_calibrate(frame, anchor, green=None, min_tile_px=30):
    """
    frame  : BGR screenshot, when player is standing in a grass area
    anchor : (x, y) pixel inside the player's tile
    green  : optional boolean grass mask (default: hue-based grass_mask)
    Returns (Grid, info_dict). Raises ValueError if the lines can't be found.
    """
    H, W = frame.shape[:2]
    B = frame[..., 0].astype(np.float32)
    G = grass_utils.grass_mask(frame) if green is None else green
    R = (
        cv2.morphologyEx(
            G.astype(np.uint8),
            cv2.MORPH_CLOSE,
            np.ones((17, 17), np.uint8),
        )
        > 0
    )
    Rf = R.astype(np.float32)

    # ---- rows ----
    width = Rf.sum(axis=1)
    prof = np.where(
        width > 120,
        (B * Rf).sum(axis=1) / np.maximum(width, 1),
        np.nan,
    )
    rows = _gap_lines(prof, min_tile_px)
    if len(rows) < 4:
        raise ValueError(f"only {len(rows)} row lines found - need a larger grass area")

    # --- row fit ---
    k = np.arange(len(rows))
    r2, r1, r0 = np.polyfit(k, rows, 2)
    row_err = float(np.abs(rows - (r0 + r1 * k + r2 * k * k)).max())

    # ---- columns, in a top band and a bottom band (2 tile rows each) ----
    def band(y0, y1):
        y0, y1 = int(y0), int(y1)
        Rb, Bb = Rf[y0:y1], B[y0:y1]
        cover = Rb.mean(axis=0)
        p = np.where(
            cover > 0.6,
            (Bb * Rb).sum(axis=0) / np.maximum(Rb.sum(axis=0), 1),
            np.nan,
        )
        return _gap_lines(p, min_tile_px)

    bottom_band = band(rows[-3], rows[-1])
    top_band = band(rows[0], rows[2])

    if len(bottom_band) < 4:
        raise ValueError(f"only {len(bottom_band)} column lines found in the bottom band")

    y_ref = float((rows[-3] + rows[-1]) / 2)
    y_top = float((rows[0] + rows[2]) / 2)

    # --- bottom band: pitch and c0 ---
    j = np.arange(len(bottom_band))
    pitch, c0 = np.polyfit(j, bottom_band, 1)
    col_err = float(np.abs(bottom_band - (c0 + pitch * j)).max())

    # ---- perspective: how far the top lines are squeezed relative to the bottom ----
    cx, m, b = W / 2, 0.0, 1.0
    # fmt: off
    pairs = [(bx, tx)   for tx in top_band 
                        for bx in [bottom_band[np.argmin(abs(bottom_band - tx))]] 
                        if abs(bx - tx) < 0.4 * pitch]

    if len(pairs) >= 3:
        bx, tx = np.array(pairs).T
        for _ in range(2):  # robust refit
            b, a = np.polyfit(bx, tx, 1)
            res = np.abs(tx - (a + b * bx))
            keep = res <= max(3.0, 2.5 * np.median(res))
            bx, tx = bx[keep], tx[keep]

        b, a = np.polyfit(bx, tx, 1)
        if abs(1 - b) > 0.004:
            m = (1 - b) / (y_ref - y_top)
            cx = a / (1 - b)

    grid = Grid(
        r0=float(r0),
        r1=float(r1),
        r2=float(r2),
        c0=float(c0),
        pitch=float(pitch),
        y_ref=y_ref,
        cx=float(cx),
        m=float(m),
        anchor=tuple(anchor),
    )

    info = dict(
        row_lines=rows.round(1).tolist(),
        col_lines_bottom=bottom_band.round(1).tolist(),
        col_lines_top=top_band.round(1).tolist(),
        row_fit_max_err_px=round(row_err, 1),
        col_fit_max_err_px=round(col_err, 1),
        top_over_bottom_scale=round(float(b), 4),
    )
    return grid, info


def draw_grid_check(frame, grid: Grid, radius=4, path=SRC_DIR / "assets/images/local/pokeradar" / "grid_check.png"):
    """Draw the (2*radius+1)^2 tiles around the player so you can eyeball the fit."""
    out = frame.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            x0, y0, x1, y1 = [int(round(v)) for v in grid.rect(dx, dy)]
            cv2.rectangle(out, (x0, y0), (x1, y1), (255, 255, 255), 1)
    x0, y0, x1, y1 = [int(round(v)) for v in grid.rect(0, 0)]
    cv2.rectangle(out, (x0, y0), (x1, y1), (0, 255, 255), 2)
    cv2.imwrite(path, out)
    return out
