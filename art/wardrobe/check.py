"""Counts spots where skin comes through the clothes in many poses. Runs inside Blender: check.py -- outfit [outfit ...]"""
import os
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
body = np.load(os.path.join(HERE, "local", os.environ.get("CE_BODY", "body") + ".npz"))
J, BP, BF, BW, BG = (body[k] for k in ("J", "P", "F", "W", "G"))
PARENT = {0: None, 1: 0, 2: 1, 3: 2, 4: 3, 5: 0, 6: 5, 7: 6, 8: 7, 9: 0, 10: 9, 11: 10, 12: 11, 13: 12, 14: 11, 15: 14, 16: 15, 17: 16, 18: 17, 19: 18, 20: 19, 21: 11, 22: 21, 23: 22, 24: 23, 25: 24, 26: 25, 27: 26}
FLIP = np.diag([-1.0, 1, 1])


def turn(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


ALONG = J[26] - J[24]
SIDE = np.cross(ALONG, [0, 1.0, 0])


def arm(drop=40, fore=15, twist=0, flex=0, wag=0, swing=0, bend=0, out=0, knee=0):
    """The same pose on both sides, given for the right."""
    p = {22: turn([0, 1, 0], drop) @ turn([1, 0, 0], swing), 24: turn([1, 0, 0], fore) @ turn(ALONG, twist * .25), 25: turn(ALONG, twist * .4), 26: turn(ALONG, twist * .35) @ turn(SIDE, flex) @ turn([0, 1, 0], wag),
         5: turn([1, 0, 0], bend) @ turn([0, 1, 0], -out), 6: turn([1, 0, 0], -knee)}
    p.update({k - 7 if k > 20 else k - 4: FLIP @ m @ FLIP for k, m in list(p.items())})
    return p


POSES = {"stand": arm(42, 15, 0), "stand palms in": arm(42, 18, 50), "stand palms back": arm(42, 18, -50), "wrist up": arm(40, 20, 20, 30), "wrist down": arm(40, 20, 20, -30), "wrist side": arm(40, 20, 0, 0, 20), "wrist other side": arm(40, 20, 0, 0, -20),
         "ride": arm(35, 55, 40, bend=62, out=24, knee=60), "run": arm(38, 60, 40, swing=25, bend=35, knee=30), "guard": arm(15, 80, 40, 15), "arms up": arm(-25, 40, 20)}


def skin(P, W, pose):
    M = {}
    for k in range(28):
        r = pose.get(k, np.eye(3))
        L = np.eye(4)
        L[:3, :3], L[:3, 3] = r, J[k] - r @ J[k]
        M[k] = (M[PARENT[k]] if PARENT[k] is not None else np.eye(4)) @ L
    return np.einsum("nij,nj->ni", np.einsum("nk,kij->nij", W, np.stack([M[k] for k in range(28)])), np.c_[P, np.ones(len(P))])[:, :3]


def flat(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    return P[F].mean(1), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def covered(tr, C, N, reach):
    return np.array([tr.ray_cast(Vector(c + n * 1e-4), Vector(n), reach)[0] is not None for c, n in zip(C, N)])


for outfit in sys.argv[sys.argv.index("--") + 1:]:
    d = np.load(os.path.join(HERE, "local", outfit + ".shape.npz"))
    items = [str(i) for i in d["items"]]
    n = np.cumsum([0] + [len(d[i + "|P"]) for i in items])
    P, W = np.concatenate([d[i + "|P"] for i in items]), np.concatenate([d[i + "|W"] for i in items])
    T = np.concatenate([d[i + "|T"] + s for i, s in zip(items, n)])
    use = BG[BF].max(1) < 2
    F = BF[use]
    C, N = flat(BP, F)
    # Only skin that is under cloth on every side counts.
    under = covered(BVHTree.FromPolygons(P.tolist(), T.tolist(), all_triangles=True), C, N, .07)
    print(f"{outfit}: {under.sum()} covered spots")
    for name, pose in POSES.items():
        Q, B = skin(P, W, pose), skin(BP, BW, pose)
        tr = BVHTree.FromPolygons(Q.tolist(), T.tolist(), all_triangles=True)
        c, m = flat(B, F)
        bare = under & ~covered(tr, c, m, .09)
        out = []
        for i in np.flatnonzero(bare):
            q, k, _, r = tr.find_nearest(Vector(c[i]))
            if r < .03 and (Vector(c[i]) - q).dot(k) > .0004:
                out.append((i, r))
        if out:
            i, r = np.array([o[0] for o in out]), np.array([o[1] for o in out])
            where = {}
            for x, y, z in C[i]:
                key = "hand" if abs(x) > .66 else "wrist" if abs(x) > .55 else "forearm" if abs(x) > .43 else "upper arm" if abs(x) > .21 else "neck" if z > 1.44 else "chest" if z > 1.0 else "legs"
                where[key] = where.get(key, 0) + 1
            print(f"   {name}: {len(out)} spots, up to {r.max() * 1000:.1f} mm, {where}")
