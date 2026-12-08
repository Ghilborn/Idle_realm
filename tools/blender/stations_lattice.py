"""Look-and-fix board: the reference warped onto the render's lattice, side by side and blended.

    python tools/blender/stations_lattice.py <sheet_dir> <out.png> <piece> <ref.jpg> Lx,Ly Bx,By Rx,Ry [cells=3]

L, B, R are the reference's slab corners in full-size reference pixels (left, bottom/front, right); the slab is
cells x cells. Model frame of the kit: +X runs down-right on screen, +Y up-right; L is model (0,0), B is (cells,0),
R is (cells,cells). The reference is mapped so its three corners land on the render's lattice (ground plane exact;
heights follow the same affine map), then drawn with the cell grid and 0.5-unit height ticks on both.
"""
import json
import sys
from PIL import Image, ImageDraw

import os
_K = float(os.environ.get("KIT3_S2", "2")) / 2
RX, RY, RZ = 64.0 * _K, 32.0 * _K, 78.3837 * _K


def proj(x, y, z=0.0):
    return RX * (x + y), -(RY * (y - x) + RZ * z)


def solve(src, dst):
    """Affine (a,b,c,d,e,f): dst = (a x + b y + c, d x + e y + f) from three point pairs (Cramer)."""
    (x1, y1), (x2, y2), (x3, y3) = src
    det = x1 * (y2 - y3) - y1 * (x2 - x3) + (x2 * y3 - x3 * y2)

    def row(v1, v2, v3):
        a = (v1 * (y2 - y3) - y1 * (v2 - v3) + (v2 * y3 - v3 * y2)) / det
        b = (x1 * (v2 - v3) - v1 * (x2 - x3) + (x2 * v3 - x3 * v2)) / det
        c = (x1 * (y2 * v3 - y3 * v2) - y1 * (x2 * v3 - x3 * v2) + v1 * (x2 * y3 - x3 * y2)) / det
        return a, b, c
    return row(*(p[0] for p in dst)), row(*(p[1] for p in dst))


def main():
    d, out, pid, ref = sys.argv[1:5]
    kv = dict(a.split("=", 1) for a in sys.argv[5:] if "=" in a)
    L, B, R = (tuple(float(v) for v in a.split(",")) for a in [x for x in sys.argv[5:8] if "=" not in x] or ["0,0", "0,0", "0,0"])
    n = float(kv.get("cells", 3))
    off = float(kv.get("off", 0))
    js = json.load(open(f"{d}/stations.json"))
    sh = Image.open(f"{d}/stations.png").convert("RGBA")
    p = js["pieces"][pid]
    x, y, w, h = p["rect"]
    ox, oy = p["anchor"]
    pad = int(240 * _K)
    W, H = w + 2 * pad, h + 2 * pad
    mine = Image.new("RGBA", (W, H), (36, 34, 32, 255))
    mine.alpha_composite(sh.crop((x, y, x + w, y + h)), (pad, pad))
    org = (pad + ox, pad + oy)                                    # the model origin on this canvas
    to = lambda mx, my, mz=0.0: (org[0] + proj(mx, my, mz)[0], org[1] + proj(mx, my, mz)[1])
    if "pts" in kv:                                                 # two-point similarity: ref px <-> model point
        (p1, p2) = [tuple(float(v) for v in q.split(",")) for q in kv["pts"].split(";")]
        c1, c2 = to(*p1[2:5]), to(*p2[2:5])
        sc = (c2[0] - c1[0]) / (p2[0] - p1[0])                     # canvas px per reference px
        print("vertical mismatch (px):", round((c2[1] - c1[1]) - sc * (p2[1] - p1[1]), 1), "scale", round(sc, 3))
        a, b, c = 1 / sc, 0.0, p1[0] - c1[0] / sc
        dd, e, f = 0.0, 1 / sc, p1[1] - c1[1] / sc
        off, n = kv.get("o", "0,0").split(",")[0], 0
        off = float(off); n = float(kv.get("cells", 2))
    else:
        dst = [to(off, off), to(off + n, off), to(off + n, off + n)]
        (a, b, c), (dd, e, f) = solve(dst, [L, B, R])              # canvas -> reference pixels (PIL wants the inverse)
    im = Image.open(ref).convert("RGB")
    warp = im.transform((W, H), Image.AFFINE, (a, b, c, dd, e, f), Image.BICUBIC, fillcolor=(36, 34, 32))
    blend = Image.blend(warp, mine.convert("RGB"), 0.5)

    def grid(img):
        g = ImageDraw.Draw(img)
        for i in range(int(n) + 1):
            g.line([to(off + i, off), to(off + i, off + n)], fill=(0, 220, 220), width=1)
            g.line([to(off, off + i), to(off + n, off + i)], fill=(230, 0, 230), width=1)
        for (mx, my) in ((off, off), (off + n, off), (off + n, off + n)):
            for k in range(1, 8):
                q = to(mx, my, k * 0.5)
                g.line([(q[0] - 7, q[1]), (q[0] + 7, q[1])], fill=(255, 255, 0), width=2)
                if k % 2 == 0:
                    g.text((q[0] + 10, q[1] - 5), str(k // 2), fill=(255, 255, 0))
        return img
    panels = [grid(warp.copy()), grid(mine.convert("RGB")), grid(blend)]
    corners = [to(off, off), to(off + n, off), to(off + n, off + n), to(off, off + n)]
    cx0 = int(min(pad, min(c[0] for c in corners)) - 30); cx1 = int(max(pad + w, max(c[0] for c in corners)) + 30)
    cy0 = int(min(pad, min(c[1] for c in corners) - RZ * 1.5) - 10); cy1 = int(max(pad + h, max(c[1] for c in corners)) + 30)
    cx0, cy0 = max(0, cx0), max(0, cy0)
    cw, ch = min(W, cx1) - cx0, min(H, cy1) - cy0
    o = Image.new("RGB", (cw * 3 + 20, ch), (20, 20, 20))
    for i, pn in enumerate(panels):
        o.paste(pn.crop((cx0, cy0, cx0 + cw, cy0 + ch)), (i * (cw + 10), 0))
    k = 2 if o.width < 1200 else 1
    if k > 1:
        o = o.resize((o.width * k, o.height * k), Image.LANCZOS)
    o.save(out)
    print(o.size)


main()
