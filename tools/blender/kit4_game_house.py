"""Kit v4 check: draws a house from the piece list the game's own BuildingKit.assemble laid out (tools/kit4_game_l.gd),
with the kit v4 sheets in place of the kit v3 ones, at the game's positions and draw order. Needs numpy and Pillow.

    python tools/blender/kit4_game_house.py <out.png> <game json> <sheet dir> --style=stone [--cover=slate|clay|thatch]
    python tools/blender/kit4_game_house.py <out.png> <game json> assets/rendered/buildings3 --kit3   (today's art)

Sheets: walls_<set> -> walls4_<style>; roofs_steep / roofs_shallow -> the kit v4 roof sheet of that pitch and cover;
gable columns (g*, their _t / _s variants too) -> roofs_steep_gables_<style>. Two kit v4 additions the game does not
place yet are added where they belong (each needs one line in BuildingKit once approved): after every gable column its
<id>_rim (the roof over the column: the game draws no slope facing away), and at an inside corner of the outline the
kit v4 post_inner / post_inner_upper / plinth_corner_inner in place of the game's post_outer / plinth_corner, drawn
after the edge pieces beside it (order +0.25).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

GROUND = np.array((0.47, 0.45, 0.42), np.float32)
PL_MAP = 12.5          # the common plinth, map px (kit3_dims "pl": 25 sheet px)


class Sheets:
    def __init__(self, d):
        self.d, self.idx, self.pages = d, {}, {}

    def get(self, sheet, pid):
        if sheet not in self.idx:
            p = os.path.join(self.d, sheet + ".json")
            self.idx[sheet] = json.load(open(p)) if os.path.exists(p) else {"pieces": {}}
        m = self.idx[sheet]["pieces"].get(pid)
        if m is None:
            return None, None
        pg = os.path.join(self.d, m["page"])
        if pg not in self.pages:
            self.pages[pg] = np.asarray(Image.open(pg).convert("RGBA"), np.float32) / 255.0
        x, y, w, h = m["rect"]
        return self.pages[pg][y:y + h, x:x + w], m


def place(canvas, img, px, py, mode="over"):
    px, py = int(round(px)), int(round(py))
    h, w = img.shape[:2]
    y0, x0 = max(py, 0), max(px, 0)
    y1, x1 = min(py + h, canvas.shape[0]), min(px + w, canvas.shape[1])
    if y1 <= y0 or x1 <= x0:
        return
    s = img[y0 - py:y1 - py, x0 - px:x1 - px]
    d = canvas[y0:y1, x0:x1]
    a = s[..., 3:4]
    if mode == "over":
        d[...] = s[..., :3] * a + d * (1 - a)
    else:
        d[...] = d * (1 - a + a * s[..., :3])


def inside_verts(parts):
    """Outline vertices with three of their four cells inside: the inside corners."""
    cells = set()
    for (x, y, w, h) in parts:
        cells |= {(i, j) for i in range(x, x + w) for j in range(y, y + h)}
    out = set()
    for (i, j) in cells:
        for (vx, vy) in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)):
            n = sum((a, b) in cells for (a, b) in ((vx - 1, vy - 1), (vx, vy - 1), (vx - 1, vy), (vx, vy)))
            if n == 3:
                out.add((vx - 0.5, vy - 0.5))       # (the game's u, v are cell-centred: a vertex is at a half)
    return out


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = dict((x[2:].split("=", 1) + [""])[:2] for x in sys.argv[1:] if x.startswith("--"))
    out, gj, d = a
    style = o.get("style", "stone")
    cover = o.get("cover", "")
    g = json.load(open(gj))
    S = Sheets(d)
    S3 = Sheets(o.get("kit3dir", "assets/rendered/buildings3"))
    inner = inside_verts(g["parts"])
    pieces = []
    for p in g["pieces"]:
        sh, pid = p["sheet"], p["id"]
        if "kit3" in o:          # (the game's own kit v3 sheets, as the game draws it today: for comparison)
            pieces.append(p)
            continue
        if sh == "roofs_common":
            pieces.append(dict(p, kit3=True))      # (the chimney: no kit v4 chimney yet, today's art)
            continue
        if sh.startswith("walls_"):
            sh = "walls4_" + style
            if pid == "post_outer" and p["z"] > 1:
                # the game sets an upper post a plinth lower (the kit v2/v3 post stands from the plinth top); the kit v4
                # upper post is anchored at its storey's base like the upper walls
                pid = "post_outer_upper"
                p = dict(p, z=p["z"] + PL_MAP)
            if (p["u"], p["v"]) in inner and pid in ("post_outer", "post_outer_upper", "plinth_corner"):
                # an inside corner piece is drawn after the two edge pieces beside it (the game's +0.3 / +0.25 put a
                # post before them, which suits an outside corner; at an inside one their straight-run ends covered
                # the corner and left a step)
                pid = {"post_outer": "post_inner", "post_outer_upper": "post_inner_upper",
                       "plinth_corner": "plinth_corner_inner"}[pid]
                p = dict(p, order=p["order"] + 0.25)
        elif sh.startswith("roofs_steep") or sh.startswith("roofs_shallow"):
            pitch = "roofs_steep" if sh.startswith("roofs_steep") else "roofs_shallow"
            if pid.startswith("g"):
                base = pid[:-2] if pid.endswith(("_t", "_s")) else pid
                pieces.append(dict(p, sheet=f"{pitch}_gables_{style}", id=base))
                pieces.append(dict(p, sheet=pitch + cover, id=base + "_rim", order=p["order"] + 10.0))
                continue
            sh = pitch + cover
        pieces.append(dict(p, sheet=sh, id=pid))
    # upper wall pieces: the game's z for a storey above the ground is its base, like the kit v4 upper pieces
    pieces.sort(key=lambda p: p["order"])
    xs = [64 * (p["u"] - p["v"]) for p in pieces]
    ys = [32 * (p["u"] + p["v"]) - 2 * p["z"] for p in pieces]
    Hc, Wc = 1100, 1300
    ox = Wc / 2 - (max(xs) + min(xs)) / 2
    oy = Hc - 160 - max(ys)
    img = np.zeros((Hc, Wc, 3), np.float32) + GROUND
    for p in pieces:                       # ground shadows first
        im, m = S.get(p["sheet"] + "_shadow", p["id"] + "_ground")
        if im is None or p["z"] > 1:
            continue
        gs = S.idx[p["sheet"] + "_shadow"].get("ground_shift", [0, 0])
        E = 2 * p["z"] + 2 * m.get("ground_z", 0)
        place(img, im, ox + 64 * (p["u"] - p["v"]) + E * gs[0] - m["anchor"][0],
              oy + 32 * (p["u"] + p["v"]) - 2 * p["z"] + E * gs[1] + E - m["anchor"][1], "mul")
    missing = []
    for p in pieces:
        im, m = (S3 if p.get("kit3") else S).get(p["sheet"], p["id"])
        if im is None:
            missing.append(f"{p['sheet']}/{p['id']}")
            continue
        place(img, im, ox + 64 * (p["u"] - p["v"]) - m["anchor"][0], oy + 32 * (p["u"] + p["v"]) - 2 * p["z"] - m["anchor"][1])
    if missing:
        print("missing", sorted(set(missing)))
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out)
    print("saved", out, len(pieces), "pieces")


if __name__ == "__main__":
    main()
