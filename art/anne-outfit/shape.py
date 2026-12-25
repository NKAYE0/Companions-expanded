"""The body measurements and the cross-section of the coat at each height. Works inside Blender as well."""
import numpy as np

CLOSED_TO = 1.375


def curve(x, xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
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


# Height, half width, front and back of the fitted part.
FIT = np.array([
    [1.040, .183, .172, -.088], [1.080, .168, .169, -.072], [1.110, .157, .168, -.062], [1.140, .149, .169, -.060], [1.170, .146, .173, -.065],
    [1.230, .151, .176, -.080], [1.290, .166, .183, -.097], [1.330, .176, .186, -.105], [1.370, .190, .172, -.110], [1.410, .197, .136, -.111],
    [1.440, .197, .110, -.108], [1.465, .191, .092, -.103], [1.485, .176, .080, -.096], [1.500, .150, .073, -.088], [1.512, .124, .069, -.082], [1.524, .102, .066, -.077]])


def section(phi, z, grow=0.0, n=2.35):
    """A point on the fitted coat. phi 0 is the front and grows towards +X."""
    a, f, b = (curve(z, FIT[:, 0], FIT[:, i]) for i in (1, 2, 3))
    s, c = np.sin(phi), np.cos(phi)
    mid = (f + b) / 2
    x = (a + grow) * np.sign(s) * np.abs(s) ** (2 / n)
    y = mid + ((f - b) / 2 + grow) * np.sign(c) * np.abs(c) ** (2 / n)
    return np.stack(np.broadcast_arrays(x, y, z), -1)


def edges(z):
    """Where the two front edges sit: the studded one on +X and the one under it. They part at the neck and below the belt."""
    right = curve(z, [.36, .55, .75, .95, 1.10, 1.30, CLOSED_TO, 1.45, 1.53], [.10, .08, .04, -.02, -.07, -.07, -.05, .20, .42])
    left = curve(z, [.36, .55, .75, .95, 1.10, 1.30, CLOSED_TO, 1.45, 1.53], [-.16, -.10, -.02, .06, .10, .10, .08, -.20, -.42])
    return right, left


def body_samples(path, count=60000):
    """Points spread over the body with their outward direction."""
    d = np.load(path)
    P, F = d["P"], d["F"]
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    fn = np.cross(b - a, c - a)
    area = np.linalg.norm(fn, axis=1)
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    rng = np.random.default_rng(1)
    t = rng.choice(len(F), count, p=area / area.sum())
    u, v = rng.random(count), rng.random(count)
    over = u + v > 1
    u[over], v[over] = 1 - u[over], 1 - v[over]
    w = np.stack([1 - u - v, u, v], 1)
    mix = lambda A: (A[F[t]] * w[..., None]).sum(1)
    n = mix(N)
    return mix(P), n / np.linalg.norm(n, axis=1, keepdims=True), mix(d["W"])
