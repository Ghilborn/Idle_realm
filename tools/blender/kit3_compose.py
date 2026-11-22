"""Kit v3 self-check: assemble one common house from kit v3 sheets the way BuildingKit draws pieces (anchor maths,
sheet "scale": 2.0, kit3_dims storeys, shadow sprites multiplied after the base pieces, dusk = day x CanvasModulate
+ additive glow), and save a montage: day | day without shadow sprites | dusk, plus a 2x crop.

    blender -b --python tools/blender/kit3_compose.py -- [--sheets=<dir>] [--out=<png>] [--set=common|wealthy]

House: 3 x 2 cells, two storeys (stone plinth, timber-framed walls, door and windows on the L front, windows on
the R side), ridge along x (span 2) with a chimney.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import common as C  # noqa: E402

ROOT = "A:/IdleRealm"
RX, RY = 64.0, 32.0
MOD = np.array((0.65, 0.665, 0.796), np.float32)
GROUND = np.array((0.47, 0.45, 0.42), np.float32)
DIMS = {"common": (25, 192), "wealthy": (21, 230), "slum": (18, 128), "civic": (32, 228), "castle": (25, 235),
        "farm": (25, 143)}   # kit3_dims (sheet px)
PL, TOP = DIMS["common"]
SET = ["common"]


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return {x.split("=")[0].lstrip("-"): (x.split("=", 1)[1] if "=" in x else "1") for x in a}


class Sheets:
    def __init__(self, d):
        self.d = d
        self.idx, self.pages = {}, {}

    def get(self, sheet, pid):
        if sheet not in self.idx:
            p = os.path.join(self.d, sheet + ".json")
            self.idx[sheet] = json.load(open(p)) if os.path.exists(p) else {"pieces": {}}
        m = self.idx[sheet]["pieces"].get(pid)
        if m is None:
            return None, None
        pg = os.path.join(self.d, m["page"])
        if pg not in self.pages:
            self.pages[pg] = C.load_rgba(pg)
        x, y, w, h = m["rect"]
        img = self.pages[pg][y:y + h, x:x + w]
        k = int(round(2.0 / float(self.idx[sheet].get("scale", 2.0))))
        if k > 1:   # half-resolution sheet (shadows): back to scale 2.0
            img = np.repeat(np.repeat(img, k, 0), k, 1)
            m = dict(m, anchor=[m["anchor"][0] * k, m["anchor"][1] * k])
        return img, m


def plan():
    """[(sheet, id, u, v, z_px, order)] of the house (u, v map position of the anchor)."""
    P_ = []
    front = ["wall_window_L", "wall_door_closed_L", "wall_window_L"]
    upper_f = ["upper_window_L", "upper_plain_L", "upper_window_L"]
    for i in range(3):
        P_.append((f"walls_{SET[0]}", "plinth_L", i + 0.5, 0, 0, (1, i - 0)))
        P_.append((f"walls_{SET[0]}", front[i], i + 0.5, 0, 0, (2, i)))
        P_.append((f"walls_{SET[0]}", upper_f[i], i + 0.5, 0, TOP, (5, i)))
    dep = 3 if SET[0] in ("civic", "castle") else 2
    for j, (g, u) in enumerate((("wall_window_R", "upper_window_R"), ("wall_plain_R", "upper_plain_R"),
                                ("wall_window_R", "upper_plain_R"))[:dep]):
        P_.append((f"walls_{SET[0]}", "plinth_R", 3, j + 0.5, 0, (1, 3 - j - 0.5)))
        P_.append((f"walls_{SET[0]}", g, 3, j + 0.5, 0, (2, 3 - j - 0.5)))
        P_.append((f"walls_{SET[0]}", u, 3, j + 0.5, TOP, (5, 3 - j - 0.5)))
    for (u, v) in ((0, 0), (3, 0), (3, dep)):
        P_.append((f"walls_{SET[0]}", "post_outer", u, v, 0, (3, u - v)))
    P_.append((f"walls_{SET[0]}", "plinth_corner", 3, 0, 0, (1.5, 3)))
    storey = TOP - PL
    P_.append((f"roofs_{SET[0]}", "chimney", 0.5, dep / 2.0, storey, (7, 0)))
    for k, part in enumerate(("far", "mid", "near")):
        P_.append((f"roofs_{SET[0]}", f"roof_x{dep}_{part}", k + 0.5, dep / 2.0, storey, (8, k)))
    return P_


def place(canvas, img, ox, oy, u, v, z, anc, mode="over"):
    px = int(round(ox + RX * (u + v) - anc[0]))
    py = int(round(oy - RY * (v - u) - z - anc[1]))
    h, w = img.shape[:2]
    y0, x0 = max(py, 0), max(px, 0)
    y1, x1 = min(py + h, canvas.shape[0]), min(px + w, canvas.shape[1])
    s = img[y0 - py:y1 - py, x0 - px:x1 - px]
    d = canvas[y0:y1, x0:x1]
    a = s[..., 3:4]
    if mode == "over":
        d[...] = s[..., :3] * a + d * (1 - a)
    elif mode == "mul":
        d[...] = d * (1 - a + a * s[..., :3])
    else:
        d[...] = np.clip(d + s[..., :3] * a, 0, 1)


def main():
    o = args()
    global PL, TOP
    SET[0] = o.get("set", "common")
    PL, TOP = DIMS[SET[0]]
    d = o.get("sheets", f"{ROOT}/assets/rendered/buildings3")
    out = o.get("out", f"{ROOT}/build/mockups/kit3/g9_pilot_house.png")
    C.reset()
    sh = Sheets(d)
    W, H = 1000, 820
    ox, oy = 250, 600
    day = np.zeros((H, W, 3), np.float32) + GROUND
    pl = sorted(plan(), key=lambda p: p[5])
    missing = []
    # ground shadows: a decal on the ground, under every building piece; E = extra lift over the rendered ground
    gs = None
    for (s, pid, u, v, z, _o) in pl:
        img, m = sh.get(s + "_shadow", pid + "_ground")
        if img is not None:
            gs = gs or sh.idx[s + "_shadow"]["ground_shift"]
            E = z + 2 * m["ground_z"]          # sheet px at 2.0 (ground_z is in map px)
            place(day, img, ox + E * gs[0], oy + E * gs[1], u, v, z - E, m["anchor"], "mul")
    for (s, pid, u, v, z, _o) in pl:
        img, m = sh.get(s, pid)
        if img is None:
            missing.append(pid)
            continue
        place(day, img, ox, oy, u, v, z, m["anchor"])
    noshadow = np.zeros((H, W, 3), np.float32) + GROUND
    for (s, pid, u, v, z, _o) in pl:
        img, m = sh.get(s, pid)
        if img is not None:
            place(noshadow, img, ox, oy, u, v, z, m["anchor"])
    for (s, pid, u, v, z, _o) in pl:
        img, m = sh.get(s + "_shadow", pid)
        if img is not None:
            place(day, img, ox, oy, u, v, z, m["anchor"], "mul")
    dusk = day * MOD
    for (s, pid, u, v, z, _o) in pl:
        img, m = sh.get(s + "_glow", pid + "_glow")
        if img is not None:
            place(dusk, img, ox, oy, u, v, z, m["anchor"], "add")
    row = np.concatenate([day, noshadow, dusk], 1)
    crop = day[180:520, 120:470]
    crop2 = np.repeat(np.repeat(crop, 2, 0), 2, 1)
    pad = np.zeros((crop2.shape[0], row.shape[1] - crop2.shape[1], 3), np.float32) + 0.1
    full = np.concatenate([row, np.concatenate([crop2, pad], 1)], 0)
    full = np.concatenate([full, np.ones(full.shape[:2] + (1,), np.float32)], -1)
    C.save_rgba(full, out)
    half = full[::2, ::2]
    C.save_rgba(half, out.replace(".png", "_half.png"))
    print(f"saved {out} {full.shape[1]}x{full.shape[0]} missing {missing}", flush=True)


main()
