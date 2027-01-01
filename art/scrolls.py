"""Scroll and vine drawings shared by the jewelled weapons."""
import numpy as np
from forge import follow


def curl(pen, x, y, r, a, way=1, turns=1.25, thin=.07, fill=255, leaves=True):
    """A spiral scroll with a bud in the middle and small leaves outside. It starts at angle a."""
    t = np.linspace(0, 1, 46)
    q, rr = a + way * turns * 2 * np.pi * t, r * (1 - .80 * t ** .85)
    path = np.stack([x + rr * np.cos(q), y + rr * np.sin(q)], 1)
    pen.stroke(path, thin, thin * 1.35, fill)
    pen.dot(*path[-1], thin * 2.3, fill)
    if leaves:
        for f in (.10, .24, .38):
            i = int(f * 45)
            o, g = np.array([np.cos(q[i]), np.sin(q[i])]), np.array([-np.sin(q[i]), np.cos(q[i])]) * way
            l = r * .42
            pen.stroke(follow([path[i], path[i] + o * l * .45 + g * l * .35, path[i] + o * l * .55 + g * l * 1.0], 9), thin * 1.5, thin * .35, fill)


def vine(pen, path, half, thin=.07, fill=255, gap=1.5):
    """A stem with scrolls to both sides, as wide as the room it has."""
    path = follow(path, 400)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    out = np.stack([way[:, 1], -way[:, 0]], 1)
    at, side, stem = 0.0, 1, []
    while at < run[-1]:
        i = min(int(np.searchsorted(run, at)), 399)
        r = max(.16, float(half(run[i] / run[-1])) * .46)
        c = path[i] + out[i] * side * r * .95
        a = np.arctan2(*(-out[i] * side)[::-1])
        curl(pen, *c, r, a, side, 1.25, thin, fill, r > .26)
        stem.append(path[i] + out[i] * side * r * -.05)
        p = path[i] - out[i] * side * r * 1.15
        pen.dot(*p, thin * 1.5, fill)
        for d in (-1, 1):
            pen.dot(*(p + way[i] * d * thin * 3.4), thin * .9, fill)
        at += r * gap
        side = -side
    if len(stem) > 2:
        pen.stroke(follow(stem, 300), thin * 1.2, thin * .8, fill)
