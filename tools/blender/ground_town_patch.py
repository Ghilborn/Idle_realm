"""6x6 patches and the in-game swap sheet for ground_town.py tiles (tier 1 mock-ups).

  blender -b --python tools/blender/ground_town_patch.py -- <tiles dir> <out dir> [patches|swap] [--art-scale=2.0]

patches -> <out dir>/patch_{setts,side,rough,kerb,island,lane}.png  (6x6 cells at sheet resolution, meadow grass under the transparent parts)
swap    -> <out dir>/terrain_swap.png: assets/rendered/terrain.png with the new setts in row 10, cols 0-8 and the lane in row 10, cols 9-17
           (slot n = gx mod 3 + 3 * (gy mod 3) for the Godot cell; tile file phases are (gx mod 3, (-gy) mod 3)).
"""
import math
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
tiles, out = args[0], args[1]
what = [a for a in args[2:] if not a.startswith("--")] or ["patches"]
os.makedirs(out, exist_ok=True)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "rendered")
K = 128
_terr = C.load_terrain(os.path.join(ROOT, "terrain.png"))
GRASS = [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0)]
_cache = {}
_grs = C.load_grass(os.path.join(ROOT, "grass.png"))


def tile(stem):
    if stem not in _cache:
        _cache[stem] = C.load_rgba(os.path.join(tiles, stem + ".png"))
    return _cache[stem]


def grass(gx, gy):
    c = GRASS[(gx * 7 + gy * 3 + (gx * gy)) % len(GRASS)]
    return _terr[c[1] * K:(c[1] + 1) * K, c[0] * K:(c[0] + 1) * K]


def over(dst, src, x0, y0):
    h, w = src.shape[:2]
    ys, xs = max(0, -y0), max(0, -x0)
    ye, xe = min(h, dst.shape[0] - y0), min(w, dst.shape[1] - x0)
    s = src[ys:ye, xs:xe]
    d = dst[y0 + ys:y0 + ye, x0 + xs:x0 + xe]
    a = s[..., 3:4]
    d[..., :3] = s[..., :3] * a + d[..., :3] * (1 - a)
    d[..., 3:4] = a + d[..., 3:4] * (1 - a)


def patch(name, fn, n=6):
    W, H = (2 * n - 1) * 64 + 128, (2 * n - 2) * 32 + 128 + 40
    cv = np.zeros((H, W, 4), np.float32)
    ox, oy = (n - 1) * 64 + 64, 96 + 40
    cells = sorted(((gx, gy) for gx in range(n) for gy in range(n)), key=lambda c: (c[0] + c[1], c[0]))
    for gx, gy in cells:  # ground first (grass under everything), then the pieces, back to front
        x, y = ox + (gx - gy) * 64 - 64, oy + (gx + gy) * 32 - 96
        over(cv, grass(gx, gy), x, y)
        k = (gx * 5 + gy * 3 + gx * gy) % 6
        over(cv, _grs[0:K, k * K:(k + 1) * K], x, y)  # the meadow carpet (plain grass) over the ground cell
    for gx, gy in cells:
        x, y = ox + (gx - gy) * 64 - 64, oy + (gx + gy) * 32 - 96
        st = fn(gx, gy)
        if st:
            over(cv, tile(st), x, y)
    C.save_rgba(cv, os.path.join(out, "patch_%s.png" % name))
    print("patch", name, flush=True)


def ph(gx, gy):
    return gx % 3, (-gy) % 3


def half_tiles(terr):
    """The 3 x 13 floor-half tiles: cells west / north / both of a building (its back walls cross them) are floor on the building's
    half of the diamond (i > 0 for a building to the east, j > 0 for one to the south) and meadow grass on the other half."""
    flo = terr[8 * K:9 * K, 16 * K:17 * K]
    ys, xs = np.mgrid[0:K, 0:K].astype(np.float32)
    sx, sy = xs + 0.5 - 64, ys + 0.5 - 96
    ci, cj = (sx / 64 + sy / 32) / 2, (sy / 32 - sx / 64) / 2
    out = []
    for kind in (1, 2, 3):
        cond = {1: ci, 2: cj, 3: np.maximum(ci, cj)}[kind]
        w = np.clip(cond * 40 + 0.5, 0, 1)[..., None]  # a ~1 px soft seam on the wall line
        for c in GRASS:
            g = terr[c[1] * K:(c[1] + 1) * K, c[0] * K:(c[0] + 1) * K]
            t = np.zeros_like(g)
            a = flo[..., 3:4] * w + g[..., 3:4] * (1 - w)
            t[..., :3] = (flo[..., :3] * flo[..., 3:4] * w + g[..., :3] * g[..., 3:4] * (1 - w)) / np.maximum(a, 1e-6)
            t[..., 3:4] = a
            out.append(t)
    return out


def add_half(t):
    for n, tile_ in enumerate(half_tiles(_terr)):
        r, c = 21 + n // 20, n % 20
        t[r * K:(r + 1) * K, c * K:(c + 1) * K] = tile_
    return t


def main():
    if "sheet" in what:  # the production terrain.png: 39 rows, see TerrainArt.COBBLE / MARKET_COBBLE / ROUGH_COBBLE / TRADE_COBBLE / PAVE_MASKS
        t = np.concatenate([_terr[:20 * K], np.zeros((19 * K, _terr.shape[1], 4), np.float32)], 0)
        import json
        kit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "roads_kit")
        js = json.load(open(os.path.join(kit, "roads_ground.json")))
        sheet = C.load_rgba(os.path.join(kit, "roads_ground.png"))
        for v in range(6):
            pc = js["pieces"]["cobble_i%d" % v]
            x, y, w, h = pc["rect"]
            ax, ay = pc["anchor"]
            t[20 * K + 96 - ay:20 * K + 96 - ay + h, v * K + 64 - ax:v * K + 64 - ax + w] = sheet[y:y + h, x:x + w]
        for n in range(9):
            a, b = n % 3, n // 3
            bb = (-b) % 3
            t[10 * K:11 * K, n * K:(n + 1) * K] = tile("setts_%d_%d" % (a, bb))
            t[10 * K:11 * K, (9 + n) * K:(10 + n) * K] = tile("lane_%d_%d" % (a, bb))
            t[21 * K:22 * K, n * K:(n + 1) * K] = tile("market_%d_%d" % (a, bb))
            t[21 * K:22 * K, (9 + n) * K:(10 + n) * K] = tile("rough_%d_%d" % (a, bb))
        slots = [1, 2, 4, 8, 5, 6, 9, 10, 16, 32, 64, 128]
        for g, gname in enumerate(("setts", "market", "rough")):
            for si, slot in enumerate(slots):
                for bb in range(3):
                    for a in range(3):
                        n = (g * 12 + si) * 9 + a + 3 * bb
                        r, c = 22 + n // 20, n % 20
                        t[r * K:(r + 1) * K, c * K:(c + 1) * K] = tile("%sm%d_%d_%d" % (gname, slot, a, bb))
        C.save_rgba(t, os.path.join(out, "terrain_prod.png"))
        print("sheet", flush=True)
    if "shortm" in what:  # preview: grass.png + 8 masks x 9 phases of short carpet that fades out towards paving, from col 82 on
        sd = os.path.join(os.path.dirname(os.path.abspath(tiles)), "shortm")
        g = np.concatenate([_grs, np.zeros((K, max(0, (82 + 72) * K - _grs.shape[1]), 4), np.float32)], 1)
        for si, m in enumerate([1, 2, 4, 8, 5, 6, 9, 10]):
            for ph_ in range(9):
                f = C.load_rgba(os.path.join(sd, "v5B_shortm_%d_%d_m%d.png" % (ph_ % 3, ph_ // 3, m)))
                c0 = 82 + si * 9 + ph_
                g[0:K, c0 * K:(c0 + 1) * K] = f
        C.save_rgba(g, os.path.join(out, "grass_shortm.png"))
        print("shortm", flush=True)
    if "floorhalf" in what:
        t = np.concatenate([_terr[:20 * K], np.zeros((3 * K, _terr.shape[1], 4), np.float32)], 0)
        C.save_rgba(add_half(t), os.path.join(out, "terrain_floorhalf.png"))
        print("floorhalf", flush=True)
    if "patches" in what:
        patch("setts", lambda gx, gy: "setts_%d_%d" % ph(gx, gy))
        patch("rough", lambda gx, gy: "rough_%d_%d" % ph(gx, gy))
        patch("market", lambda gx, gy: "market_%d_%d" % ph(gx, gy))
        patch("districts", lambda gx, gy: "%s_%d_%d" % (("setts", "market", "rough")[min(2, gx // 2)], ph(gx, gy)[0], ph(gx, gy)[1]))

        def side(gx, gy):
            a, b = ph(gx, gy)
            return {2: "side_%d_%d_m8", 3: "side_%d_%d", 4: "side_%d_%d_m4"}.get(gy, "") % (a, b) if gy in (2, 3, 4) else None
        patch("side", side)

        def kerb(gx, gy):
            a, b = ph(gx, gy)
            if gy < 2:
                return None
            if gy == 2:
                return "kerb_%d_%d_N" % (a, b)
            if gy == 5:
                return "kerb_%d_%d_S" % (a, b)
            return "setts_%d_%d" % (a, b)
        patch("kerb", kerb)

        def island(gx, gy):
            ci, cj = gx - 2, -(gy - 2)
            f = os.path.join(tiles, "island_%d_%d.png" % (ci, cj))
            if os.path.exists(f):
                return "island_%d_%d" % (ci, cj)
            if math.hypot(ci, cj) < 1.55:
                return None
            return "setts_%d_%d" % (ci % 3, cj % 3)
        patch("island", island)

        def lane(gx, gy):
            a, b = ph(gx, gy)
            if gy == 2:
                return "lanev_%d_%d_N" % (a, b)
            if gy == 3:
                return "lanev_%d_%d_S" % (a, b)
            return None
        patch("lane", lane)
    if "swap" in what:
        t = np.concatenate([_terr[:20 * K], np.zeros((4 * K, _terr.shape[1], 4), np.float32)], 0)  # + row 20: the road kit's trade-road cobble; rows 21-22: floor halves
        import json
        kit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "roads_kit")
        js = json.load(open(os.path.join(kit, "roads_ground.json")))
        sheet = C.load_rgba(os.path.join(kit, "roads_ground.png"))
        for v in range(6):
            pc = js["pieces"]["cobble_i%d" % v]
            x, y, w, h = pc["rect"]
            ax, ay = pc["anchor"]
            t[20 * K + 96 - ay:20 * K + 96 - ay + h, v * K + 64 - ax:v * K + 64 - ax + w] = sheet[y:y + h, x:x + w]
        for n in range(9):
            a, b = n % 3, n // 3
            t[10 * K:11 * K, n * K:(n + 1) * K] = tile("setts_%d_%d" % (a, (-b) % 3))
            t[10 * K:11 * K, (9 + n) * K:(10 + n) * K] = tile("lane_%d_%d" % (a, (-b) % 3))
        add_half(t)
        for n in range(9):  # district grades: market setts row 23 cols 0-8, rough row 23 cols 9-17
            a, b = n % 3, n // 3
            t[23 * K:24 * K, n * K:(n + 1) * K] = tile("market_%d_%d" % (a, (-b) % 3))
            t[23 * K:24 * K, (9 + n) * K:(10 + n) * K] = tile("rough_%d_%d" % (a, (-b) % 3))
        C.save_rgba(t, os.path.join(out, "terrain_swap.png"))
        print("swap", flush=True)


main()
