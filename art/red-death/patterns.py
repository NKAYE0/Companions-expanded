"""Patterns shared by the sculpting and painting steps."""
import numpy as np


def soft(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def scales(u, v, long, wide):
    """Overlapping scales. Each rises towards its free end, which points to lower v. Returns a height from 0 to 1."""
    best = np.zeros(np.broadcast(u, v).shape, np.float32)
    row = np.floor(v / long)
    for back in (0, 1):
        r = row + back
        shift = (r % 2) * .5
        cu = (np.floor(u / wide - shift + .5) + shift) * wide
        # From the root of the scale (1) down to its tip (0) and past.
        t = (v - (r - .55) * long) / (1.55 * long)
        x = (u - cu) / (wide * .56)
        rim = np.sqrt(np.clip(t, 0, 1) * 1.9) * np.where(t < .5, 1, 1)
        inside = (np.abs(x) < np.minimum(rim, 1.0)) & (t > 0) & (t < 1.05)
        edge = np.clip((np.minimum(rim, 1) - np.abs(x)) / .28, 0, 1)
        h = (1.02 - t) * (.55 + .45 * np.sqrt(edge)) + .10 * np.exp(-(x / .16) ** 2)
        best = np.maximum(best, np.where(inside, h, 0))
    return best
