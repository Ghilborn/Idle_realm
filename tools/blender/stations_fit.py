"""Look-and-fix board for pieces without a measured slab: the reference object box is fitted to the render's box
(same height, bottoms aligned), then shown side by side and blended.

    python tools/blender/stations_fit.py <sheet_dir> <out.png> <piece> <ref.jpg> x0,y0,x1,y1   (box as 0-1 fractions of the reference)
"""
import json
import sys
from PIL import Image


def main():
    d, out, pid, ref, box = sys.argv[1:6]
    fx0, fy0, fx1, fy1 = (float(v) for v in box.split(","))
    js = json.load(open(f"{d}/stations.json"))
    sh = Image.open(f"{d}/stations.png").convert("RGBA")
    x, y, w, h = js["pieces"][pid]["rect"]
    mine = sh.crop((x, y, x + w, y + h))
    bb = mine.split()[3].point(lambda v: 255 if v > 24 else 0).getbbox() or (0, 0, w, h)
    mw, mh = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.open(ref).convert("RGB")
    rx0, ry0, rx1, ry1 = fx0 * im.width, fy0 * im.height, fx1 * im.width, fy1 * im.height
    s = mh / (ry1 - ry0)                                          # scale the reference object to the render's height
    r = im.crop((int(rx0), int(ry0), int(rx1), int(ry1))).resize((max(1, int((rx1 - rx0) * s)), max(1, int(mh))), Image.LANCZOS)
    W = max(r.width, mw) + 40
    H = mh + 40
    bg = (36, 34, 32)
    pr = Image.new("RGB", (W, H), bg); pr.paste(r, ((W - r.width) // 2, 20))
    pm = Image.new("RGBA", (W, H), bg + (255,)); pm.alpha_composite(mine.crop(bb), ((W - mw) // 2, 20))
    pm = pm.convert("RGB")
    bl = Image.blend(pr, pm, 0.5)
    o = Image.new("RGB", (W * 3 + 20, H), (20, 20, 20))
    for i, p in enumerate((pr, pm, bl)):
        o.paste(p, (i * (W + 10), 0))
    k = 2 if o.width < 1100 else 1
    if k > 1:
        o = o.resize((o.width * k, o.height * k), Image.LANCZOS)
    o.save(out)
    print(o.size, "render", mw, "x", mh, "px")


main()
