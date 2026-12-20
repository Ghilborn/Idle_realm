"""Labelled preview boards of the farm crops rendered by farm_render.py: each crop at game size (sheet px halved)
and enlarged (the 2x render), on a grass ground, with the hero standing beside the patch for scale.

    python tools/blender/farm_board.py <render_dir> <out.png> [crop,crop,...] [--cols=4] [--game-only]
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from farm_hd import CROPS  # noqa: E402

RX, RY = 64.0, 32.0          # sheet px per unit (art scale 2.0)
GRASS = (78, 112, 58, 255)


def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def hero():
    """The hero standing, facing SE (base body + clothes), at sheet scale, and its feet in the image."""
    lay = os.path.join(ROOT, "assets", "rendered", "layers")
    out, feet = None, None
    for name in ("hero_m_base", "hero_m_clothes", "hero_m_hair_short"):
        jp = os.path.join(lay, name + ".json")
        if not os.path.exists(jp):
            continue
        d = json.load(open(jp))
        pg, x, y, w, h, ox, oy = d["anims"]["stance"][5][0]
        im = Image.open(os.path.join(lay, d["pages"][pg])).convert("RGBA").crop((x, y, x + w, y + h))
        if out is None:
            out = Image.new("RGBA", (160, 200), (0, 0, 0, 0))
            feet = (80, 180)
        out.alpha_composite(im, (feet[0] + ox, feet[1] + oy))
    return out, feet


def tile(rdir, crop, H, F, hero_at=None):
    """The render on grass with the hero beside it; returns the tile at the render's own scale (2x game px, times
    the render's zoom)."""
    img = Image.open(os.path.join(rdir, crop + ".png")).convert("RGBA")
    meta = json.load(open(os.path.join(rdir, crop + ".json")))
    ax, ay = meta["anchor"]
    cu, cv = meta["cells"]
    z = meta.get("zoom", 1)
    if H is not None and z != 1:
        H = H.resize((H.width * z, H.height * z), Image.LANCZOS)
        F = (F[0] * z, F[1] * z)
    pad = 40 * z
    W = img.width + 2 * pad + (70 if hero_at is None else 150) * z
    Ht = max(img.height, 220 * z) + 2 * pad
    base = Image.new("RGBA", (W, Ht), GRASS)
    oy = Ht - pad - img.height
    base.alpha_composite(img, (pad, oy))
    if H is not None:          # hero east of the patch, by its middle
        hx, hy = hero_at or (cu + 0.45, cv * 0.5)
        sx = pad + ax + RX * z * (hx + hy)
        sy = oy + ay - RY * z * (hy - hx)
        base.alpha_composite(H, (int(sx - F[0]), int(sy - F[1])))
    return base


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = dict((x[2:].split("=", 1) + [""])[:2] for x in sys.argv[1:] if x.startswith("--"))
    rdir, out = a[0], a[1]
    crops = a[2].split(",") if len(a) > 2 else [c for c in CROPS if os.path.exists(os.path.join(rdir, c + ".png"))]
    cols = int(o.get("cols", 4))
    H, F = hero()
    cells = []
    for c in crops:
        big = tile(rdir, c, H, F)
        small = big.resize((big.width // 2, big.height // 2), Image.LANCZOS)
        lab = CROPS[c]["label"]
        if "game-only" in o:
            cells.append((lab, [small]))
        else:
            cells.append((lab, [small, big]))
    fh = font(26)
    fs = font(16)
    cw = max(sum(i.width for i in ims) + 20 * (len(ims) - 1) for _, ims in cells) + 30
    ch = max(max(i.height for i in ims) for _, ims in cells) + 80
    rows = (len(cells) + cols - 1) // cols
    board = Image.new("RGB", (cw * min(cols, len(cells)), ch * rows), (24, 26, 30))
    d = ImageDraw.Draw(board)
    for k, (lab, ims) in enumerate(cells):
        x0, y0 = (k % cols) * cw + 15, (k // cols) * ch + 10
        d.text((x0, y0), lab, fill=(240, 236, 220), font=fh)
        x = x0
        for n, im in enumerate(ims):
            board.paste(im.convert("RGB"), (x, y0 + 44 + (max(i.height for i in ims) - im.height)))
            d.text((x, y0 + 44 + max(i.height for i in ims) + 2), "game size" if n == 0 else "enlarged 2x", fill=(170, 170, 160),
                   font=fs)
            x += im.width + 20
    board.save(out)
    print("saved", out, board.size)


if __name__ == "__main__":
    main()
