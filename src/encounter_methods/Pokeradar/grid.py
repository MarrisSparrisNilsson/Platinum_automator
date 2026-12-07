from dataclasses import dataclass

import numpy as np


# ---------------------------------------------------------------------------
# Grid model (calibrated for a 649 x 583 capture)
# ---------------------------------------------------------------------------
@dataclass
class Grid:

    # row boundaries:  y(k) = r0 + r1*k + r2*k^2          (rows grow taller downward)
    r0: float = 45.76
    r1: float = 50.118
    r2: float = 0.6212
    # column boundaries at reference height y_ref:  X_j = c0 + pitch*j
    c0: float = 14.56
    pitch: float = 62.82
    y_ref: float = 445.0
    # perspective: columns shrink toward cx as you go up
    cx: float = 355.0
    m: float = 2.118e-4
    # any pixel inside the player's tile
    anchor: tuple = (360, 285)

    def __post_init__(self):
        ax, ay = self.anchor
        self.kp = int(np.floor(self._k_of_y(ay)))
        ym = (self.y(self.kp) + self.y(self.kp + 1)) / 2
        self.jp = int(np.floor((self._cx_inverse(ax, ym) - self.c0) / self.pitch))

    # --- rows ---
    def y(self, k):
        return self.r0 + self.r1 * k + self.r2 * k * k

    def _k_of_y(self, y):
        # # invert the quadratic (positive root)
        # a, b, c = self.r2, self.r1, self.r0 - y
        # return (-b + np.sqrt(b * b - 4 * a * c)) / (2 * a)

        # invert y(k) = r0 + r1*k + r2*k^2 (pick the root where y grows with k)
        a, b, c = self.r2, self.r1, self.r0 - y
        if abs(a) < 1e-9:
            return -c / b
        d = np.sqrt(max(b * b - 4 * a * c, 0.0))
        for s in (1, -1):
            k = (-b + s * d) / (2 * a)
            if b + 2 * a * k > 0:
                return k
        return (-b + d) / (2 * a)

    # --- columns ---
    def _scale(self, y):
        return 1.0 + self.m * (y - self.y_ref)

    def x(self, j, y):
        return self.cx + (self.c0 + self.pitch * j - self.cx) * self._scale(y)

    def _cx_inverse(self, x, y):
        return self.cx + (x - self.cx) / self._scale(y)

    # --- tiles ---
    def rect(self, dx, dy):
        """
        dx, dy : tile offsets relative to the player tile
        k : row index of the tile (dy offset from player tile)
        j : column index of the tile (dx offset from player tile)

        kp : row index of the player tile
        jp : column index of the player tile

        Returns: (x0, y0, x1, y1) in pixels of tile (dx, dy) relative to the player tile.
        """
        k = self.kp + dy
        y0 = self.y(k)
        y1 = self.y(k + 1)

        ym = (y0 + y1) / 2
        j = self.jp + dx

        x0 = self.x(j, ym)
        x1 = self.x(j + 1, ym)

        return (x0, y0, x1, y1)

    def tile_offsets(self, w, h):
        out = []
        for dy in range(-self.kp - 6, 20):
            _, y0, _, y1 = self.rect(0, dy)
            if y1 <= 0 or y0 >= h:
                continue
            for dx in range(-self.jp - 2, 20):
                x0, _, x1, _ = self.rect(dx, dy)
                if x1 <= 0 or x0 >= w:
                    continue
                out.append((dx, dy))
        return out
