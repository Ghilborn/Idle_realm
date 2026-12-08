"""Puts the trade-station art on the footprint the game expects (owner 2026-12-08). Run after tools/install_stations.py:
    python tools/fix_station_art.py
1. ROT1 sets were rendered with their facing labels a quarter turn early (their "E" art shows its front to the camera,
   so it faces S): each sprite takes the next facing (E -> S, S -> W, W -> N, N -> E), the glow sprites too.
2. FIT pieces (two-cell benches and tables, the 2 x 2 smelter) get an anchor fitted to the art: the opaque art's centre x over the
   footprint's centre and its lowest pixel FIT_INSET px above the footprint's lowest corner, where the footprint is
   the cells anchor + k * ALONG[facing] (scripts/world/settlement/interior_view.gd placements). The glow sprite of a
   piece moves with it. The forge keeps its measured anchor (tools/install_stations.py FORGE_SHIFT, approved).
3. SEAT pieces get "seat": the stool in their art, where the seated hero is drawn.
Each entry is marked "fixed" so a second run changes nothing."""
import json
from PIL import Image

DST = "assets/rendered/buildings3/"
ROT1 = ("fletching_bench", "enchanter_table", "scribe_table", "oven")
FIT = ("workbench", "leather_bench", "loom", "fletching_bench", "drying_rack", "alchemist_table", "enchanter_table",
       "scribe_table", "oven", "spinning_wheel", "smelter")
CELLS = {"smelter": [2, 2]}
BACK = {"smelter": 0.3}  # (cells: art smaller than its footprint slides back onto the wall instead of standing centred)  # (the smelter's art was installed as one cell; it stands on the piece's 2 x 2)
ALONG = {"N": (-1, 0), "E": (0, -1), "S": (1, 0), "W": (0, 1)}
FRONT = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
FIT_INSET = 3
DEEP = ("spinning_wheel",)  # (the art is 1 along the wall and 2 deep: the wheel at the wall, its stool in front; installed as [2, 1])
NEXT = {"E": "S", "S": "W", "W": "N", "N": "E"}
# Where the stool of a seat_in_art piece stands, in map cells from the centre of the cell in front of the piece
# (measured on the art; the seated hero is drawn there: Hero.piece_stand, owner 2026-12-08).
STOOL = {"spinning_wheel": {"S": [-0.1, 0.34], "E": [0.27, -0.12], "N": [-0.16, -0.57], "W": [-0.59, -0.14]}}
SIT_HIPS = 0.43  # (cells: the sit pose's hips are this far ahead of his feet, toward the piece he faces: drawn back by it)
STOOL_DROP = 0.31  # (cells down the screen, u and v alike: the stool's seat is about 10 px lower than a chair's)
SEAT = {t: {f: [round(st[0] + FRONT[f][0] * SIT_HIPS + STOOL_DROP, 2), round(st[1] + FRONT[f][1] * SIT_HIPS + STOOL_DROP, 2)]
            for f, st in by.items()} for t, by in STOOL.items()}


def fit_anchor(e, f):
    x, y, w, h = e["rect"]
    a = Image.open(DST + e["page"]).convert("RGBA").crop((x, y, x + w, y + h)).split()[3].point(lambda q: 255 if q > 128 else 0)
    bb = a.getbbox()
    ca, cd = e["cells"]
    k = 32 * float(e.get("scale", 4.0))  # sheet px per half a cell across (a cell is 2k wide, k tall)
    cells = [(ALONG[f][0] * i - FRONT[f][0] * j, ALONG[f][1] * i - FRONT[f][1] * j) for i in range(ca) for j in range(cd)]
    xs = [(u - v) * k for u, v in cells]
    ys = [(u + v) * k / 2 for u, v in cells]
    cx = (min(xs) + max(xs)) / 2
    by = max(ys) + k / 2
    return [round((bb[0] + bb[2]) / 2 - cx), round(bb[3] - 1 + FIT_INSET - by)]


def main():
    F = json.load(open(DST + "furniture.json"))
    G = json.load(open(DST + "furniture_glow.json"))
    fp, gp = F["pieces"], G["pieces"]
    for tag in ROT1:
        old = {f: fp.get("%s_%s" % (tag, f)) for f in "NESW"}
        if any(v is None or v.get("fixed") for v in old.values()):
            continue
        for f, v in old.items():
            v["facing"] = NEXT[f]
            fp["%s_%s" % (tag, NEXT[f])] = v
        oldg = {f: gp.get("%s_%s_glow" % (tag, f)) for f in "NESW"}
        for f, v in oldg.items():
            if v is not None:
                gp.pop("%s_%s_glow" % (tag, f))
        for f, v in oldg.items():
            if v is not None:
                v["facing"] = NEXT[f]
                v["of"] = "%s_%s" % (tag, NEXT[f])
                gp["%s_%s_glow" % (tag, NEXT[f])] = v
    for tag in FIT:
        for f in "NESW":
            id_ = "%s_%s" % (tag, f)
            e = fp.get(id_)
            if e is None or e.get("fixed"):
                continue
            if tag in CELLS:
                e["cells"] = CELLS[tag]
            elif e.get("cells") != [2, 1]:
                continue
            if tag in DEEP:
                e["cells"] = [1, 2]
            na = fit_anchor(e, f)
            if tag in DEEP:
                # Its footprint is the wheel's cell only; the stool is drawn over the cell in front, where the spinner
                # sits (seat_in_art in data/settlement/furniture.json): anchor on the back cell, drawn unscaled.
                k = 32 * float(e.get("scale", 4.0))
                u, v = -FRONT[f][0], -FRONT[f][1]
                na = [round(na[0] + (u - v) * k), round(na[1] + (u + v) * k / 2)]
                e["cells"] = [1, 1]
            if tag in BACK:
                k = 32 * float(e.get("scale", 4.0))
                u, v = -FRONT[f][0] * BACK[tag], -FRONT[f][1] * BACK[tag]
                na = [round(na[0] - (u - v) * k), round(na[1] - (u + v) * k / 2)]
            d = (na[0] - e["anchor"][0], na[1] - e["anchor"][1])
            e["anchor"] = na
            g = gp.get(id_ + "_glow")
            if g is not None:
                g["anchor"] = [g["anchor"][0] + d[0], g["anchor"][1] + d[1]]
            print("%-20s anchor moved %+d, %+d" % (id_, d[0], d[1]))
    for tag, by in SEAT.items():
        for f, st in by.items():
            if "%s_%s" % (tag, f) in fp:
                fp["%s_%s" % (tag, f)]["seat"] = st
                fp["%s_%s" % (tag, f)]["seat_floor"] = STOOL[tag][f]  # (where his shadow goes: the stool's feet)
    for tag in set(ROT1) | set(FIT):
        for f in "NESW":
            if "%s_%s" % (tag, f) in fp:
                fp["%s_%s" % (tag, f)]["fixed"] = True
    json.dump(F, open(DST + "furniture.json", "w"))
    json.dump(G, open(DST + "furniture_glow.json", "w"))
    print("ok")


main()
