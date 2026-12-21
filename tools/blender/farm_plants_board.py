"""Preview boards for farm_plants_render.py output: one board per group, each plant's views side by side at game
size and enlarged, the hero for scale.

    python tools/blender/farm_plants_board.py <render_dir> <out_dir>
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from farm_board import font, hero, tile  # noqa: E402
import farm_plants as FP  # noqa: E402

BOARDS = [
    ("1_fields_and_young_models", ["field", "desert_field", "young", "sapling"]),
    ("2_farmable_grasses", ["wheat", "barley", "flax", "jute", "hops"]),
    ("3_farmable_crops", ["tomatoes", "cotton", "grapes", "potatoes", "onions", "garlic"]),
    ("4_farmable_fruiting_plants", ["apple", "peach", "banana"]),
    ("5_wild_plants_a", ["wild_berries", "nightshade", "chanterelle", "morel", "desert_truffle", "ginseng"]),
    ("6_wild_plants_b", ["silk_cocoon", "cattail", "skunk_cabbage", "aloe", "blood_moss"]),
]


def views(rdir, name):
    """[(file tag, caption)] for a plant, in board order."""
    group = FP.PLANTS[name][0]
    if group == "field":
        return [(f"{name}_mature", "3 x 3 tiles")]
    if name == "young":
        return [("young_young", "")]
    if name == "sapling":
        return [("sapling_young_f0", "facing 1"), ("sapling_young_f1", "facing 2")]
    if name in FP.SPLIT and group != "fruit":
        return [(f"{name}_maturing", "Maturing (the plant)"), (f"{name}_fruit", "Fruit sprite"),
                (f"{name}_mature", "Mature: plant + fruit")]
    if group in ("grass", "crop"):
        return [(f"{name}_maturing", "Maturing"), (f"{name}_mature", "Mature, ready to harvest")]
    if group == "fruit":
        sap = [(f"{name}_young_f0", "Sapling"), (f"{name}_young_f1", "facing 2")] if name == "banana" else []
        return sap + [(f"{name}_maturing_f0", "Grown, no fruit"), (f"{name}_maturing_f1", "facing 2"),
                      (f"{name}_fruit_f0", "Fruit sprite"),
                      (f"{name}_mature_f0", "Grown + fruit"), (f"{name}_mature_f1", "facing 2")]
    return [(f"{name}_mature", "Mature")]


def main():
    rdir, odir = sys.argv[1], sys.argv[2]
    os.makedirs(odir, exist_ok=True)
    H, F = hero()
    fh, fs = font(30), font(18)
    for bname, names in BOARDS:
        rows = []
        for n in names:
            vs = [(t, cap) for t, cap in views(rdir, n) if os.path.exists(os.path.join(rdir, t + ".png"))]
            if not vs:
                continue
            cells = json.load(open(os.path.join(rdir, vs[0][0] + ".json")))["cells"][0]
            at = (cells + 0.75, cells + 0.1) if FP.PLANTS[n][0] != "field" else None
            big = []
            for t, cap in vs:
                z = json.load(open(os.path.join(rdir, t + ".json"))).get("zoom", 1)
                big.append((tile(rdir, t, H, F, at), cap, z))
            rows.append((n, big))
        if not rows:
            continue
        W = max(sum(b.width for b, _, _ in big) + sum(b.width // (2 * z) for b, _, z in big) + 30 * len(big) + 80 for _, big in rows)
        Hs = [max(b.height for b, _, _ in big) + 110 for _, big in rows]
        board = Image.new("RGB", (W, sum(Hs)), (24, 26, 30))
        d = ImageDraw.Draw(board)
        y = 0
        for (n, big), h in zip(rows, Hs):
            d.text((20, y + 14), FP.PLANTS[n][1], fill=(240, 236, 220), font=fh)
            top = y + 60
            hb = max(b.height for b, _, _ in big)
            x = 20
            for b, cap, z in big:          # game size first
                sm = b.resize((b.width // (2 * z), b.height // (2 * z)), Image.LANCZOS)
                board.paste(sm.convert("RGB"), (x, top + hb - sm.height))
                x += sm.width + 8
            d.text((20, top + hb + 6), "game size", fill=(150, 150, 140), font=fs)
            x += 30
            for b, cap, z in big:
                board.paste(b.convert("RGB"), (x, top + hb - b.height))
                d.text((x, top + hb + 6), (cap + "  " if cap else "") + f"(enlarged {2 * z}x)", fill=(200, 200, 190), font=fs)
                x += b.width + 20
            y += h
        out = os.path.join(odir, bname + ".png")
        board.save(out)
        print("saved", out, board.size)


if __name__ == "__main__":
    main()
