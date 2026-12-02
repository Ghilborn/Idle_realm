"""Tier 1 v2 visual mock-up renderer & grungy rotting swamp cave montage for `kit3_bog_dungeon.py`.

Renders all 8 A 2.0 grungy rotting swamp cave props (`KIT_ART_SCALE=2`, 14 samples + OIDN, exact
Kit v3 voxel pitch GV=1/66u, VZ=1/78.3837u, `common.lights()`) into
`build/mockups/swamp_dungeon/work_cave_v2/`, plus Cycles glow passes for the 3 lit pieces, and
composes ONE approval montage at:
  `build/mockups/swamp_dungeon/bog_cave_tier1_v2_montage.png`
with:
  - Top half: labeled 1:1 game-scale lineup of all 8 grungy rotting props on dark charcoal-umber.
  - Bottom half: 1:1 phone-pixel in-context grungy rotting wet cave floor preview heavily graded
    toward `reference_art/dungeons/swamp_cave_reference.jpg` (dark wet charcoal-brown mud/stone,
    murky stagnant olive-black sludge water with yellow-olive scum & faint mist, muted dead
    olive-ochre rot fringes — ZERO bright clean emerald green!), sooty wet rock walls with slime
    drips, a framed reference inset for direct palette verification, and stark pale bone-white
    cursed fire lighting.

Usage:
  $env:KIT_ART_SCALE="2"
  A:\Tools\blender\blender.exe -b --python A:\IdleRealm_swamp_dungeon\tools\blender\render_tier1_bog_props.py
"""
import json
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.append(HERE)

import common as C  # noqa: E402
import kit3_pieces as P  # noqa: E402
import kit3_bog_dungeon as BD  # noqa: E402

WORK_DIR = os.path.join(ROOT, "build", "mockups", "swamp_dungeon", "work_cave_v2")
OUT_MONTAGE = os.path.join(ROOT, "build", "mockups", "swamp_dungeon", "bog_cave_tier1_v2_montage.png")
REF_IMG_PATH = os.path.join(ROOT, "reference_art", "dungeons", "swamp_cave_reference.jpg")
ASSETS_DIR = os.path.join(ROOT, "assets", "rendered")

SAMPLES = 14
GLOW_SAMPLES = 14
S2 = P.S2                               # 2.0
PX = 64.0 / math.sqrt(2.0) * S2         # sheet px per world unit (90.5097)
ROT = mathutils.Euler((math.pi / 2.0 - C.ELEVATION, 0.0, math.radians(45.0)), "XYZ")
MARGIN = 6
GLOW_PAD = 90
WISP_COLOR = (0.88, 0.94, 0.98)         # stark ghostly bone-white cursed flame light
FUNGI_GLOW_COLOR = (0.78, 0.56, 0.40)   # dim sickly bruised-ochre spore light


def proj(x, y, z):
    """World -> A 2.0 sheet px offset from origin (right, down)."""
    return P.RX * (x + y), -(P.RY * (y - x) + P.RZ * z)


def corners(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def win_of(pts):
    xs, ys = zip(*[proj(*p) for p in pts])
    x0, y0 = int(math.floor(min(xs))) - MARGIN, int(math.floor(min(ys))) - MARGIN
    x1, y1 = int(math.ceil(max(xs))) + MARGIN, int(math.ceil(max(ys))) + MARGIN
    return [x0, y0, x1 - x0, y1 - y0]


def trim(img, win, thr=0.004, pad=2):
    a = img[..., 3]
    ys, xs = np.nonzero(a > thr)
    if len(xs) == 0:
        return None
    x0, x1 = max(0, int(xs.min()) - pad), min(img.shape[1], int(xs.max()) + 1 + pad)
    y0, y1 = max(0, int(ys.min()) - pad), min(img.shape[0], int(ys.max()) + 1 + pad)
    return img[y0:y1, x0:x1].copy(), (-win[0] - x0, -win[1] - y0)


def resize_rgba_box(img, target_w, target_h):
    """Clean area-averaged resize of an RGBA float32 array without PIL dependency."""
    sh, sw = img.shape[:2]
    ys = np.linspace(0, sh, target_h + 1)
    xs = np.linspace(0, sw, target_w + 1)
    out = np.zeros((target_h, target_w, img.shape[2]), dtype=np.float32)
    for j in range(target_h):
        y0, y1 = int(ys[j]), max(int(ys[j]) + 1, int(ys[j + 1]))
        strip = img[y0:y1].mean(axis=0)
        for i in range(target_w):
            x0, x1 = int(xs[i]), max(int(xs[i]) + 1, int(xs[i + 1]))
            out[j, i] = strip[x0:x1].mean(axis=0)
    return out


# --------------------------------------------------------------------------------------------------------------
# Blender scene & Kit v3 shader setup
# --------------------------------------------------------------------------------------------------------------
SH = {}
RIG = {}


def _make_shaders():
    # Solid wet grungy cave material (Kit v3 Principled BSDF with subtle damp sheen)
    m = bpy.data.materials.new("bog_solid")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.74
    b.inputs["Specular IOR Level"].default_value = 0.34
    SH["solid"] = m

    for nm, strength in (("glow_day", 0.22), ("glow_on", 2.0), ("glow_dim", 0.65)):
        m = bpy.data.materials.new(nm)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Col"
        nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Roughness"].default_value = 0.40
        b.inputs["Emission Strength"].default_value = strength
        SH[nm] = m


def setup_scene():
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 3
    scene.render.filter_size = 0.65
    scene.render.use_persistent_data = False
    _make_shaders()

    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.clip_start, cd.clip_end = 0.1, 300.0
    cam = bpy.data.objects.new("Cam", cd)
    cam.rotation_euler = ROT
    cam.location = ROT.to_matrix() @ mathutils.Vector((0.0, 0.0, 100.0))
    scene.collection.objects.link(cam)
    scene.camera = cam
    bpy.context.view_layer.update()

    # Standard IdleRealm upper-left key + cool fill lights
    C.lights(strength=3.0, warm=True)
    RIG["lights"] = [o for o in scene.collection.objects if o.type == "LIGHT"]

    # Invisible dark damp bounce plane for day pass + dark cave-floor catcher for glow spill pass
    for nm, rgb, cam_vis in (("bounce", (0.12, 0.11, 0.09), False), ("ground", (0.24, 0.23, 0.20), True)):
        bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
        gp = bpy.context.active_object
        gp.name = nm
        gm = bpy.data.materials.new(nm)
        gm.use_nodes = True
        bb = gm.node_tree.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = rgb + (1.0,)
        bb.inputs["Roughness"].default_value = 0.85
        gp.data.materials.append(gm)
        gp.visible_camera = cam_vis
        RIG[nm] = gp
    RIG["ground"].hide_render = True
    return scene


def set_window(scene, win):
    x0, y0, w, h = win
    big = max(w, h)
    scene.render.resolution_x, scene.render.resolution_y = w, h
    cd = scene.camera.data
    cd.ortho_scale = big / PX
    cd.shift_x = (x0 + w / 2.0) / big
    cd.shift_y = -(y0 + h / 2.0) / big


def build_meshes(F):
    objs = []
    nf = 0
    for (lab, cls), (q, alb, _em) in P.faces(F).items():
        n = len(q)
        nf += n
        mesh = bpy.data.meshes.new(f"bog_{lab}_{cls}")
        mesh.vertices.add(4 * n)
        mesh.vertices.foreach_set("co", q.reshape(-1))
        mesh.loops.add(4 * n)
        mesh.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
        mesh.polygons.add(n)
        mesh.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * 4)
        mesh.update()
        one = np.ones((n, 1), np.float32)
        at = mesh.attributes.new("Col", "FLOAT_COLOR", "FACE")
        at.data.foreach_set("color", np.concatenate([alb, one], 1).reshape(-1))
        is_glow = cls >= P.CLS_GLOW
        mesh.materials.append(SH["glow_day"] if is_glow else SH["solid"])
        ob = bpy.data.objects.new(mesh.name, mesh)
        ob["glow"] = bool(is_glow)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs, nf


def clear_objs(objs, lamps=()):
    for ob in objs:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    for lo in lamps:
        ld = lo.data
        bpy.data.objects.remove(lo)
        bpy.data.lights.remove(ld)


def spill_fade(win0, win, pad):
    h, w = win[3], win[2]
    X = np.arange(w)[None, :] + win[0] + 0.5
    Y = np.arange(h)[:, None] + win[1] + 0.5
    x0, y0, ww, hh = win0
    dx = np.maximum(np.maximum(x0 - X, X - (x0 + ww)), 0.0)
    dy = np.maximum(np.maximum(y0 - Y, Y - (y0 + hh)), 0.0)
    t = np.clip((np.hypot(dx, dy) - 0.15 * pad) / (0.80 * pad), 0.0, 1.0)
    return (1.0 - t * t * (3.0 - 2.0 * t)).astype(np.float32)


def render_all(scene):
    os.makedirs(WORK_DIR, exist_ok=True)
    results = {}
    t_all = time.time()
    bg = scene.world.node_tree.nodes["Background"]

    for pid, fn, meta in BD.pieces("bog_dungeon"):
        tp = time.time()
        S = fn()
        occ_voxels = int(S.occ.sum())
        F = P.Field([(1, S, 0.0, 0.0, 0.0)])
        lo, hi = F.bounds([1])
        win = win_of(corners(lo, hi))
        objs, nf = build_meshes(F)

        # ---- Day pass ----
        for lo_l in RIG["lights"]:
            lo_l.hide_render = False
        bg.inputs["Color"].default_value = (0.48, 0.50, 0.52, 1.0)
        bg.inputs["Strength"].default_value = 0.55
        RIG["bounce"].hide_render = False
        RIG["ground"].hide_render = True
        for ob in objs:
            if ob["glow"]:
                ob.data.materials[0] = SH["glow_day"]
        scene.cycles.samples = SAMPLES
        scene.cycles.seed = abs(hash(pid)) % 997
        set_window(scene, win)
        day_raw_path = os.path.join(WORK_DIR, f"_{pid}_raw.png")
        C.render(day_raw_path)
        day_raw = C.load_rgba(day_raw_path)
        day_img, day_anc = trim(day_raw, win)
        day_path = os.path.join(WORK_DIR, f"{pid}.png")
        C.save_rgba(day_img, day_path)

        # ---- Fast glow pass for lit pieces ----
        glow_img, glow_anc = None, None
        has_glow = (F.cls >= P.CLS_GLOW).any()
        if has_glow:
            lamps = []
            is_fungi = ("fungi" in pid)
            boost = 0.35 if is_fungi else (2.5 if "brazier" in pid else 1.85)
            l_col = FUNGI_GLOW_COLOR if is_fungi else WISP_COLOR
            for (gx, gy, gz, w) in F.glow_points(1, cell=0.45):
                ld = bpy.data.lights.new("Wisp", "POINT")
                ld.color = l_col
                ld.energy = min(34.0, w * boost)
                ld.shadow_soft_size = 0.08
                lo_p = bpy.data.objects.new("Wisp", ld)
                lo_p.location = (gx, gy, gz + 0.04)
                bpy.context.scene.collection.objects.link(lo_p)
                lamps.append(lo_p)

            for lo_l in RIG["lights"]:
                lo_l.hide_render = True
            bg.inputs["Strength"].default_value = 0.0
            RIG["bounce"].hide_render = True
            RIG["ground"].hide_render = False
            g_mat = SH["glow_dim"] if is_fungi else SH["glow_on"]
            for ob in objs:
                if ob["glow"]:
                    ob.data.materials[0] = g_mat
            gwin = [win[0] - GLOW_PAD, win[1] - GLOW_PAD, win[2] + 2 * GLOW_PAD, win[3] + 2 * GLOW_PAD]
            set_window(scene, gwin)
            scene.cycles.samples = GLOW_SAMPLES
            glow_raw_path = os.path.join(WORK_DIR, f"_{pid}_glow_raw.png")
            C.render(glow_raw_path)
            glow_raw = C.load_rgba(glow_raw_path)
            clear_objs([], lamps)

            g_rgb = np.clip(glow_raw[..., :3] * glow_raw[..., 3:4], 0.0, 1.0)
            fade = spill_fade(win, gwin, GLOW_PAD)
            ga = g_rgb.max(-1) * fade
            ga = np.where(ga < 3.0 / 255.0, 0.0, ga)
            grgb_norm = g_rgb / np.maximum(g_rgb.max(-1, keepdims=True), 1e-6)
            g_rgba = np.concatenate([np.clip(grgb_norm, 0.0, 1.0), ga[..., None]], axis=-1).astype(np.float32)
            tr = trim(g_rgba, gwin, thr=2.0 / 255.0)
            if tr is not None:
                glow_img, glow_anc = tr
                C.save_rgba(glow_img, os.path.join(WORK_DIR, f"{pid}_glow.png"))
            if os.path.exists(glow_raw_path):
                os.remove(glow_raw_path)

        clear_objs(objs)
        if os.path.exists(day_raw_path):
            os.remove(day_raw_path)

        dt = time.time() - tp
        results[pid] = {
            "img": day_img,
            "anchor": day_anc,
            "glow": glow_img,
            "glow_anchor": glow_anc,
            "vox_dims": list(S.n),
            "vox_occ": occ_voxels,
            "faces": nf,
            "px": [day_img.shape[1], day_img.shape[0]],
            "glow_px": [glow_img.shape[1], glow_img.shape[0]] if glow_img is not None else None,
            "time_s": round(dt, 2),
            "meta": meta,
        }
        print(f"saved {pid}: {day_img.shape[1]}x{day_img.shape[0]} px, vox={S.n} ({occ_voxels} occ), "
              f"glow={results[pid]['glow_px']}, Time {dt:.1f}s", flush=True)

    # Estimate Tier 3 packed sheet PNG size (base + glow + shadow sprites)
    day_area = sum(v["px"][0] * v["px"][1] for v in results.values())
    glow_area = sum((v["glow_px"][0] * v["glow_px"][1]) for v in results.values() if v["glow_px"])
    shadow_area = sum(int(v["px"][0] * v["px"][1] * 0.45) for v in results.values()
                      if v["meta"].get("shadow", True))
    total_area = day_area + glow_area + shadow_area
    # Kit v3 packed RGBA PNGs typically average ~0.75-0.95 bytes/px after palette/deflate + packing waste (~1.25x)
    est_kb = int(round(total_area * 1.25 * 0.85 / 1024.0))

    summary = {k: {kk: vv for kk, vv in v.items() if kk not in ("img", "glow")} for k, v in results.items()}
    summary["_total_render_s"] = round(time.time() - t_all, 2)
    summary["_est_tier3_sheet_kb"] = est_kb
    summary["_area_px"] = {"day": day_area, "glow": glow_area, "shadow": shadow_area}
    with open(os.path.join(WORK_DIR, "tier1_stats.json"), "w") as fh:
        json.dump(summary, fh, indent=2)
    print(f"Time total render: {time.time() - t_all:.1f}s | est Tier 3 sheet ~{est_kb} KB", flush=True)
    return results


# --------------------------------------------------------------------------------------------------------------
# Minimal crisp 5x7 bitmap font for montage labels
# --------------------------------------------------------------------------------------------------------------
_FONT5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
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
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(canvas, text, cx, y, color=(0.82, 0.80, 0.72), scale=1, align="center"):
    text = text.upper()
    cw = 6 * scale
    tw = len(text) * cw - scale
    x0 = int(cx - tw // 2) if align == "center" else int(cx)
    H, W = canvas.shape[:2]
    for ci, ch in enumerate(text):
        rows = _FONT5X7.get(ch, _FONT5X7[" "])
        bx = x0 + ci * cw
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0, py0 = bx + rx * scale, y + ry * scale
                    px1, py1 = px0 + scale, py0 + scale
                    if px1 > 0 and py1 > 0 and px0 < W and py0 < H:
                        canvas[max(0, py0):min(H, py1), max(0, px0):min(W, px1), :3] = color


def blit_alpha(dst, src, x, y, tint=None):
    """Alpha-composite src (h, w, 4) onto dst at top-left (x, y) with optional RGB multiply tint."""
    H, W = dst.shape[:2]
    sh, sw = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + sw), min(H, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    sx0, sy0 = x0 - x, y0 - y
    patch = src[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
    a = patch[..., 3:4]
    rgb = patch[..., :3] * (np.asarray(tint, np.float32) if tint is not None else 1.0)
    dst[y0:y1, x0:x1, :3] = rgb * a + dst[y0:y1, x0:x1, :3] * (1.0 - a)


def blit_add(dst, src, x, y, strength=1.0):
    """Additive-composite glow sprite (rgb * a * strength) onto dst."""
    H, W = dst.shape[:2]
    sh, sw = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + sw), min(H, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    sx0, sy0 = x0 - x, y0 - y
    patch = src[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
    add = patch[..., :3] * patch[..., 3:4] * strength
    dst[y0:y1, x0:x1, :3] = np.clip(dst[y0:y1, x0:x1, :3] + add, 0.0, 1.0)


def draw_ellipse_shadow(dst, cx, cy, rx, ry, alpha=0.58):
    """Soft elliptical contact shadow on the cave floor."""
    H, W = dst.shape[:2]
    x0, x1 = max(0, int(cx - rx - 2)), min(W, int(cx + rx + 3))
    y0, y1 = max(0, int(cy - ry - 2)), min(H, int(cy + ry + 3))
    if x1 <= x0 or y1 <= y0:
        return
    Y, X = np.mgrid[y0:y1, x0:x1]
    r = np.hypot((X - cx) / max(rx, 1.0), (Y - cy) / max(ry, 1.0))
    sh = np.clip(1.0 - r * r, 0.0, 1.0) ** 1.35 * alpha
    dst[y0:y1, x0:x1, :3] *= (1.0 - sh[..., None])


def draw_radial_halo(dst, cx, cy, radius, rgb=(0.86, 0.93, 0.98), strength=0.30):
    """Soft additive radial cave-light halo around glowing props or eerie mire mist."""
    H, W = dst.shape[:2]
    x0, x1 = max(0, int(cx - radius)), min(W, int(cx + radius + 1))
    y0, y1 = max(0, int(cy - radius)), min(H, int(cy + radius + 1))
    if x1 <= x0 or y1 <= y0:
        return
    Y, X = np.mgrid[y0:y1, x0:x1]
    r = np.hypot((X - cx) / radius, (Y - cy) / (radius * 0.68))
    g = np.clip(1.0 - r, 0.0, 1.0) ** 2.0 * strength
    dst[y0:y1, x0:x1, :3] = np.clip(dst[y0:y1, x0:x1, :3] + g[..., None] * np.asarray(rgb, np.float32), 0.0, 1.0)


# --------------------------------------------------------------------------------------------------------------
# Grungy Rotting Wet Cave Floor Color-Grading (mirrors what Godot's cave floor shader/tinting should do!)
# --------------------------------------------------------------------------------------------------------------
def grade_grunge_tile(tile, mode, seed=0):
    """Desaturate, darken, and grunge-grade a real game tile into rotting dark cave mud / stagnant
    olive-black mire / dead olive-ochre slime fringe / wet sooty charcoal rock (ZERO bright green!)."""
    out = tile.copy()
    rgb = out[..., :3]
    a = out[..., 3]
    H, W = rgb.shape[:2]
    Y, X = np.mgrid[0:H, 0:W]

    # Luminance & heavy desaturation (kills bright emerald greens cleanly!)
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[..., None]

    # Smooth multi-frequency organic grunge blotchiness (breaks up clean tile uniformity)
    n1 = 0.5 + 0.5 * np.sin(X * 0.09 + seed * 1.7 + np.cos(Y * 0.08 - seed) * 1.5)
    n2 = 0.5 + 0.5 * np.cos(X * 0.21 - Y * 0.17 + seed * 2.3)
    grime = 0.72 + 0.40 * (0.65 * n1 + 0.35 * n2)

    if mode == "mud":
        # Dark wet charcoal-brown mud & crumbling damp stone
        desat = rgb * 0.30 + lum * 0.70
        graded = np.power(np.clip(desat, 0.0, 1.0), 1.18) * np.array([0.32, 0.26, 0.20], np.float32)
        graded *= grime[..., None]
        # Occasional slick dark wet mud puddles
        wet = np.clip((n1 - 0.68) * 3.0, 0.0, 1.0)[..., None]
        graded = graded * (1.0 - 0.35 * wet) + np.array([0.07, 0.08, 0.06], np.float32) * wet
    elif mode == "water":
        # Murky stagnant dark greenish-black mire water (crush bright bright-cyan/pale highlights!)
        desat = rgb * 0.25 + lum * 0.75
        # Soft-compress high tile luminance so the bright diagonal water highlight becomes deep dark mire
        comp = np.power(np.clip(desat, 0.0, 1.0), 1.55)
        graded = comp * np.array([0.14, 0.19, 0.13], np.float32) + np.array([0.028, 0.038, 0.026], np.float32)
        swirl = 0.5 + 0.5 * np.sin(X * 0.08 + Y * 0.06 + seed * 1.9 + np.cos(Y * 0.11 - X * 0.05 + seed) * 1.8)
        scum = np.clip((swirl - 0.62) * 2.5, 0.0, 1.0)[..., None] * (0.45 + 0.55 * n2[..., None])
        graded = graded * (1.0 - 0.48 * scum) + np.array([0.19, 0.21, 0.09], np.float32) * scum
    elif mode == "rot_moss":
        # Muted sickly rotting olive-ochre / dead-bile slime fringe (ZERO bright emerald green!)
        desat = rgb * 0.20 + lum * 0.80
        graded = np.power(np.clip(desat, 0.0, 1.0), 1.18) * np.array([0.34, 0.32, 0.15], np.float32)
        graded *= grime[..., None]
        mud_break = np.clip((0.48 - n1) * 2.4, 0.0, 1.0)[..., None]
        graded = graded * (1.0 - 0.55 * mud_break) + np.array([0.08, 0.065, 0.048], np.float32) * mud_break
    elif mode == "rock":
        # Dark wet sooty charcoal-brown cave cliff rock with subtle organic mottled slime crust (NO banding!)
        desat = rgb * 0.18 + lum * 0.82
        graded = np.power(np.clip(desat, 0.0, 1.0), 1.18) * np.array([0.34, 0.28, 0.22], np.float32)
        # Organic multi-octave mottled rock dampness (non-periodic voxel-like grit)
        gx_c = np.floor(X / 4.0)
        gy_c = np.floor(Y / 4.0)
        h_f = np.sin(gx_c * 12.9898 + gy_c * 78.233 + seed * 37.7) * 43758.5453
        h_f = h_f - np.floor(h_f)
        gx_b = np.floor(X / 10.0)
        gy_b = np.floor(Y / 10.0)
        h_b = np.sin(gx_b * 39.346 + gy_b * 11.135 + seed * 19.3) * 24634.6345
        h_b = h_b - np.floor(h_b)
        mottle = 0.65 * h_b + 0.35 * h_f
        graded *= (0.76 + 0.36 * mottle[..., None])
        # Subtle irregular sickly olive-ochre slime crust clinging to upper lit ledges only
        if (a > 0.1).any():
            ys_vis = np.nonzero(a > 0.1)[0]
            y_top, y_bot = int(ys_vis.min()), int(ys_vis.max())
            t_v = np.clip((Y - y_top) / max(y_bot - y_top, 1.0), 0.0, 1.0)
            slime_wt = np.clip((0.36 - t_v) * 2.8, 0.0, 1.0) * np.clip((mottle - 0.44) * 2.4, 0.0, 1.0)
            slime_wt *= np.clip((lum[..., 0] - 0.16) * 3.5, 0.0, 1.0) * (a > 0.5)
            slime_col = np.array([0.19, 0.21, 0.09], np.float32)
            graded = graded * (1.0 - 0.52 * slime_wt[..., None]) + slime_col * (0.52 * slime_wt[..., None])
    else:
        graded = rgb * 0.25

    out[..., :3] = np.clip(graded, 0.0, 1.0)
    return out


# --------------------------------------------------------------------------------------------------------------
# Compose Tier 1 v2 Montage (Top: 1:1 standalone lineup; Bottom: 1:1 phone-pixel grungy rotting cave + ref inset)
# --------------------------------------------------------------------------------------------------------------
def compose_montage(results):
    W = 860
    HEADER_H = 30
    ROW1_H = 318
    ROW2_H = 205
    DIV_H = 28
    CAVE_H = 490
    H = HEADER_H + ROW1_H + ROW2_H + DIV_H + CAVE_H

    canvas = np.zeros((H, W, 4), dtype=np.float32)
    canvas[..., :3] = (0.074, 0.068, 0.062)     # dark grungy charcoal-umber card background
    canvas[..., 3] = 1.0

    # Header bar
    canvas[0:HEADER_H, :, :3] = (0.048, 0.044, 0.040)
    canvas[HEADER_H - 1:HEADER_H, :, :3] = (0.24, 0.23, 0.17)
    draw_text(canvas, "BOG CAVE PROPS V2 (GRUNGY ROTTING) - TIER 1 (A 2.0, 1:1 GAME SCALE)",
              W // 2, 11, color=(0.86, 0.84, 0.72), scale=1)

    y_r1_end = HEADER_H + ROW1_H
    canvas[y_r1_end - 1:y_r1_end, 16:W - 16, :3] = (0.17, 0.16, 0.12)

    # Row 1: 4 tall / hero pieces
    row1 = [
        ("bog_cave_entrance",   164),
        ("bog_gibbet_post",     414),
        ("bog_stalagmite_tall", 588),
        ("bog_iron_brazier",    754),
    ]
    base_y1 = y_r1_end - 38
    for pid, cx in row1:
        r = results[pid]
        img, (ax, ay) = r["img"], r["anchor"]
        bottom_off = img.shape[0] - ay
        y_top = base_y1 - img.shape[0] + (10 if pid == "bog_cave_entrance" else 0)
        x_left = cx - ax
        draw_ellipse_shadow(canvas, cx, y_top + ay, min(105, img.shape[1] * 0.38),
                            min(32, max(14, bottom_off * 0.45)), alpha=0.42)
        blit_alpha(canvas, img, x_left, y_top)
        if r["glow"] is not None:
            gax, gay = r["glow_anchor"]
            blit_add(canvas, r["glow"], cx - gax, y_top + ay - gay, strength=0.48)
        draw_text(canvas, pid, cx, y_r1_end - 26, color=(0.84, 0.82, 0.70), scale=1)
        draw_text(canvas, f"{img.shape[1]}X{img.shape[0]} PX", cx, y_r1_end - 14, color=(0.56, 0.55, 0.46), scale=1)

    # Row 2: 4 mid / low pieces
    y_r2_end = y_r1_end + ROW2_H
    row2 = [
        ("bog_broken_cart",   126),
        ("bog_plank_walkway", 344),
        ("bog_rot_fungi",     556),
        ("bog_skull_sludge",  752),
    ]
    base_y2 = y_r2_end - 38
    for pid, cx in row2:
        r = results[pid]
        img, (ax, ay) = r["img"], r["anchor"]
        y_top = base_y2 - img.shape[0]
        x_left = cx - ax
        if pid not in ("bog_skull_sludge", "bog_plank_walkway"):
            draw_ellipse_shadow(canvas, cx, y_top + ay, img.shape[1] * 0.36, 16, alpha=0.38)
        blit_alpha(canvas, img, x_left, y_top)
        if r["glow"] is not None:
            gax, gay = r["glow_anchor"]
            blit_add(canvas, r["glow"], cx - gax, y_top + ay - gay, strength=0.22 if "fungi" in pid else 0.45)
        draw_text(canvas, pid, cx, y_r2_end - 26, color=(0.84, 0.82, 0.70), scale=1)
        draw_text(canvas, f"{img.shape[1]}X{img.shape[0]} PX", cx, y_r2_end - 14, color=(0.56, 0.55, 0.46), scale=1)

    # Divider bar
    y_div = y_r2_end
    canvas[y_div:y_div + DIV_H, :, :3] = (0.048, 0.044, 0.040)
    canvas[y_div:y_div + 1, :, :3] = (0.24, 0.23, 0.17)
    canvas[y_div + DIV_H - 1:y_div + DIV_H, :, :3] = (0.24, 0.23, 0.17)
    draw_text(canvas, "IN-CONTEXT GRUNGY ROTTING CAVE FLOOR (1:1 PHONE PX) + REFERENCE INSET",
              W // 2, y_div + 10, color=(0.86, 0.84, 0.72), scale=1)

    # --- Bottom Half: 1:1 Phone-Pixel Grungy Rotting Wet Swamp Cave Preview ---
    cave = np.zeros((CAVE_H, W, 4), dtype=np.float32)
    cave[..., :3] = (0.018, 0.017, 0.014)   # deep pitch-black underground void
    cave[..., 3] = 1.0

    terr_img = C.load_terrain(os.path.join(ASSETS_DIR, "terrain.png"))
    grass_img = C.load_grass(os.path.join(ASSETS_DIR, "grass.png"))
    kit_img = C.load_rgba(os.path.join(ASSETS_DIR, "layers", "kit.png"))
    kit_meta = json.load(open(os.path.join(ASSETS_DIR, "layers", "kit.json")))["anims"]

    CELL = 128  # A 2.0 tile px
    water_tiles = [terr_img[15 * CELL:16 * CELL, c * CELL:(c + 1) * CELL] for c in range(6)]
    moss_tiles  = [grass_img[0:CELL, c * CELL:(c + 1) * CELL] for c in (28, 29, 30)]
    bog_tiles   = [grass_img[0:CELL, c * CELL:(c + 1) * CELL] for c in (34, 35, 36)]
    mud_tiles   = [grass_img[0:CELL, c * CELL:(c + 1) * CELL] for c in (37, 38, 39)]

    def _rock_sprite(name, seed):
        _pg, rx, ry, rw, rh, ox, oy = kit_meta[name][0][0]
        spr = grade_grunge_tile(kit_img[ry:ry + rh, rx:rx + rw], "rock", seed=seed)
        return spr, (-ox, -oy)

    rocks_tall = [_rock_sprite(f"rock_{i}", 11 + i * 7) for i in range(4)]
    rocks_low  = [_rock_sprite(f"rock_low_{i}", 31 + i * 7) for i in range(4)]

    # Shift cave origin slightly right (+36px) so top-left void neatly frames the reference inset!
    ox0, oy0 = W // 2 + 34, 48

    def cell_xy(gx, gy):
        return int(round(ox0 + (gx - gy) * 64.0)), int(round(oy0 + (gx + gy) * 32.0))

    # 9x9 grungy wet subterranean cave chamber with a murky stagnant sludge channel cutting diagonally!
    #   '.' = underground void
    #   'R' = tall wet sooty charcoal cliff wall with olive slime drips
    #   'r' = low front wet rock rim
    #   'W' = murky stagnant olive-black sludge water channel (with scum + eerie faint mist)
    #   'D' = dark wet charcoal-brown mud & crumbling damp stone
    #   'M' = muted dead olive-ochre rotting slime/moss fringe (ZERO bright green!)
    cave_map = [
        "....RRRR.",
        "..RRDDMWR",
        ".RDMDDDWR",
        ".RDDMWWWR",
        "RDMWWWMMR",
        "RWWWDMDDr",
        ".rWMDMDr.",
        "..rDMDr..",
        "...rrr...",
    ]
    rows_n, cols_n = len(cave_map), len(cave_map[0])

    # 1. Draw heavily grunge-graded floor tiles back-to-front
    water_centers = []
    for s_diag in range(rows_n + cols_n):
        for gy in range(rows_n):
            gx = s_diag - gy
            if not (0 <= gx < cols_n):
                continue
            ch = cave_map[gy][gx]
            if ch == ".":
                continue
            cx, cy = cell_xy(gx, gy)
            h_idx = (gx * 7 + gy * 13 + gx * gy * 3) % 97
            if ch == "W":
                tile = grade_grunge_tile(water_tiles[h_idx % len(water_tiles)], "water", seed=h_idx)
                water_centers.append((cx, cy))
            elif ch == "D":
                tile = grade_grunge_tile(mud_tiles[h_idx % len(mud_tiles)], "mud", seed=h_idx)
            elif ch == "M":
                src_m = moss_tiles[h_idx % len(moss_tiles)] if (h_idx % 2 == 0) else bog_tiles[h_idx % len(bog_tiles)]
                tile = grade_grunge_tile(src_m, "rot_moss", seed=h_idx)
            else:
                tile = grade_grunge_tile(mud_tiles[h_idx % len(mud_tiles)], "mud", seed=h_idx)
                tile[..., :3] *= 0.65
            blit_alpha(cave, tile, cx - 64, cy - 96)

    # Subtle moody floor shadow under cliff edges so rock walls feel deeply rooted in dark mud
    for gy in range(rows_n):
        for gx in range(cols_n):
            if cave_map[gy][gx] in ("R", "r"):
                cx, cy = cell_xy(gx, gy)
                draw_ellipse_shadow(cave, cx, cy + 8, 72, 34, alpha=0.52)

    # Faint eerie greenish-pale swamp cave mist drifting low along the murky stagnant water channel!
    for wcx, wcy in water_centers:
        draw_radial_halo(cave, wcx, wcy - 6, 86, rgb=(0.24, 0.34, 0.24), strength=0.11)

    # 2. Y-sorted rock walls + all 8 new grungy rotting swamp cave props!
    draw_queue = []
    for gy in range(rows_n):
        for gx in range(cols_n):
            ch = cave_map[gy][gx]
            h_idx = (gx * 11 + gy * 5) % 4
            if ch == "R":
                if (gx, gy) in ((4, 0), (5, 0)):
                    continue
                draw_queue.append((gx + gy - 0.10, "rock_tall", gx, gy, h_idx))
            elif ch == "r":
                draw_queue.append((gx + gy + 0.05, "rock_low", gx, gy, h_idx))

    # Arrange all 8 props echoing swamp_cave_reference.jpg:
    # - bog_cave_entrance recessed into the dark wet northern cliff
    # - two chained bog_plank_walkway segments crossing the murky diagonal sludge channel!
    # - bog_gibbet_post looming beside the mire on the right bank
    # - bog_broken_cart half-sunk in sludge/bones on the left bank
    # - bog_iron_brazier casting stark pale-white witch light over mud, bridge & skulls
    # - bog_stalagmite_tall rising behind the eastern water bend
    # - bog_rot_fungi (dark rust-crimson) sprouting on rotting bank edges
    # - bog_skull_sludge half-drowned in the foreground murky bank
    prop_placements = [
        ("bog_cave_entrance",   4.20, 1.30, 1.00),
        ("bog_stalagmite_tall", 6.55, 2.25, 0.92),
        ("bog_broken_cart",     2.25, 3.10, 0.94),
        ("bog_iron_brazier",    4.95, 3.65, 1.00),
        ("bog_plank_walkway",   3.55, 4.10, 0.96),
        ("bog_plank_walkway",   3.55, 5.02, 0.96),
        ("bog_gibbet_post",     6.35, 3.95, 0.98),
        ("bog_rot_fungi",       2.05, 4.90, 0.96),
        ("bog_skull_sludge",    4.90, 5.30, 0.94),
    ]
    for pid, gx, gy, lit_boost in prop_placements:
        bias = -0.35 if pid in ("bog_skull_sludge", "bog_plank_walkway") else 0.0
        draw_queue.append((gx + gy + bias, "prop", gx, gy, (pid, lit_boost)))

    draw_queue.sort(key=lambda it: it[0])

    # Pre-cast soft cave ground shadows for standing props
    for _sk, kind, gx, gy, payload in draw_queue:
        if kind != "prop":
            continue
        pid, _lb = payload
        if pid in ("bog_skull_sludge", "bog_plank_walkway"):
            continue
        cx, cy = cell_xy(gx, gy)
        r = results[pid]
        img = r["img"]
        rx = min(105, img.shape[1] * 0.38)
        ry = min(38, max(16, img.shape[1] * 0.16))
        draw_ellipse_shadow(cave, cx + 6, cy + 4, rx, ry, alpha=0.60)

    # Render Y-sorted rock walls + props
    glow_queue = []
    for _sk, kind, gx, gy, payload in draw_queue:
        cx, cy = cell_xy(gx, gy)
        if kind == "rock_tall":
            spr, (ax, ay) = rocks_tall[payload]
            blit_alpha(cave, spr, cx - ax, cy - ay)
        elif kind == "rock_low":
            spr, (ax, ay) = rocks_low[payload]
            blit_alpha(cave, spr, cx - ax, cy - ay)
        elif kind == "prop":
            pid, lb = payload
            r = results[pid]
            img, (ax, ay) = r["img"], r["anchor"]
            # Grungy dark underground cave ambience (warm-neutral desaturated drop, lit props slightly brighter)
            if r["glow"] is not None and "fungi" not in pid:
                prop_tint = (0.74 * lb, 0.72 * lb, 0.68 * lb)
            else:
                prop_tint = (0.64 * lb, 0.62 * lb, 0.56 * lb)
            blit_alpha(cave, img, cx - ax, cy - ay, tint=prop_tint)
            if r["glow"] is not None:
                glow_queue.append((pid, cx, cy, r["glow"], r["glow_anchor"]))

    # 3. Moody underground cave edge vignette
    Y, X = np.mgrid[0:CAVE_H, 0:W]
    vx = (X - (W * 0.5 + 24.0)) / (W * 0.52)
    vy = (Y - CAVE_H * 0.50) / (CAVE_H * 0.54)
    vig = np.clip(1.0 - 0.58 * np.clip(vx * vx + vy * vy - 0.42, 0.0, 1.0), 0.30, 1.0)
    cave[..., :3] *= vig[..., None]

    # 4. Additive stark pale bone-white cursed fire pools & subtle fungi spore glow
    for pid, cx, cy, gimg, (gax, gay) in glow_queue:
        if pid == "bog_iron_brazier":
            draw_radial_halo(cave, cx, cy - 46, 175, rgb=(0.86, 0.92, 0.96), strength=0.36)
            draw_radial_halo(cave, cx, cy - 4,  125, rgb=(0.76, 0.82, 0.82), strength=0.22)
            blit_add(cave, gimg, cx - gax, cy - gay, strength=0.98)
        elif pid == "bog_cave_entrance":
            draw_radial_halo(cave, cx - 18, cy - 20, 145, rgb=(0.84, 0.90, 0.94), strength=0.26)
            blit_add(cave, gimg, cx - gax, cy - gay, strength=0.86)
        elif pid == "bog_rot_fungi":
            draw_radial_halo(cave, cx, cy - 16, 68, rgb=(0.62, 0.42, 0.30), strength=0.12)
            blit_add(cave, gimg, cx - gax, cy - gay, strength=0.28)

    # 5. Crisp framed reference art inset in top-left dark void corner for instant palette verification
    if os.path.exists(REF_IMG_PATH):
        ref_raw = C.load_rgba(REF_IMG_PATH)
        rw, rh = 216, 122
        ref_small = resize_rgba_box(ref_raw, rw, rh)
        ix, iy = 12, 12
        # Dark frame backing + 1px warm-olive border
        cave[iy - 2:iy + rh + 16, ix - 2:ix + rw + 2, :3] = (0.28, 0.27, 0.19)
        cave[iy - 1:iy + rh + 15, ix - 1:ix + rw + 1, :3] = (0.04, 0.04, 0.03)
        cave[iy:iy + rh, ix:ix + rw, :3] = ref_small[..., :3]
        draw_text(cave, "REF: SWAMP_CAVE_REFERENCE.JPG", ix + rw // 2, iy + rh + 4,
                  color=(0.82, 0.80, 0.66), scale=1)

    y_cave = y_div + DIV_H
    canvas[y_cave:y_cave + CAVE_H, 0:W] = cave

    os.makedirs(os.path.dirname(OUT_MONTAGE), exist_ok=True)
    C.save_rgba(canvas, OUT_MONTAGE)
    print(f"saved montage: {OUT_MONTAGE} ({W}x{H} px)", flush=True)


def main():
    scene = setup_scene()
    results = render_all(scene)
    compose_montage(results)


if __name__ == "__main__":
    main()
