"""Paints and places the parts that were sculpted with clay.py."""
import os
import numpy as np
from forge import Canvas


class Skin(Canvas):
    """The picture of one sculpted part. It knows where on the part every spot is, and how deep or raised it lies."""

    def __init__(self, folder, name):
        q = np.load(os.path.join(folder, f"sculpt_{name}.npz"))
        side = int(q["side"])
        super().__init__(side, side, 1)
        every = max(1, round(side / self.w))
        pick = lambda n: np.asarray(q[n], float)[every // 2::every, every // 2::every][:self.h, :self.w]
        self.open, self.proud, self.kinds = np.clip(pick("open"), 0, 1), pick("proud"), pick("kinds")
        self.kinds = self.kinds / (self.kinds.sum(-1, keepdims=True) + 1e-9)
        self.lean, self.on = pick("normal"), pick("used").astype(bool)
        self.lean[~self.on] = [0, 0, 1]
        self.x, self.y, self.z = np.moveaxis(pick("spot"), -1, 0)
        # How many dots of the picture there are on each centimetre of the part.
        P, T, uv = q["P"], q["T"], q["uv"] * self.w
        area = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum()
        a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        flat = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()
        self.dots = np.sqrt(flat / area)

    def read(self, flat, x, y):
        """Reads a flat drawing at two coordinates of every spot."""
        a, b = np.clip(x * flat.scale - .5, 0, flat.w - 1.001), np.clip(y * flat.scale - .5, 0, flat.h - 1.001)
        i, j = a.astype(int), b.astype(int)
        u, v = a - i, b - j
        m = flat.height
        return m[j, i] * (1 - u) * (1 - v) + m[j, i + 1] * u * (1 - v) + m[j + 1, i] * (1 - u) * v + m[j + 1, i + 1] * u * v

    def carve(self, mask, depth):
        """Presses a drawing into the surface, or raises it if the depth is below zero. Depth is in centimetres."""
        self.height -= mask * depth * self.dots / self.scale


def piece(folder, name, uv, at=(0, 0, 0)):
    """The light model of a sculpted part, with its mirrored other half."""
    q = np.load(os.path.join(folder, f"sculpt_{name}.npz"))
    P, T, spots, side = q["P"], q["T"], q["uv"], float(q["side"])
    spots = uv(spots[..., 0].ravel() * side, spots[..., 1].ravel() * side)
    P, n = P[T.ravel()], T.size
    T = np.arange(n).reshape(-1, 3)
    if not q["half"]:
        return P + at, spots, T
    return np.concatenate([P, P * [1, -1, 1]]) + at, np.concatenate([spots, spots]), np.concatenate([T, T[:, ::-1] + n])
