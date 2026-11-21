"""Kit v2 assembler mock-up (gate G4): builds common-district houses from the rendered SHEET PIECES only
(build/mockups/kit2/sheets/common.png + .json), placed by the anchors the game would use (edge midpoints,
vertices, cell centres; 64x32 tiles at 1.5x -> 48x24 px per cell step), then checks them.

  (a) 3x2 house, (b) L-plan house, each in 4 views (the plan is turned in 90 deg steps; light stays upper left,
      so pieces are re-used, never mirrored), (c) house (a) cut away, (d) house (a) at night with the glow overlay,
  seam check: house (a) assembled from sprites vs the SAME pieces' voxels merged into one scene and rendered once.

    blender -b --python tools/blender/kit2_assemble_mockup.py -- [--sheets=<dir>] [--out=<dir>] [--samples=16]
"""
import json
import os
import sys
import time

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit2_catalog as CAT  # noqa: E402
import kit2_pieces as K  # noqa: E402
import kit2_render as R  # noqa: E402

WS = R.WS
V = CAT.V
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

# tiny bitmap font + text/blank/paste helpers, reused from the mock-up script (it cannot be imported: it runs main())
_src = open(os.path.join(HERE, "kit2_style_mockup.py"), encoding="utf-8").read().split("\n")
_a = next(i for i, ln in enumerate(_src) if ln.startswith("FONT = {"))
_b = next(i for i, ln in enumerate(_src) if ln.startswith("def bbox_crop"))
exec("\n".join(_src[_a:_b]), globals())


def skey(p):
    """Painter order: layer, then depth. A corner post stands in front of the walls that meet at it, so it sorts
    just after the deepest of them (+0.75) but before pieces that are really nearer."""
    d = p["x"] - p["y"] + (0.0 if p["id"].startswith("post_") else 0.0)
    return (p["layer"], d, p["x"] + p["y"])


# ----------------------------------------------------------------------------------------------------
# Sheet access and 2D compositing
# ----------------------------------------------------------------------------------------------------
class Sheet:
    def __init__(self, d, name="common"):
        self.j = json.load(open(os.path.join(d, name + ".json")))
        self.pages = {n: C.load_rgba(os.path.join(d, n)) for n, _w, _h in self.j["pages"]}
        assert self.j["scale"] == WS

    def has(self, pid):
        return pid in self.j["pieces"]

    def get(self, pid):
        p = self.j["pieces"][pid]
        x, y, w, h = p["rect"]
        return self.pages[p["page"]][y:y + h, x:x + w], p["anchor"]


def screen(wx, wy):
    """World cell units -> canvas offset px (right, down) of a piece anchor at base z (exact for half cells)."""
    return int(round(32.0 * (wx + wy) * WS)), int(round(-16.0 * (wy - wx) * WS))


def paste_over(canvas, spr, x, y):
    h, w = spr.shape[:2]
    reg = canvas[y:y + h, x:x + w]
    a_s, a_c = spr[..., 3:4], reg[..., 3:4]
    ao = a_s + a_c * (1 - a_s)
    rgb = (spr[..., :3] * a_s + reg[..., :3] * a_c * (1 - a_s)) / np.maximum(ao, 1e-5)
    reg[..., :3], reg[..., 3:4] = rgb, ao


def compose(sheet, placements, suffix="", only_glow=False):
    """placements: dicts with id, x, y (world units), layer. Returns (img, ox, oy)."""
    items = []
    for p in sorted(placements, key=skey):
        pid = p["id"] + suffix
        if not sheet.has(pid):
            continue
        spr, anc = sheet.get(pid)
        sx, sy = screen(p["x"], p["y"])
        items.append((spr, sx - anc[0], sy - anc[1]))
    x0 = min(i[1] for i in items) - 4
    y0 = min(i[2] for i in items) - 4
    x1 = max(i[1] + i[0].shape[1] for i in items) + 4
    y1 = max(i[2] + i[0].shape[0] for i in items) + 4
    cv = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    for spr, x, y in items:
        paste_over(cv, spr, x - x0, y - y0)
    return cv, -x0, -y0


def embed(img, ox, oy, left, top, W, H):
    """Place img (origin pixel ox,oy) on a W x H canvas whose origin is at (left, top)."""
    o = np.zeros((H, W, 4), np.float32)
    x, y = left - ox, top - oy
    o[y:y + img.shape[0], x:x + img.shape[1]] = img
    return o


# ----------------------------------------------------------------------------------------------------
# Plans (cell (i, j) has its centre at (i + .5, j + .5)); views turn the plan CCW in 90 deg steps
# ----------------------------------------------------------------------------------------------------
HOUSE_A = dict(
    cells={(i, j) for i in range(3) for j in range(2)},
    kinds={("S", 0, 0): "window", ("S", 1, 0): "door", ("S", 2, 0): "window", ("E", 2, 0): "window", ("E", 2, 1): "plain2",
           ("N", 0, 1): "plain", ("N", 1, 1): "window", ("N", 2, 1): "plain2", ("W", 0, 0): "window", ("W", 0, 1): "door"},
    ridges=[dict(axis="y", cells=[(1.5, 0.5), (1.5, 1.5)], lo=True, hi=True)],
    valleys=[])
HOUSE_B = dict(
    cells={(i, j) for i in range(3) for j in range(4)} | {(i, j) for i in range(3, 6) for j in range(1, 4)},
    kinds={("S", 1, 0): "door", ("S", 0, 0): "window", ("S", 2, 0): "plain2", ("E", 2, 0): "window",
           ("S", 3, 1): "window", ("S", 4, 1): "plain", ("S", 5, 1): "window", ("E", 5, 1): "window", ("E", 5, 2): "door",
           ("E", 5, 3): "plain2", ("N", 3, 3): "window", ("N", 4, 3): "plain", ("N", 5, 3): "window",
           ("N", 0, 3): "plain", ("N", 1, 3): "window", ("N", 2, 3): "plain2", ("W", 0, 0): "window", ("W", 0, 1): "plain",
           ("W", 0, 2): "window", ("W", 0, 3): "plain2"},
    ridges=[dict(axis="y", cells=[(1.5, 0.5)], lo=True, hi=False),
            dict(axis="x", cells=[(3.5, 2.5), (4.5, 2.5), (5.5, 2.5)], lo=False, hi=True)],
    valleys=[(1.5, 2.5)], inner=[(2.5, 0.5)])
SIDES = {"S": ((0, -1), (0.5, 0.0)), "N": ((0, 1), (0.5, 1.0)), "E": ((1, 0), (1.0, 0.5)), "W": ((-1, 0), (0.0, 0.5))}
NEAR = {(0, -1), (1, 0)}


def rot(p, r):
    return CAT.rot_pt(p, r)


def plan_placements(plan, r, mode="day", prefix="", dormer_cells=(), buttress=False):
    """mode day: exterior near walls, roofs.  cut: stubs near, interior faces far, floor, no roof."""
    cells = plan["cells"]
    out = []
    kinds = plan["kinds"]
    for (i, j) in sorted(cells):
        if mode == "cut":
            out.append(dict(id="floor_planks", x=rot((i + .5, j + .5), r)[0], y=rot((i + .5, j + .5), r)[1], layer=0))
        for sd, (nrm, off) in SIDES.items():
            if (i + nrm[0], j + nrm[1]) in cells:
                continue
            kind = kinds.get((sd, i, j), "plain")
            kb = {"plain": "plain", "plain2": "plain", "window": "window", "door": "door"}[kind]
            v2 = ["", "2", "3"][(i * 7 + j * 3 + (1 if kind == "plain2" else 0)) % 3] if kb == "plain" else ""
            mid = rot((i + off[0], j + off[1]), r)
            n = rot(nrm, r)
            f = "L" if n[1] != 0 else "R"
            out.append(dict(id=f"plinth_{f}", x=mid[0], y=mid[1], layer=1))
            if n in NEAR:
                pid = f"stub_{kb}_{f}" if mode == "cut" else (f"wall_door_closed_{f}" if kb == "door" else f"wall_{kb}{v2}_{f}")
                out.append(dict(id=pid, x=mid[0], y=mid[1], layer=2))
            elif mode == "cut":
                out.append(dict(id=f"interior_{kb}_{f}", x=mid[0], y=mid[1], layer=2))
    # vertices: outer (1 cell around) and inner (3 cells around) corners
    vs = {(i + a, j + b) for (i, j) in cells for a in (0, 1) for b in (0, 1)}
    for (vx, vy) in sorted(vs):
        quad = [(a, b) for a in (0, 1) for b in (0, 1) if (vx - a, vy - b) in cells]
        c = len(quad)
        if c not in (1, 3):
            continue
        if c == 1:
            qa, qb = quad[0]
        else:
            qa, qb = next((a, b) for a in (0, 1) for b in (0, 1) if (a, b) not in quad)
        d = rot((1 if qa == 0 else -1, 1 if qb == 0 else -1), r)  # directions the walls run from this vertex
        pid = "post_" + ("p" if d[0] > 0 else "n") + ("p" if d[1] > 0 else "n")
        p = rot((vx, vy), r)
        out.append(dict(id="plinth_corner", x=p[0], y=p[1], layer=1.5))
        if mode == "day" or _post_far(cells, vx, vy, r):
            out.append(dict(id=pid, x=p[0], y=p[1], layer=float(os.environ.get("KIT2_POST_LAYER", "2"))))
    if mode == "day":
        out += roof_placements(plan, r, dormer_cells)
        if buttress:  # civic: a stone pier on the near edge of the first and last cell of a near face
            for (i, j) in sorted(cells):
                for sd, (nrm, off) in SIDES.items():
                    n = rot(nrm, r)
                    if (i + nrm[0], j + nrm[1]) in cells or n not in NEAR or kinds.get((sd, i, j), "plain") != "plain":
                        continue
                    mid = rot((i + off[0], j + off[1]), r)
                    out.append(dict(id="buttress_" + ("L" if n[1] != 0 else "R"), x=mid[0], y=mid[1], layer=2.2))
    if prefix:
        for p in out:
            if p["id"] != "floor_planks":
                p["id"] = prefix + p["id"]
    return out


def _post_far(cells, vx, vy, r):
    """In the cut-away only keep posts that do not touch a (stubbed) near wall."""
    for a in (0, 1):
        for b in (0, 1):
            if (vx - a, vy - b) in cells:
                for sd, (nrm, off) in SIDES.items():
                    if (vx - a + nrm[0], vy - b + nrm[1]) not in cells:
                        # an edge of this cell; does it touch the vertex and face the viewer?
                        mid = (vx - a + off[0], vy - b + off[1])
                        if abs(mid[0] - vx) + abs(mid[1] - vy) == 0.5 and rot(nrm, r) in NEAR:
                            return False
    return True


def roof_placements(plan, r, dormer_cells=()):
    out = []
    for rg in plan["ridges"]:
        ra = rg["axis"] if r % 2 == 0 else {"x": "y", "y": "x"}[rg["axis"]]
        n = len(rg["cells"])
        for k, c in enumerate(rg["cells"]):
            end = None
            if k == 0 and rg["lo"]:
                end = (0, -1) if rg["axis"] == "y" else (-1, 0)
            if k == n - 1 and rg["hi"]:
                end = (0, 1) if rg["axis"] == "y" else (1, 0)
            part = "mid" if end is None else ("near" if rot(end, r) in NEAR else "far")
            p = rot(c, r)
            pid = f"roof_{ra}3_{part}"
            if part == "mid":
                pid += "_dormer" if c in dormer_cells else ["", "2", "3"][(int(c[0] * 2) + int(c[1] * 3)) % 3]
                pid = pid.replace("mid_dormer", "dormer")
            out.append(dict(id=pid, x=p[0], y=p[1], layer=3))
    for c in plan["valleys"]:
        p = rot(c, r)
        out.append(dict(id=f"roof_valley_{r % 4}", x=p[0], y=p[1], layer=3))
    for c in plan.get("inner", []):
        p = rot(c, r)
        out.append(dict(id=f"roof_inner_{r % 4}", x=p[0], y=p[1], layer=3))
    return out


# ----------------------------------------------------------------------------------------------------
# Whole-model reference: the same pieces' voxels merged into ONE scene (identical lattice), rendered once
# ----------------------------------------------------------------------------------------------------
_scene_cache = {}


def piece_scene(pid):
    if pid not in _scene_cache:
        for n, b, _m in CAT.SHEETS["common"]():
            if n == pid:
                _scene_cache[pid] = b()
    return _scene_cache[pid]


def merged_scene(placements):
    items = []
    for p in sorted(placements, key=skey):
        S = piece_scene(p["id"])
        off = np.array((round(p["x"] / V), round(p["y"] / V), 0))
        lo = np.round(S.org / V).astype(int) + off
        items.append((S, lo))
    mn = np.min([lo for _s, lo in items], 0)
    mx = np.max([lo + np.array(S.n) for S, lo in items], 0)
    big = CAT.scene(mn[0] * V, mx[0] * V - 0.4 * V + 1e-3, mn[1] * V, mx[1] * V - 0.4 * V + 1e-3, mx[2] * V)
    assert tuple(big.n) == tuple(int(v) for v in (mx - mn)), (big.n, mx - mn)
    for S, lo in items:
        o = lo - mn
        sl = tuple(slice(int(a), int(a + n)) for a, n in zip(o, S.n))
        m = S.occ
        big.occ[sl] |= m
        big.mat[sl][m] = S.mat[m]
        big.jit[sl][m] = S.jit[m]
        big.glow[sl][m] = S.glow[m]
    return big


# ----------------------------------------------------------------------------------------------------
# Night (as the G3 mock-up): dim the day sprite, add crisp emissive panes, a faint spill and ground pools
# ----------------------------------------------------------------------------------------------------
def blur(a, r):
    out = a.astype(np.float32)
    for ax in (0, 1):
        for _ in range(3):
            pw = [(r + 1, r) if i == ax else (0, 0) for i in range(out.ndim)]
            c = np.cumsum(np.pad(out, pw, mode="edge"), axis=ax)
            n = 2 * r + 1
            hi = [slice(None)] * out.ndim
            lo = [slice(None)] * out.ndim
            hi[ax] = slice(n, n + out.shape[ax])
            lo[ax] = slice(0, out.shape[ax])
            out = (c[tuple(hi)] - c[tuple(lo)]) / n
    return out


def night(day, glow, pool):
    a = day[..., 3:4]
    tint = np.array((0.30, 0.38, 0.62), np.float32)
    dim = np.clip(day[..., :3] * tint * 0.9 + 0.012, 0, 1)
    g = glow[..., :3] * glow[..., 3:4]
    spill = np.clip(blur(g, 2) - g, 0, 1) * 0.35 * a
    rgb = dim * a + g + spill
    al = np.maximum(a, glow[..., 3:4])
    pa = pool[..., 3:4]
    rgb = rgb + pool[..., :3] * pa * (1 - 0.6 * a) * (1 - g.max(-1, keepdims=True))
    al = np.maximum(al, pa * (1 - a))
    out = np.zeros_like(day)
    out[..., :3] = np.clip(rgb / np.maximum(al, 1e-4), 0, 1)
    out[..., 3:4] = np.clip(al, 0, 1)
    return out


def bbox_crop(px):
    ys, xs = np.where(px[..., 3] > 0.05)
    return px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def resize(img, f):
    import bpy
    h, w = img.shape[:2]
    nw, nh = max(1, int(w * f)), max(1, int(h * f))
    im = bpy.data.images.new("rs", w, h, alpha=True)
    im.pixels = np.ascontiguousarray(img[::-1]).ravel()
    im.scale(nw, nh)
    out = np.array(im.pixels[:], np.float32).reshape(nh, nw, 4)[::-1].copy()
    bpy.data.images.remove(im)
    return out


def over_bg(img, bg=(0.36, 0.40, 0.34)):
    a = img[..., 3:4]
    return img[..., :3] * a + np.array(bg, np.float32) * (1 - a)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    sheets = os.path.abspath(opt.get("sheets", os.path.join(ROOT, "build", "mockups", "kit2", "sheets")))
    out = os.path.abspath(opt.get("out", os.path.join(ROOT, "build", "mockups", "kit2")))
    samples = int(opt.get("samples", 16))
    t0 = time.time()
    sh = Sheet(sheets)
    tmp = os.path.join(out, "_g4_tmp.png")
    rep = {}
    # --- (a) and (b), four views each ---------------------------------------------------------------
    views = {}
    for name, plan in (("a", HOUSE_A), ("b", HOUSE_B)):
        for r in range(4):
            pl = plan_placements(plan, r)
            img, ox, oy = compose(sh, pl)
            views[(name, r)] = (img, ox, oy)
            missing = {p["id"] for p in pl if not sh.has(p["id"])}
            print(f"house {name} view {r}: {len(pl)} placements, {img.shape[1]}x{img.shape[0]}, missing {missing}", flush=True)
    if "dump" in opt:
        os.makedirs(opt["dump"], exist_ok=True)
        for (name, r), (img, _ox, _oy) in views.items():
            C.save_rgba(bbox_crop(img), os.path.join(opt["dump"], f"{name}_view{r}.png"))
    # --- (c) cut-away, (d) night ----------------------------------------------------------------------
    cut_pl = plan_placements(HOUSE_A, 0, "cut")
    cut, _, _ = compose(sh, cut_pl)
    day_pl = plan_placements(HOUSE_A, 0)
    day, dox, doy = views[("a", 0)]
    # glow / pool layers are composed straight onto the day canvas
    def on_day(layer, ids):
        pls = [p for p in day_pl if sh.has(p["id"] + ids)]
        cv = np.zeros_like(day)
        for p in sorted(pls, key=skey):
            spr, anc = sh.get(p["id"] + ids)
            sx, sy = screen(p["x"], p["y"])
            x, y = dox + sx - anc[0], doy + sy - anc[1]
            h, w = spr.shape[:2]
            sx0, sy0 = max(0, -x), max(0, -y)
            ex, ey = min(w, cv.shape[1] - x), min(h, cv.shape[0] - y)
            if ex > sx0 and ey > sy0:
                paste_over(cv, spr[sy0:ey, sx0:ex], x + sx0, y + sy0)
        return cv
    glow_d, pool_d = on_day(None, "_glow"), on_day(None, "_pool")
    night_img = night(day, glow_d, pool_d)
    # --- seam check: assembled sprites vs one merged-voxel render (and a noise floor: same scene, other seed) -----
    big = merged_scene(day_pl)
    big.vao = None
    ref, rox, roy = R.render_scene(big, tmp, samples, seed=0)
    ref2, _a, _b = R.render_scene(big, tmp, samples, seed=7)
    left, top = max(dox, rox), max(doy, roy)
    W = max(day.shape[1] - dox, ref.shape[1] - rox) + left
    H = max(day.shape[0] - doy, ref.shape[0] - roy) + top
    A, B, B2 = (embed(day, dox, doy, left, top, W, H), embed(ref, rox, roy, left, top, W, H),
                embed(ref2, rox, roy, left, top, W, H))

    def dif(x, y):
        d = np.abs(over_bg(x) - over_bg(y)).max(-1)
        return np.maximum(d, np.abs(x[..., 3] - y[..., 3]))
    d_seam, d_noise = dif(A, B), dif(B, B2)
    cover = (A[..., 3] > 0.5) | (B[..., 3] > 0.5)
    thr = 0.10
    n_cover = int(cover.sum())
    n_seam = int(((d_seam > thr) & cover).sum())
    n_noise = int(((d_noise > thr) & cover).sum())
    n_both = int(((d_seam > thr) & (d_noise <= thr) & cover).sum())
    rep.update(covered_px=n_cover, differing_seam_vs_whole=n_seam, differing_noise_floor=n_noise, differing_beyond_noise=n_both,
               pct_beyond_noise=round(100.0 * n_both / n_cover, 2), thr=thr)
    print("SEAM", json.dumps(rep), flush=True)
    # --- montage ---------------------------------------------------------------------------------------
    pad, lab = 12, 18
    bgc = (0.12, 0.11, 0.10)

    def rowof(panels, maxw=1600):
        """panels: (label, img). Scale down uniformly to fit maxw."""
        tw = sum(p[1].shape[1] for p in panels) + pad * (len(panels) + 1)
        f = min(1.0, (maxw - pad * (len(panels) + 1)) / max(1, sum(p[1].shape[1] for p in panels)))
        ps = [(l, resize(i, f) if f < 0.999 else i) for l, i in panels]
        h = max(i.shape[0] for _l, i in ps) + lab + pad
        row = blank(maxw, h, bgc)
        x = pad
        for l, i in ps:
            text(row, l, x, 3, 2)
            paste(row, i, x, h - i.shape[0] - pad // 2)
            x += i.shape[1] + pad
        return row, f

    def crop(i):
        return bbox_crop(i)
    names = ["view 0", "view 1", "view 2", "view 3"]
    r1, f1 = rowof([(f"A {n}", crop(views[("a", k)][0])) for k, n in enumerate(names)])
    r2, f2 = rowof([(f"B L plan {n}", crop(views[("b", k)][0])) for k, n in enumerate(names)])
    dimg = np.zeros((H, W, 4), np.float32)
    dimg[..., :3] = np.clip(d_seam[..., None] * 4, 0, 1)
    dimg[..., 0] = np.where((d_seam > thr) & cover, 1.0, dimg[..., 0])
    dimg[..., 3] = 1.0
    sx0, sx1 = np.where(cover.any(0))[0][[0, -1]]
    sy0, sy1 = np.where(cover.any(1))[0][[0, -1]]
    sl = (slice(sy0, sy1 + 1), slice(sx0, sx1 + 1))
    pw = lambda img: np.concatenate([over_bg(img)[sl], np.ones(img[sl].shape[:2] + (1,), np.float32)], -1)
    r3, f3 = rowof([("C CUT-AWAY", crop(cut)), ("D NIGHT", crop(night_img)), ("WHOLE MODEL", pw(B)),
                    (f"SEAM DIFF {n_both} PX", dimg[sl])])
    full = np.concatenate([r1, r2, r3], 0)
    os.makedirs(out, exist_ok=True)
    C.save_rgba(full, os.path.join(out, "g4_common.png"))
    # full-size extras for inspection
    C.save_rgba(dimg[sl], os.path.join(out, "g4_seam_diff.png"))
    C.save_rgba(A, os.path.join(out, "g4_seam_assembled.png"))
    C.save_rgba(B, os.path.join(out, "g4_seam_whole.png"))
    C.save_rgba(crop(cut), os.path.join(out, "g4_cutaway.png"))
    C.save_rgba(crop(night_img), os.path.join(out, "g4_night.png"))
    rep["montage"] = list(full.shape[:2])
    rep["scales"] = [f1, f2, f3]
    rep["time_s"] = round(time.time() - t0, 1)
    json.dump(rep, open(os.path.join(out, "g4_report.json"), "w"), indent=1)
    if os.path.exists(tmp):
        os.remove(tmp)
    print("saved g4_common", full.shape, f"Time {time.time() - t0:.0f}s", flush=True)



# ----------------------------------------------------------------------------------------------------
# Districts (rollout): one assembled building per district in views 0 and 2, cut-away and night
# ----------------------------------------------------------------------------------------------------
HOUSE_W = dict(
    cells={(i, j) for i in range(3) for j in range(3)},
    kinds={("S", 0, 0): "window", ("S", 1, 0): "door", ("S", 2, 0): "window", ("E", 2, 0): "window", ("E", 2, 1): "window",
           ("E", 2, 2): "plain", ("N", 0, 2): "plain", ("N", 1, 2): "window", ("N", 2, 2): "plain",
           ("W", 0, 0): "window", ("W", 0, 1): "window", ("W", 0, 2): "plain"},
    ridges=[dict(axis="y", cells=[(1.5, 0.5), (1.5, 1.5), (1.5, 2.5)], lo=True, hi=True)], valleys=[])
BARN = dict(
    cells={(i, j) for i in range(5, 8) for j in range(2)},
    kinds={("S", 6, 0): "door", ("E", 7, 0): "window", ("N", 6, 1): "window"},
    ridges=[dict(axis="y", cells=[(6.5, 0.5), (6.5, 1.5)], lo=True, hi=True)], valleys=[])


def district_placements(d, r, mode):
    plan = HOUSE_W if d == "wealthy" else HOUSE_A
    pl = plan_placements(plan, r, mode, dormer_cells={(1.5, 1.5)} if d == "wealthy" else (), buttress=d == "civic")
    if d == "castle":
        pl = [p for p in pl if not p["id"].startswith("roof_")]
        if mode == "day":
            for (i, j) in sorted(plan["cells"]):
                c = rot((i + .5, j + .5), r)
                pl.append(dict(id="roof_flat", x=c[0], y=c[1], layer=3))
            for v in ((0, 0), (3, 2)):
                c = rot(v, r)
                pl.append(dict(id="tower_body", x=c[0], y=c[1], layer=2.6))
                pl.append(dict(id="tower_cap", x=c[0], y=c[1], layer=3.6))
    if d == "farm" and mode == "day":
        pl += plan_placements(BARN, r, "day", prefix="barn_")
    return pl


def night_layers(sh, pl, day, dox, doy):
    def layer(suffix):
        cv = np.zeros_like(day)
        for p in sorted([p for p in pl if sh.has(p["id"] + suffix)], key=skey):
            spr, anc = sh.get(p["id"] + suffix)
            sx, sy = screen(p["x"], p["y"])
            x, y = dox + sx - anc[0], doy + sy - anc[1]
            h, w = spr.shape[:2]
            sx0, sy0 = max(0, -x), max(0, -y)
            ex, ey = min(w, cv.shape[1] - x), min(h, cv.shape[0] - y)
            if ex > sx0 and ey > sy0:
                paste_over(cv, spr[sy0:ey, sx0:ex], x + sx0, y + sy0)
        return cv
    return night(day, layer("_glow"), layer("_pool"))


def compose_fixed(sh, pl, box):
    """Compose, then embed on a canvas of fixed origin box=(left, top, W, H) so day and night line up."""
    img, ox, oy = compose(sh, pl)
    return img, ox, oy


def main_districts():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    sheets = os.path.abspath(opt.get("sheets", os.path.join(ROOT, "build", "mockups", "kit2", "sheets")))
    out = os.path.abspath(opt.get("out", os.path.join(ROOT, "build", "mockups", "kit2")))
    t0 = time.time()
    pad, lab = 12, 18
    bgc = (0.12, 0.11, 0.10)
    rows = []
    for d in ("slum", "wealthy", "civic", "castle", "farm"):
        sh = Sheet(sheets, d)
        panels = []
        for r in (0, 2):
            pl = district_placements(d, r, "day")
            img, ox, oy = compose(sh, pl)
            panels.append((f"{d} view {r}", bbox_crop(img)))
            if r == 0:
                day, dox, doy = img, ox, oy
                night_img = night_layers(sh, pl, day, dox, doy)
        cut_pl = [p for p in district_placements(d, 0, "cut")]
        cut, _a, _b = compose(sh, cut_pl)
        panels += [(f"{d} cut-away", bbox_crop(cut)), (f"{d} night", bbox_crop(night_img))]
        for nm, im in (("a", panels[0][1]), ("b", panels[1][1])):
            pass
        C.save_rgba(panels[0][1], os.path.join(out, f"g4_{d}_view0.png"))
        miss = {p["id"] for p in district_placements(d, 0, "day") if not sh.has(p["id"])}
        print(d, "missing", miss, [p[1].shape for p in panels], flush=True)
        tw = sum(p[1].shape[1] for p in panels) + pad * (len(panels) + 1)
        f = min(1.0, (1600 - pad * (len(panels) + 1)) / max(1, sum(p[1].shape[1] for p in panels)))
        ps = [(l, resize(i, f) if f < 0.999 else i) for l, i in panels]
        h = max(i.shape[0] for _l, i in ps) + lab + pad
        row = blank(1600, h, bgc)
        x = pad
        for l, i in ps:
            text(row, l, x, 3, 2)
            paste(row, i, x, h - i.shape[0] - pad // 2)
            x += i.shape[1] + pad
        rows.append(row)
    # last row: the common seam diff, after (before/after numbers in the label)
    rep_b = json.load(open(os.path.join(out, "g4_report_before.json")))
    rep_a = json.load(open(os.path.join(out, "g4_report.json")))
    seam = C.load_rgba(os.path.join(out, "g4_seam_diff.png"))
    lbl = f"COMMON SEAM DIFF  BEFORE {rep_b['differing_beyond_noise']} PX  AFTER {rep_a['differing_beyond_noise']} PX  NOISE FLOOR {rep_a['differing_noise_floor']}"
    h = seam.shape[0] + lab + pad
    row = blank(1600, h, bgc)
    text(row, lbl, pad, 3, 2)
    paste(row, seam, pad, h - seam.shape[0] - pad // 2)
    rows.append(row)
    full = np.concatenate(rows, 0)
    C.save_rgba(full, os.path.join(out, "g4_districts.png"))
    print("saved g4_districts", full.shape, f"Time {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    if "--districts" in sys.argv:
        main_districts()
    else:
        main()
