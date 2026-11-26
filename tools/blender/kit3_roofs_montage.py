"""Montage stage of kit3_roofs_mock.py: tiles + hero for scale (game sprite, 1:1) + labels (roof_labels.ps1)."""
import json
import os
import subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
import common as C  # noqa: E402
import kit3_render as KR  # noqa: E402

BG = np.array((0.141, 0.133, 0.122), np.float32)
LAYERS = os.path.join(ROOT, "assets", "rendered", "layers")
CELL_W = 760
FAMS = ["today", "A", "B", "C", "D"]
TITLE = {
    "today": "TODAY  two parallel long gables",
    "A": "A  one steep full-width gable + dormers",
    "B": "B  half-hipped single ridge, hipped wings",
    "C": "C  stepped: tall block, lean-to, small cross gable",
    "D": "D  cross-gable front bay, porch, corner turret",
}
SUB = {
    ("today", "rect"): "7 deep splits 4+3: two 9-long ridges, valley between, pitch 1.4",
    ("today", "L"): "bar splits 3+2, arm is a third slab; each part its own full roof",
    ("A", "rect"): "one 9-long ridge; pitch 1.4 cut to 0.76 (rise 3.0) for the 7 span",
    ("A", "L"): "10-long main ridge; arm = lower cross gable (rise 1.8) dying into slope",
    ("B", "rect"): "one 7-long ridge, jerkinhead ends (hip starts 58% up), no dormers",
    ("B", "L"): "main half-hipped; arm fully hipped (rise 1.8), valley where it meets the slope",
    ("C", "rect"): "2-storey 6x7 block, ridge 7; catslide lean-to 3 wide + small cross gable",
    ("C", "L"): "2-storey block + lean-to; front arm is a low cross gable on the gable wall",
    ("D", "rect"): "main ridge 9; gabled bay over the door (rise 1.95), porch roof, octagon turret",
    ("D", "L"): "bar ridge 10; arm gable + door bay (both lower), porch, octagon turret",
}


def hero_sprite():
    """Hero (male, base + clothes + hair) facing SE, first stance frame, at 1:1: (rgba, anchor x, anchor y)."""
    cv = np.zeros((300, 200, 4), np.float32)
    AX, AY = 100, 220
    for lay in ("hero_m_base", "hero_m_clothes", "hero_m_hair_short"):
        js = json.load(open(os.path.join(LAYERS, lay + ".json")))
        page = C.load_rgba(os.path.join(LAYERS, js["pages"][0]))
        pg, x, y, w, h, ox, oy = js["anims"]["stance"][5][0]
        im = page[y:y + h, x:x + w]
        cx, cy = AX + ox, AY + oy
        a = im[..., 3:4]
        reg = cv[cy:cy + h, cx:cx + w]
        reg[..., :3] = im[..., :3] * a + reg[..., :3] * (1 - a)
        reg[..., 3:4] = a + reg[..., 3:4] * (1 - a)
    pm = cv.copy()
    pm[..., :3] *= pm[..., 3:4]
    d = (pm[0::2, 0::2] + pm[1::2, 0::2] + pm[0::2, 1::2] + pm[1::2, 1::2]) / 4
    a = d[..., 3:4]
    d[..., :3] = np.where(a > 1e-4, d[..., :3] / np.maximum(a, 1e-4), 0)
    return d, AX // 2, AY // 2


def over(cv, im, x, y):
    h, w = im.shape[:2]
    y0, x0 = max(0, -y), max(0, -x)
    y1, x1 = min(h, cv.shape[0] - y), min(w, cv.shape[1] - x)
    if y1 <= y0 or x1 <= x0:
        return
    s = im[y0:y1, x0:x1]
    r = cv[y + y0:y + y1, x + x0:x + x1]
    a = s[..., 3:4]
    r[..., :3] = s[..., :3] * a + r[..., :3] * (1 - a)
    r[..., 3:4] = a + r[..., 3:4] * (1 - a)


def run(work, out):
    hero, hax, hay = hero_sprite()
    tiles = {}
    for fp in ("rect", "L"):
        for fam in FAMS:
            n = f"{fam}_{fp}"
            js = json.load(open(os.path.join(work, n + ".json")))
            im = C.load_rgba(os.path.join(work, n + ".png"))
            win = js["win"]
            hx, hy = js["hero"]
            px, py = KR.proj(hx, hy, 0.0)
            px, py = int(round(px - win[0])), int(round(py - win[1]))
            yy, xx = np.mgrid[-8:9, -16:17]
            sh = np.clip(1 - (xx / 16.0) ** 2 - (yy / 7.0) ** 2, 0, 1)[..., None] * 0.4
            blob = np.concatenate([np.zeros(sh.shape[:2] + (3,), np.float32), sh], 2).astype(np.float32)
            over(im, blob, px - 16, py - 8)
            over(im, hero, px - hax, py - hay)
            tiles[n] = (im, js)
    lab = []
    for fp in ("rect", "L"):
        for fam in FAMS:
            js = tiles[f"{fam}_{fp}"][1]
            lab.append({"name": f"lab_{fam}_{fp}", "w": CELL_W, "h": 50, "lines": [
                {"text": TITLE[fam], "size": 18, "bold": True, "color": "#f0e6d2"},
                {"text": SUB[(fam, fp)] + f"  |  top {js['ridge_z']:.1f}u", "size": 13, "bold": False, "color": "#b8ad98"}]})
    lab.append({"name": "hdr_rect", "w": 2 * CELL_W + 20, "h": 34, "lines": [
        {"text": "FOOTPRINT 1: plain 9 x 7 (too wide for one kit span)  -  hero = game sprite at 1:1 phone pixels, view SE",
         "size": 20, "bold": True, "color": "#ffd98a"}]})
    lab.append({"name": "hdr_L", "w": 2 * CELL_W + 20, "h": 34, "lines": [
        {"text": "FOOTPRINT 2: L about 10 x 9 (bar 10x5 + front arm 5x4)  -  rule: exactly one dominant ridge",
         "size": 20, "bold": True, "color": "#ffd98a"}]})
    note = [("Rule for all new families", 18, True),
            ("- one dominant ridge; every other roof shorter, lower,", 14, False),
            ("  perpendicular to it or a lean-to (no parallel long ridges)", 14, False),
            ("- pitch capped by rise: wide spans get a flatter pitch", 14, False),
            ("  (rise over eave <= 3.0u; hero is 1.9u tall, wall 2.45u)", 14, False),
            ("- same slate, timber, plaster, plinth as kit v3; no moss", 14, False),
            ("Mock density: 1/44 u voxels, Cycles 12 spp, OIDN", 14, False)]
    lab.append({"name": "note", "w": CELL_W, "h": 190, "lines": [
        {"text": t, "size": s, "bold": b, "color": "#f0e6d2" if b else "#c9bfa9"} for (t, s, b) in note]})
    ldir = os.path.join(work, "labels")
    os.makedirs(ldir, exist_ok=True)
    jp = os.path.join(work, "labels.json")
    json.dump(lab, open(jp, "w"))
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "roof_labels.ps1"),
                    jp, ldir], check=True)

    def L(name):
        return C.load_rgba(os.path.join(ldir, name + ".png"))

    W_ALL = 2 * CELL_W + 40
    blocks = []
    for fp in ("rect", "L"):
        blocks.append(("hdr", fp, None))
        for row in (("today", "A"), ("B", "C"), ("D", "note")):
            blocks.append(("row", fp, row))
    ys, y = [], 8
    for kind, fp, row in blocks:
        if kind == "hdr":
            h = 38
        else:
            h = 50 + max((tiles[f"{f}_{fp}"][0].shape[0] if f != "note" else 0) for f in row) + 10
        ys.append((y, h))
        y += h
    canvas = np.zeros((y + 8, W_ALL, 4), np.float32)
    canvas[..., :3] = BG
    canvas[..., 3] = 1
    for (kind, fp, row), (y0, h) in zip(blocks, ys):
        if kind == "hdr":
            over(canvas, L("hdr_" + fp), 20, y0)
            continue
        for ci, f in enumerate(row):
            x0 = 20 + ci * (CELL_W + 20)
            if f == "note":
                over(canvas, L("note"), x0, y0)
                continue
            over(canvas, L(f"lab_{f}_{fp}"), x0, y0)
            im = tiles[f"{f}_{fp}"][0]
            over(canvas, im, x0 + (CELL_W - im.shape[1]) // 2, y0 + 50 + (h - 60 - im.shape[0]) // 2)
    C.save_rgba(canvas, out)
    print("montage ->", out, canvas.shape[1], "x", canvas.shape[0], flush=True)
