"""Small helpers shared by the shaping and painting steps."""
import numpy as np


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(x, xs, ys):
    """A smooth line through a table of points."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    if xs[0] > xs[-1]:
        xs, ys = xs[::-1], ys[::-1]
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(ys)
    same = d[:-1] * d[1:] > 0
    m[1:-1][same] = 2 * d[:-1][same] * d[1:][same] / (d[:-1][same] + d[1:][same])
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
    t = (x - xs[i]) / h[i]
    return ys[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1)


def pack(areas, size, gap=6):
    """Finds the largest scale at which every area fits in the picture and returns x, y, width and height for each."""
    def attempt(scale):
        want = sorted(((k, max(20, int(s[0] * w * scale)), max(20, int(s[1] * w * scale))) for k, (s, w) in areas.items()), key=lambda q: (-q[2], -q[1]))
        # Free space is a skyline of (x, y, width) steps.
        sky, out = [(0, 0, size)], {}
        for k, w, h in want:
            if w + gap > size:
                return None
            best = None
            for i, (x, _, _) in enumerate(sky):
                if x + w + gap > size:
                    continue
                y, need, j = 0, w + gap, i
                while need > 0:
                    y = max(y, sky[j][1])
                    need -= sky[j][2]
                    j += 1
                if y + h + gap <= size and (best is None or (y + h, x) < best[:2]):
                    best = (y + h, x, y)
            if best is None:
                return None
            _, x, y = best
            out[k] = (x + gap // 2, y + gap // 2, w, h)
            new, end = [], x + w + gap
            for a, b, c in sky:
                if a < x:
                    new.append((a, b, min(c, x - a)))
                if a + c > end:
                    s = max(a, end)
                    new.append((s, b, a + c - s))
            sky = sorted(new + [(x, y + h + gap, w + gap)])
        return out
    low, high, best = 50.0, 6000.0, None
    for _ in range(26):
        mid = (low + high) / 2
        r = attempt(mid)
        if r:
            low, best = mid, r
        else:
            high = mid
    assert best, "the picture is too small"
    print(f"picture detail {low:.0f} dots per metre, {sum(b[2] * b[3] for b in best.values()) / size ** 2:.0%} used")
    return best
