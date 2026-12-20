"""Preview boards for the kit v4 road tiles (tools/blender/kit4_roads.py): lays terrain-format tiles (128 x 128, diamond in the
bottom 64 px, anchor (64, 96), art scale 2) out on an iso grid the way the TileMap draws them, old (terrain.png) beside new.

    python3 tools/roads_preview.py <new tiles dir> <out dir> [--board=patches|scene]
Game size = the 2x tiles halved (camera zoom 1: 64 x 32 diamonds); enlarged = the tiles at their own 2x pixels.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TERRAIN = os.path.join(ROOT, "assets", "rendered", "terrain.png")
_sheet = None


def old_tile(c, r):
    global _sheet
    if _sheet is None:
        _sheet = Image.open(TERRAIN).convert("RGBA")
    return _sheet.crop((c * 128, r * 128, c * 128 + 128, r * 128 + 128))


def lay(cells, w, h, bg=(38, 44, 40, 255), origin=None):
    """cells: {(gx, gy): tile image}. Returns an image with the grid centred."""
    img = Image.new("RGBA", (w, h), bg)
    if origin is None:
        xs = [(gx - gy) * 64 for gx, gy in cells]
        ys = [(gx + gy) * 32 for gx, gy in cells]
        origin = (w // 2 - (min(xs) + max(xs)) // 2, h // 2 - (min(ys) + max(ys)) // 2 - 32)
    for (gx, gy) in sorted(cells, key=lambda c: (c[0] + c[1], c[0])):
        t = cells[(gx, gy)]
        x = origin[0] + (gx - gy) * 64 - 64
        y = origin[1] + (gx + gy) * 32 - 96 + 32
        img.alpha_composite(t, (x, y))
    return img


def tp(lst, gx, gy):
    return lst[(gx % 3) + 3 * (gy % 3)]


def label(img, text, xy=(12, 10)):
    d = ImageDraw.Draw(img)
    d.rectangle((xy[0] - 6, xy[1] - 4, xy[0] + 8 * len(text) + 6, xy[1] + 16), fill=(0, 0, 0, 170))
    d.text(xy, text, fill=(235, 235, 225, 255))


def main():
    new_dir, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    grass = [old_tile(c, r) for c, r in ((0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2))]
    old = {"setts": [old_tile(c, 10) for c in range(9)], "trade": [old_tile(c, 21) for c in range(9)],
           "dirt": [old_tile(9 + c, 10) for c in range(9)]}
    new = {}
    for k in old:
        p = [os.path.join(new_dir, f"{k}_{i}.png") for i in range(9)]
        if all(os.path.exists(x) for x in p):
            new[k] = [Image.open(x).convert("RGBA") for x in p]
    boards = []
    for k in new:
        for which, lst in (("today", old[k]), ("new", new[k])):
            cells = {}
            for gx in range(-3, 4):
                for gy in range(-3, 4):
                    road = abs(gx - gy) <= 2 if k != "setts" else True
                    cells[(gx, gy)] = tp(lst, gx, gy) if road else tp(grass, gx, gy)
            im = lay(cells, 1000, 560)
            label(im, f"{k} - {which}")
            boards.append((k, which, im))
    # enlarged: today | new per kind
    for k in new:
        a = [b[2] for b in boards if b[0] == k]
        both = Image.new("RGBA", (2000, 560))
        both.alpha_composite(a[0], (0, 0))
        both.alpha_composite(a[1], (1000, 0))
        both.convert("RGB").save(os.path.join(out, f"{k}_today_vs_new_enlarged.png"))
        g = both.resize((1000, 280), Image.LANCZOS)
        g.convert("RGB").save(os.path.join(out, f"{k}_today_vs_new_game_size.png"))
    print("boards in", out)


if __name__ == "__main__" and "--board=scene" not in sys.argv:
    main()


# ---- scene board: a street with grass verges, a building's floor beside it, a trade road and a dirt lane ----------------------
SLOTS = [1, 2, 4, 8, 5, 6, 9, 10, 16, 32, 64, 128]


def scene_map():
    """{(gx, gy): kind} over a 16 x 14 patch: 'grass', 'setts', 'trade', 'dirt', 'floor_<k>'."""
    m = {}
    for gx in range(16):
        for gy in range(14):
            m[(gx, gy)] = "grass"
    for gx in range(0, 16):
        for gy in (5, 6, 7):
            m[(gx, gy)] = "setts"
    for gx in range(6, 10):        # a little square off the street
        for gy in (8, 9):
            m[(gx, gy)] = "setts"
    for gx in range(1, 5):         # a house floor on the street's far side
        for gy in (2, 3, 4):
            m[(gx, gy)] = "floor_flagstone" if gx < 3 else "floor_planks"
    for gx in range(11, 13):       # a dirt lane leaving the street
        for gy in range(8, 14):
            m[(gx, gy)] = "dirt"
    for gx in range(0, 9):         # the trade road
        for gy in (11, 12):
            m[(gx, gy)] = "trade"
    return m


def mask_of(m, c):
    def grassy(d):
        return m.get((c[0] + d[0], c[1] + d[1]), "grass") == "grass"
    k = 0
    for d, b in (((1, 0), 1), ((-1, 0), 2), ((0, 1), 4), ((0, -1), 8)):
        if grassy(d):
            k |= b
    if k == 0:
        for d, b in (((1, -1), 16), ((-1, -1), 32), ((1, 1), 64), ((-1, 1), 128)):
            if grassy(d):
                return b
    return k


def scene(tiles, floors):
    """tiles: {'grass': [9], 'setts': [9], 'trade': [9], 'dirt': [9], 'mask': {slot: [9]}}; floors: {name: (img, anchor)}."""
    m = scene_map()
    cells, over = {}, []
    for (gx, gy), k in m.items():
        if k == "setts":
            s = mask_of(m, (gx, gy))
            if s and s in tiles["mask"]:
                cells[(gx, gy)] = tiles["mask"][s][(gx % 3) + 3 * ((-gy) % 3)]
            else:
                cells[(gx, gy)] = tp(tiles["setts"], gx, gy)
        elif k.startswith("floor_"):
            cells[(gx, gy)] = tp(tiles["setts"], gx, gy)
            over.append(((gx, gy), floors[k]))
        else:
            cells[(gx, gy)] = tp(tiles[k], gx, gy)
    W, H = 2200, 1300
    img = lay(cells, W, H, origin=(W // 2 - 64, 120))
    for (gx, gy), (fim, (ax, ay)) in sorted(over, key=lambda o: o[0][0] + o[0][1]):
        x = W // 2 - 64 + (gx - gy) * 64
        y = 120 + (gx + gy) * 32 + 32
        img.alpha_composite(fim, (x - ax, y - ay))
    return img


def load_floors():
    import json
    d = os.path.join(ROOT, "assets", "rendered", "kit4")
    js = json.load(open(os.path.join(d, "floors4.json")))
    sh = Image.open(os.path.join(d, "floors4.png")).convert("RGBA")
    out = {}
    for k in ("floor_flagstone", "floor_planks"):
        p = js["pieces"][k]
        x, y, w, h = p["rect"]
        out[k] = (sh.crop((x, y, x + w, y + h)), tuple(p["anchor"]))
    return out


def scene_boards(new_dir, out):
    grass = [old_tile(c, r) for c, r in ((0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2))]
    oldm = {}
    for si, s in enumerate(SLOTS):
        lst = []
        for k in range(9):
            n = si * 9 + k
            lst.append(old_tile(n % 20, 22 + n // 20))
        oldm[s] = lst
    old = {"grass": grass, "setts": [old_tile(c, 10) for c in range(9)], "trade": [old_tile(c, 21) for c in range(9)],
           "dirt": [old_tile(9 + c, 10) for c in range(9)], "mask": oldm}
    new = {"grass": grass, "mask": {}}
    for k in ("setts", "trade", "dirt"):
        new[k] = [Image.open(os.path.join(new_dir, f"{k}_{i}.png")).convert("RGBA") for i in range(9)]
    for s in SLOTS:
        p = [os.path.join(new_dir, f"mask_{s}_{i}.png") for i in range(9)]
        if all(os.path.exists(x) for x in p):
            new["mask"][s] = [Image.open(x).convert("RGBA") for x in p]
    fl = load_floors()
    for which, t in (("today", old), ("new", new)):
        im = scene(t, fl)
        label(im, f"roads {which}: town street + verges, house floor, square, dirt lane, trade road")
        im.convert("RGB").save(os.path.join(out, f"scene_{which}_enlarged.png"))
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).convert("RGB").save(os.path.join(out, f"scene_{which}_game_size.png"))


if __name__ == "__main__" and "--board=scene" in sys.argv:
    scene_boards(sys.argv[1], sys.argv[2])
