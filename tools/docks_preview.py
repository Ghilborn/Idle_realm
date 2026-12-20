"""Preview board for the harbour sheet (tools/blender/docks4.py): a short pier on today's water laid out the way DockView stacks
its pieces (decks and far-side edges first, then near-side edges, lanterns, dressing and boats by depth), old sheet beside new.

    python3 tools/docks_preview.py <new sheet dir> <out dir>
"""
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SIDES = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}


def load(d):
    js = json.load(open(os.path.join(d, "harbour.json")))
    page = Image.open(os.path.join(d, js["pages"][0][0])).convert("RGBA")
    out = {}
    for k, p in js["pieces"].items():
        x, y, w, h = p["rect"]
        out[k] = (page.crop((x, y, x + w, y + h)), tuple(p["anchor"]))
    return out


def board(pcs, W=1400, H=900, ox=700, oy=150):
    terr = Image.open(os.path.join(ROOT, "assets", "rendered", "terrain.png")).convert("RGBA")
    water = [terr.crop((c * 128, 13 * 128, c * 128 + 128, 14 * 128)) for c in range(6)]
    img = Image.new("RGBA", (W, H), (30, 50, 60, 255))

    def at(gx, gy):
        return ox + (gx - gy) * 64, oy + (gx + gy) * 32

    for gx in range(-4, 9):
        for gy in range(-2, 12):
            x, y = at(gx, gy)
            img.alpha_composite(water[(gx * 7 + gy * 3) % 6], (x - 64, y - 96 + 32 - 32))
    cells = {(gx, gy) for gx in (1, 2, 3) for gy in range(0, 8)} | {(gx, gy) for gx in (0, 4) for gy in (6, 7)}
    items = []   # (depth, name, gx, gy)

    def edge_kind(c, s):
        n = (c[0] + SIDES[s][0], c[1] + SIDES[s][1])
        if n in cells:
            return ""
        if s == "S" and c[1] == 7:
            return "rope"
        if s == "E" and c == (3, 3):
            return "ladder"
        return "rail"

    for c in sorted(cells):
        items.append((c[0] + c[1], 0, f"deck_v_{(c[0] * 5 + c[1] * 3) % 3}", c))
        for s in "NESW":
            k = edge_kind(c, s)
            if not k:
                continue
            nm = f"edge_{k}_{s}"
            if s in "NW":
                items.append((c[0] + c[1] - 0.5, 0, nm, c))
            else:
                items.append((c[0] + c[1] + 0.5, 1, nm, c))
        if c in ((3, 2), (1, 5)):
            side = "E" if c[0] == 3 else "W"
            items.append((c[0] + c[1] + 0.6, 1, f"lantern_{side}", c))
    for c, nm in (((0, 6), "crates"), ((4, 7), "barrels"), ((2, 6), "coil"), ((4, 6), "bollard")):
        items.append((c[0] + c[1] + 0.7, 1, nm, c))
    items.append((5.0 + 6, 1, "rowboat_v", (5.2, 3.5)))
    for depth, layer, nm, c in sorted(items, key=lambda t: (t[1], t[0])):
        if nm not in pcs:
            continue
        im, (ax, ay) = pcs[nm]
        x, y = at(*c)
        img.alpha_composite(im, (int(x - ax), int(y - ay)))
    return img


def main():
    new_dir, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    old = load(os.path.join(ROOT, "assets", "rendered", "buildings3"))
    new = load(new_dir)
    ims = []
    for which, p in (("today", old), ("new", new)):
        im = board(p)
        d = ImageDraw.Draw(im)
        d.rectangle((6, 6, 140, 26), fill=(0, 0, 0, 170))
        d.text((12, 10), f"docks - {which}", fill=(235, 235, 225, 255))
        ims.append(im)
    both = Image.new("RGBA", (2800, 900))
    both.alpha_composite(ims[0], (0, 0))
    both.alpha_composite(ims[1], (1400, 0))
    both.convert("RGB").save(os.path.join(out, "docks_today_vs_new_enlarged.png"))
    both.resize((1400, 450), Image.LANCZOS).convert("RGB").save(os.path.join(out, "docks_today_vs_new_game_size.png"))


if __name__ == "__main__":
    main()
