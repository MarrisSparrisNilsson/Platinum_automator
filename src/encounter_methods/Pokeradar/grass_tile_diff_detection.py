"""
tile_diff.py
============
Compare two screenshots and report WHICH TILES changed, as whole-number
offsets relative to the tile the player is standing on.

    (0, 0)   = player's own tile
    (+1, 0)  = one tile to the right      (-1, 0) = one tile to the left
    (0, +1)  = one tile DOWN              (0, -1) = one tile UP

Why per-tile instead of raw contours?
    A change (e.g. a grass clump appearing) is often drawn as several small
    fragments, and can spill a few pixels over a tile border. Counting changed
    pixels inside each grid cell and thresholding the fraction is stable
    against both problems and always yields whole-number positions.
"""

import cv2
import numpy as np

from src.definitions import SRC_DIR

# ---------------------------------------------------------------------------
# Calibration (measured from your screenshots, 573 x 506 px)
# ---------------------------------------------------------------------------
TILE_W = 63.0  # tile width  in pixels
TILE_H = 55.5  # tile height in pixels
PLAYER_TILE_TOPLEFT = (258, 214)  # (x, y) of the top-left corner of the player's tile

PIXEL_THRESH = 40  # per-pixel brightness change that counts as "changed" (0-255)
CLOSE_KERNEL = 11  # merges the fragments of one changed object into a single blob
MIN_AREA = 150  # blobs smaller than this many pixels are noise
COMPACT_LIMIT = 1.25  # blob up to 1.25 tiles wide/tall = a single-tile change
LARGE_TILE_FRACTION = 0.15  # for big blobs (moving sprites): tiles need this share changed
MIN_VISIBLE = 0.6  # for big blobs: skip tiles <60% inside the frame


def match_lighting(prev, curr):
    """Scale `curr` so its per-channel mean equals `prev`'s.
    Cancels a global brightness shift (time of day) between the two frames."""
    gain = prev.reshape(-1, 3).mean(0) / np.maximum(curr.reshape(-1, 3).mean(0), 1e-6)
    return np.clip(curr.astype(np.float32) * gain, 0, 255).astype(np.uint8)


def _tile_of(px, py):
    """Whole-number tile offset (dx, dy) containing pixel (px, py)."""
    ox, oy = PLAYER_TILE_TOPLEFT
    return int(np.floor((px - ox) / TILE_W)), int(np.floor((py - oy) / TILE_H))


def detect_changed_tiles(
    prev,
    curr,
    ignore=(),
    normalize_lighting=True,
):
    """
    Parameters
    ----------
    prev, curr : BGR images of identical size
    ignore     : iterable of (dx, dy) tile offsets to skip (e.g. the player's own
                    tile, or a tile where an NPC walks around)
    Returns    : list of dicts {"offset": (dx, dy), "area": int, "kind": str},
                    sorted by row then column
    """
    # TODO: Add functionality to check for different grass types
    #       (e.g. dark grass, light grass or shiny grass)

    if prev.shape != curr.shape:
        raise ValueError("Frames must be the same size")
    if normalize_lighting:
        curr = match_lighting(prev, curr)

    diff = cv2.absdiff(
        cv2.GaussianBlur(prev, (3, 3), 0),
        cv2.GaussianBlur(curr, (3, 3), 0),
    ).max(axis=2)
    mask = ((diff > PIXEL_THRESH).astype(np.uint8)) * 255
    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_CLOSE,
        np.ones((CLOSE_KERNEL, CLOSE_KERNEL), np.uint8),
    )

    H, W = mask.shape
    ox, oy = PLAYER_TILE_TOPLEFT
    ignore = set(ignore)
    found = {}

    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < MIN_AREA:
            continue

        if w <= COMPACT_LIMIT * TILE_W and h <= COMPACT_LIMIT * TILE_H:
            # compact blob -> exactly one tile: the one holding the blob's centre
            off = _tile_of(x + w / 2, y + h / 2)
            if off not in ignore:
                found[off] = {"offset": off, "area": int(area), "kind": "tile"}
        else:
            # large blob (e.g. a walking NPC) -> every tile it substantially covers
            comp = labels == i
            dx0, dy0 = _tile_of(x, y)
            dx1, dy1 = _tile_of(x + w - 1, y + h - 1)
            for dy in range(dy0, dy1 + 1):
                for dx in range(dx0, dx1 + 1):
                    if (dx, dy) in ignore:
                        continue
                    xa, xb = ox + dx * TILE_W, ox + (dx + 1) * TILE_W
                    ya, yb = oy + dy * TILE_H, oy + (dy + 1) * TILE_H
                    xa_, xb_ = int(round(max(xa, 0))), int(round(min(xb, W)))
                    ya_, yb_ = int(round(max(ya, 0))), int(round(min(yb, H)))
                    if xb_ <= xa_ or yb_ <= ya_:
                        continue
                    if (xb_ - xa_) * (yb_ - ya_) / (TILE_W * TILE_H) < MIN_VISIBLE:
                        continue
                    cnt = int(comp[ya_:yb_, xa_:xb_].sum())
                    if cnt / ((xb_ - xa_) * (yb_ - ya_)) >= LARGE_TILE_FRACTION:
                        found[(dx, dy)] = {"offset": (dx, dy), "area": cnt, "kind": "large-blob"}

    return sorted(found.values(), key=lambda r: (r["offset"][1], r["offset"][0]))


# ---------------------------------------------------------------------------
# Multi-frame consensus
# ---------------------------------------------------------------------------


def make_baseline(frames):
    """
    Per-pixel MEDIAN of several frames (lighting-matched to the first one).
    A median ignores things that appear in only a minority of frames (a passing
    NPC, a one-frame flicker), whereas a plain mean would leave a ghost of them.
    """
    frames = list(frames)
    if len(frames) == 1:
        return frames[0]
    ref = frames[0]
    aligned = [ref] + [match_lighting(ref, f) for f in frames[1:]]
    return np.median(np.stack(aligned), axis=0).astype(np.uint8)


def detect_changed_tiles_multi(
    before_frames,
    after_frames,
    min_vote=0.6,
    ignore=(),
    normalize_lighting=True,
):
    """
    Consensus version of detect_changed_tiles().

    before       : one BGR frame, or a list of frames (-> median baseline)
    after_frames : list of BGR frames taken after the change
    min_vote     : a tile is reported only if it was flagged in at least this
                    share of the after-frames (0.6 = 60 %)

    Returns list of {"offset": (dx, dy), "votes": share 0-1, "mean_area": px},
    sorted by row then column.
    """
    if not isinstance(before_frames, (list, tuple)):
        before_frames = [before_frames]
    baseline = make_baseline(before_frames)

    tally = {}
    for frame in after_frames:
        for r in detect_changed_tiles(baseline, frame, ignore, normalize_lighting):
            # Setdefault: if the tile offset is not yet in the dict, create a new list for it.
            tally.setdefault(r["offset"], []).append(r["area"])

    n = len(after_frames)
    out = [
        {
            "offset": off,
            "votes": round(len(a) / n, 2),
            "mean_area": int(np.mean(a)),
        }
        for off, a in tally.items()
        if len(a) / n >= min_vote
    ]
    return sorted(out, key=lambda r: (r["offset"][1], r["offset"][0]))


def draw_debug(curr, results, path=SRC_DIR / "assets/images/local/pokeradar" / "tile_diff_debug.png"):
    """Overlay the tile grid and the flagged tiles so you can verify calibration."""
    img = curr.copy()
    H, W = img.shape[:2]
    ox, oy = PLAYER_TILE_TOPLEFT

    # grid lines
    k = int(np.floor(-ox / TILE_W))
    while ox + k * TILE_W < W:
        x = int(round(ox + k * TILE_W))
        cv2.line(
            img,
            (x, 0),
            (x, H),
            (255, 255, 255),
            1,
        )
        k += 1
    k = int(np.floor(-oy / TILE_H))
    while oy + k * TILE_H < H:
        y = int(round(oy + k * TILE_H))
        cv2.line(
            img,
            (0, y),
            (W, y),
            (255, 255, 255),
            1,
        )
        k += 1

    # player tile (green) and changed tiles (red)
    def box(dx, dy, color, t):
        p1 = (
            int(round(ox + dx * TILE_W)),
            int(round(oy + dy * TILE_H)),
        )
        p2 = (
            int(round(ox + (dx + 1) * TILE_W)),
            int(round(oy + (dy + 1) * TILE_H)),
        )
        cv2.rectangle(img, p1, p2, color, t)
        return p1

    box(0, 0, (0, 255, 0), 2)
    for r in results:
        dx, dy = r["offset"]
        p = box(dx, dy, (0, 0, 255), 3)
        cv2.putText(
            img=img,
            text=f"{dx},{dy}",
            org=(p[0] + 4, p[1] + 20),
            fontFace=cv2.FONT_HERSHEY_SIMPLEX,
            fontScale=0.6,
            color=(0, 255, 255),
            thickness=2,
        )
    cv2.imwrite(path, img)
    print(f"debug overlay -> {path}")


if __name__ == "__main__":
    import sys

    prev = cv2.imread(sys.argv[1])
    curr = cv2.imread(sys.argv[2])
    res = detect_changed_tiles(prev, curr)
    for r in res:
        print(f"tile {r['offset']}  area={r['area']}px  ({r['kind']})")
    draw_debug(curr, res)

    before_frames = [cv2.imread(p) for p in ("b1.png", "b2.png", "b3.png")]  # or a single frame
    after_frames = [cv2.imread(p) for p in ("a1.png", "a2.png", "a3.png", "a4.png", "a5.png")]

    changes = detect_changed_tiles_multi(
        before_frames,
        after_frames,
        min_vote=0.6,
        ignore={(0, 0)},
    )
    # [{'offset': (1, 0), 'votes': 1.0, 'mean_area': 264}, ...]
