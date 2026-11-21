"""Kit v2 sheet renderer (gate G4): renders the pieces of kit2_catalog.py at 1.5x, each on its own, trimmed and
shelf-packed into <out>/<sheet>.png (+ _2.png ...) with <sheet>.json:
  {"sheet", "scale": 1.5, "pages", "pieces": {id: {"page", "rect": [x,y,w,h], "anchor": [ax,ay], ...meta}}}
The anchor is the world origin of the piece (edge midpoint / vertex / cell centre at base z) in rect pixels.
Lit pieces also get "<id>_glow" (emissive panes) and "<id>_pool" (soft light pool on the ground) entries.

    blender -b --python tools/blender/kit2_render.py -- <sheet> <out_dir> [--samples=16] [--only=id,id] [--nocontext]
        [--dry]  (build every piece, no render: counts, empties, estimated sheet px)

<sheet> is a game sheet of kit2_families.CATALOG (walls_common, roofs_civic, furniture, props, terrain, fort,
docks_farm, dressing, greenery, ...): its glow overlays go to <sheet>_glow.png/.json (family M), aliases
("=other_id") share the other piece's rect. The G4 mock-up sheets of kit2_catalog.SHEETS (common, slum, ...) keep
the old single-sheet layout.

render_scene() is shared with kit2_assemble_mockup.py (same camera maths, so assembled pieces and whole-model
renders line up to the pixel).
"""
import json
import os
import sys
import time

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit2_catalog as CAT  # noqa: E402
import kit2_pieces as K  # noqa: E402

WS = 1.5          # art scale: sheet px per display px
UP_PX = 39.19     # screen px of one unit of height (as g3_render)
MAX_W, MAX_H = 2048, 2048
PAD = 1
MARGIN = 6
POOL_COL = (1.0, 0.70, 0.32)
POOL_ALPHA, POOL_FALL = 0.38, 1.6   # G5: softer, wider pool (was 0.55, 2.2)


def project(x, y, z):
    """World (units) -> screen offset in display px (right, up) from the world origin."""
    return 32.0 * (x + y), 16.0 * (y - x) + UP_PX * z


def pool_img(Wp, Hp, ox, oy, pools):
    yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
    pl = np.zeros((Hp, Wp), np.float32)
    for (px, py, r) in pools:
        cx = ox + 32 * (px + py) * WS
        cy = oy - 16 * (py - px) * WS
        pl += np.exp(-(((xx - cx) / (r * 45.25 * WS)) ** 2 + ((yy - cy) / (r * 22.6 * WS)) ** 2) * POOL_FALL)
    o = np.zeros((Hp, Wp, 4), np.float32)
    o[..., 0], o[..., 1], o[..., 2], o[..., 3] = POOL_COL[0], POOL_COL[1], POOL_COL[2], np.clip(pl, 0, 1) * POOL_ALPHA
    return o


def extent(S, pools=()):
    """Screen bbox (display px, relative to the world origin) of the occupied voxels (+ pool ellipses)."""
    ix = [np.where(S.occ.any(a))[0] for a in ((1, 2), (0, 2), (0, 1))]
    lo = np.array([i[0] for i in ix]) * S.v + S.org
    hi = (np.array([i[-1] for i in ix]) + 1) * S.v + S.org
    xs, ups = [], []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                a, b = project(x, y, z)
                xs.append(a)
                ups.append(b)
    for (px, py, r) in pools:
        a, b = project(px, py, 0)
        xs += [a - r * 56, a + r * 56]
        ups += [b - r * 28, b + r * 28]
    return min(xs), max(xs), min(ups), max(ups)


AO_R = 4
OPTS = {}


def ctx_big(S, ctx=()):
    """Occupancy of S plus its standard neighbours (list of (Scene, dx, dy) in units) for the voxel AO."""
    v = S.v
    parts = [(S, np.round(S.org / v).astype(int))]
    for (S2, cx, cy) in ctx:
        parts.append((S2, np.round(S2.org / v).astype(int) + np.array((round(cx / v), round(cy / v), 0))))
    mn = np.min([o for _s, o in parts], 0) - AO_R
    mx = np.max([o + np.array(s_.n) for s_, o in parts], 0) + AO_R
    big = np.zeros(tuple(mx - mn), bool)
    for s_, o in parts:
        o = o - mn
        big[tuple(slice(int(a), int(a + n)) for a, n in zip(o, s_.n))] |= s_.occ
    return big, parts[0][1] - mn, AO_R


def render_scene(S, tmp, samples=16, glow=False, pools=(), extent_scene=None, seed=0, ctx=()):
    """Render the voxel scene S at 1.5x. Returns (img, ox, oy): origin pixel of the world origin in img.
    The origin always lands on an integer pixel, so pieces rendered separately align to the pixel."""
    x0, x1, u0, u1 = extent(extent_scene or S, pools)
    half = int(max(abs(x0), abs(x1)) * WS) + MARGIN
    Wp = 2 * half
    base = int(-u0 * WS) + MARGIN
    Hp = int(u1 * WS) + MARGIN + base
    ox, oy = Wp // 2, Hp - base
    if glow is None:  # soft ground pool: no 3D render needed
        return pool_img(Wp, Hp, ox, oy, pools), ox, oy
    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.seed = seed
    scene.cycles.use_denoising = True
    scene.render.filter_size = 0.6
    cam = C.camera(Wp, Hp, base, ss=1)
    big = max(Wp, Hp)
    cam.data.ortho_scale = big / (C.PX_PER_UNIT * WS)
    cam.data.shift_x = 0.0
    cam.data.shift_y = (Hp / 2.0 - base) / big
    if not glow:
        S.vao = ctx_big(S, ctx)
        S.hide = S.hide if S.hide == "sides" else bool(S.hide)
    if glow:
        S.vao = None
        ob = S.build_mesh("glow", bpy, occ=S.occ & S.glow, emit=0.0, ao=False, colour_fn=K.glow_colour_for(S))
    else:
        ob = S.build_mesh("day", bpy)
    C.render(tmp)
    img = C.load_rgba(tmp)
    bpy.data.objects.remove(ob)
    return img, ox, oy


def trim(img, ox, oy):
    a = img[..., 3]
    ys, xs = np.nonzero(a > 0.004)
    if len(xs) == 0:
        return None
    x0, x1 = max(0, xs.min() - PAD), min(img.shape[1], xs.max() + 1 + PAD)
    y0, y1 = max(0, ys.min() - PAD), min(img.shape[0], ys.max() + 1 + PAD)
    return img[y0:y1, x0:x1].copy(), (ox - x0, oy - y0)


# Ground light pools (px, py, radius) in piece-local units, for lit pieces.
POOLS = {"wall_window_L": [(0.0, -0.6, 0.6)], "wall_window_R": [(0.6, 0.0, 0.6)],
         "wall_door_closed_L": [(0.0, -0.7, 0.85)], "wall_door_closed_R": [(0.7, 0.0, 0.85)]}


class _LazyFam:
    """kit2_families imports kit2_landmarks -> kit2_assemble_mockup -> this module: import it on first use."""
    def __getattr__(self, name):
        import kit2_families
        return getattr(kit2_families, name)


FAM = _LazyFam()


def pools_for(pid, meta, S):
    """Ground light pools for a lit catalogue piece: in front of lit walls / doors, around fires and lamps."""
    if pid in POOLS:
        return POOLS[pid]
    k = meta.get("kind")
    if k == "fx":
        return []
    big = any(w in pid for w in ("door", "shop", "gate"))
    r = 0.85 if big else 0.6
    if k == "edge" and meta.get("facing") in ("L", "R"):
        return [(0.0, -0.7, r)] if meta["facing"] == "L" else [(0.7, 0.0, r)]
    gi = np.argwhere(S.occ & S.glow)
    c = (gi.mean(0) + 0.5) * S.v + S.org
    return [(float(c[0]), float(c[1]), 0.75 if meta.get("fire") or "fire" in pid else 0.45)]


def context_for(pid):
    """Standard neighbourhood (id, dx, dy in units) that shades a piece as if it stood in a building (AO only)."""
    g = pid.split("_")
    if pid.startswith(("wall_", "interior_", "stub_")):
        f = pid[-1]
        stub = pid.startswith("stub_")
        d = (1, 0) if f == "L" else (0, 1)
        base = ("stub_plain_" if stub else "wall_plain_") + f
        ctx = [(base, d[0], d[1]), (base, -d[0], -d[1]), ("plinth_" + f, 0, 0)]
        if "roofctx" in OPTS and not (stub or pid.startswith("interior_")):
            ctx.append(("roof_y3_mid", -1.5, 0) if f == "R" else ("roof_x3_mid", 0, 1.5))
        return ctx
    if pid in ("plinth_L", "plinth_R"):
        f = pid[-1]
        d = (1, 0) if f == "L" else (0, 1)
        return [(pid, d[0], d[1]), (pid, -d[0], -d[1]), ("wall_plain_" + f, 0, 0)]
    if pid == "plinth_corner":
        return [("plinth_L", -0.5, 0), ("plinth_R", 0, 0.5)]
    if pid.startswith("post_"):
        dx = 1 if g[1][0] == "p" else -1
        dy = 1 if g[1][1] == "p" else -1
        return [("wall_plain_L", 0.5 * dx, 0), ("wall_plain_R", 0, 0.5 * dy), ("plinth_L", 0.5 * dx, 0),
                ("plinth_R", 0, 0.5 * dy), ("plinth_corner", 0, 0)]
    if pid.startswith("roof_inner_"):  # the L of the common plan (kit2_assemble_mockup.HOUSE_B), turned by the view
        r = int(g[2])
        rt = lambda p: CAT.rot_pt(p, r)
        o = rt((2.5, 0.5))
        ra, rb = ("y", "x") if r % 2 == 0 else ("x", "y")
        part = "near" if r in (0, 1) else "far"
        ctx = []
        for cid, c in ((f"roof_{ra}3_{part}", (1.5, 0.5)), (f"roof_{rb}3_mid3", (3.5, 2.5)), (f"roof_{rb}3_mid2", (4.5, 2.5)),
                       (f"roof_valley_{r}", (1.5, 2.5))):
            p = rt(c)
            ctx.append((cid, p[0] - o[0], p[1] - o[1]))
        return ctx
    if pid.startswith(("roof_", "barn_roof_")) and "valley" not in pid and "inner" not in pid:
        pre = "barn_" if pid.startswith("barn_") else ""
        g = pid[len(pre):].split("_")
        if len(g) < 3 or g[1][:1] not in ("x", "y") or not g[1][1:].isdigit():
            return []
        ridge, part = g[1][0], "mid" if g[2].startswith(("mid", "dormer")) else g[2]
        a = (0, 1) if ridge == "y" else (1, 0)
        mid = f"{pre}roof_{g[1]}_mid"
        sg = {"mid": (-1, 1), "near": (1,), "far": (-1,)}[part]
        if ridge == "x":
            sg = {"mid": (-1, 1), "near": (-1,), "far": (1,)}[part]
        return [(mid, a[0] * k, a[1] * k) for k in sg]
    return []


def pack(crops, sheet, out_dir, aliases=(), extra=None):
    """Shelf-pack crops [(id, img, anchor, meta)] into <sheet>.png (+ _2 ...) and write <sheet>.json."""
    order = sorted(range(len(crops)), key=lambda k: -crops[k][1].shape[0])
    pages = [[]]
    x = y = row_h = 0
    for k in order:
        h, w = crops[k][1].shape[:2]
        if x + w > MAX_W:
            x, y, row_h = 0, y + row_h, 0
        if y + h > MAX_H:
            pages.append([])
            x = y = row_h = 0
        pages[-1].append((k, x, y))
        x += w
        row_h = max(row_h, h)
    index = {"sheet": sheet, "scale": WS, "voxel_units": CAT.V, "pages": [], "pieces": {}}
    index.update(extra or {})
    total = 0
    for pi, page in enumerate(pages):
        if not page:
            continue
        pw = max(x + crops[k][1].shape[1] for k, x, _y in page)
        ph = max(y + crops[k][1].shape[0] for k, _x, y in page)
        canvas = np.zeros((ph, pw, 4), dtype=np.float32)
        name = f"{sheet}.png" if pi == 0 else f"{sheet}_{pi + 1}.png"
        for k, x, y in page:
            pid, img, anc, meta = crops[k]
            h, w = img.shape[:2]
            canvas[y:y + h, x:x + w] = img
            index["pieces"][pid] = {"page": name, "rect": [x, y, w, h], "anchor": [int(anc[0]), int(anc[1])], **meta}
        C.save_rgba(canvas, os.path.join(out_dir, name))
        index["pages"].append([name, pw, ph])
        total += pw * ph
    for (pid, target, meta) in aliases:
        if target in index["pieces"]:
            src = index["pieces"][target]
            index["pieces"][pid] = {**{k: src[k] for k in ("page", "rect", "anchor")}, **meta, "alias_of": target}
        else:
            print(f"ALIAS MISSING {pid} -> {target}", flush=True)
    with open(os.path.join(out_dir, f"{sheet}.json"), "w") as fh:
        json.dump(index, fh, indent=1, sort_keys=True)
    return index, total


def dry_run(sheet, pieces):
    """Build every piece without rendering: voxel counts, empties, estimated sprite px (bbox at 1.5x)."""
    t0 = time.time()
    n, px, empt, fam = 0, 0, [], {}
    for pid, build, meta in pieces:
        if isinstance(build, str):
            continue
        try:
            S = build()
        except Exception as e:  # report and go on, so one dry run lists every broken builder
            print(f"BUILD ERROR {pid}: {type(e).__name__}: {e}", flush=True)
            continue
        if S.count() == 0:
            empt.append(pid)
            continue
        x0, x1, u0, u1 = extent(S)
        px += int((x1 - x0) * WS + 2) * int((u1 - u0) * WS + 2)
        f = FAM.family_of(sheet, pid)
        fam[f] = fam.get(f, 0) + 1
        if (S.occ & S.glow).any():
            fam["M"] = fam.get("M", 0) + 1
        n += 1
    nal = sum(1 for p in pieces if isinstance(p[1], str))
    print(f"DRY {sheet}: {n} sprites + {nal} aliases, families {fam}, est bbox px {px}, "
          f"empty {empt}, build {time.time() - t0:.0f}s", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    sheet, out_dir = argv[0], os.path.abspath(argv[1])
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[2:] if a.startswith("--"))
    OPTS.update(opts)
    only = set(opts["only"].split(",")) if "only" in opts else None
    samples = int(opts.get("samples", 16))
    os.makedirs(out_dir, exist_ok=True)
    sheets = list(FAM.CATALOG) if sheet == "all" else [sheet]
    if "dry" in opts:
        for sh in sheets:
            dry_run(sh, FAM.CATALOG[sh]() if sh in FAM.CATALOG else CAT.SHEETS[sh]())
        return
    full = sheet in FAM.CATALOG
    pieces = FAM.CATALOG[sheet]() if full else CAT.SHEETS[sheet]()
    builders = {p[0]: p[1] for p in pieces if not isinstance(p[1], str)}
    aliases = [(p[0], p[1][1:], p[2]) for p in pieces if isinstance(p[1], str)]
    cache = {}

    def cache_scene(pid):
        if pid not in cache:
            cache[pid] = builders[pid]()
        return cache[pid]
    if only:
        pieces = [p for p in pieces if p[0] in only]
        aliases = [a for a in aliases if a[0] in only]
    pieces = [p for p in pieces if not isinstance(p[1], str)]
    t0 = time.time()
    tmp = os.path.join(bpy.app.tempdir or out_dir, f"_{sheet}_cell.png")
    crops, glows = [], []
    for i, (pid, build, meta) in enumerate(pieces):
        S = build()
        S.hide = (True if pid.startswith(("post_", "barn_post_")) else "sides" if pid.startswith("roof_inner_") else False) \
            and "nohide" not in opts
        if S.count() == 0:
            print(f"EMPTY {pid}", flush=True)
            continue
        ctx = [(cache_scene(c), cx, cy) for (c, cx, cy) in context_for(pid) if "nocontext" not in opts and c in builders]
        img, ox, oy = render_scene(S, tmp, samples, ctx=ctx)
        t = trim(img, ox, oy)
        if t is None:
            print(f"EMPTY {pid} (render)", flush=True)
            continue
        crops.append((pid, t[0], t[1], meta))
        if (S.occ & S.glow).any():
            gl = glows if full else crops
            gimg, gx, gy = render_scene(S, tmp, samples, glow=True, extent_scene=S)
            t = trim(gimg, gx, gy)
            if t is not None:
                gl.append((pid + "_glow", t[0], t[1], dict(meta, overlay=True, of=pid)))
            pools = pools_for(pid.replace("barn_", ""), meta, S) if full else POOLS.get(pid.replace("barn_", ""), [])
            if pools:
                pl, px_, py_ = render_scene(S, tmp, 1, glow=None, pools=pools)
                t = trim(pl, px_, py_)
                gl.append((pid + "_pool", t[0], t[1], dict(meta, overlay=True, soft=True, of=pid)))
        print(f"piece {i + 1}/{len(pieces)} {pid} {crops[-1][1].shape[1]}x{crops[-1][1].shape[0]} {time.time() - t0:.0f}s",
              flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    index, total = pack(crops, sheet, out_dir, aliases)
    msg = f"saved {sheet}: {len(crops)} pieces + {len(aliases)} aliases, pages {index['pages']}, {total} sheet px"
    if glows:
        _g, gtotal = pack(glows, sheet + "_glow", out_dir, extra={"overlay": "additive, night and interiors", "of_sheet": sheet})
        msg += f"; {sheet}_glow: {len(glows)} overlays, {gtotal} px"
    print(msg + f", Time {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
