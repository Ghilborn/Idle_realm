"""Tier 1 approval stills & montages for the 13 redesigned A 2.0 voxel weapons/offhands.

Outputs (under build/mockups/weapons_t1/):
  1. tier1_lineup.png     - Studio lineup of all 13 voxel weapons + reference comparison strip
  2. tier1_hero_grid.png  - 2x5 labeled hero loadout grid (2x zoom, incl. Bow+Quiver SE & NE)
                            + 1:1 phone-pixel strip along the bottom

Run:
  blender -b --python tools/blender/weapon_t1_preview.py
"""
import math
import os
import shutil
import sys
import time

import bpy
import mathutils
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(D, "..", ".."))
sys.path[:0] = [D, os.path.join(D, "hero_base")]

import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402
import rig as HR  # noqa: E402
import weapon_models as W  # noqa: E402

OUT_DIR = os.path.join(ROOT, "build", "mockups", "weapons_t1")
REF_IMG = os.path.join(ROOT, "reference_art", "weapons", "weapons_redesign_reference.jpg")
ARTIFACT_DIR = r"C:\Users\Rioht\.gemini\antigravity\brain\14c05907-3077-4c43-9a09-0f90a16ae4e8"

# ---------------------------------------------------------------------------
# Crisp 5x7 pixel bitmap font (zero external dependencies)
# ---------------------------------------------------------------------------

_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img, text, x, y, scale=2, color=(0.94, 0.90, 0.78), center_x=False):
    text = text.upper()
    char_w = 6 * scale
    total_w = len(text) * char_w - scale
    if center_x:
        x = int(x - total_w // 2)
    h, w = img.shape[:2]
    for ci, ch in enumerate(text):
        glyph = _FONT.get(ch, _FONT[" "])
        gx = x + ci * char_w
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    py0 = y + row_i * scale
                    px0 = gx + col_i * scale
                    py1 = min(h, py0 + scale)
                    px1 = min(w, px0 + scale)
                    if py0 >= 0 and px0 >= 0 and py1 > py0 and px1 > px0:
                        img[py0:py1, px0:px1, :3] = color
                        img[py0:py1, px0:px1, 3] = 1.0


def resize_rgba(img, new_h, new_w):
    """Simple crisp bilinear resize for RGBA float images."""
    h, w = img.shape[:2]
    ys = np.linspace(0, h - 1, new_h)
    xs = np.linspace(0, w - 1, new_w)
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, h - 1)
    x1 = np.minimum(x0 + 1, w - 1)
    fy = (ys - y0)[:, None, None]
    fx = (xs - x0)[None, :, None]
    top = img[y0][:, x0] * (1 - fx) + img[y0][:, x1] * fx
    bot = img[y1][:, x0] * (1 - fx) + img[y1][:, x1] * fx
    return (top * (1 - fy) + bot * fy).astype(np.float32)


def zoom_nn(img, factor):
    return np.repeat(np.repeat(img, factor, axis=0), factor, axis=1)


def composite_over(dst, src, y, x):
    h, w = src.shape[:2]
    a = src[..., 3:4]
    dst[y:y + h, x:x + w, :3] = src[..., :3] * a + dst[y:y + h, x:x + w, :3] * (1.0 - a)
    dst[y:y + h, x:x + w, 3] = 1.0


def is_black(px):
    o = px[..., 3] > 0.8
    return o.sum() > 15 and px[..., :3][o].mean() < 0.012


def render_safe(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    px = C.load_rgba(path)
    if is_black(px):
        print(f"retrying black frame on CPU: {path}", flush=True)
        sc = bpy.context.scene
        sc.cycles.device = "CPU"
        sc.cycles.denoising_use_gpu = False
        sc.render.use_persistent_data = False
        sc.render.threads_mode = "FIXED"
        sc.render.threads = max(1, (os.cpu_count() or 4) - 2)
        bpy.ops.render.render(write_still=True)
        px = C.load_rgba(path)
    return px


# ---------------------------------------------------------------------------
# Deliverable 1: Studio Lineup of all 13 redesigned weapons + reference strip
# ---------------------------------------------------------------------------

LINEUP_SPECS = [
    # (id, label, euler_deg (rx, ry, rz), target_height_world)
    ("sword",        "SWORD",        (-90,   0,  78), 1.24),
    ("dagger",       "DAGGER",       (-90,   0,  78), 0.72),
    ("battle_axe",   "BATTLE AXE",   ( 90,   0,  80), 1.24),
    ("spear",        "SPEAR",        (  0,   0,  82), 1.56),
    ("mace",         "MACE",         ( 90,   0,  22), 1.15),
    ("quarterstaff", "Q-STAFF",      (  0,   0,  15), 1.48),
    ("mage_staff",   "MAGE STAFF",   (  0,   0,  18), 1.56),
    ("shield",       "SHIELD",       (  0,   0, 168), 0.88),
    ("bardiche",     "BARDICHE",     (  0,   0, -82), 1.54),
    ("bow",          "BOW",          (  0,   0,  86), 1.44),
    ("quiver",       "QUIVER",       (  0, -14,  10), 0.90),
    ("spell_focus",  "FOCUS",        ( 10,  -8,  28), 0.62),
    ("spellbook",    "SPELLBOOK",    ( 56, -12,  14), 0.54),
]


def render_lineup():
    t0 = time.time()
    C.reset()
    sc = bpy.context.scene
    sc.cycles.samples = 16
    sc.render.resolution_x = 1950
    sc.render.resolution_y = 480

    # Front studio orthographic camera looking along +Y with subtle 6 deg elevation
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.type = "ORTHO"
    spacing = 0.56
    total_w = spacing * len(LINEUP_SPECS) + 0.35
    cam_data.ortho_scale = total_w
    cam_data.clip_start = 0.1
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("StudioCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (0.0, -8.0, 0.85)
    cam.rotation_euler = (math.radians(84), 0.0, 0.0)

    # Studio lighting: warm upper-left key + cool right fill + subtle rim
    key = bpy.data.lights.new("Key", "SUN")
    key.energy = 3.8
    key.angle = math.radians(14)
    key.color = (1.0, 0.95, 0.86)
    ko = bpy.data.objects.new("Key", key)
    ko.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-35))
    sc.collection.objects.link(ko)

    fill = bpy.data.lights.new("Fill", "SUN")
    fill.energy = 0.85
    fill.color = (0.72, 0.82, 1.0)
    fo = bpy.data.objects.new("Fill", fill)
    fo.rotation_euler = (math.radians(60), math.radians(20), math.radians(45))
    sc.collection.objects.link(fo)

    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.55, 0.58, 0.66, 1.0)
    bg.inputs["Strength"].default_value = 0.7

    # Place all 13 models side by side, normalized nicely for studio visibility
    x_start = -0.5 * (len(LINEUP_SPECS) - 1) * spacing
    for idx, (wid, _lbl, rot_deg, tgt_h) in enumerate(LINEUP_SPECS):
        piv = bpy.data.objects.new(f"piv_{wid}", None)
        sc.collection.objects.link(piv)
        if wid == "shield":
            objs = W.build_shield_objects(f"st_{wid}", parent=piv)
        else:
            g = W.GRIDS[wid]()
            objs = g.to_blender(f"st_{wid}", parent=piv)
        piv.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        bpy.context.view_layer.update()
        # Measure world bbox to center & scale cleanly to target studio display height
        pts = []
        for o in objs:
            for c in o.bound_box:
                pts.append(o.matrix_world @ mathutils.Vector(c))
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        zs = [p.z for p in pts]
        cur_h = max(1e-4, max(zs) - min(zs))
        s = tgt_h / cur_h
        # Keep scale within reasonable range so relative proportions still feel true
        piv.scale = (s, s, s)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
        cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
        cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
        cz = 0.5 * (min(p.z for p in pts) + max(p.z for p in pts))
        x_slot = x_start + idx * spacing
        piv.location = (x_slot - cx, -cy, 0.02 - cz)

    raw_path = os.path.join(OUT_DIR, "_raw_lineup.png")
    lineup_px = render_safe(raw_path)

    # Composite final tier1_lineup.png: Reference strip on top + Voxel Lineup + Labels
    W_OUT = lineup_px.shape[1]
    ref_h = 0
    ref_px = None
    if os.path.exists(REF_IMG):
        r0 = C.load_rgba(REF_IMG)
        # Fit reference strip across the first 11 slots (~84% width) cleanly
        ref_w = int(W_OUT * 0.84)
        ref_h = int(r0.shape[0] * ref_w / r0.shape[1])
        ref_px = resize_rgba(r0, ref_h, ref_w)

    header_h = 44
    ref_pad = (ref_h + 44) if ref_px is not None else 0
    label_h = 48
    H_OUT = header_h + ref_pad + lineup_px.shape[0] + label_h

    canvas = np.zeros((H_OUT, W_OUT, 4), dtype=np.float32)
    canvas[..., :3] = (0.11, 0.12, 0.15)  # sleek dark slate matching reference
    canvas[..., 3] = 1.0

    draw_text(canvas, "TIER 1 A 2.0 VOXEL WEAPONS & OFFHANDS (13 ITEMS) VS REFERENCE",
              W_OUT // 2, 14, scale=2, color=(0.95, 0.86, 0.62), center_x=True)

    y_cur = header_h
    if ref_px is not None:
        draw_text(canvas, "REFERENCE ART (11 ITEMS)", 24, y_cur + 6, scale=2, color=(0.72, 0.75, 0.82))
        y_cur += 28
        composite_over(canvas, ref_px, y_cur, 16)
        draw_text(canvas, "+ 2 NEW", 16 + ref_px.shape[1] + 24, y_cur + ref_h // 2 - 22, scale=2, color=(0.82, 0.56, 0.96))
        draw_text(canvas, "FOCUS &", 16 + ref_px.shape[1] + 24, y_cur + ref_h // 2 + 4, scale=2, color=(0.82, 0.56, 0.96))
        draw_text(canvas, "TOME", 16 + ref_px.shape[1] + 24, y_cur + ref_h // 2 + 28, scale=2, color=(0.82, 0.56, 0.96))
        y_cur += ref_h + 16

    # Subtle separator bar
    canvas[y_cur - 4:y_cur - 2, 16:W_OUT - 16, :3] = (0.38, 0.34, 0.25)
    composite_over(canvas, lineup_px, y_cur, 0)

    # Labels centered directly beneath each of the 13 slots
    slot_px = W_OUT / (total_w / spacing)
    # Exact projection of each x_slot onto image X
    for idx, (_wid, lbl, _rot, _th) in enumerate(LINEUP_SPECS):
        x_slot = x_start + idx * spacing
        px_x = int((x_slot / total_w + 0.5) * W_OUT)
        draw_text(canvas, lbl, px_x, y_cur + lineup_px.shape[0] + 14, scale=2, color=(0.94, 0.88, 0.72), center_x=True)

    out_path = os.path.join(OUT_DIR, "tier1_lineup.png")
    C.save_rgba(canvas, out_path)
    print(f"saved {out_path} ({time.time() - t0:.1f}s)", flush=True)
    return out_path


# ---------------------------------------------------------------------------
# Deliverable 2: Hero 2x5 Loadout Grid (2x zoom) + 1:1 Phone-Pixel Strip
# ---------------------------------------------------------------------------

HERO_LOADOUTS = [
    # (key, label, [weapon_ids], row_list)  row 5 = SE, row 3 = NE (back view)
    ("sword_shield",  "SWORD + SHIELD",       ["sword", "shield"],                 [5]),
    ("dual_daggers",  "DUAL DAGGERS (R+L)",   ["dagger", "dagger_offhand"],        [5]),
    ("axe_shield",    "BATTLE AXE + SHIELD",  ["battle_axe", "shield"],            [5]),
    ("mace_shield",   "MACE + SHIELD",        ["mace", "shield"],                  [5]),
    ("spear_2h",      "SPEAR (2H)",           ["spear"],                           [5]),
    ("bardiche_2h",   "BARDICHE (2H)",        ["bardiche"],                        [5]),
    ("qstaff_2h",     "QUARTERSTAFF (2H)",    ["quarterstaff"],                    [5]),
    ("mstaff_2h",     "MAGE STAFF (2H)",      ["mage_staff"],                      [5]),
    ("bow_quiver",    "BOW + QUIVER (SE/NE)", ["bow", "quiver"],                   [5, 3]),
    ("focus_tome",    "FOCUS + SPELLBOOK",    ["spell_focus", "spellbook"],        [5]),
]


def render_hero_grid():
    t0 = time.time()
    R._mats.clear()
    C.reset()
    sc = bpy.context.scene
    sc.cycles.samples = 16
    sc.render.use_persistent_data = True

    # Exact game camera at native ART_SCALE=2.0 (full hero + tall 2H polearms fit cleanly)
    F = 256
    cam = C.camera(F, F, base_from_bottom=44, ss=1)
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)

    # Build hero_base male in clothes + tousled hair
    rig = HR.hero_rig("m")
    HR.body(rig, "m", "clothes", "show")
    HR.hair(rig, "m", "tousled", "show")

    yaws = R.row_yaws(cam)
    stance_fn = H.ANIMS["stance"][1]
    base_objs = set(bpy.data.objects)

    renders = {}  # (key, row) -> 256x256 RGBA float
    for key, _lbl, wids, rows in HERO_LOADOUTS:
        # Spawn weapon meshes for this loadout
        weap_objs = []
        for wid in wids:
            weap_objs.extend(W.WEAPONS[wid](rig, role="show"))

        for row in rows:
            rig.pose(stance_fn(rig.b, 0), yaws[row])
            bpy.context.view_layer.update()
            fpath = os.path.join(OUT_DIR, f"_hero_{key}_r{row}.png")
            renders[(key, row)] = render_safe(fpath)

        # Cleanly remove weapon objects before next loadout
        for o in weap_objs:
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)

    # Crop window around hero in 256x256 frame: [y=4:228, x=28:228] -> 224x200 (extra headroom for towering bardiche!)
    cy0, cy1, cx0, cx1 = 4, 228, 28, 228
    ch, cw = cy1 - cy0, cx1 - cx0  # 216 x 200
    cell_w, cell_h = cw * 2, ch * 2 + 34  # 400 x 466 per cell in 2x5 grid
    pad = 10
    cols, rows_g = 5, 2

    header_h = 46
    grid_w = cols * cell_w + (cols + 1) * pad
    grid_h = rows_g * cell_h + (rows_g + 1) * pad

    # Bottom 1:1 phone-pixel strip (all 11 renders at exact 1:1 sheet pixels)
    strip_items = []
    for key, lbl, _wids, rlist in HERO_LOADOUTS:
        for r in rlist:
            tag = "NE" if r == 3 else lbl.split(" ")[0]
            strip_items.append((renders[(key, r)][cy0:cy1, cx0:cx1], tag))
    strip_h = ch + 56
    H_OUT = header_h + grid_h + strip_h + 12
    W_OUT = grid_w

    canvas = np.zeros((H_OUT, W_OUT, 4), dtype=np.float32)
    canvas[..., :3] = (0.10, 0.11, 0.13)
    canvas[..., 3] = 1.0

    draw_text(canvas, "TIER 1 HERO LOADOUTS (2X ZOOM, EXACT GAME CAMERA) + 1:1 PHONE-PIXEL STRIP",
              W_OUT // 2, 14, scale=2, color=(0.95, 0.86, 0.62), center_x=True)

    # Subtle slate/grass-neutral cell background so dark iron, wood, and bright glow all read clearly
    cell_bg = np.array([0.17, 0.19, 0.18], dtype=np.float32)

    for idx, (key, lbl, _wids, rlist) in enumerate(HERO_LOADOUTS):
        r_idx = idx // cols
        c_idx = idx % cols
        x0 = pad + c_idx * (cell_w + pad)
        y0 = header_h + pad + r_idx * (cell_h + pad)
        canvas[y0:y0 + cell_h, x0:x0 + cell_w, :3] = cell_bg
        # Top label bar inside cell
        canvas[y0:y0 + 30, x0:x0 + cell_w, :3] = (0.12, 0.13, 0.16)
        draw_text(canvas, lbl, x0 + cell_w // 2, y0 + 8, scale=2, color=(0.94, 0.89, 0.74), center_x=True)

        if len(rlist) == 1:
            crop = renders[(key, rlist[0])][cy0:cy1, cx0:cx1]
            z2 = zoom_nn(crop, 2)
            composite_over(canvas, z2, y0 + 32, x0)
        else:
            # Bow + Quiver: show SE (left half) and NE back view (right half) at crisp 2x zoom!
            # Narrower x-crop [64:192] = 128px -> 2x = 256px, overlap slightly or fit 100px each -> 200px each!
            c_se = zoom_nn(renders[(key, 5)][cy0:cy1, 78:178], 2)  # 432 x 200
            c_ne = zoom_nn(renders[(key, 3)][cy0:cy1, 78:178], 2)  # 432 x 200
            composite_over(canvas, c_se, y0 + 32, x0)
            composite_over(canvas, c_ne, y0 + 32, x0 + 200)
            # Divider line + SE / NE micro-tags
            canvas[y0 + 32:y0 + cell_h, x0 + 199:x0 + 201, :3] = (0.32, 0.30, 0.24)
            draw_text(canvas, "SE", x0 + 18, y0 + 40, scale=2, color=(0.82, 0.88, 0.96))
            draw_text(canvas, "NE BACK", x0 + 210, y0 + 40, scale=2, color=(0.96, 0.82, 0.52))

    # Bottom 1:1 phone-pixel strip
    sy0 = header_h + grid_h + 6
    canvas[sy0:sy0 + strip_h, pad:W_OUT - pad, :3] = (0.16, 0.18, 0.16)
    draw_text(canvas, "1:1 PHONE-PIXEL SIZE (REAL IN-GAME SCALE 2.0 AT DEFAULT ZOOM)",
              W_OUT // 2, sy0 + 10, scale=2, color=(0.88, 0.84, 0.72), center_x=True)

    # Space the 11 1:1 sprites evenly across the strip width
    avail_w = W_OUT - 2 * pad
    step_x = avail_w // len(strip_items)
    for i, (crop, tag) in enumerate(strip_items):
        # Crop slightly tighter horizontally [20:180] = 160px so all 11 fit cleanly
        tight = crop[:, 20:180]
        sx = pad + i * step_x + max(0, (step_x - tight.shape[1]) // 2)
        composite_over(canvas, tight, sy0 + 32, sx)

    out_path = os.path.join(OUT_DIR, "tier1_hero_grid.png")
    C.save_rgba(canvas, out_path)
    print(f"saved {out_path} ({time.time() - t0:.1f}s)", flush=True)
    return out_path


def render_shield_check():
    """Fast single-sheet verification for the redesigned Skunk Season shield crest."""
    t0 = time.time()
    # 1. Studio close-up of the shield (380x440)
    C.reset()
    sc = bpy.context.scene
    sc.cycles.samples = 16
    sc.render.resolution_x = 380
    sc.render.resolution_y = 440

    cam_data = bpy.data.cameras.new("ShieldCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 0.72
    cam = bpy.data.objects.new("ShieldCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (0.0, -4.0, -0.015)
    cam.rotation_euler = (math.radians(90), 0.0, 0.0)

    key = bpy.data.lights.new("Key", "SUN")
    key.energy = 3.8
    key.angle = math.radians(14)
    key.color = (1.0, 0.95, 0.86)
    ko = bpy.data.objects.new("Key", key)
    ko.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-35))
    sc.collection.objects.link(ko)

    fill = bpy.data.lights.new("Fill", "SUN")
    fill.energy = 0.95
    fill.color = (0.74, 0.84, 1.0)
    fo = bpy.data.objects.new("Fill", fill)
    fo.rotation_euler = (math.radians(60), math.radians(20), math.radians(45))
    sc.collection.objects.link(fo)

    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.55, 0.58, 0.66, 1.0)
    bg.inputs["Strength"].default_value = 0.75

    W.build_shield_objects("st_shield", rot=(0.0, 0.0, math.radians(176)))
    shield_px = render_safe(os.path.join(OUT_DIR, "_shield_closeup.png"))

    # 2. Hero holding Sword + Shield (SE, exact game camera)
    R._mats.clear()
    C.reset()
    sc = bpy.context.scene
    sc.cycles.samples = 16
    F = 256
    cam = C.camera(F, F, base_from_bottom=44, ss=1)
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)

    rig = HR.hero_rig("m")
    HR.body(rig, "m", "clothes", "show")
    HR.hair(rig, "m", "tousled", "show")
    W.WEAPONS["sword"](rig, role="show")
    W.WEAPONS["shield"](rig, role="show")
    yaws = R.row_yaws(cam)
    rig.pose(H.ANIMS["stance"][1](rig.b, 0), yaws[5])
    bpy.context.view_layer.update()
    hero_raw = render_safe(os.path.join(OUT_DIR, "_shield_hero_se.png"))
    hero_1x = hero_raw[4:228, 28:228]  # 224 x 200
    hero_2x = zoom_nn(hero_1x, 2)      # 448 x 400

    # 3. Build clean masked full skunk + circular tail reference (without text or fishing hook)
    ink_m, _white_m = W._sample_skunk_logo()
    ih, iw = ink_m.shape
    logo_clean = np.ones((ih, iw, 4), dtype=np.float32)
    logo_clean[ink_m, :3] = (0.08, 0.08, 0.10)
    # Fit into 360x360 preserving aspect
    ref_side = 360
    if iw >= ih:
        ref_w, ref_h = ref_side, int(ih * ref_side / iw)
    else:
        ref_h, ref_w = ref_side, int(iw * ref_side / ih)
    ref_px = resize_rgba(logo_clean, ref_h, ref_w)

    # Assemble clean 3-panel verification sheet
    pad = 16
    header_h = 48
    panel_h = 468
    w1, w2, w3, w4 = 400, 400, 412, 224
    W_OUT = pad * 5 + w1 + w2 + w3 + w4
    H_OUT = header_h + panel_h + pad * 2

    canvas = np.zeros((H_OUT, W_OUT, 4), dtype=np.float32)
    canvas[..., :3] = (0.10, 0.11, 0.14)
    canvas[..., 3] = 1.0

    draw_text(canvas, "TIER 1 SHIELD CREST CHECK: SKUNK SEASON LOGO VS VOXEL SHIELD & HERO",
              W_OUT // 2, 16, scale=2, color=(0.95, 0.86, 0.62), center_x=True)

    y0 = header_h + pad
    panels = [
        (pad, w1, "LOGO SKUNK REF", (0.94, 0.94, 0.94)),
        (pad * 2 + w1, w2, "VOXEL SHIELD CLOSE-UP", (0.14, 0.15, 0.19)),
        (pad * 3 + w1 + w2, w3, "HERO SWORD + SHIELD (2X)", (0.17, 0.19, 0.18)),
        (pad * 4 + w1 + w2 + w3, w4, "1:1 PHONE", (0.17, 0.19, 0.18)),
    ]
    for px0, pw, lbl, bgc in panels:
        canvas[y0:y0 + panel_h, px0:px0 + pw, :3] = bgc
        canvas[y0:y0 + 30, px0:px0 + pw, :3] = (0.12, 0.13, 0.16)
        draw_text(canvas, lbl, px0 + pw // 2, y0 + 8, scale=2, color=(0.94, 0.89, 0.74), center_x=True)

    # Panel 1: logo skunk crop centered
    p1x = pad + (w1 - ref_w) // 2
    p1y = y0 + 30 + (panel_h - 30 - ref_h) // 2
    composite_over(canvas, ref_px, p1y, p1x)

    # Panel 2: studio shield close-up
    p2x = pad * 2 + w1 + (w2 - shield_px.shape[1]) // 2
    p2y = y0 + 30 + (panel_h - 30 - shield_px.shape[0]) // 2
    composite_over(canvas, shield_px, p2y, p2x)

    # Panel 3: Hero Sword + Shield at 2x zoom
    p3x = pad * 3 + w1 + w2 + (w3 - hero_2x.shape[1]) // 2
    p3y = y0 + 30 + max(0, (panel_h - 30 - hero_2x.shape[0]) // 2)
    composite_over(canvas, hero_2x[:panel_h - 30], p3y, p3x)

    # Panel 4: Hero Sword + Shield at 1:1 phone-pixel scale
    p4x = pad * 4 + w1 + w2 + w3 + (w4 - hero_1x.shape[1]) // 2
    p4y = y0 + 30 + (panel_h - 30 - hero_1x.shape[0]) // 2
    composite_over(canvas, hero_1x, p4y, p4x)

    out_path = os.path.join(OUT_DIR, "weapons_t1_shield_check.png")
    C.save_rgba(canvas, out_path)
    if os.path.isdir(ARTIFACT_DIR):
        shutil.copy2(out_path, os.path.join(ARTIFACT_DIR, "weapons_t1_shield_check.png"))
        print(f"copied shield check to {ARTIFACT_DIR}", flush=True)
    print(f"saved {out_path} ({time.time() - t0:.1f}s)", flush=True)
    return out_path


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t_all = time.time()
    if "--shield-check" in sys.argv:
        render_shield_check()
        print(f"Total Time: {time.time() - t_all:.1f}s", flush=True)
        return
    p1 = render_lineup()
    p2 = render_hero_grid()
    if os.path.isdir(ARTIFACT_DIR):
        shutil.copy2(p1, os.path.join(ARTIFACT_DIR, "weapons_t1_lineup.png"))
        shutil.copy2(p2, os.path.join(ARTIFACT_DIR, "weapons_t1_hero_grid.png"))
        print(f"copied montages to {ARTIFACT_DIR}", flush=True)
    print(f"Total Time: {time.time() - t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
