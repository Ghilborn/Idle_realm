"""Board of single plants (what one seed grows into) at their three stages, from farm_hd_render.py --single:
one row per crop, each stage enlarged (the 2x render) with the same three at game size beside them, the hero for scale.

    python tools/blender/farm_stages_board.py <render_dir> <out.png> [crop,crop,...]
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from farm_board import font, hero, tile  # noqa: E402
from farm_hd import CROPS  # noqa: E402

TREE = ("Sapling", "Grown, no fruit", "Grown, with fruit")
CROP = ("Young", "Maturing", "Mature, ready to harvest")


def main():
    rdir, out = sys.argv[1], sys.argv[2]
    crops = sys.argv[3].split(",") if len(sys.argv) > 3 else [c for c in CROPS if os.path.exists(os.path.join(rdir, c + "_mature.png"))]
    H, F = hero()
    rows = []
    for c in crops:
        z = json.load(open(os.path.join(rdir, f"{c}_mature.json"))).get("zoom", 1)
        at = None if c in ("apple", "peach") else (1.95, 1.1)
        big = [tile(rdir, f"{c}_{s}", H, F, at) for s in ("young", "maturing", "mature")]
        small = [b.resize((b.width // (2 * z), b.height // (2 * z)), Image.LANCZOS) for b in big]
        zl = f"enlarged {2 * z}x"
        rows.append((c, big, small))
    fh, fs = font(30), font(18)
    W = max(sum(b.width for b in big) + sum(s.width for s in small) + 20 * 5 + 40 for _, big, small in rows)
    Hs = [max(b.height for b in big) + 110 for _, big, _ in rows]
    board = Image.new("RGB", (W, sum(Hs)), (24, 26, 30))
    d = ImageDraw.Draw(board)
    y = 0
    for (c, big, small), h in zip(rows, Hs):
        lab = CROPS[c]["label"].split(" (")[0]
        d.text((20, y + 14), lab, fill=(240, 236, 220), font=fh)
        names = TREE if c in ("apple", "peach") else CROP
        x = 20
        top = y + 60
        hb = max(b.height for b in big)
        for k, im in enumerate(small):        # game size, the three side by side
            board.paste(im.convert("RGB"), (x, top + hb - im.height))
            x += im.width + 8
        d.text((20, top + hb + 6), "game size", fill=(150, 150, 140), font=fs)
        x += 30
        for k, im in enumerate(big):
            board.paste(im.convert("RGB"), (x, top + hb - im.height))
            d.text((x, top + hb + 6), names[k] + f" ({zl})", fill=(200, 200, 190), font=fs)
            x += im.width + 20
        y += h
    board.save(out)
    print("saved", out, board.size)


if __name__ == "__main__":
    main()
