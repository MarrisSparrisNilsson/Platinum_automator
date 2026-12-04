"""
grass_outline.py
================
Find the grass area in a screenshot, classify every tile, and flag the EDGE
grass tiles (grass touching something that is not grass) that the game does
not let you use.

Tile offsets are relative to the player's tile (same convention as tile_diff.py):
    (0, 0) = player tile      +dx = right      +dy = down

Pipeline
--------
1. COLOUR   grass is green in HSV (hue ~45-75). Water/teal ~95, rock ~135,
            tree ~22, sand has almost no saturation. Hue ignores brightness, so
            day/night darkening barely matters.
2. GRID     Platinum renders the over-world with a slight perspective tilt, so
            rows get taller toward the bottom and columns converge toward the top.
            `Grid` models that (measured from your screenshot, see calibrate()).
3. VOTE     A grass tile still shows teal gaps between clumps, so every cell is
            classified by the FRACTION of green pixels it contains.
            Grass cells: 30-90 %.  Everything else: ~0 %.
4. EDGE     A grass tile that touches a non-grass tile is an edge tile.
"""

import json
from dataclasses import dataclass, field

import cv2
import numpy as np

from src.definitions import SRC_DIR
from src.encounter_methods.Pokeradar.grass_map_utils import (
    grass_mask,
    learn_grass_color,
)
from src.encounter_methods.Pokeradar.grid import Grid
from src.encounter_methods.Pokeradar.grid_calibration import (
    auto_calibrate,
    draw_grid_check,
)

GRASS_TILE_FRACTION = 0.20  # share of visible pixels that must be green
MIN_VISIBLE_FRACTION = 0.20  # less visible area than this -> "unknown"

# ((top-left), (bottom-right)) within the frame
PLAYER_BOX_720x620 = (326, 202, 392, 292)  # x0, y0, x1, y1 of the player sprite (excluded from counts)


# DEFAULT_GRID = Grid()


@dataclass
class GrassMap:
    grass: set = field(default_factory=set)  # every grass tile
    edge: set = field(default_factory=set)  # grass touching non-grass (NOT usable)
    valid_grass: set = field(default_factory=set)  # grass you may stand on
    other: set = field(default_factory=set)  # known non-grass tiles
    unknown: set = field(default_factory=set)  # cut off by the frame / hidden
    fractions: dict = field(default_factory=dict)  # per-tile green share, for tuning


# ---------------------------------------------------------------------------
# 2-4. tile classification + edge detection
# ---------------------------------------------------------------------------
def classify_tiles(
    frame,
    grid: Grid,
    exclude_boxes=(PLAYER_BOX_720x620,),
    fill_unknown=True,
    adaptive_color=True,
    sample_tile=(0, 1),
):
    """
    exclude_boxes : pixel boxes (x0, y0, x1, y1) ignored in the counts (player sprite, NPCs)
    fill_unknown  : guess hidden (not cut-off) tiles from their known neighbors
    adaptive_color: learn the grass hue from `sample_tile` (must be grass) instead of
                    using the fixed thresholds - use if lighting tints are strong
    """
    H, W = frame.shape[:2]
    if adaptive_color:
        hue, sat = learn_grass_color(frame, grid, sample_tile)
        green = grass_mask(frame, hue, sat)
    else:
        green = grass_mask(frame)

    # Boolean mask to remove
    valid = np.ones((H, W), bool)
    for x0, y0, x1, y1 in exclude_boxes:
        valid[max(y0, 0) : y1, max(x0, 0) : x1] = False

    grass_map = GrassMap()
    for dx, dy in grid.tile_offsets(W, H):
        xa, ya, xb, yb = grid.rect(dx, dy)
        full_area = (xb - xa) * (yb - ya)

        xa_, ya_ = int(round(max(xa, 0))), int(round(max(ya, 0)))
        xb_, yb_ = int(round(min(xb, W))), int(round(min(yb, H)))
        if xb_ <= xa_ or yb_ <= ya_:
            continue

        v = valid[ya_:yb_, xa_:xb_]
        # If tile is partially visible and can not be determined, add it to unknown.
        if v.sum() / full_area < MIN_VISIBLE_FRACTION:
            grass_map.unknown.add((dx, dy))
            continue

        frac = float(green[ya_:yb_, xa_:xb_][v].mean())
        grass_map.fractions[(dx, dy)] = round(frac, 3)
        # If tile includes mostly grass, then add it as grass tile coordinate.
        # Otherwise, add it to other.
        (grass_map.grass if frac >= GRASS_TILE_FRACTION else grass_map.other).add((dx, dy))

    n4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    if fill_unknown:
        for t in sorted(grass_map.unknown):
            xa, ya, xb, yb = grid.rect(*t)
            if xa < 0 or ya < 0 or xb > W or yb > H:
                continue  # outside the frame: genuinely unknown
            # fmt: off
            votes = [(t[0] + a, t[1] + b) in grass_map.grass
                    for a, b in n4 
                    if (t[0] + a, t[1] + b) in grass_map.grass | grass_map.other]
            # Vote: if more than half of the known neighbors are grass, then classify this tile as grass.
            if votes:
                (grass_map.grass if sum(votes) * 2 > len(votes) else grass_map.other).add(t)
        # Remove any newly classified tiles from unknown.
        grass_map.unknown -= grass_map.grass | grass_map.other

    neighbor_tiles = n4 + [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    # Mark edge grass tiles: any grass tile that touches a non-grass tile is an edge tile.
    for t in grass_map.grass:
        if any((t[0] + a, t[1] + b) in grass_map.other for a, b in neighbor_tiles):
            grass_map.edge.add(t)

    # Mark interior grass tiles: any grass tile that is not an edge tile.
    grass_map.valid_grass = grass_map.grass - grass_map.edge

    # DEBUG
    # t = (4, 0)
    # print(t in grass_map.valid_grass, t in grass_map.edge, t in grass_map.unknown, grass_map.fractions.get(t))

    # Filter interior grass tiles to only include those that are within the shaking grass spawn range of the player tile.
    grass_map.valid_grass = {tile for tile in grass_map.valid_grass if max(abs(tile[0]), abs(tile[1])) <= 4}

    return grass_map


# ---------------------------------------------------------------------------
# outlines + debug drawing
# ---------------------------------------------------------------------------
def tile_outline(gm: GrassMap, shape, grid: Grid):
    """Tile-aligned outline polygons of the whole grass area."""
    H, W = shape[:2]
    m = np.zeros((H, W), np.uint8)
    for t in gm.grass:
        xa, ya, xb, yb = grid.rect(*t)
        cv2.rectangle(
            m,
            (int(round(xa)), int(round(ya))),
            (int(round(xb)) - 1, int(round(yb)) - 1),
            255,
            -1,
        )
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [c[:, 0, :] for c in cs]


def pixel_outline(frame, close=17, min_area=2000):
    """Organic pixel-level outline: close the teal gaps between clumps, then trace."""
    m = cv2.morphologyEx(
        grass_mask(frame).astype(np.uint8) * 255,
        cv2.MORPH_CLOSE,
        np.ones(
            (close, close),
            np.uint8,
        ),
    )
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [cv2.approxPolyDP(c, 3, True)[:, 0, :] for c in cs if cv2.contourArea(c) >= min_area]


def draw_overlay(frame, gm: GrassMap, grid: Grid, path=SRC_DIR / "assets/images/local/pokeradar" / "grass_overlay.png"):
    img, layer = frame.copy(), frame.copy()

    def fill(tiles, color):
        for t in tiles:
            xa, ya, xb, yb = grid.rect(*t)
            cv2.rectangle(
                img=layer,
                pt1=(int(round(xa)), int(round(ya))),
                pt2=(int(round(xb)), int(round(yb))),
                color=color,
                thickness=-1,
            )

    fill(gm.valid_grass, (0, 200, 0))  # green  = usable grass
    fill(gm.edge, (0, 165, 255))  # orange = edge grass (forbidden)
    fill(gm.other, (0, 0, 200))  # red    = not grass

    # Blend the overlay with the original image to create a semi-transparent effect.
    img = cv2.addWeighted(layer, 0.38, img, 0.62, 0)

    # Draw the tile-aligned outline polygons of the whole grass area in magenta.
    for poly in tile_outline(gm, frame.shape, grid):
        cv2.polylines(
            img,
            [poly.reshape(-1, 1, 2)],
            True,
            (255, 0, 255),  # RGB
            3,
        )

    cv2.imwrite(path, img)
    return img


# ---------------------------------------------------------------------------
# one-time calibration helper
# ---------------------------------------------------------------------------
def calibrate(frame):
    """
    Print the teal gap lines found in a frame so you can re-fit Grid for a new
    capture size.
    Rows: fit y(k) = r0 + r1*k + r2*k^2 through the row troughs.
    Columns: fit c0 + pitch*j from the bottom band; compare top vs bottom band to get m, cx.
    """
    from scipy.signal import find_peaks

    G = grass_mask(frame)
    R = (
        cv2.morphologyEx(
            G.astype(np.uint8),
            cv2.MORPH_CLOSE,
            np.ones((17, 17), np.uint8),
        )
        > 0
    )
    rw = R.sum(axis=1)
    P = np.where(rw > 120, (G & R).sum(axis=1) / np.maximum(rw, 1), 1.0)
    rows, _ = find_peaks(-P, distance=40, prominence=0.08)
    print("row troughs  :", rows.tolist())
    H = frame.shape[0]
    for name, (y0, y1) in {"top band": (H // 5, H // 3), "bottom band": (H * 11 // 20, H - 10)}.items():
        cw = R[y0:y1].sum(axis=0)
        Pc = np.where(cw > (y1 - y0) * 0.6, (G & R)[y0:y1].sum(axis=0) / np.maximum(cw, 1), 1.0)
        cols, _ = find_peaks(-Pc, distance=40, prominence=0.08)
        print(f"col troughs ({name}):", cols.tolist())


if __name__ == "__main__":

    pokeradar_area_img_location = SRC_DIR / "assets/images/local/pokeradar/pokeradar_area_frames"
    start_frame_path = pokeradar_area_img_location / f"pokeradar_area_frame0.png"

    frame = cv2.imread(str(start_frame_path))

    # GRID_720x620 = Grid(
    #     r0=45.76,
    #     r1=50.118,
    #     r2=0.6212,
    #     c0=14.56,
    #     pitch=62.82,
    #     y_ref=445.0,
    #     cx=355.0,
    #     m=2.118e-4,
    #     anchor=(360, 285),
    # )

    # TODO: GET THE PLAYER ANCHOR DYNAMICALLY FROM THE PLAYER SPRITE, NOT HARDCODED

    grid, info = auto_calibrate(frame, anchor=(360, 285))
    draw_grid_check(frame, grid)  # writes grid_check.png to eyeball it

    gm = classify_tiles(frame, grid=grid, exclude_boxes=(PLAYER_BOX_720x620,))  # frame = BGR screenshot, player standing still

    print(f"\nWe got a grass map with {len(gm.grass)} grass tiles")
    print(len(gm.edge), "edge tiles (forbidden)")
    print(len(gm.valid_grass), "interior tiles (valid)")
    print(len(gm.other), "other tiles (not grass)")
    print(len(gm.unknown), "unknown tiles.")

    print("\ninterior:", json.dumps(list(tuple(g) for g in gm.valid_grass)))
    print("\nedge:", json.dumps(list(tuple(g) for g in gm.edge)))
    print("\nother:", json.dumps(list(tuple(g) for g in gm.other)))
    print("\nunknown:", json.dumps(list(tuple(g) for g in gm.unknown)))
    # gm.interior  # {(dx, dy), ...} grass you may use
    # gm.edge  # forbidden edge grass
    # gm.other  # known non-grass
    # gm.unknown  # cut off by the frame border

    draw_overlay(frame, gm, grid)  # debug image like grass_overlay.png
    tile_outline(gm, frame.shape, grid)  # tile-aligned outline polygons
    pixel_outline(frame)  # organic pixel-level outline
