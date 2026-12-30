"""The surface of a weapon taken from the owner's own picture of it (reference_art/weapons/tiers): laid out in the model's metres,
with the ink outline, the background and the halo removed, and the engraving read as relief.

    w.picture = Picture("sword.png", middle=749, unit=2000, step=K, row=lambda z: ..., flip=False, glow=None)
"""
import math
import os

import bpy
import numpy as np

SHEETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "reference_art", "weapons", "tiers")


class Picture:
    def __init__(self, file, middle, unit, step, row, flip=False, glow=None, trim=2, ink=0.23, gain=1.0, affine=None, back=None, skip=(), swap=None, halo=1.0, tint=(1, 1, 1), hide=()):
        """middle: the figure's middle column, in 1/unit of the picture's width; step: metres to a unit across; row(z): the unit row at a height;
        glow: "blue", "red", "green" or "violet" = the colour that shines; trim: how much of the drawn outline is dropped (px at 1344 wide)."""
        # affine: 2 x 3, (x, z, 1) in metres -> (column, row) in units, in place of middle / row; back: the same for a second picture seen from behind;
        # skip: materials that keep their own made-up surface; swap: colours exchanged, e.g. (1, 2, 0); gain: lighter or darker
        # halo: how unlike its surroundings the drawing must be to count as the weapon (more where a wide shine lies round it)
        # tint: a colour laid over all; hide: materials that show the picture from behind only (`back`)
        self.halo, self.tint, self.hide = halo, tint, set(hide)
        self.gain, self.affine, self.back, self.skip, self.swap = gain, affine, back, set(skip), swap
        self.file, self.middle, self.unit, self.step, self.row, self.flip, self.glow, self.trim, self.ink = file, middle, unit, step, row, flip, glow, trim, ink


def grow(a):
    """A mask spread by one pixel."""
    b = a.copy()
    b[1:] |= a[:-1]
    b[:-1] |= a[1:]
    b[:, 1:] |= a[:, :-1]
    b[:, :-1] |= a[:, 1:]
    return b


def blur(a, n):
    for _ in range(n):
        p = np.pad(a, ((1, 1), (1, 1)) + ((0, 0),) * (a.ndim - 2), mode="edge")
        a = (p[1:-1, 1:-1] * 4 + p[:-2, 1:-1] * 2 + p[2:, 1:-1] * 2 + p[1:-1, :-2] * 2 + p[1:-1, 2:] * 2 + p[:-2, :-2] + p[2:, 2:] + p[:-2, 2:] + p[2:, :-2]) / 16
    return a


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def outline(ob, x0, z0, dens, w, h):
    """The model's own shape seen from the front, as a mask."""
    m = np.zeros((h, w), bool)
    V = np.array([v.co for v in ob.data.vertices])
    px = np.c_[(V[:, 0] - x0) * dens, (V[:, 2] - z0) * dens]
    ob.data.calc_loop_triangles()
    for t in ob.data.loop_triangles:
        a, b, c = px[list(t.vertices)]
        lo, hi = np.floor(np.minimum(np.minimum(a, b), c)).astype(int), np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, [w - 1, h - 1])
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or (hi < lo).any():
            continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        u = ((b[0] - X) * (c[1] - Y) - (c[0] - X) * (b[1] - Y)) / det
        v = ((c[0] - X) * (a[1] - Y) - (a[0] - X) * (c[1] - Y)) / det
        m[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] |= (u >= -0.01) & (v >= -0.01) & (u + v <= 1.01)
    return m


def fit(points):
    """An affine from pairs ((x, z), (column, row))."""
    A = np.array([[p[0][0], p[0][1], 1] for p in points], float)
    return np.linalg.lstsq(A, np.array([p[1] for p in points], float), rcond=None)[0].T


def sample(pic, xs, zs, affine=None):
    """The picture's colours at the model's own places: a row for each height in zs, a column for each x in xs."""
    im = bpy.data.images.load(os.path.abspath(os.path.join(SHEETS, pic.file)), check_existing=True)
    W, H = im.size
    src = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[::-1, :, :3]
    k = W / pic.unit
    affine = pic.affine if affine is None else affine
    if affine is not None:
        XX, ZZ = np.meshgrid(xs, zs)
        cols, rows = [(m[0] * XX + m[1] * ZZ + m[2]) * k for m in affine]
    else:
        cols, rows = np.meshgrid((pic.middle + (-xs if pic.flip else xs) / pic.step) * k, np.array([pic.row(z) for z in zs]) * k)
    r0, c0 = np.clip(rows, 0, H - 1.001), np.clip(cols, 0, W - 1.001)
    ri, ci = r0.astype(int), c0.astype(int)
    fr, fc = (r0 - ri)[..., None].astype(np.float32), (c0 - ci)[..., None].astype(np.float32)
    a = (src[ri, ci] * (1 - fc) + src[ri, ci + 1] * fc) * (1 - fr) + (src[ri + 1, ci] * (1 - fc) + src[ri + 1, ci + 1] * fc) * fr
    if pic.swap:
        a = a[..., list(pic.swap)]
    return a * np.array(pic.tint, np.float32)


def flood(seen, free):
    while True:
        more = (grow(seen) & free) | seen
        if (more == seen).all():
            return seen
        seen = more


def loops(m):
    """The edges of a mask as closed lines of (column, row) corners."""
    p = np.pad(m, 1)
    nxt = {}
    for (dy, dx), a, b in (((-1, 0), (0, 0), (1, 0)), ((0, 1), (1, 0), (1, 1)), ((1, 0), (1, 1), (0, 1)), ((0, -1), (0, 1), (0, 0))):
        rim = p[1:-1, 1:-1] & ~np.roll(np.roll(p, -dy, 0), -dx, 1)[1:-1, 1:-1]
        for y, x in zip(*np.nonzero(rim)):
            nxt.setdefault((x + a[0], y + a[1]), []).append((x + b[0], y + b[1]))
    out = []
    while nxt:
        at = first = next(iter(nxt))
        ln = []
        while at in nxt:
            ln.append(at)
            to = nxt[at].pop()
            if not nxt[at]:
                del nxt[at]
            at = to
            if at == first:
                break
        out.append(np.array(ln, float))
    return out


def simple(p, eps):
    """A closed line with the points that hardly matter left out."""
    def go(i, j):
        if j <= i + 1:
            return []
        a, b = p[i], p[j % len(p)]
        d = b - a
        q = p[i + 1:j] - a
        n = np.hypot(*d)
        far = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / n if n > 1e-9 else np.hypot(q[:, 0], q[:, 1])
        k = int(far.argmax())
        return [] if far[k] < eps else go(i, i + 1 + k) + [i + 1 + k] + go(i + 1 + k, j)
    m = int(np.hypot(*(p - p[0]).T).argmax())
    return p[[0] + go(0, m) + [m] + go(m, len(p))]


def inside(poly, X, Y):
    m = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if y0 != y1:
            m ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    return m


def trace(pic, s, x, z, cap, shut=(), sides="tblr", thin=0.5, step=7.0, keep=60.0, eps=0.55, ink=0.24, gap=1, solid=(), drop=(), grey=False, must=()):
    """A part cut out along the drawn outline and swelled to a rounded depth, both faces alike.
    s: metres to a unit; x, z: the box in metres (z from high to low); cap(z): the most half depth there, in units; shut: (x, z) places of open air that the outline closes off;
    sides: the box edges where open air begins; thin: strips narrower than twice this (units) go; keep: the least area of a loose piece;
    gap: how wide a break in the ink is closed (half units); solid / drop: shapes [(x, z)] that are surely the weapon / surely not;
    grey: patches of the picture's grey ground shut in by the drawing are open air too (2: in the `solid` shapes as well);
    must: shapes that are the weapon, whatever else is said. -> points, triangles, height of each point."""
    from mathutils.geometry import delaunay_2d_cdt
    px = 2.0 / s
    w, h = int((x[1] - x[0]) * px), int((z[0] - z[1]) * px)
    xs, zs = x[0] + (np.arange(w) + 0.5) / px, z[0] - (np.arange(h) + 0.5) / px
    a = sample(pic, xs, zs)
    wall = (a @ np.array([0.3, 0.59, 0.11], np.float32)) < ink
    for _ in range(gap):
        wall = grow(wall)
    X_, Z_ = np.meshgrid(xs, zs)
    sure, out = np.zeros((h, w), bool), np.zeros((h, w), bool)
    for p in solid:
        sure |= inside(list(p), X_, Z_)
    for p in drop:
        out |= inside(list(p), X_, Z_)
    wall = (wall | sure) & ~out
    air = np.zeros((h, w), bool)
    for q, at in (("t", np.s_[0, :]), ("b", np.s_[-1, :]), ("l", np.s_[:, 0]), ("r", np.s_[:, -1])):
        if q in sides:
            air[at] = True
    for p in shut:
        air[int(np.clip((z[0] - p[1]) * px, 0, h - 1)), int(np.clip((p[0] - x[0]) * px, 0, w - 1))] = True
    if grey:
        lum = a.mean(2)
        c_, lo = (0.17, 0.36) if grey == 2 and pic.step and "bow" in pic.file else (0.10, 0.44)  # the ground behind the bows is mauve
        g_ = (np.ptp(a, 2) < c_) & (lum > lo) & (lum < 0.74)
        if grey != 2:
            g_ &= ~sure
        core = g_
        for _ in range(3):
            core = ~grow(~np.pad(core, 1, mode="edge"))[1:-1, 1:-1]
        g_ = flood(core, g_)
        for _ in range(2):
            g_ = grow(g_)
        air |= g_
        wall &= ~air
        out |= g_
    for p in must:
        p = inside(list(p), X_, Z_)
        sure, wall, out, air = sure | p, wall | p, out & ~p, air & ~p
    body = ~flood(air & ~wall, ~wall)
    if os.environ.get("TRACE"):  # what was taken for open air, in magenta
        d = np.where(body[..., None], a, np.array([1, 0, 1], np.float32))[::-1]
        o = bpy.data.images.new("cut", w, h)
        o.pixels = np.dstack([d, np.ones((h, w), np.float32)]).astype(np.float32).ravel()
        o.filepath_raw, o.file_format = os.environ["TRACE"], "PNG"
        o.save()
    n = max(1, int(round(thin * 2)))
    for _ in range(n + gap):
        body = ~grow(~np.pad(body, 1, mode="edge"))[1:-1, 1:-1]
    for _ in range(n):
        body = grow(body)
    body = (body | sure) & ~out
    left, good = body.copy(), np.zeros_like(body)
    while left.any():
        i = np.unravel_index(left.argmax(), left.shape)
        one = np.zeros_like(body)
        one[i] = True
        one = flood(one, left)
        left &= ~one
        if one.sum() > keep * 4:
            good |= one
    depth, m = np.zeros((h, w), np.float32), np.pad(good, 1)
    while m.any():
        depth += m[1:-1, 1:-1]
        m = ~grow(~m)
    pts, edges = [], []
    for ln in loops(good):
        if len(ln) < 12:
            continue
        ln = (np.roll(ln, 2, 0) + 2 * np.roll(ln, 1, 0) + 3 * ln + 2 * np.roll(ln, -1, 0) + np.roll(ln, -2, 0)) / 9
        ln = simple(ln, eps * 2)
        if len(ln) >= 3:
            k = len(pts)
            pts += [tuple(p) for p in ln]
            edges += [(k + i, k + (i + 1) % len(ln)) for i in range(len(ln))]
    rim = len(pts)
    g = step * 2
    for j, y in enumerate(np.arange(g / 2, h, g * 0.87)):
        for q in np.arange(g / 2 * (1 + j % 2), w, g):
            if depth[int(y), int(q)] > g * 0.32:
                pts.append((q, y))
    # and along the ridges, where the depth is greatest
    dd = np.pad(depth, 1)
    top = (depth >= 3) & (depth >= dd[1:-1, :-2]) & (depth >= dd[1:-1, 2:]) & ((depth > dd[1:-1, :-2]) | (depth > dd[1:-1, 2:]))
    for y in range(int(g / 2), h, max(4, int(g))):
        q = np.nonzero(top[y])[0]
        last = -99
        for v in q:
            if v - last > g * 0.6:
                pts.append((float(v) + 0.5, float(y) + 0.25))
                last = v
    V, _, T = delaunay_2d_cdt([tuple(map(float, p)) for p in pts], edges, [], 0, 1e-4)[:3]
    V = np.array([tuple(v) for v in V])
    T = np.array([t for t in T if len(t) == 3])
    c = V[T].mean(1)
    T = T[good[np.clip(c[:, 1].astype(int), 0, h - 1), np.clip(c[:, 0].astype(int), 0, w - 1)]]
    X, Z = x[0] + V[:, 0] / px, z[0] - V[:, 1] / px
    # points on the rim itself are thin; the rest swell with their distance from it
    on = np.zeros(len(V), bool)
    count = {}
    for t in T:
        for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            e = tuple(sorted(map(int, e)))
            count[e] = count.get(e, 0) + 1
    border = [e for e, q in count.items() if q == 1]
    for e in border:
        on[list(e)] = True
    d = depth[np.clip(V[:, 1].astype(int), 0, h - 1), np.clip(V[:, 0].astype(int), 0, w - 1)] / 2
    C = np.array([cap(v) for v in Z])
    Y = np.where(on, np.minimum(0.7, C * 0.25), C * (1 - np.exp(-1.5 * d / C))) * s
    N = len(V)
    P = np.r_[np.c_[X, -Y, Z], np.c_[X, Y, Z]]
    A = np.r_[T, T[:, ::-1] + N]
    way = {}
    for t in T:
        for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            way[tuple(map(int, e))] = 1
    B = []
    for a_, b_ in border:
        if (a_, b_) not in way:
            a_, b_ = b_, a_
        B += [(b_, a_, a_ + N), (b_, a_ + N, b_ + N)]
    print("TRACED", len(T) * 2 + len(B), "triangles", flush=True)
    return P, np.r_[A, np.array(B)], pic


def lay(pic, ob, name, out, affine=None):
    """-> images (colour, relief, glow or None) and (x0, z0, wide, tall) in metres."""
    im = bpy.data.images.load(os.path.abspath(os.path.join(SHEETS, pic.file)))
    W, H = im.size
    P = np.array([v.co for v in ob.data.vertices])
    pad = 0.012
    x0, z0 = P[:, 0].min() - pad, P[:, 2].min() - pad
    wide, tall = np.ptp(P[:, 0]) + 2 * pad, np.ptp(P[:, 2]) + 2 * pad
    k = W / pic.unit  # picture pixels to a unit
    affine = pic.affine if affine is None else affine
    if affine is not None:
        pic.step = 1 / math.sqrt(abs(np.linalg.det(np.array(affine)[:, :2])))
    dens = min(k / pic.step, 3600 / tall) * getattr(pic, "sharp", 1)
    w, h = int(wide * dens), int(tall * dens)
    zs, xs = z0 + (np.arange(h) + 0.5) / dens, x0 + (np.arange(w) + 0.5) / dens
    a = sample(pic, xs, zs, affine)
    if getattr(pic, "touch", None) and affine is pic.affine:  # the weapon's own changes to the picture
        a = pic.touch(pic, a, xs, zs)
    good = outline(ob, x0, z0, dens, w, h)
    if os.environ.get("TRACE"):  # the model's outline drawn over the picture, to set its shape right; ticks every 10 units
        d = a.copy()
        d[grow(good) & ~good] = (1, 0, 1)
        o = bpy.data.images.new("trace", w, h)
        o.pixels = np.dstack([d, np.ones((h, w), np.float32)]).astype(np.float32).ravel()
        o.filepath_raw, o.file_format = os.path.join(out, f"{name}_trace.png"), "PNG"
        o.save()
        raise SystemExit
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    # where the model strays from the drawing: whatever looks like the ground just outside it
    q = max(1, int(round(dens * pic.step / k * W / 1344)))
    m = good[::q, ::q]
    hh, ww = m.shape
    f = m.copy()
    for _ in range(8):
        f = grow(f)
    known = (~f).astype(np.float32)
    ground = a[::q, ::q] * known[..., None]
    ground = np.where(known[..., None] > 0, blur(ground, 6) / np.maximum(blur(known[..., None], 6), 1e-3), 0)
    seen = ~f
    for _ in range(max(hh, ww)):
        near = grow(seen) & ~seen
        if not near.any():
            break
        g_, c_ = np.pad(seen.astype(np.float32), 1), np.pad(ground, ((1, 1), (1, 1), (0, 0)))
        s_ = g_[:-2, 1:-1] + g_[2:, 1:-1] + g_[1:-1, :-2] + g_[1:-1, 2:]
        v_ = c_[:-2, 1:-1] + c_[2:, 1:-1] + c_[1:-1, :-2] + c_[1:-1, 2:]
        ground[near] = v_[near] / s_[near][:, None]
        seen |= near
    ground = np.repeat(np.repeat(ground, q, 0), q, 1)
    ground = np.pad(ground, ((0, max(0, h - ground.shape[0])), (0, max(0, w - ground.shape[1])), (0, 0)), mode="edge")[:h, :w]
    stray = 1 - smooth(0.10 * pic.halo, 0.19 * pic.halo, np.sqrt(((a - ground) ** 2).sum(2)))
    stray = smooth(0.25, 0.6, blur(stray, 2 * q))
    f = ~good[::q, ::q]  # only what reaches in from outside
    f = flood(f, f | (stray[::q, ::q] > 0.2))
    stray *= np.pad(np.repeat(np.repeat(f, q, 0), q, 1), ((0, q), (0, q)), mode="edge")[:h, :w]
    # drop a rim of the shape, and past it whatever is still ink and joined to that rim
    one = max(0.5, dens * pic.step / k * W / 1344)  # laid-out pixels to a picture pixel at 1344 wide
    bad = ~good
    for _ in range(max(1, int(round(pic.trim * one)))):
        bad = grow(bad)
    for _ in range(int(round(9 * one))):
        bad |= grow(bad) & (lum < pic.ink)
    for _ in range(max(1, int(round(one)))):  # and its soft edge
        bad = grow(bad)
    good = ~bad
    # carry the colours outward over what was cut
    g = good.astype(np.float32)
    c = a * g[..., None]
    for _ in range(400):
        if good.all():
            break
        near = grow(good) & ~good
        if not near.any():
            break
        pg, pc = np.pad(g, 1), np.pad(c, ((1, 1), (1, 1), (0, 0)))
        s = pg[:-2, 1:-1] + pg[2:, 1:-1] + pg[1:-1, :-2] + pg[1:-1, 2:]
        v = pc[:-2, 1:-1] + pc[2:, 1:-1] + pc[1:-1, :-2] + pc[1:-1, 2:]
        c[near] = v[near] / s[near][:, None]
        g[near] = 1
        good |= near
    a = c
    if pic.glow == "red" and "bow" in pic.file:  # the ink between limb and fire would look like cracks
        d = 1 - smooth(0.07, 0.24, a @ np.array([0.3, 0.59, 0.11], np.float32))
        a = a + (blur(a, 8) * 1.1 - a) * d[..., None]
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    relief = np.clip(0.5 + (blur(lum, 1) - blur(lum, 40)) * 0.9, 0, 1)
    shine = None
    if pic.glow:
        r, gg, b = a[..., 0], a[..., 1], a[..., 2]
        key = {"blue": b - r, "red": r - b - 0.25, "green": gg - np.maximum(r, b), "violet": np.minimum(b, 1) - gg}[pic.glow]
        m = smooth(0.14, 0.32, key) * smooth(0.45, 0.70, a.max(2))
        m = np.maximum(m, np.clip(blur(m, 10) * 1.8 - 0.4, 0, 1))  # the white sparks inside a lit stone are lit too
        shine = a * m[..., None]
    a = np.clip(a * pic.gain, 0, 1)

    def image(tag, d, colour):
        o = bpy.data.images.new(f"{name}_{tag}", w, h)
        o.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        d = d if d.ndim == 3 else np.repeat(d[..., None], 3, 2)
        o.pixels = np.dstack([d, np.ones((h, w), np.float32)]).astype(np.float32).ravel()
        o.filepath_raw, o.file_format = os.path.join(out, f"{name}_{tag}.png"), "PNG"
        o.save()
        return o
    for _ in range(3 * q):  # and its soft border
        stray = np.maximum(stray, blur(stray, 1))
    return image("pic", a, True), image("relief", relief, False), (image("shine", shine, True) if shine is not None else None), (x0, z0, w / dens, h / dens), image("stray", stray, False)
