"""Install the kit v4 round of the road ground, harbour and kerbs (owner-approved 2026-12-20) into the game's art.

    python3 tools/roads4_install.py <render dir>
<render dir> holds the outputs of
    setts/    tools/blender/roads4_setts.py --job=setts,market,mask_setts   (setts_a_b, market_a_b, settsm<slot>_a_b)
    dirt/     tools/blender/kit4_roads.py --kinds=dirt                      (dirt_<k>, k = the game's variant index)
    harbour/  tools/blender/docks4.py                                       (harbour.png/.json, _glow, _shadow)
    kerb/     tools/kerb4.py                                                (kerb_top.png, kerb_side.png)
Terrain cells (TerrainArt): COBBLE row 10 cols 0-8, ROAD_DIRT row 10 cols 9-17, MARKET_COBBLE row 21 cols 0-8, PAVE_MASKS grade 0
(rows 22+, n = slot index * 9 + a + 3 * b, 20 a row). List index n of COBBLE / ROAD_DIRT / MARKET_COBBLE is torus phase
(n mod 3, (-(n div 3)) mod 3); a mask's index is (a, b) itself (TerrainArt._edged). Grades 1 and 2 of the masks, ROUGH_COBBLE and
TRADE_COBBLE are not drawn by the game and stay as they are.
"""
import os
import shutil
import sys

from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
K = 128
SLOTS = [1, 2, 4, 8, 5, 6, 9, 10, 16, 32, 64, 128]


def main():
    src = os.path.abspath(sys.argv[1])
    tp = os.path.join(ROOT, "assets", "rendered", "terrain.png")
    sheet = Image.open(tp).convert("RGBA")

    def put(path, r, c):
        t = Image.open(path).convert("RGBA")
        assert t.size == (K, K), path
        sheet.paste(t, (c * K, r * K))

    for n in range(9):
        a, b = n % 3, (-(n // 3)) % 3
        put(os.path.join(src, "setts", f"setts_{a}_{b}.png"), 10, n)
        put(os.path.join(src, "dirt", f"dirt_{n}.png"), 10, 9 + n)
        put(os.path.join(src, "setts", f"market_{a}_{b}.png"), 21, n)
    for si, slot in enumerate(SLOTS):
        for b in range(3):
            for a in range(3):
                n = si * 9 + a + 3 * b
                put(os.path.join(src, "setts", f"settsm{slot}_{a}_{b}.png"), 22 + n // 20, n % 20)
    sheet.save(tp)
    b3 = os.path.join(ROOT, "assets", "rendered", "buildings3")
    for f in ("harbour.png", "harbour.json", "harbour_glow.png", "harbour_glow.json", "harbour_shadow.png", "harbour_shadow.json"):
        shutil.copy(os.path.join(src, "harbour", f), os.path.join(b3, f))
    kd = os.path.join(ROOT, "assets", "rendered", "kerb")
    for f in ("kerb_top.png", "kerb_side.png"):
        shutil.copy(os.path.join(src, "kerb", f), os.path.join(kd, f))
    print("installed from", src)


if __name__ == "__main__":
    main()
