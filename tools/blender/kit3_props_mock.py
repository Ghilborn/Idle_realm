"""Tier-1 comparison board for the kit v3 props / furniture / terrain remodel (docs/art/building_kit_v3.md section 9).

    blender -b --python tools/blender/kit3_props_mock.py -- <out.png> <new_root> [ref.png] [--scale=0.5]

new_root holds <sheet>/<sheet>.json + png (the --only renders). For every piece found there the current sheet
(assets/rendered/buildings3) is cropped next to it: old left, new right. A crop of the reference sits on top.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import common as C  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OLD = os.path.join(ROOT, "assets", "rendered", "buildings3")
BG = np.array((0.19, 0.18, 0.165), np.float32)
_PAGES = {}


def page(d, name):
    k = os.path.join(d, name)
    if k not in _PAGES:
        _PAGES[k] = C.load_rgba(k)
    return _PAGES[k]


def crop(d, js, pid):
    p = js["pieces"].get(pid)
    if p is None:
        return None
    if "alias_of" in p and "rect" not in p:
        return crop(d, js, p["alias_of"])
    x, y, w, h = p["rect"]
    return page(d, p["page"])[y:y + h, x:x + w]


def paste(canvas, im, x, y):
    h, w = im.shape[:2]
    a = im[..., 3:4]
    region = canvas[y:y + h, x:x + w, :3]
    canvas[y:y + h, x:x + w, :3] = im[..., :3] * a + region * (1 - a)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, new_root = argv[0], argv[1]
    ref = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else None
    tiles = []
    for sheet in sorted(os.listdir(new_root)):
        nd = os.path.join(new_root, sheet)
        jp = os.path.join(nd, sheet + ".json")
        if not os.path.exists(jp):
            continue
        njs = json.load(open(jp))
        ojs = json.load(open(os.path.join(OLD, sheet + ".json")))
        for pid in njs["pieces"]:
            n = crop(nd, njs, pid)
            o = crop(OLD, ojs, pid)
            if n is None:
                continue
            tiles.append((sheet, pid, o, n))
    GAP, W_MAX = 14, 3300
    rows, cur, cw, ch = [], [], 0, 0
    for t in tiles:
        o, n = t[2], t[3]
        w = (o.shape[1] if o is not None else 0) + n.shape[1] + GAP * 3
        h = max(o.shape[0] if o is not None else 0, n.shape[0]) + GAP
        if cw + w > W_MAX and cur:
            rows.append((cur, ch))
            cur, cw, ch = [], 0, 0
        cur.append(t)
        cw += w + GAP
        ch = max(ch, h)
    if cur:
        rows.append((cur, ch))
    top = 0
    refim = None
    if ref:
        refim = C.load_rgba(ref)
        top = 520
    H = top + sum(r[1] for r in rows) + GAP
    canvas = np.zeros((H, W_MAX + 40, 4), np.float32)
    canvas[..., :3] = BG
    canvas[..., 3] = 1
    if refim is not None:
        rh, rw = refim.shape[:2]
        # centre crop of the reference (market / street detail), 1:1
        y0, x0 = max(0, rh // 2 - 250), max(0, rw // 2 - W_MAX // 2)
        cr = refim[y0:y0 + 500, x0:x0 + W_MAX]
        canvas[10:10 + cr.shape[0], 10:10 + cr.shape[1], :3] = cr[..., :3]
    y = top
    for cur, ch in rows:
        x = GAP
        for sheet, pid, o, n in cur:
            for im in (o, n):
                if im is None:
                    x += 40
                    continue
                paste(canvas, im, x, y + ch - im.shape[0] - GAP // 2)
                x += im.shape[1] + GAP
            x += GAP
        y += ch
    C.save_rgba(canvas, out)
    print("mock ->", out, canvas.shape, len(tiles), "pieces", flush=True)


main()
