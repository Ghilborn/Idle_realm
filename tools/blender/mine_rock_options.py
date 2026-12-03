"""Mock-up of three rock wall materials, one straight back-wall strip (4 tiles) and one front rim each, with the hero and the floor for scale.

    set KIT_ART_SCALE=1.4286      (art scale 2.0 x the in-game camera zoom 0.7143: one render pixel = one phone pixel)
    blender -b --python tools/blender/mine_rock_options.py -- options <out.png> [--samples=24]

The face of the wall is a function D(x, z): how far (in u) the rock surface stands back from the wall line at along-wall position x and height z,
made monotone (a face only recedes as it climbs). The height field follows: z(x, depth) = the number of 1/168 u levels whose D is <= depth.
  1  stacked offset blocks: courses of 0.07-0.16 u, every course cut into blocks of 0.18-0.5 u with their own offsets (hard 90 degree steps, ledges)
  2  larger fractured slabs: Voronoi cells stretched along a 35 degree break line, each with its own setback and tilt (diagonal breaks)
  3  mix: blocks (fine courses) low down, slabs above, rougher and larger the higher it goes
All: grey-brown palette, per-block tints, the top fades to black over its upper quarter, nothing is lit above that.
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import mine_kit as K  # noqa: E402
import mine_walls as W  # noqa: E402
import mine_v2_mockup as M  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
STEP, VOX = 1.0 / 84.0, 1.0 / 168.0
PW, PH = 420, 330
ORIGIN_UP = 160           # the world origin lands this many px below the top of a panel
TORCH_R = 300
SHIFT = 1.2               # the scene is moved along x so it sits in the middle of the panel
HW, HR = 1.5, 0.45        # wall and rim height (u)
XS = np.arange(-3.6, 3.6 + 1e-6, STEP).astype(np.float32)
GY = np.arange(-1.3, 3.5, STEP).astype(np.float32)   # game y: rock for y < 0 (the back wall), floor to 2.9, rim from 2.9
NX, NY = len(XS), len(GY)
FLOOR_END = 2.9


def opt(name, default):
    for a in args:
        if a.startswith(f"--{name}="):
            return type(default)(a.split("=", 1)[1])
    return default


# --- face functions -----------------------------------------------------------------------------------------------------

def blocks(seed, H, hmin, hmax, wmin, wmax, off, drift, tint=0.12):
    rs = np.random.RandomState(seed)
    nz = int(H / VOX) + 1
    D = np.zeros((NX, nz), np.float32)
    T = np.zeros((NX, nz), np.float32)
    z, c = 0.0, 0
    while z < H + 0.2:
        h = rs.uniform(hmin, hmax)
        k0, k1 = int(z / VOX), min(nz, int((z + h) / VOX))
        x = float(XS[0])
        while x < XS[-1] + 0.5:
            w = rs.uniform(wmin, wmax)
            i0, i1 = max(0, int((x - XS[0]) / STEP)), min(NX, int((x + w - XS[0]) / STEP))
            if i1 > i0 and k1 > k0:
                D[i0:i1, k0:k1] = drift * c + rs.uniform(0.0, off)
                T[i0:i1, k0:k1] = rs.uniform(-tint, tint)
            x += w
        z += h
        c += 1
    return D, T


def slabs(seed, H, sx, sz, ang_deg, stretch, off, tilt, drift, tint=0.14):
    rs = np.random.RandomState(seed)
    nz = int(H / VOX) + 1
    X = XS[:, None] * np.ones((1, nz), np.float32)
    Z = (np.arange(nz, dtype=np.float32) * VOX)[None, :] * np.ones((NX, 1), np.float32)
    a = math.radians(ang_deg)
    seeds = []
    for gx in np.arange(XS[0] - sx, XS[-1] + sx, sx):
        for gz in np.arange(-sz, H + sz, sz):
            seeds.append((gx + rs.uniform(0, sx), gz + rs.uniform(0, sz), rs.uniform(0, off), rs.uniform(-tilt, tilt), rs.uniform(-tint, tint)))
    best = np.full(X.shape, 1e9, np.float32)
    idx = np.zeros(X.shape, np.int32)
    for k, (px, pz, o, t, ti) in enumerate(seeds):
        dx, dz = X - px, Z - pz
        u = (dx * math.cos(a) + dz * math.sin(a)) / stretch    # long along the break line
        v = -dx * math.sin(a) + dz * math.cos(a)
        d = u * u + v * v
        m = d < best
        best = np.where(m, d, best)
        idx = np.where(m, k, idx)
    offs = np.array([s[2] for s in seeds], np.float32)
    tl = np.array([s[3] for s in seeds], np.float32)
    zc = np.array([s[1] for s in seeds], np.float32)
    tn = np.array([s[4] for s in seeds], np.float32)
    D = offs[idx] + tl[idx] * (Z - zc[idx]) + drift * Z
    return np.maximum(D, 0.0).astype(np.float32), tn[idx]


def face(option, H, seed):
    """(D, T): receding face offsets and per-block tints, for height H."""
    if option == 1:
        D, T = blocks(seed, H, 0.07, 0.16, 0.18, 0.5, 0.05, 0.010)
    elif option == 2:
        D, T = slabs(seed, H, 0.9, 0.5, 35.0, 2.2, 0.07, 0.06, 0.11)
    else:
        D1, T1 = blocks(seed, H, 0.06, 0.10, 0.16, 0.38, 0.045, 0.008)
        D2, T2 = slabs(seed + 3, H, 1.2, 0.7, 38.0, 2.2, 0.10, 0.07, 0.12)
        nz = D1.shape[1]
        Z = (np.arange(nz, dtype=np.float32) * VOX)[None, :] * np.ones((NX, 1), np.float32)
        k = K.smoothstep(0.45, 0.65, Z)
        D = D1 * (1 - k) + (D2 * 1.15 + 0.03) * k
        T = np.where(Z < 0.55, T1, T2)
    return np.maximum.accumulate(D, axis=1), T


def surface(Dm, T, depth):
    """z and the tint for an array of depths into the rock (columns follow XS)."""
    z = np.zeros(depth.shape, np.float32)
    t = np.zeros(depth.shape, np.float32)
    nz = Dm.shape[1]
    for i in range(NX):
        d = depth[i]
        k = np.searchsorted(Dm[i], np.maximum(d, 0.0), side="right")
        k = np.where(d > 0, k, 0)
        z[i] = k * VOX
        t[i] = T[i, np.clip(k - 1, 0, nz - 1)]
    return z, t


# --- the scene ------------------------------------------------------------------------------------------------------------

def palette(U, V, z, tint):
    big, fine, mid = W._n01(U, V, 0.9, 3, 11), W._n01(U, V, 0.05, 2, 12), W._n01(U, V, 0.3, 3, 13)
    fac = np.clip(0.50 + 0.22 * (big - 0.5) * 2 + 0.10 * (mid - 0.5) * 2 + 0.10 * (fine - 0.5) * 2 + tint * 1.1, 0, 1)
    col = W._ramp([(0.0, "#34302c"), (0.35, "#5f5750"), (0.7, "#8a7f74"), (1.0, "#b0a597")], fac)
    return col


def build(option):
    K.PERIOD = None
    X = XS[:, None] * np.ones((1, NY), np.float32)
    Y = GY[None, :] * np.ones((NX, 1), np.float32)
    wob_a = 0.05 * K.fbm(XS * 1.0, XS * 0 + 3.0, 1.7, 3, 5)      # the wall line wanders a little
    wob_b = 0.05 * K.fbm(XS * 1.0, XS * 0 + 9.0, 1.3, 3, 6)
    Dw, Tw = face(option, HW, 21 + option)
    Dr, Tr = face(option, HR, 61 + option)
    dep_w = (wob_a[:, None] - Y)                                   # depth into the back wall (y < wobble)
    dep_r = (Y - (FLOOR_END + wob_b[:, None]))                    # depth into the front rim
    zw, tw = surface(Dw, Tw, dep_w)
    zr, tr = surface(Dr, Tr, dep_r)
    rsb = np.random.RandomState(8 + option)
    hb = np.zeros(NX, np.float32)
    xb = 0
    while xb < NX:     # the rim is broken: each stretch of 0.25-0.6 u stands at its own height
        wb_ = int(rsb.uniform(0.25, 0.6) / STEP)
        hb[xb:xb + wb_] = np.round(rsb.uniform(0.18, HR) / VOX) * VOX
        xb += wb_
    zr = np.minimum(zr, hb[:, None])
    z = np.maximum(zw, zr)
    tint = np.where(zw >= zr, tw, tr)
    zq = z.copy()
    # colour: palette, crevices darker, the top fading to black over its upper quarter, the rim top dark
    rgb = palette(X, Y, z, tint)
    zp = np.pad(z, 1, mode="edge")
    conc = (zp[2:, 1:-1] + zp[:-2, 1:-1] + zp[1:-1, 2:] + zp[1:-1, :-2]) / 4 - z
    rgb = rgb * (1 - np.clip(conc * 22, 0, 0.55) + np.clip(-conc * 14, 0, 0.25))[..., None]
    fw = K.smoothstep(0.72 * HW, 0.98 * HW, zw) * (Y < 1.0)
    fr = K.smoothstep(0.55 * HR, 0.95 * HR, zr) * 0.8 * (Y > 1.0)
    f = np.maximum(fw, fr)
    rgb = rgb * (1 - f)[..., None] + np.array([0.004, 0.003, 0.002], np.float32) * f[..., None]
    attrs = W.with_colour({}, rgb)
    # mesh: everything above the floor, minus the interior of the wall's black cap
    verts = np.stack([X, Y, z], -1).reshape(-1, 3).astype(np.float32)
    idx = np.arange(NX * NY).reshape(NX, NY)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    z4 = [z[:-1, :-1], z[1:, :-1], z[1:, 1:], z[:-1, 1:]]
    zmax, zmin = np.maximum.reduce(z4), np.minimum.reduce(z4)
    back = (Y[:-1, :-1] < 0.5)
    cap = back & (zmin >= HW - 1e-4)
    keep = (zmax > 0.002) & ~cap & (np.abs(X[:-1, :-1]) < 3.4)
    ob = K.mesh_from_arrays("rock", verts, q[keep].astype(np.int32), False, {k: v.reshape(-1) for k, v in attrs.items()})
    C.assign(ob, W.baked_material("rock_baked"))
    # the floor
    fx = np.arange(-3.6, 3.6, STEP).astype(np.float32)
    fy = np.arange(-0.2, FLOOR_END + 0.1, STEP).astype(np.float32)
    FX, FY = fx[:, None] * np.ones((1, len(fy)), np.float32), fy[None, :] * np.ones((len(fx), 1), np.float32)
    fz = K.quantise(0.012 * K.fbm(FX, FY, 0.2, 3, 41) + 0.02 * K.fbm(FX, FY, 0.8, 3, 42)).astype(np.float32)
    fl = K.grid_mesh("floor", fz, float(fx[0]), float(fy[0]), STEP, W.with_colour({}, W.dirt_rgb(FX, FY)))
    C.assign(fl, W.baked_material("dirt_baked"))
    rs = np.random.RandomState(3)
    pts = [(rs.uniform(-3.4, 3.4), rs.uniform(0.05, 2.8), -0.01) for _ in range(120)]
    sizes = [0.02 + rs.rand() ** 2.4 * 0.08 for _ in pts]
    rk = K.rubble("pebbles", pts, sizes, 6, K.cave_material("pebble", 9, veins=False), 1, True)
    return ob


def render_panel(option, samples, lit):
    W.setup_scene(samples, PW, PH, PH - ORIGIN_UP)
    scene = bpy.context.scene
    build(option)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.scale = (1.0, -1.0, 1.0)
            o.location = (SHIFT, 0.0, 0.0)
    bpy.context.view_layer.update()
    raw = os.path.join(os.environ.get("TEMP", "."), "rock_opt_raw.png")
    img = W.render_to(raw)
    cam = scene.camera

    def px(gx, gy, z=0.0):
        p = world_to_camera_view(scene, cam, mathutils.Vector((gx + SHIFT, -gy, z)))
        return p.x * PW, (1 - p.y) * PH
    hx, hy = px(-0.2, 1.35)
    return img, (hx, hy), px


def compose(img, feet, lit, px):
    hx, hy = feet
    hero, off = M.hero_frame()
    n = int(round(200 * M.HERO_SCALE))
    pm = hero.copy()
    pm[..., :3] *= pm[..., 3:4]
    im = bpy.data.images.new("hs", 200, 200, alpha=True)
    im.pixels = np.ascontiguousarray(pm[::-1]).ravel()
    im.scale(n, n)
    pm = np.array(im.pixels[:], np.float32).reshape(n, n, 4)[::-1]
    bpy.data.images.remove(im)
    hero = np.concatenate([pm[..., :3] / np.maximum(pm[..., 3:4], 1e-4), pm[..., 3:4]], -1).astype(np.float32)
    h, w = hero.shape[:2]
    y0, x0 = int(hy) - int(round(170 * M.HERO_SCALE)), int(hx) - int(round(100 * M.HERO_SCALE))
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    al = img[..., 3:4]
    base = img[..., :3] * al + np.array([0.02, 0.03, 0.025], np.float32) * (1 - al)
    sh = np.clip(1 - np.hypot((xx - hx) / 19.0, (yy - hy) / 8.0), 0, 1)[..., None]
    base = base * (1 - 0.5 * sh * (al > 0.5))
    a = hero[..., 3:4]
    base[y0:y0 + h, x0:x0 + w] = hero[..., :3] * a + base[y0:y0 + h, x0:x0 + w] * (1 - a)
    if lit:
        pools = [(hx, hy - 40, TORCH_R, (0.70, 0.46, 0.27))]
        tx, ty = px(1.4, 0.0, 0.6)
        pools.append((tx, ty, 190, (0.78, 0.46, 0.22)))
        L = K.pools_lightmap(PW, PH, (0.36, 0.33, 0.45), pools)
        base = np.clip(base * L, 0, 1)
    out = np.ones((PH, PW, 4), np.float32)
    out[..., :3] = base
    return out


def options_cmd():
    out = args[1]
    samples = opt("samples", 24)
    rows = [[], []]
    for option in (1, 2, 3):
        img, feet, px = render_panel(option, samples, True)
        rows[0].append(compose(img, feet, True, px))
        rows[1].append(compose(img, feet, False, px))
        print("panel", option, flush=True)
    sheet = np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)
    C.save_rgba(sheet, out)
    big = np.repeat(np.repeat(sheet, 2, 0), 2, 1)
    C.save_rgba(big, out.replace(".png", "_2x.png"))
    print("saved", out, sheet.shape)


if args[0] == "options":
    options_cmd()
