"""Shared tools for sculpting in Blender and keeping the fine detail in pictures. Shapes are built as clay, then turned into light models.
Every part is mirrored at y = 0 unless it is made with half=False. Use it from a sculpt.py that Blender runs."""
import os
import sys
import bpy
import numpy as np
import openvdb

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def soft(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(points, n):
    """A rounded line through a few points."""
    p = np.asarray(points, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        k = np.linspace(0, 1, 16, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k ** 2 + (3 * b - a - 3 * c + d) * k ** 3))
    out = np.concatenate(out + [p[-1:]])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))])
    at = np.linspace(0, run[-1], n)
    return np.stack([np.interp(at, run, out[:, i]) for i in range(p.shape[1])], 1)


class Clay:
    """A block of space that holds the distance to the surface at every spot. Shapes are added or cut away."""

    def __init__(self, low, high, step):
        self.low, self.step = np.array(low, float), step
        self.n = np.ceil((np.array(high) - self.low) / step).astype(int) + 1
        self.f = np.full(self.n, 9.0, np.float32)
        self.kind = np.zeros(self.n, np.uint8)

    def part(self, low, high):
        a = np.clip(np.floor((np.asarray(low) - self.low) / self.step).astype(int), 0, self.n)
        b = np.clip(np.ceil((np.asarray(high) - self.low) / self.step).astype(int) + 1, 0, self.n)
        box = tuple(slice(i, max(i, j)) for i, j in zip(a, b))
        axes = [(np.arange(s.start, s.stop) * self.step + o).astype(np.float32) for s, o in zip(box, self.low)]
        return box, np.meshgrid(*axes, indexing="ij")

    def add(self, box, d, kind, k):
        f = self.f[box]
        if not f.size:
            return
        if k:
            h = np.clip(.5 + .5 * (f - d) / k, 0, 1)
            new = f * (1 - h) + d * h - k * h * (1 - h)
        else:
            new = np.minimum(f, d)
        self.kind[box] = np.where(d < f, kind, self.kind[box])
        self.f[box] = new

    def cut(self, box, d, k=.05, kind=None):
        f = self.f[box]
        h = np.clip(.5 - .5 * (f + d) / k, 0, 1)
        if kind is not None:
            self.kind[box] = np.where(-d > f - .06, kind, self.kind[box])
        self.f[box] = f * (1 - h) - d * h + k * h * (1 - h)

    def egg(self, at, size, kind=0, k=.3, cut=False):
        at, size = np.asarray(at, float), np.asarray(size, float)
        box, (x, y, z) = self.part(at - size - k - .3, at + size + k + .3)
        p = [(v - c) for v, c in zip((x, y, z), at)]
        a = np.sqrt(sum((v / s) ** 2 for v, s in zip(p, size)))
        b = np.sqrt(sum((v / s ** 2) ** 2 for v, s in zip(p, size))) + 1e-6
        d = a * (a - 1) / b
        self.cut(box, d, k, kind) if cut else self.add(box, d, kind, k)

    def limb(self, points, thick, kind=0, k=.12, flat=1.0, axis=None, n=14, cut=False):
        """A tapering tube along a curve. Flat squeezes it along one direction."""
        points = np.asarray(points, float)
        thick = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, len(thick)), thick)
        q = curve(np.concatenate([points, thick[:, None]], 1), n)
        r = q[:, 3]
        room = r.max() + k + .15
        box, (x, y, z) = self.part(q[:, :3].min(0) - room, q[:, :3].max(0) + room)
        if not x.size:
            return
        P = np.stack([x, y, z], -1)
        squeeze = None
        if axis is not None and flat != 1:
            axis = np.asarray(axis, float) / np.linalg.norm(axis)
            squeeze = axis
        d = np.full(x.shape, 9.0, np.float32)
        for i in range(n - 1):
            a, b = q[i, :3], q[i + 1, :3]
            ab = b - a
            t = np.clip(((P - a) @ ab.astype(np.float32)) / (ab @ ab + 1e-9), 0, 1)
            v = P - a.astype(np.float32) - t[..., None] * ab.astype(np.float32)
            if squeeze is not None:
                v = v + (v @ squeeze.astype(np.float32))[..., None] * squeeze.astype(np.float32) * (1 / flat - 1)
            e = np.sqrt((v * v).sum(-1)) - (r[i] + (r[i + 1] - r[i]) * t)
            if squeeze is not None:
                e = np.where(e < 0, e * flat, e * (.5 + .5 * flat))
            d = np.minimum(d, e)
        self.cut(box, d, k, kind if kind != 0 else None) if cut else self.add(box, d, kind, k)

    def everywhere(self):
        return self.part(self.low, self.low + self.n * self.step)

    def block(self, at, size, kind=0, k=.1, round_=.1, turn=0.0):
        """A box with rounded edges, turned round the y axis."""
        at, size = np.asarray(at, float), np.asarray(size, float)
        room = np.full(3, np.linalg.norm(size) + k + .2)
        box, (x, y, z) = self.part(at - room, at + room)
        x, y, z = x - at[0], y - at[1], z - at[2]
        x, z = x * np.cos(turn) + z * np.sin(turn), z * np.cos(turn) - x * np.sin(turn)
        q = np.stack([np.abs(v) - s + round_ for v, s in zip((x, y, z), size)])
        self.add(box, np.sqrt((np.maximum(q, 0) ** 2).sum(0)) + np.minimum(q.max(0), 0) - round_, kind, k)


# ---------- turning clay into light models ----------

def surface(c):
    """The outside of the clay as an even mesh."""
    g = openvdb.FloatGrid(9.0)
    g.copyFromArray(np.minimum(c.f, 9.0))
    p, t, q = g.convertToPolygons(0.0, 0.0)
    T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]] + ([t] if len(t) else []))
    return p * c.step + c.low, T


def look(c, at):
    """Reads the distance at any spots."""
    q = (np.asarray(at) - c.low) / c.step
    q = np.clip(q, 0, c.n - 1.001)
    i = q.astype(int)
    w = q - i
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1):
                k = np.abs(1 - a - w[..., 0]) * np.abs(1 - b - w[..., 1]) * np.abs(1 - d - w[..., 2])
                out = out + k * c.f[i[..., 0] + a, i[..., 1] + b, i[..., 2] + d]
    return out


def slope(c, at, e=.045):
    g = np.stack([look(c, at + d) - look(c, at - d) for d in np.eye(3) * e], -1)
    return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-9)


def kind(c, at):
    i = np.clip(np.round((np.asarray(at) - c.low) / c.step).astype(int), 0, c.n - 1)
    return c.kind[i[..., 0], i[..., 1], i[..., 2]]


def mesh_of(p, t, name="m"):
    m = bpy.data.meshes.new(name)
    m.from_pydata(p.tolist(), [], t.tolist())
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    return o


TONE = np.array([(.30, .012, .010), (.85, .55, .18), (.80, .72, .58), (1, .55, .05), (.03, .004, .004), (.55, .005, .012)])


def show(c, p, t, folder, name, half=True, tone=TONE, views=((0, 0), (40, 18))):
    """Quick pictures of the clay itself."""
    import math
    from mathutils import Matrix, Vector
    sc = bpy.context.scene
    n = slope(c, p + 0.0)
    shade = np.clip(.5 + sum(look(c, p + n * d) / d for d in (.12, .3)) / 2 * .5, 0, 1)
    col = np.asarray(tone)[kind(c, p - n * .02)] * (shade[:, None] ** 2.2)
    P = np.concatenate([p, p * [1, -1, 1]]) if half else p
    T = np.concatenate([t, t[:, ::-1] + len(p)]) if half else t
    o = mesh_of(P, T)
    o.data.shade_smooth()
    a = o.data.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.tile(col, (2, 1))[:len(P)], np.ones((len(P), 1))], 1).astype(np.float32).ravel())
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    v = m.node_tree.nodes.new("ShaderNodeVertexColor")
    v.layer_name = "c"
    m.node_tree.links.new(v.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = .32, .35
    o.data.materials.append(m)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.32, .34, .38, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.lens = cam, 70
    lamps, big = [], float(np.ptp(P, 0).max()) / 11
    for place, size, power in (((-9, 9, 14), 7, 2600), ((12, 3, 8), 5, 1300), ((0, -10, 8), 8, 700)):
        l = bpy.data.lights.new("l", "AREA")
        l.size, l.energy = size * big, power * big ** 2
        q = bpy.data.objects.new("l", l)
        sc.collection.objects.link(q)
        lamps.append((q, Vector(place) * big))
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 14, True
    sc.render.resolution_x, sc.render.resolution_y = 760, 760
    centre = Vector((p.min(0) + p.max(0)) / 2 * [1, 0 if half else 1, 1])
    # Screen up is X and right is Z in the side view.
    base = Matrix(((0, 1, 0), (0, 0, -1), (-1, 0, 0))).transposed()
    base = Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed()
    for i, (turn, tilt) in enumerate(views):
        R = Matrix.Rotation(math.radians(turn), 3, "X") @ Matrix.Rotation(math.radians(tilt), 3, "Z") @ base
        cam.matrix_world = Matrix.Translation(centre + R @ Vector((0, 0, float(np.ptp(P, 0).max()) * 2.45))) @ R.to_4x4()
        for q, place in lamps:
            q.location = centre + R @ place
            q.rotation_euler = (centre - q.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(folder, f"{name}_{i}.png")
        bpy.ops.render.render(write_still=True)


def light(c, p, t, name, folder, faces, side, half=True, hidden=None, margin=.003):
    """Makes the light model, lays it out flat and reads the fine detail into pictures. Saved for the builder."""
    o = mesh_of(p, t)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=.0005)
    bpy.ops.mesh.select_all(action="SELECT")
    if half:
        bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    m = o.modifiers.new("less", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = faces / len(o.data.polygons), True
    bpy.ops.object.modifier_apply(modifier="less")
    # Faces that other parts cover are not needed.
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    if hidden:
        bmesh.ops.delete(b, geom=[f for f in b.faces if all(hidden(*v.co) for v in f.verts)], context="FACES")
    b.to_mesh(o.data)
    b.free()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(78), island_margin=margin, area_weight=.2)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    d = o.data
    P = np.empty(len(d.vertices) * 3)
    d.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    T = np.empty(len(d.loops), int)
    d.loops.foreach_get("vertex_index", T)
    uv = np.empty(len(d.loops) * 2)
    d.uv_layers.active.data.foreach_get("uv", uv)
    T, uv = T.reshape(-1, 3), uv.reshape(-1, 3, 2)
    uv[..., 1] = 1 - uv[..., 1]
    if half:
        P[np.abs(P[:, 1]) < .02, 1] = 0
    # Smooth shading, one direction for every point.
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    N = np.zeros_like(P)
    for k in range(3):
        u, v = P[T[:, (k + 1) % 3]] - P[T[:, k]], P[T[:, (k + 2) % 3]] - P[T[:, k]]
        angle = np.arccos(np.clip((u * v).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1) + 1e-12), -1, 1))
        np.add.at(N, T[:, k], fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12) * angle[:, None])
    if half:
        N[P[:, 1] == 0, 1] = 0
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    out = bake(c, P, T, uv, N, side)
    if half:
        # The part seen from the side: how far each spot stands out, and its material.
        solid = c.f <= 0
        solid[:, :int(.05 / c.step - c.low[1] / c.step)] = False
        last = solid.shape[1] - 1 - solid[:, ::-1].argmax(1)
        any_ = solid.any(1)
        i, j = np.indices(any_.shape)
        f0, f1 = c.f[i, last, j], c.f[i, np.minimum(last + 1, solid.shape[1] - 1), j]
        depth = np.where(any_, c.low[1] + (last + f0 / (f0 - f1 - 1e-6)) * c.step, 0)
        out.update(side_depth=depth.astype(np.float32), side_kind=np.where(any_, c.kind[i, last, j], 255).astype(np.uint8), side_low=np.array([c.low[0], c.low[2], c.step]))
    os.makedirs(folder, exist_ok=True)
    # Rounded so the file stays small.
    for key, steps in (("normal", 250), ("open", 250), ("proud", 250), ("kinds", 30), ("spot", 100), ("side_depth", 1000)):
        if key in out:
            out[key] = (np.round(out[key] * steps) / steps).astype(np.float16 if key != "side_depth" else np.float32)
    np.savez_compressed(os.path.join(folder, f"sculpt_{name}.npz"), P=P, T=T, uv=uv, N=N, half=half, **out)
    print("LIGHT", name, len(T), "used", round(float(out["used"].mean()), 2))


def bake(c, P, T, uv, N, side):
    """Fills a picture with the clay's own shading, shadows and materials."""
    Q, M = P[T], N[T]
    # The direction of the picture's right side on every triangle, averaged where the picture is joined.
    e1, e2, d1, d2 = Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0], uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    right = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * np.sign(det)[:, None]
    right /= np.linalg.norm(right, axis=1, keepdims=True) + 1e-12
    key = np.concatenate([np.repeat(T.ravel()[:, None], 1, 1), np.round(uv.reshape(-1, 2) * 1e5)], 1)
    _, same = np.unique(key, axis=0, return_inverse=True)
    same = same.ravel()
    R = np.zeros((same.max() + 1, 3))
    np.add.at(R, same, np.repeat(right, 3, 0))
    R = R[same].reshape(-1, 3, 3)
    hand = np.sign(det)
    spot = np.zeros((side, side, 3), np.float32)
    n, r = np.zeros_like(spot), np.zeros_like(spot)
    turn = np.zeros((side, side), np.float32)
    used = np.zeros((side, side), bool)
    px = uv * side
    for i in range(len(T)):
        a, b, d = px[i]
        x0, y0 = np.maximum(np.floor(px[i].min(0) - 1.5).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(px[i].max(0) + 1.5).astype(int), side)
        x, y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        area = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9 or not x.size:
            continue
        w1 = ((x - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (y - a[1])) / area
        w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
        w = np.stack([1 - w1 - w2, w1, w2], -1)
        size = np.sqrt(abs(area))
        true = (w > -1e-6).all(-1)
        # A thin rim round each triangle is filled too, but never over another triangle.
        near = (w > -1.2 / max(size, 1.2)).all(-1) & ~used[y0:y1, x0:x1]
        put = true | near
        box = (slice(y0, y1), slice(x0, x1))
        for target, values in ((spot, Q[i]), (n, M[i]), (r, R[i])):
            target[box][put] = (w @ values)[put]
        turn[box][put] = hand[i]
        used[box] |= true
    full = turn != 0
    p, n, r = spot[full], n[full], r[full]
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    # Slides each spot along its direction onto the clay.
    steps = np.linspace(-.22, .22, 23)
    f = np.stack([look(c, p + n * s) for s in steps], 1)
    cross = (f[:, :-1] <= 0) & (f[:, 1:] > 0)
    miss = np.where(cross, np.abs((steps[:-1] + steps[1:]) / 2)[None], 9)
    j = miss.argmin(1)
    rows = np.arange(len(p))
    f0, f1 = f[rows, j], f[rows, j + 1]
    go = np.where(miss[rows, j] < 9, steps[j] + (steps[1] - steps[0]) * f0 / (f0 - f1 + 1e-9), 0)
    p = p + n * go[:, None]
    g = slope(c, p)
    r = r - n * (r * n).sum(1, keepdims=True)
    r /= np.linalg.norm(r, axis=1, keepdims=True) + 1e-9
    up = np.cross(n, r) * turn[full][:, None]          # points down the picture
    local = np.stack([(g * r).sum(1), -(g * up).sum(1), np.maximum((g * n).sum(1), .12)], 1)
    local /= np.linalg.norm(local, axis=1, keepdims=True)
    # Shadow from nearby shapes, and how much each spot stands proud of its surroundings.
    open_ = np.ones(len(p))
    for s, weight in ((.08, .25), (.18, .30), (.40, .30), (.80, .25)):
        open_ -= weight * np.clip(1 - look(c, p + g * s) / s, 0, 1)
    proud = np.clip(.5 + sum((look(c, p + g * -s) + s) / s for s in (.10, .22)) * .8, 0, 1)
    dirs = np.stack([r, -r, up, -up], 0)
    ring = np.mean([look(c, p + v * .12 - g * .02) for v in dirs], 0) / .12
    kinds = []
    jig = np.random.default_rng(2).normal(0, .022, (6, 1, 3))
    for k in range(6):
        kinds.append(np.mean([kind(c, p - g * .02 + v) == k for v in jig], 0))
    def picture(v):
        a = np.zeros((side, side) + v.shape[1:], np.float32)
        a[full] = v
        return a
    return dict(normal=picture(local), open=picture(open_), proud=picture(ring), kinds=picture(np.stack(kinds, 1)), spot=picture(p), used=full, side=side)


def run(jobs, folder, tone=TONE):
    """Makes every part. Each job is a name, a function and the settings for its light copy. Add "-- --look folder [--views turn,tilt;...]" for quick pictures."""
    for name, make, given in jobs:
        if "--only" in ARGS and ARGS[ARGS.index("--only") + 1] != name:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        clay, half = make(), given.get("half", True)
        p, t = surface(clay)
        print("SCULPT", name, clay.n, len(t), p.min(0).round(2), p.max(0).round(2))
        if "--look" not in ARGS:
            light(clay, p, t, name, folder, **given)
        else:
            keep = (p[t][:, :, 1].min(1) > -.03) if half else np.ones(len(t), bool)
            views = ARGS[ARGS.index("--views") + 1] if "--views" in ARGS else "0,0;40,18"
            show(clay, p, t[keep], ARGS[ARGS.index("--look") + 1], name, half, tone, [[float(a) for a in v.split(",")] for v in views.split(";")])
