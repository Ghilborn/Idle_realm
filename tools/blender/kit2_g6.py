"""Gate G6 (catalogue check before the tier-3 batch): quick low-sample renders, no sheets written.

  blender -b --python tools/blender/kit2_g6.py -- --catalog [--samples=8]
      -> build/mockups/kit2/g6_catalog.png: one piece per family per district (+ a night panel for family M)
  blender -b --python tools/blender/kit2_g6.py -- --fixes --valley=<dir with b_view0.png after>
      -> build/mockups/kit2/g6_fixes.png: G5 fixes before / after (night glow, belfry, gallows, valley crease, swatches)
"""
import json
import os
import sys
import time

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit2_assemble_mockup as AM  # noqa: E402
import kit2_families as FAM  # noqa: E402
import kit2_render as R  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "build", "mockups", "kit2")
BG = (0.36, 0.40, 0.34)

# (family label, sheet, piece ids)
PICKS = []
for _s in FAM.SETS:
    roof = {"wealthy": "hip_y3_near", "civic": "hip_y3_near", "castle": "roof_y3_near"}.get(_s, "roof_y3_near")
    r2 = "barn_roof_x4_mid" if _s == "farm" else "roof_x3_mid"
    PICKS.append((f"A WALLS + B ROOFS: {_s.upper()}", None,
                  [(f"walls_{_s}", i) for i in ("wall_window_L", "wall_plain2_R", "wall_door_open_R", "shop_open_L", "upper_window_R")]
                  + [(f"roofs_{_s}", roof), (f"roofs_{_s}", r2)]))
PICKS += [
    ("N PORCH BALCONY BUTTRESS", None, [("walls_common", "porch_roof_L"), ("walls_common", "balcony_R"),
                                         ("walls_slum", "jetty_posts_L"), ("walls_civic", "buttress_L"), ("walls_castle", "crenel_L")]),
    ("B EXTRAS", None, [("roofs_civic", "belfry"), ("roofs_castle", "tower_cap_2"), ("roofs_common", "chimney2"),
                        ("roofs_wealthy", "roof_y3_dormer"), ("roofs_common", "roof_valley_0")]),
    ("C FLOORS / D STAIRS", "terrain", ["floor_planks_1", "floor_flagstone_1", "floor_checker_1", "floor_cobble_1",
                                         "stairs_wood_mid_S", "stairs_stone_bottom_E", "ladder_L", "trapdoor_open"]),
    ("H HEIGHTS", "terrain", ["cliff_rock_L", "cliff_earth_R", "cliff_retaining_outer", "ramp_cobble_S", "steps_timber_E", "cliff_earth_lip_L"]),
    ("E DOORS / I WALLS", "fort", ["town_gate_L", "castle_portcullis_down_R", "town_gate_leaves_closed_L", "town_wall_outer_loop_L",
                                   "castle_wall_corner", "town_tower_top", "castle_tower_cap"]),
    ("F FURNITURE", "furniture", ["bed_S", "table_E", "forge_S", "bookshelf_W", "throne_S", "loom_E", "anvil", "fire_big_0"]),
    ("G PROPS", "props", ["fountain", "gallows_L", "stall_red_L", "sign_blacksmith_L", "sign_tavern_R", "well", "fence_wattle_L"]),
    ("J DOCKS FARM", "docks_farm", ["windmill", "windmill_sails_0", "barn_door_closed_L", "crane_L", "crop_wheat", "scarecrow"]),
    ("K DRESSING / L GREENERY", None, [("dressing", "log_pile"), ("dressing", "glow_bottles"), ("dressing", "barrels_3"),
                                       ("greenery", "ivy_2_L"), ("greenery", "shrub_3"), ("greenery", "tree_small_2"),
                                       ("greenery", "flower_box_red_R")]),
]
NIGHT = [("walls_common", "wall_window_L"), ("walls_wealthy", "wall_door_open_R"), ("walls_common", "shop_open_L"),
         ("furniture", "forge_S"), ("dressing", "glow_bottles"), ("props", "brazier")]


def builders():
    cache = {}

    def get(sheet, pid):
        if sheet not in cache:
            cache[sheet] = {p[0]: p for p in FAM.CATALOG[sheet]()}
        p = cache[sheet][pid]
        if isinstance(p[1], str):
            p = cache[sheet][p[1][1:]]
        return p
    return get


def on_bg(img):
    a = img[..., 3:4]
    o = np.ones_like(img)
    o[..., :3] = img[..., :3] * a + np.array(BG, np.float32) * (1 - a)
    return o


def render_piece(get, sheet, pid, tmp, samples, night=False):
    _id, build, meta = get(sheet, pid)
    S = build()
    img, ox, oy = R.render_scene(S, tmp, samples)
    if not night:
        return img
    if not (S.occ & S.glow).any():
        print(f"NO GLOW {sheet}/{pid}", flush=True)
        return img
    g, _x, _y = R.render_scene(S, tmp, samples, glow=True, extent_scene=S)
    pools = R.pools_for(pid, meta, S) if (S.occ & S.glow).any() else []
    if pools:  # pool canvas has its own size: re-render day and glow on the pool's canvas so they line up
        pl, px_, py_ = R.render_scene(S, tmp, 1, glow=None, pools=pools)
        img, _a, _b = R.render_scene(S, tmp, samples, pools=pools)
        g, _a, _b = R.render_scene(S, tmp, samples, glow=True, pools=pools)
    else:
        pl = np.zeros_like(img)
    return AM.night(img, g, pl)


def layout(rows, path, W=1600, scale_to=230):
    gap, lab = 10, 18
    built = []
    for title, ims in rows:
        cells, x, cur = [], gap, []
        for name, im in ims:
            im = AM.bbox_crop(im) if im[..., 3].max() > 0.05 else im
            f = min(1.0, scale_to / max(im.shape[:2]))
            if f < 0.999:
                im = AM.resize(im, f)
            im = on_bg(im)
            if im.shape[1] < 96:  # room for the label
                pad = np.ones((im.shape[0], 96, 4), np.float32)
                pad[..., :3] = (0.12, 0.11, 0.10)
                pad[:, :im.shape[1]] = im
                im = pad
            if x + im.shape[1] + gap > W:
                cells.append(cur)
                cur, x = [], gap
            cur.append((name, im))
            x += im.shape[1] + gap
        cells.append(cur)
        for k, c in enumerate(cells):
            built.append((title if k == 0 else "", c))
    hs = [max(i.shape[0] for _n, i in c) + 2 * lab + gap for _t, c in built]
    m = AM.blank(W, sum(hs), (0.12, 0.11, 0.10))
    y = 0
    for (title, c), h in zip(built, hs):
        if title:
            AM.text(m, title, gap, y + 3, 2)
        x = gap
        for name, im in c:
            AM.text(m, name[:24].replace("_", " "), x, y + lab, 1)
            AM.paste(m, im, x, y + 2 * lab)
            x += im.shape[1] + gap
        y += h
    C.save_rgba(m, path)
    return m.shape


def catalog(samples):
    t0 = time.time()
    get = builders()
    tmp = os.path.join(OUT, "_g6_tmp.png")
    rows = []
    for title, sheet, ids in PICKS:
        ims = []
        for it in ids:
            sh, pid = (sheet, it) if isinstance(it, str) else it
            ims.append((pid, render_piece(get, sh, pid, tmp, samples)))
        rows.append((title, ims))
    rows.append(("M GLOW OVERLAYS AT NIGHT", [(pid, render_piece(get, sh, pid, tmp, samples, night=True)) for sh, pid in NIGHT]))
    if os.path.exists(tmp):
        os.remove(tmp)
    shp = layout(rows, os.path.join(OUT, "g6_catalog.png"))
    print(f"saved g6_catalog {shp} Time {time.time() - t0:.0f}s", flush=True)


def fixes(valley_dir):
    ld = lambda p: C.load_rgba(os.path.join(OUT, p))  # noqa: E731
    pre = "g5_prefix/"
    rows = []
    for nm in ("temple", "gate"):
        b = AM.night(ld(pre + f"g5_{nm}.png"), ld(pre + f"g5_{nm}_glow.png"), ld(pre + f"g5_{nm}_pool.png"))
        a = AM.night(ld(f"g5_{nm}.png"), ld(f"g5_{nm}_glow.png"), ld(f"g5_{nm}_pool.png"))
        rows.append((f"NIGHT GLOW {nm.upper()}: BEFORE / AFTER", [("before", b), ("after (amber, capped)", a)]))
    rows.append(("GUILD BELFRY: BEFORE / AFTER", [("before (plain drum)", ld(pre + "g5_guild.png")),
                                                  ("after (framed louvred base)", ld("g5_guild.png"))]))
    rows.append(("MARKET GALLOWS: BEFORE / AFTER", [("before (block)", ld(pre + "g5_market.png")),
                                                    ("after (deck posts steps)", ld("g5_market.png"))]))

    def crop(img, x0, y0, x1, y1):
        c = img[y0:y1, x0:x1]
        return np.repeat(np.repeat(c, 2, 0), 2, 1)
    vb = C.load_rgba(os.path.join(OUT, "g5_after", "b_view0.png"))
    va = C.load_rgba(os.path.join(valley_dir, "b_view0.png"))
    rows.append(("L ROOF VALLEY CREASE 2X: BEFORE / AFTER", [("before (dark specks)", crop(vb, 170, 200, 330, 330)),
                                                             ("after", crop(va, 170, 200, 330, 330))]))
    sw = C.load_rgba(os.path.join(ROOT, "docs", "art", "style_v2_swatches.png"))
    rows.append(("SWATCHES (REGENERATED, ALL SLOTS)", [("style_v2_swatches.png", sw)]))
    rep = json.load(open(os.path.join(valley_dir, "g4_report.json")))
    rows.append((f"SEAM DIFF {rep['differing_beyond_noise']} PX BEYOND NOISE (FLOOR {rep['differing_noise_floor']}): UNCHANGED",
                 [("seam diff", C.load_rgba(os.path.join(valley_dir, "g4_seam_diff.png")))]))
    shp = layout(rows, os.path.join(OUT, "g6_fixes.png"), scale_to=520)
    print(f"saved g6_fixes {shp}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict((a[2:].split("=", 1) + ["1"])[:2] for a in argv if a.startswith("--"))
    if "catalog" in opt:
        catalog(int(opt.get("samples", 8)))
    if "fixes" in opt:
        fixes(opt["valley"])


main()
