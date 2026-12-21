"""Kit v4 check: draws the buildings of a city as the game lays them out (tools/kit4_city.gd writes their pieces) from
the game's own sheets, at sheet scale 2 (one map px = 2 image px): ground shadows first, then each building far to near,
its pieces in their draw order. A quick look at a street; the game itself sorts per screen column. Needs numpy, Pillow.

    python tools/blender/kit4_city_shot.py <out.png> <city json> [--around=x,y] [--cells=14] [--max=2400]
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIRS = ["assets/rendered/buildings3", "assets/rendered/buildings2", "assets/rendered/buildings"]
GROUND = np.array((0.42, 0.45, 0.36), np.float32)


class Sheets:
    def __init__(self):
        self.idx, self.pages = {}, {}

    def _load(self, sheet):
        if sheet in self.idx:
            return self.idx[sheet]
        if sheet.startswith("kit4/"):
            cands = [os.path.join(ROOT, "assets/rendered/kit4", sheet[5:] + ".json")]
        else:
            cands = [os.path.join(ROOT, d, sheet + ".json") for d in DIRS]
        for c in cands:
            if os.path.exists(c):
                d = json.load(open(c))
                d["_dir"] = os.path.dirname(c)
                self.idx[sheet] = d
                return d
        self.idx[sheet] = None
        return None

    def get(self, sheet, pid):
        d = self._load(sheet)
        if d is None or pid not in d["pieces"]:
            return None, None, 1.0
        m = d["pieces"][pid]
        pg = os.path.join(d["_dir"], m["page"])
        if pg not in self.pages:
            self.pages[pg] = Image.open(pg).convert("RGBA")
        x, y, w, h = m["rect"]
        im = self.pages[pg].crop((x, y, x + w, y + h))
        sc = float(m.get("scale", d.get("scale", 1.0)))
        k = 2.0 / sc
        ax, ay = m["anchor"]
        if abs(k - 1.0) > 1e-3:
            im = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
            ax, ay = ax * k, ay * k
        return np.asarray(im, np.float32) / 255.0, (ax, ay), sc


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


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = dict((x[2:].split("=", 1) + [""])[:2] for x in sys.argv[1:] if x.startswith("--"))
    out, cj = a
    city = json.load(open(cj))
    B = city["buildings"]
    cx = [b["rect"][0] + b["rect"][2] / 2 for b in B]
    cy = [b["rect"][1] + b["rect"][3] / 2 for b in B]
    if "around" in o:
        ax, ay = map(float, o["around"].split(","))
    else:
        ax, ay = float(np.median(cx)), float(np.median(cy))
    R = float(o.get("cells", 14))
    pick = [b for b, x, y in zip(B, cx, cy) if abs(x - ax) <= R and abs(y - ay) <= R]
    pick.sort(key=lambda b: (b["rect"][0] + b["rect"][2] / 2) + (b["rect"][1] + b["rect"][3] / 2))
    S = Sheets()
    pts = [(64 * (p["u"] - p["v"]), 32 * (p["u"] + p["v"]) - 2 * p["z"]) for b in pick for p in b["pieces"]]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    pad = 260
    W, H = int(max(xs) - min(xs) + 2 * pad), int(max(ys) - min(ys) + 2 * pad + 200)
    ox, oy = pad - min(xs), pad + 200 - min(ys)
    img = np.zeros((H, W, 3), np.float32) + GROUND
    for b in pick:
        for p in b["pieces"]:
            if p["role"] != "shadow_ground":
                continue
            d = S._load(p["sheet"])
            im, anc, _sc = S.get(p["sheet"], p["id"])
            if im is None:
                continue
            gs = d.get("ground_shift", [0, 0])
            E = 2 * p["z"] + 2 * p.get("ground_z", 0)
            place(img, im, ox + 64 * (p["u"] - p["v"]) + E * gs[0] - anc[0],
                  oy + 32 * (p["u"] + p["v"]) - 2 * p["z"] + E * gs[1] + E - anc[1], "mul")
    miss = set()
    for b in pick:
        for p in sorted([p for p in b["pieces"] if p["role"] != "shadow_ground"], key=lambda p: p["order"]):
            im, anc, _sc = S.get(p["sheet"], p["id"])
            if im is None:
                miss.add(f"{p['sheet']}/{p['id']}")
                continue
            px, py = ox + 64 * (p["u"] - p["v"]) - anc[0], oy + 32 * (p["u"] + p["v"]) - 2 * p["z"] - anc[1]
            if "foot" in p:     # (a gable column on another part's slope: cut off below its foot line, as Building does)
                (a, b) = [(ox + 64 * (f[0] - f[1]), oy + 32 * (f[0] + f[1]) - 2 * f[2]) for f in p["foot"]]
                im = im.copy()
                xs = px + np.arange(im.shape[1]) + 0.5
                fy = a[1] + (b[1] - a[1]) / (b[0] - a[0]) * (xs - a[0])
                ys = py + np.arange(im.shape[0])[:, None] + 0.5
                im[..., 3] *= (ys <= fy[None, :])
            place(img, im, px, py, "mul" if p["role"] == "shadow" else "over")
    if miss:
        print("missing", sorted(miss)[:20])
    res = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    mx = int(o.get("max", 2400))
    if res.width > mx:
        res = res.resize((mx, round(res.height * mx / res.width)), Image.LANCZOS)
    res.save(out)
    print("saved", out, len(pick), "buildings", res.size)


if __name__ == "__main__":
    main()
