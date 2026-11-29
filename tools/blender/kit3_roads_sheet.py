"""Road kit, tier 2 (A 2.0, scale 2.0): production sheets for roads, bridges, boardwalks and road props.
Spec and JSON layout: docs/art/roads_kit.md. Look: the approved tier-1 mock-ups (kit3_roads.py, t1b_roads.png).

  KIT_ART_SCALE=2 blender -b --python tools/blender/kit3_roads_sheet.py -- <out dir> [ground] [deck] [props] [--samples=40]
                                                                              [--only=<substring of piece id>]
Writes (sheet pngs lossy-friendly RGBA + json index, same layout as kit v3 `buildings3`):
  roads_ground.png/.json      ground tiles (cobble, dirt, path) with verge variants, 128 x 128 cells, diamond in the bottom 64 px
  roads_deck.png/.json        bridge + boardwalk deck pieces (+ roads_deck_shadow.png/.json, multiply, half resolution)
  roads_props.png/.json       signposts, lampposts, milestones, split-rail fences (+ _shadow, + _glow additive)
G8 method: every piece is rendered alone in the real lighting of the kit (warm key upper left, cool sky fill); pieces stay
inside their own cell footprint (period 1 along the road), so no neighbour is needed for ownership; shadows cast onto the
ground are separate multiply sprites; night = day sheet darkened + additive glow sprites.
"""
import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit3_roads as R  # noqa: E402

lin, tone, mix, pick, hsh, PAL = R.lin, R.tone, R.mix, R.pick, R.hsh, R.PAL
S = 2.0
CELL = 128           # px of one cell diamond width at scale 2.0
SAMPLES = 40
T0 = time.time()
LOG = []


def log(*a):
    print("[%5.0fs]" % (time.time() - T0), *a, flush=True)


# ---- harness ---------------------------------------------------------------------------------
_mats = {}


def mat(name, **kw):
    if name not in _mats:
        _mats[name] = R.mat_vc(name, **kw)
    return _mats[name]


class B2(R.B):
    def rotz(self, ang):
        bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(ang, 3, "Z"), verts=self.bm.verts)

    def clip_cell(self, half=0.5):
        for no in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
            geom = self.bm.verts[:] + self.bm.edges[:] + self.bm.faces[:]
            bmesh.ops.bisect_plane(self.bm, geom=geom, plane_co=(no[0] * half, no[1] * half, 0), plane_no=no, clear_outer=True)


def setup(fw, fh, base, ox=None, sun=5.2):
    sc = C.reset()
    sc.cycles.samples = SAMPLES
    cam = C.camera(fw, fh, base)
    if ox is not None:
        cam.data.shift_x = (fw / 2 - ox) / max(fw, fh)
    C.lights(sun)
    sc.view_settings.exposure = 0.35
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.1
    _mats.clear()
    return sc


def clear():
    for o in list(bpy.data.objects):
        if o.type in ("MESH", "LIGHT") and not o.name.startswith(("Sun", "Fill")):
            d, ty = o.data, o.type
            bpy.data.objects.remove(o, do_unlink=True)
            if ty == "MESH":
                bpy.data.meshes.remove(d)
            else:
                bpy.data.lights.remove(d)


TMP = ""


def shoot():
    path = os.path.join(TMP, "_t.png")
    C.render(path)
    return C.load_rgba(path)


def diamond_mask(fw, fh, cx, cy, pad=0.0):
    yy, xx = np.mgrid[0:fh, 0:fw]
    d = np.abs(xx + 0.5 - cx) / (CELL / 2 + pad) + np.abs(yy + 0.5 - cy) / (CELL / 4 + pad / 2)
    return np.clip((1.0 - d) * (CELL / 4) / 1.0 + 0.5, 0, 1)[..., None]  # ~1px soft edge


def trim(px, ax, ay, thr=0.02):
    a = px[..., 3]
    ys, xs = np.where(a > thr)
    if len(xs) == 0:
        return px[:1, :1], ax, ay
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return px[y0:y1, x0:x1], ax - x0, ay - y0


class Sheet:
    def __init__(self, name, scale=2.0, extra=None):
        self.name, self.scale, self.items, self.extra = name, scale, [], extra or {}

    def add(self, pid, px, ax, ay, **meta):
        px, ax, ay = trim(px, ax, ay)
        self.items.append((pid, px, ax, ay, meta))

    def save(self, out, jextra=None):
        maxw = 2048
        x = y = rowh = 0
        place = {}
        for pid, px, ax, ay, meta in self.items:
            h, w = px.shape[:2]
            if x + w + 2 > maxw:
                x, y, rowh = 0, y + rowh + 2, 0
            place[pid] = (x, y)
            x += w + 2
            rowh = max(rowh, h)
        H = y + rowh + 2
        page = np.zeros((H, maxw, 4), np.float32)
        pieces = {}
        for pid, px, ax, ay, meta in self.items:
            x, y = place[pid]
            h, w = px.shape[:2]
            page[y:y + h, x:x + w] = px
            d = dict(meta)
            d.update({"kind": "cell", "page": self.name + ".png", "rect": [x, y, w, h], "anchor": [int(ax), int(ay)]})
            pieces[pid] = d
        C.save_rgba(page, os.path.join(out, self.name + ".png"))
        j = {"kit": 3, "scale": self.scale, "pages": [[self.name + ".png", maxw, H]], "pieces": pieces}
        j.update(self.extra)
        j.update(jextra or {})
        with open(os.path.join(out, self.name + ".json"), "w") as fh:
            json.dump(j, fh, indent=1, sort_keys=True)
        log("saved", self.name, "%dx%d" % (maxw, H), "%d pieces" % len(pieces), "%.2f MB png" % (os.path.getsize(os.path.join(out, self.name + ".png")) / 1e6))


def finish(b, name="vc", **kw):
    return b.finish(mat(name, **kw))


# ---- periodic noise (period 1 cell) ------------------------------------------------------------
def pn(x, y, seed, n=4):
    X, Y = x * n, y * n
    xi, yi = math.floor(X), math.floor(Y)
    fx, fy = X - xi, Y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(a, b):
        return hsh(a % n, b % n, seed)

    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy


# ---- ground tiles ------------------------------------------------------------------------------
# Verge sides, Godot grid: E = +i = Blender +x, W = -x, S = +j = Blender -y, N = -j = Blender +y.
SIDES = [(1, (1, 0)), (2, (-1, 0)), (4, (0, -1)), (8, (0, 1))]
KID = {"cobble": 1, "dirt": 2, "path": 3}
STEP = 1 / 44


def edge_info(mask, x, y, kid):
    """(distance to the nearest verge edge, verge width there)."""
    best = (9.0, 0.0)
    for bit, (dx, dy) in SIDES:
        if mask & bit:
            d = 0.5 - (x * dx + y * dy)
            s = y if dx else x
            w = {1: 0.17, 2: 0.14, 3: 0.12}[kid] + 0.06 * (pn(s, 0.37 + bit, 90 + kid * 3 + bit, 6) - 0.5) * 2
            if d - w < best[0] - best[1]:
                best = (d, w)
    return best


def verge_cell(x, y, d, w, rng):
    dirt = d > w - 0.05
    if dirt:
        return (0.0 + 0.008 * rng.random(), tone(pick(rng, PAL["dirt"]), 0.9 + 0.2 * rng.random()))
    n = pn(x, y, 5, 5)
    g = PAL["grass"][min(4, int(n * 5))]
    return (0.005 + rng.random() * 0.035, tone(g, 0.9 + 0.2 * rng.random()))


def ground_tile(kind, mask, var):
    kid = KID[kind]
    rng = random.Random(hsh(kid, mask, var, 17))
    b = B2("tile")
    half = 0.5
    n = int(1 / STEP)
    inside_fn = lambda x, y: (mask == 0) or edge_info(mask, x, y, kid)[0] >= edge_info(mask, x, y, kid)[1]

    def surf(x, y):
        """Height and colour of the road surface column at (x, y) (non-cobble kinds)."""
        if kind == "dirt":
            c = pick(rng, PAL["dirt"])
            t = 0.88 + 0.24 * pn(x * 1.0, y * 1.0, 31 + var, 8) * 0.6 + 0.12 * rng.random()
            h = 0.0 + 0.012 * rng.random()
            if var in (4, 5) and abs(abs(y) - 0.22) < 0.07 and mask == 0:
                return (-0.035, tone(PAL["rut"], 0.85 + 0.3 * rng.random()))
            if var in (6, 7) and abs(abs(x) - 0.22) < 0.07 and mask == 0:
                return (-0.035, tone(PAL["rut"], 0.85 + 0.3 * rng.random()))
            if var in (4, 5, 6, 7) and mask == 0:
                rr = abs(y) if var < 6 else abs(x)
                if rr < 0.06 and pn(x, y, 40, 6) < 0.3:
                    return (0.025, R.grass_col(x, y, rng))
            return (h, tone(c, t))
        # path
        if pn(x, y, 41 + var, 6) < 0.2:
            return (0.02, R.grass_col(x, y, rng))
        return (-0.005 + 0.01 * rng.random(), tone(pick(rng, PAL["path"]), 0.92 + 0.16 * rng.random()))

    if kind == "cobble":
        b.box((0, 0, -0.07), (1.0, 1.0, 0.08), PAL["mortar"])   # mortar bed, top at -0.03
    for i in range(n):
        for j in range(n):
            x, y = -half + (i + .5) * STEP, -half + (j + .5) * STEP
            d, w = edge_info(mask, x, y, kid) if mask else (9, 0)
            if mask and d < w:
                h, c = verge_cell(x, y, d, w, rng)
            elif kind == "cobble":
                continue
            else:
                h, c = surf(x, y)
            b.box((x, y, (h - 0.06) / 2), (STEP, STEP, h + 0.06), c)
    if kind == "cobble":
        spx, spv = 0.25, 0.2
        for jj in range(5):
            for ii in range(4):
                off = ((jj * 0.37) % 1.0) * spx
                cx = -0.5 + spx * (ii + 0.5) + off
                cy = -0.5 + spv * (jj + 0.5)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        x, y = cx + dx, cy + dy
                        if abs(x) > 0.62 or abs(y) > 0.62:
                            continue
                        hh = hsh(ii, jj, kid, var, 3)
                        d, w = edge_info(mask, x, y, kid) if mask else (9, 0)
                        edge = mask and d < w + 0.1
                        if mask and d < w + 0.01:
                            continue
                        if edge and hsh(ii, jj, mask, 5) < 0.2:
                            continue
                        k = 0.8 if edge else 1.0
                        sx = (0.2 + 0.035 * hsh(ii, jj, 11)) * k
                        sy = (0.165 + 0.025 * hsh(ii, jj, 12)) * k
                        sz = (0.065 + 0.02 * hsh(ii, jj, 13)) * (0.8 if edge else 1)
                        col = R.pick(random.Random(int(hh * 1e6) + var * 7), PAL["cobble"], PAL["cobble_w"])
                        if edge and hsh(ii, jj, 14) < 0.3:
                            col = mix(col, PAL["dirt"][0], 0.5)
                        t = 0.9 + 0.2 * hsh(ii, jj, 15, var)
                        sett(b, (x, y, -0.03 - (0.015 if edge else 0)), (sx, sy, sz), col, (hsh(ii, jj, 16) - .5) * 0.2, t)
    # pebbles / tufts
    if kind in ("dirt", "path"):
        for _ in range(16 if kind == "dirt" else 9):
            x, y = rng.uniform(-.5, .5), rng.uniform(-.5, .5)
            d, w = edge_info(mask, x, y, kid) if mask else (9, 0)
            if mask and d < w:
                continue
            r = rng.uniform(0.02, 0.045)
            b.blob((x, y, 0.0), (r, r * rng.uniform(.7, 1), r * .6), pick(rng, PAL["pebble"]), rotz=rng.random() * 3, seg=(6, 4))
    for _ in range(14 if mask else 0):
        x, y = rng.uniform(-.5, .5), rng.uniform(-.5, .5)
        d, w = edge_info(mask, x, y, kid)
        if d < w - 0.05:
            g = pick(rng, PAL["grass"])
            for _k in range(rng.randint(3, 5)):
                hh2 = rng.uniform(0.06, 0.15)
                b.box((x + rng.uniform(-.04, .04), y + rng.uniform(-.04, .04), 0.02 + hh2 / 2), (0.02, 0.02, hh2), tone(g, rng.uniform(.9, 1.25)),
                      rot=(rng.uniform(-.3, .3), rng.uniform(-.3, .3), 0))
    return b


def sett(b, c, size, rgb, rot, t=1.0):
    sx, sy, sz = size
    b.box((c[0], c[1], c[2] + sz * 0.35), (sx, sy, sz * 0.7), tone(rgb, 0.92 * t), rot=(0, 0, rot))
    b.box((c[0], c[1], c[2] + sz * 0.7 + 0.004), (sx - 0.03, sy - 0.03, sz * 0.4), tone(rgb, 1.05 * t), rot=(0, 0, rot))


def do_ground(out, only):
    fw = fh = CELL
    setup(fw, fh, 32)
    sh = Sheet("roads_ground", extra={"cell": CELL, "diamond": "bottom 64 px of each 128 x 128 tile, as TerrainArt",
                                      "mask_bits": {"E": 1, "W": 2, "S": 4, "N": 8}})
    mk = diamond_mask(fw, fh, 64, 96)
    count = 0
    for kind in ("cobble", "dirt", "path"):
        jobs = [(0, v) for v in range(8 if kind == "dirt" else 6)]
        for m in range(1, 16):
            jobs.append((m, 0))
            if m in (1, 2, 4, 8):
                jobs.append((m, 1))
        for m, v in jobs:
            pid = "%s_i%d" % (kind, v) if m == 0 else "%s_m%d%s" % (kind, m, "b" if v else "")
            if only and only not in pid:
                continue
            clear()
            finish(ground_tile(kind, m, v), noise_scale=90.0, bump=0.2)
            px = shoot()
            px[..., 3:4] *= mk
            sh.add(pid, px, 64, 96, ground=True, kind_name=kind, mask=m, variant=v)
            count += 1
    sh.save(out)
    log("ground tiles", count)


# ---- bridge / boardwalk deck pieces -------------------------------------------------------------
KINDS = {
    "bridge": dict(H=0.5, post_h=0.95, th=0.06, pile_bottom=-0.14),
    "board": dict(H=0.28, post_h=0.8, th=0.055, pile_bottom=-0.1),
}
AXES = {"i": 0.0, "j": -math.pi / 2, "sum": -math.pi / 4, "diff": math.pi / 4}
# the descent directions for ramps: (name, rotation about z so that local +u points downhill)
DIRS8 = [("E", 0.0), ("SE", -math.pi / 4), ("S", -math.pi / 2), ("SW", -3 * math.pi / 4), ("W", math.pi), ("NW", 3 * math.pi / 4),
         ("N", math.pi / 2), ("NE", math.pi / 4)]  # Godot grid: E=+i=Blender +x; S=+j=Blender -y; (SE = i+j = Blender (1,-1))
LANE_PHASE = [(-0.3, 0.1, -0.1, 0.25, -0.2)[k] for k in range(5)]
LANE_TONE = [0.95, 1.05, 0.88, 1.0, 1.1]


def deck_geom(kind, rails, piles, hi, lo):
    """One cell of road deck in local coordinates: u along the road (-0.5..0.5), v across. Lift of the surface
    runs from `hi` at u=-0.5 to `lo` at u=+0.5 (flat deck: hi == lo)."""
    k = KINDS[kind]
    b = B2("deck")
    th, rng = k["th"], random.Random(5)
    zs = lambda u: hi + (lo - hi) * (u + 0.5)
    ang = math.atan2(hi - lo, 1.0)          # positive: +u goes down
    seg = 1.0 / math.cos(ang)

    def tilt(c_u, c_v, zoff, size, rgb):
        b.box((c_u, c_v, zs(c_u) + zoff), size, rgb, rot=(0, ang, 0))

    for kk in range(5):                      # deck boards along u, one butt joint per lane per cell
        v = -0.4 + 0.2 * kk
        p = LANE_PHASE[kk]
        for a, c in ((-0.5, p), (p, 0.5)):
            mid = (a + c) / 2
            ln = (c - a) * (seg) - 0.012
            col = tone(PAL["plank"][kk % 5], LANE_TONE[kk])
            tilt(mid, v, -th / 2, (ln, 0.184, th), col)
            for nu in (a + 0.07, c - 0.07):
                if abs(nu) < 0.48:
                    tilt(nu, v, 0.002, (0.02, 0.02, 0.008), tone(PAL["iron"], 1.8))
    for v in (-0.36, 0.0, 0.36):             # stringers under the deck
        tilt(0, v, -th - 0.07, (seg, 0.12, 0.1), tone(PAL["timber"][(int(v * 10)) % 4], 1.0))
    tilt(0, 0, -th - 0.19, (0.14, 0.98, 0.1), tone(PAL["timber"][1], 1.05))   # cross beam at the pile line
    if piles and zs(0) > 0.12:
        for v in (-0.39, 0.39):
            zb = k["pile_bottom"]
            ztop = zs(0) - th - 0.2
            b.box((0, v, (ztop + zb) / 2), (0.13, 0.13, ztop - zb), PAL["timber"][(0 if v < 0 else 2)])
            b.blob((0, v, zb + 0.02), (0.19, 0.19, 0.012), lin("#cfdede") if kind == "bridge" else lin("#8fa09a"), seg=(8, 3))
        # a diagonal brace between the two piles
        for sg in (1, -1):
            ln = math.hypot(0.78 / 2, 0.3)
            b.box((0, sg * 0.2, ztop - 0.12), (0.06, ln, 0.06), PAL["timber"][2], rot=(sg * math.atan2(0.3, 0.39), 0, 0))
    for side in rails:                       # rail on side 'a' (v < 0) or 'b' (v > 0)
        v = -0.43 if side == "a" else 0.43
        ph = k["post_h"]
        b.box((0, v, zs(0) + ph / 2 - 0.02), (0.1, 0.1, ph), PAL["timber"][(1 if side == "a" else 3)])
        b.box((0, v, zs(0) + ph), (0.13, 0.13, 0.04), tone(PAL["timber"][3], 1.15))
        vi = v + (0.07 if side == "a" else -0.07)
        for zz, hh in ((ph * 0.93, 0.1), (ph * 0.52, 0.08)):
            b.box((0, vi, zs(0) + zz), (seg, 0.045, hh), tone(PAL["plank"][2 if side == "a" else 4], 0.85), rot=(0, ang, 0))
    return b


def deck_item(kind, axis, rails, piles, hi=None, lo=None, rot=None):
    H = KINDS[kind]["H"]
    b = deck_geom(kind, rails, piles, H if hi is None else hi, H if lo is None else lo)
    b.rotz(AXES[axis] if rot is None else rot)
    if axis in ("sum", "diff") or (rot is not None and abs(math.sin(2 * rot)) > 0.1 and abs(math.cos(2 * rot)) < 0.9):
        b.clip_cell()
    return b


def shadow_of(builder, frame, base, ox, extra_fn=None):
    """Shadow sprite (alpha = shadow) of whatever `builder()` builds, cast on the ground plane z=0, half resolution."""
    fw, fh = frame
    sc = bpy.context.scene
    clear()
    b = builder()
    ob = finish(b, noise_scale=70.0, bump=0.0)
    ob.visible_camera = False
    plane = C.shadow_catcher(14.0)
    sc.cycles.samples = 16
    px = shoot()
    sc.cycles.samples = SAMPLES
    bpy.data.objects.remove(plane, do_unlink=True)
    a = px[..., 3]
    # drop the faint sky-fill occlusion floor (keep only real cast shadow)
    a = np.clip((a - 0.04) / 0.96, 0, 1)
    out = np.zeros(px.shape, np.float32)
    out[..., 0], out[..., 1], out[..., 2] = 0.18, 0.2, 0.3
    out[..., 3] = a * 0.85
    return C.downsample(out, 2)


def do_deck(out, only):
    FW, FH, BASE = CELL, 224, 44
    SW, SH, SBASE, SOX = 320, 224, 60, 80
    sh = Sheet("roads_deck", extra={"cell": CELL, "frame": [FW, FH], "origin": "anchor = cell centre on the ground (z=0)",
                                    "axes": {"i": "along grid i (screen down-right)", "j": "along grid j (screen down-left)",
                                             "sum": "i+j diagonal (screen vertical)", "diff": "i-j diagonal (screen horizontal)"},
                                    "rails": {"a": "rail on the lower-v side", "b": "rail on the upper-v side"}})
    shs = Sheet("roads_deck_shadow", scale=1.0, extra={"blend": "multiply", "encoding": "factor = mix(vec3(1), rgb, a)", "of_sheet": "roads_deck", "overlay": "multiply, ground level"})
    n = 0
    # (1) flat deck pieces
    for kind in ("bridge", "board"):
        for axis in AXES:
            for rails in ((), ("a",), ("b",), ("a", "b")):
                for piles in (0, 1):
                    pid = "%s_deck_%s_%s%s" % (kind, axis, "".join(rails) or "none", "_p" if piles else "")
                    if only and only not in pid:
                        continue
                    setup(FW, FH, BASE)
                    finish(deck_item(kind, axis, rails, piles), noise_scale=90.0, bump=0.2)
                    px = shoot()
                    sh.add(pid, px, FW // 2, FH - BASE, kind_name=kind, axis=axis, rails="".join(rails), piles=bool(piles), lift=KINDS[kind]["H"])
                    n += 1
    log("deck pieces", n)
    # (2) ramps: 2 steps per ramp over 2 cells, 8 directions; both rails; piles on the high step over water
    for kind in ("bridge", "board"):
        H = KINDS[kind]["H"]
        for dname, rot in DIRS8:
            for step, (hi, lo) in ((1, (H, H / 2)), (2, (H / 2, 0.0))):
                for rails in (("a", "b"),):
                    pid = "%s_ramp_%s_%d" % (kind, dname, step)
                    if only and only not in pid:
                        continue
                    setup(FW, FH, BASE)
                    finish(deck_item(kind, "i", rails, step == 1, hi=hi, lo=lo, rot=rot), noise_scale=90.0, bump=0.2)
                    px = shoot()
                    sh.add(pid, px, FW // 2, FH - BASE, kind_name=kind, ramp=dname, step=step, lift_hi=hi, lift_lo=lo,
                           note="surface descends towards %s; step 1 is the bridge end, step 2 meets the ground" % dname)
                    n += 1
    log("ramps done, total", n)
    # (3) shadow sprites (rails matter, piles do not): one per kind x axis x rails, one per ramp
    setup(SW, SH, SBASE, ox=SOX)
    ns = 0
    for kind in ("bridge", "board"):
        for axis in AXES:
            for rails in ((), ("a",), ("b",), ("a", "b")):
                pid = "%s_deck_%s_%s" % (kind, axis, "".join(rails) or "none")
                if only and only not in pid:
                    continue
                px = shadow_of(lambda: deck_item(kind, axis, rails, 0), (SW, SH), SBASE, SOX)
                shs.add(pid + "_ground", px, SOX // 2, (SH - SBASE) // 2, ground=True, of=pid + "(any _p)")
                ns += 1
        H = KINDS[kind]["H"]
        for dname, rot in DIRS8:
            for step, (hi, lo) in ((1, (H, H / 2)), (2, (H / 2, 0.0))):
                pid = "%s_ramp_%s_%d" % (kind, dname, step)
                if only and only not in pid:
                    continue
                px = shadow_of(lambda: deck_item(kind, "i", ("a", "b"), 0, hi=hi, lo=lo, rot=rot), (SW, SH), SBASE, SOX)
                shs.add(pid + "_ground", px, SOX // 2, (SH - SBASE) // 2, ground=True, of=pid)
                ns += 1
    log("deck shadows", ns)
    sh.save(out)
    shs.save(out)


# ---- props ---------------------------------------------------------------------------------------
def sign_geom(boards, rng):
    """Signpost with blank arrow boards (the game writes the town names on them)."""
    b = B2("sign")
    x = y = 0.0
    post = PAL["timber"][1]
    b.box((x, y, 0.03), (0.34, 0.34, 0.06), PAL["stone"], t=0.9)
    b.box((x, y, 0.95), (0.12, 0.12, 1.9), post)
    b.box((x, y, 1.92), (0.16, 0.16, 0.05), tone(post, 1.15))
    meta = []
    for yaw, z, ln in boards:
        col = tone(pick(rng, PAL["plank"]), 1.6)
        d = mathutils.Vector((math.cos(yaw), math.sin(yaw), 0))
        c = (d.x * (0.07 + ln / 2), d.y * (0.07 + ln / 2), z)
        b.box(c, (ln, 0.04, 0.24), col, rot=(0, 0, yaw))
        tip = (d.x * (0.07 + ln + 0.05), d.y * (0.07 + ln + 0.05), z)
        b.box(tip, (0.14, 0.04, 0.14), col, rot=(0, 0, yaw + math.pi / 4))
        for u in (0.1, ln * 0.9):
            b.box((d.x * u, d.y * u, z + 0.07), (0.025, 0.05, 0.025), tone(PAL["iron"], 1.8), rot=(0, 0, yaw))
        for zz in (z - 0.07, z + 0.07):    # carved rules above and below the label panel
            b.box((c[0], c[1], zz), (ln * 0.8, 0.044, 0.012), tone(col, 0.6), rot=(0, 0, yaw))
        n = mathutils.Vector((-d.y, d.x, 0))
        if n.dot(mathutils.Vector((0.707, -0.707, 0))) < 0:
            n = -n
        meta.append((c, d, n, ln, z, yaw))
    return b, meta


SIGNS = {
    "A": [(math.radians(80), 1.6, 0.8), (math.radians(8), 1.33, 0.75), (math.radians(188), 1.06, 0.7)],
    "B": [(math.radians(45), 1.55, 0.8), (math.radians(200), 1.2, 0.75)],
    "C": [(math.radians(100), 1.6, 0.75), (math.radians(-20), 1.33, 0.8), (math.radians(170), 1.06, 0.7)],
    "D": [(math.radians(10), 1.65, 0.7), (math.radians(95), 1.4, 0.7), (math.radians(190), 1.15, 0.7)],
}


def proj(pt):
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    v = world_to_camera_view(sc, sc.camera, mathutils.Vector(pt))
    return np.array([v.x * sc.render.resolution_x, (1 - v.y) * sc.render.resolution_y])


def lamp_geom(arm_rot, lit):
    b, em = B2("lamp"), B2("lampem")
    rng = random.Random(3)
    lp = R.lamppost(b, em, rng, 0.0, 0.0)
    for o in (b, em):
        o.rotz(arm_rot)
    return b, em, lp


def milestone_geom(rz):
    b = B2("ms")
    R.milestone(b, random.Random(4), 0.0, 0.0, rz=rz)
    return b


def fence_geom(dirs, var):
    """Split-rail fence cell: post at the cell centre, two weathered rails running to the listed cell sides."""
    b = B2("fence")
    rng = random.Random(8 + var)
    wood = PAL["plank"]
    hh = 0.78 + 0.03 * var
    b.box((0, 0, hh / 2 - 0.04), (0.085, 0.085, hh), tone(PAL["timber"][1 + var], 1.0), rot=(0, 0, 0.08 * var))
    b.box((0, 0, hh - 0.04), (0.07, 0.07, 0.03), tone(wood[0], 0.8))
    for dx, dy in dirs:
        yaw = math.atan2(dy, dx)
        for zz in (0.28, 0.58):
            col = tone(pick(rng, wood), rng.uniform(.75, 1.05))
            b.box((dx * 0.25, dy * 0.25, zz), (0.5, 0.055, 0.09), col, rot=(0, 0, yaw))
        b.box((dx * 0.07, dy * 0.07, 0.43), (0.14, 0.2, 0.06), tone(wood[1], 0.9), rot=(0, 0, yaw))
    return b


FENCES = {"i": [(1, 0), (-1, 0)], "j": [(0, 1), (0, -1)],
          "end_E": [(1, 0)], "end_W": [(-1, 0)], "end_S": [(0, -1)], "end_N": [(0, 1)],
          "corner_ES": [(1, 0), (0, -1)], "corner_EN": [(1, 0), (0, 1)], "corner_WS": [(-1, 0), (0, -1)], "corner_WN": [(-1, 0), (0, 1)],
          "post": []}


def do_props(out, only):
    FW, FH, BASE = 160, 288, 40
    SW, SH, SBASE, SOX = 400, 280, 56, 80
    sh = Sheet("roads_props", extra={"cell": CELL, "frame": [FW, FH], "origin": "anchor = piece base at the cell centre on the ground"})
    shs = Sheet("roads_props_shadow", scale=1.0, extra={"blend": "multiply", "encoding": "factor = mix(vec3(1), rgb, a)", "of_sheet": "roads_props"})
    gls = Sheet("roads_props_glow", extra={"overlay": "additive, night", "encoding": "dst += rgb * a", "of_sheet": "roads_props"})
    jobs = []
    for v in SIGNS:
        jobs.append(("signpost_" + v, "sign", v))
    for k, rot in (("W", 0.0), ("S", math.pi / 2), ("E", math.pi), ("N", -math.pi / 2)):
        jobs.append(("lamppost_arm_" + k, "lamp", rot))
    for k, rz in (("i", 0.0), ("j", math.pi / 2)):
        jobs.append(("milestone_" + k, "ms", rz))
    for name, d in FENCES.items():
        for v in (0, 1):
            jobs.append(("fence_%s_v%d" % (name, v), "fence", (d, v)))
    jobs = [j for j in jobs if not only or only in j[0]]
    setup(FW, FH, BASE)
    for pid, typ, arg in jobs:
        clear()
        meta = {}
        if typ == "sign":
            b, boards = sign_geom(SIGNS[arg], random.Random(2))
            finish(b, noise_scale=90.0, bump=0.2)
            px = shoot()
            lab = []
            for c, d, n, ln, z, yaw in boards:
                ctr = proj((c[0] + n.x * 0.025, c[1] + n.y * 0.025, c[2]))
                r = mathutils.Vector((0, 0, 1)).cross(n)
                p2 = proj((c[0] + n.x * 0.025 + r.x * 0.5, c[1] + n.y * 0.025 + r.y * 0.5, c[2]))
                u = (p2 - ctr) / max(np.linalg.norm(p2 - ctr), 1e-6)
                lab.append({"center": [round(float(ctr[0])), round(float(ctr[1]))], "text_dir": [round(float(u[0]), 3), round(float(u[1]), 3)],
                            "length_px": round(0.8 * ln * float(np.linalg.norm(proj((c[0] + r.x, c[1] + r.y, c[2])) - proj(c))), 1),
                            "height_px": 0.12 * 78, "points_to": "yaw %d deg" % round(math.degrees(yaw))})
            meta = {"boards": lab}
            sh.add(pid, px, FW // 2, FH - BASE, **meta)
            gb = None
        elif typ == "lamp":
            b, em, lp = lamp_geom(arg, True)
            finish(b, noise_scale=90.0, bump=0.2)
            em.finish(mat("em", emit=1.4))
            px = shoot()
            sh.add(pid, px, FW // 2, FH - BASE, lit=True, lantern=[round(float(v), 3) for v in
                                                                 (mathutils.Matrix.Rotation(arg, 3, "Z") @ mathutils.Vector((-0.34, 0, 1.86)))])
        elif typ == "ms":
            finish(milestone_geom(arg), noise_scale=90.0, bump=0.2)
            sh.add(pid, shoot(), FW // 2, FH - BASE)
        else:
            d, v = arg
            finish(fence_geom(d, v), noise_scale=90.0, bump=0.2)
            sh.add(pid, shoot(), FW // 2, FH - BASE, sides=[("E" if x > 0 else "W") if x else ("N" if y > 0 else "S") for x, y in d])
    log("props", len(jobs))
    # glow sprites: lantern halo (additive) and the ground light pool, per arm
    GW, GH, GB = 512, 320, 160
    for k, rot in (("W", 0.0), ("S", math.pi / 2), ("E", math.pi), ("N", -math.pi / 2)):
        pid = "lamppost_arm_" + k
        if only and only not in pid:
            continue
        # halo: emissive core + gaussian bloom
        setup(FW, FH, BASE)
        clear()
        b, em, lp = lamp_geom(rot, True)
        b.finish(mat("vc2"))
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.is_holdout = True
        em.finish(mat("em", emit=6.0))
        px = shoot()
        cx, cy = proj(mathutils.Matrix.Rotation(rot, 3, "Z") @ mathutils.Vector((-0.34, 0, 1.86)))
        yy, xx = np.mgrid[0:FH, 0:FW]
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2)
        halo = np.exp(-d2 / (2 * 13.0 ** 2)) * 0.45 + np.exp(-d2 / (2 * 5.0 ** 2)) * 0.45
        out_g = np.zeros((FH, FW, 4), np.float32)
        out_g[..., :3] = np.array([1.0, 0.72, 0.36], np.float32)
        out_g[..., :3] = np.clip(out_g[..., :3] * 0.9 + px[..., :3] * px[..., 3:4] * 0.3, 0, 1)
        out_g[..., 3] = np.clip(halo + px[..., 3] * 0.6, 0, 1)
        gls.add(pid + "_glow", out_g, FW // 2, FH - BASE, lit=True, of=pid)
        # pool: a ground plane lit by a point light at the lantern, everything else hidden
        setup(GW, GH, GB)
        for o in list(bpy.data.objects):
            if o.type == "LIGHT":
                o.data.energy = 0.0
        bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
        bpy.context.scene.view_settings.exposure = 0.0
        bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
        pl = bpy.context.active_object
        pm = bpy.data.materials.new("plane")
        pm.use_nodes = True
        pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
        pm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
        pl.data.materials.append(pm)
        b2, em2, lp2 = lamp_geom(rot, False)
        ob = b2.finish(mat("vc3"))
        ob.visible_camera = False
        lt = bpy.data.lights.new("lamp", "POINT")
        lt.energy = 650
        lt.shadow_soft_size = 0.15
        lo = bpy.data.objects.new("lamp", lt)
        lo.location = mathutils.Matrix.Rotation(rot, 3, "Z") @ mathutils.Vector((-0.34, 0, 1.86))
        bpy.context.scene.collection.objects.link(lo)
        px = shoot()
        lum = np.clip(px[..., :3].mean(axis=2) * 1.0, 0, 1)
        yy, xx = np.mgrid[0:GH, 0:GW]
        # fade to zero at the diamond-shaped ellipse border so the sprite has no edge
        r = np.sqrt(((xx - GW / 2) / (GW / 2)) ** 2 + ((yy - (GH - GB)) / (GB * 0.95)) ** 2)
        fade = np.clip(1 - r, 0, 1) ** 1.2
        a = np.clip(lum * 1.8, 0, 1) * fade
        pool = np.zeros((GH, GW, 4), np.float32)
        pool[..., :3] = np.array([1.0, 0.68, 0.34], np.float32)
        pool[..., 3] = a * 0.8
        gls.add(pid + "_pool", pool, GW // 2, GH - GB, ground=True, of=pid)
    log("glow")
    # shadows
    setup(SW, SH, SBASE, ox=SOX)
    for pid, typ, arg in jobs:
        if typ == "sign":
            px = shadow_of(lambda: sign_geom(SIGNS[arg], random.Random(2))[0], (SW, SH), SBASE, SOX)
        elif typ == "lamp":
            px = shadow_of(lambda: lamp_geom(arg, False)[0], (SW, SH), SBASE, SOX)
        elif typ == "ms":
            px = shadow_of(lambda: milestone_geom(arg), (SW, SH), SBASE, SOX)
        else:
            px = shadow_of(lambda: fence_geom(arg[0], arg[1]), (SW, SH), SBASE, SOX)
        shs.add(pid + "_ground", px, SOX // 2, (SH - SBASE) // 2, ground=True, of=pid)
    log("shadows", len(jobs))
    sh.save(out)
    shs.save(out)
    gls.save(out)


def main():
    global TMP, SAMPLES
    a = sys.argv[sys.argv.index("--") + 1:]
    out = a[0]
    TMP = os.path.join(out, "_work")
    os.makedirs(TMP, exist_ok=True)
    only = None
    todo = []
    for x in a[1:]:
        if x.startswith("--samples="):
            SAMPLES = int(x.split("=")[1])
        elif x.startswith("--only="):
            only = x.split("=", 1)[1]
        else:
            todo.append(x)
    todo = todo or ["ground", "deck", "props"]
    for t in todo:
        {"ground": do_ground, "deck": do_deck, "props": do_props}[t](out, only)
    log("done")


main()
