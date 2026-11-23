"""Renders game sprite layers for the voxel hero, NPCs and monsters, as trimmed frame
atlases the game stacks at run time (scripts/hero/hero_sprites.gd).

Every frame is cropped to what's drawn and stored with its offset from the anchor (the
point between the feet), so frames can be any size (the fishing cast reaches far) and
empty space costs nothing. Per layer: <name>.png (one or more pages: <name>_1.png...) and
<name>.json:
    {"scale": 2, "pages": [...], "anims": {anim: [[[page, x, y, w, h, ox, oy], ...] per frame] per direction]}}
Directions are the game's sheet rows: w nw n ne e se s sw. Layers other than the body
are rendered with the body (and head) as holdout, so they stack body, head, weapon.
Plate armour pixels are marked with alpha 254 so the game can tint them to the ore.

    blender -b --python tools/blender/render_layers.py -- <out_dir> <work_dir> <layer> [...] [--anims=a,b] [--dirs=5]
"""
import json
import math
import os
import shutil
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import hero_cloth as CL  # noqa: E402
import hero_model as M  # noqa: E402
import npc_model as N  # noqa: E402
import render_characters as R  # noqa: E402
import voxelize as V  # noqa: E402
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hero_base"))
import rig as HR  # noqa: E402

PAGE = 4096
BODY_ANIMS = ["stance", "run", "die", "block", "throw", "slash", "stab", "heavy", "chop", "mine", "bash", "shoot", "fish"]
WALK_ANIMS = ["stance", "run"]


def weapon_anims(w):
    a = ["stance", "run", "die", "block", "throw", H.WEAPON_ANIM.get(w, "slash")]
    return a


def _body(fn):
    def make(rig):
        fn(rig)
        N.reshape(rig)
    return make


# Metal weapons: their metal parts are marked with alpha 253 (and a mask page) so the game
# tints them to the ore they were made from (shaders/ore_tint.gdshader).
METAL_WEAPONS = ("dagger", "shortsword", "longsword", "greatsword", "hatchet", "mace")
WEAPON_METAL = ("blade", "axehead", "edge", "macehead")


def jobs():
    """name -> dict(build, parts=[(fn, role)], anims, weapon (for posing), mask)."""
    J = {}
    hero = M.HERO
    for name, fn in M.BODIES.items():
        J[name] = dict(build=hero, parts=[(fn, "show")], anims=BODY_ANIMS, mask=name == "steel_armor")
    for name, fn in M.HEADS.items():
        J[name] = dict(build=hero, parts=[(M.body_clothes, "hold"), (fn, "show")], anims=BODY_ANIMS)
    for name, fn in R.WEAPONS.items():
        J[name] = dict(build=hero, parts=[(M.body_clothes, "hold"), (M.head_hair, "hold"), (fn, "show")], anims=weapon_anims(name),
                       mask=WEAPON_METAL if name in METAL_WEAPONS else False,
                       weapon=name)
    # Female hero: the same outfits on the female build, three heads, then capes (simulated cloth).
    fem = N.BUILDS["female"]
    for name, fn in M.BODIES.items():
        J["f_" + name] = dict(build=fem, parts=[(fn, "show")], anims=BODY_ANIMS, mask=name == "steel_armor")
    fheads = {"f_head1": N.head_f_long, "f_head2": N.head_f_ponytail, "f_head3": M.head_hood}
    for name, fn in fheads.items():
        J[name] = dict(build=fem, parts=[(M.body_clothes, "hold"), (fn, "show")], anims=BODY_ANIMS)
    for style in CL.STYLES:
        J["cape_" + style] = dict(build=hero, parts=[(M.body_clothes, "hold"), (M.head_hair, "hold")], anims=BODY_ANIMS, cape=style)
        J["f_cape_" + style] = dict(build=fem, parts=[(M.body_clothes, "hold"), (N.head_f_long, "hold")], anims=BODY_ANIMS, cape=style)
    J.update(HR.jobs(BODY_ANIMS))  # the hero: 146-voxel bases, outfits and hair (hero_base/)
    for role in N.ROLES:
        for k in range(4):
            spec = N.npc_spec(role, sum(map(ord, role)) * 10 + k, sex="mf"[k % 2])
            J[f"npc_{role}_{k}"] = dict(npc=spec, anims=WALK_ANIMS)
    return J


def build(job):
    if "npc" in job:
        rig = N.build(job["npc"])
        return rig
    if "vox" in job:
        rig = HR.hero_rig(job["vox"])
        for fn in job["parts"]:
            fn(rig)
        return rig
    rig = R.Rig(job["build"])
    for fn, role in job["parts"]:
        before = set(bpy.data.objects)
        fn(rig)
        for o in set(bpy.data.objects) - before:
            if o.type == "MESH":
                o["role"] = role
    N.reshape(rig)
    return rig


def add_fish_lines(rig, frames):
    """Fishing line + bobber objects in the grip's frame, one per fish frame that shows one."""
    bpy.context.view_layer.update()
    g = rig.j["grip_r"]
    m = g.matrix_world.copy()
    line_mat = R.flat("line", "#e8e4d4")
    out = {}
    for i in range(frames):
        pts = H.fish_line(i)
        if not pts:
            continue
        before = set(bpy.data.objects)
        w = [m @ mathutils.Vector(p) for p in pts]
        for a, b in zip(w, w[1:]):
            C.assign(C.branch(a, b, 0.006, 0.006, line_mat), line_mat)
        C.assign(C.ico(0.035, w[-1], 2), R.flat("bobber", "#c82a22"))
        C.assign(C.ico(0.022, w[-1] + mathutils.Vector((0, 0, 0.03)), 2), R.flat("bobber_w", "#f0ece0"))
        new = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
        bpy.ops.object.select_all(action="DESELECT")
        for o in new:
            o.select_set(True)
        bpy.context.view_layer.objects.active = new[0]
        bpy.ops.object.join()
        line = bpy.context.view_layer.objects.active
        line.parent = g
        line.matrix_parent_inverse = m.inverted()
        line["role"] = "show"
        out[i] = line
    return out


def render_layer(name, job, out_dir, work, dirs):
    R._mats.clear()
    M._mats.clear()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    scene.render.use_persistent_data = "vox" in job  # rigid parts only: no need to rebuild each frame
    big = "fish" in job["anims"] and job.get("weapon") == "fishing_rod"
    F = 512 if big else 256
    cam = C.camera(F, F, base_from_bottom=120 if big else 60, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    M.set_metal(None)
    rig = build(job)
    cape = None
    if job.get("cape"):
        before = set(bpy.data.objects)
        cape = CL.build_cape(rig, job["cape"])
        for o in set(bpy.data.objects) - before:
            if o.type == "MESH":
                o["role"] = "show"
    lines = add_fish_lines(rig, H.ANIMS["fish"][0]) if big else {}
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    V.voxelize([o for o in meshes if not o.get("vox")], 0.0225)
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.is_holdout = o.get("role") == "hold"
    yaws = R.row_yaws(cam)
    sims = {}
    if cape is not None:
        for row in dirs:
            for anim in job["anims"]:
                n, fn = H.ANIMS[anim]

                def pose_frame(i, fn=fn, row=row):
                    rig.pose(fn(rig.b, i), yaws[row])
                    M.drive_robe(rig)
                sims[(anim, row)] = cape.simulate(rig, pose_frame, n, loop=anim in ("stance", "run"), run=anim == "run")
    order = []
    f = 1
    for row in dirs:
        for anim in job["anims"]:
            n, fn = H.ANIMS[anim]
            for i in range(n):
                rig.pose(fn(rig.b, i), yaws[row])
                M.drive_robe(rig)
                if anim in H.TWO_HAND:
                    bpy.context.view_layer.update()
                    target = rig.j["grip_r"].matrix_world @ mathutils.Vector(H.TWO_HAND[anim])
                    H.solve_left_hand(rig, target)
                rig.key(f)
                if cape is not None:
                    cape.apply(rig, sims[(anim, row)][i])
                    cape.key(f)
                for k, o in lines.items():
                    o.hide_render = not (anim == "fish" and k == i)
                    o.keyframe_insert("hide_render", frame=f)
                order.append((row, anim, i, f))
                f += 1
    scene.frame_start, scene.frame_end = 1, f - 1
    d = os.path.join(work, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    scene.render.filepath = os.path.join(d, "f_")
    bpy.ops.render.render(animation=True)
    if job.get("mask"):  # second pass: only the plate shows, everything else held out
        for o in bpy.data.objects:
            if o.type == "MESH":
                keys = job["mask"] if isinstance(job["mask"], tuple) else ("plate", "mail", "sabaton")
                plate = any(m and any(k in m.name for k in keys) for m in o.data.materials)
                o.is_holdout = not plate
        scene.render.filepath = os.path.join(d, "m_")
        bpy.ops.render.render(animation=True)
    anchor = (F // 2, F - (120 if big else 60))
    pack(name, order, d, out_dir, anchor, job.get("mask"), 253 if isinstance(job.get("mask"), tuple) else 254)


def pack(name, order, d, out_dir, anchor, mask, marker=254, cutoff=0.004):
    """Trims every frame and shelf-packs them into PAGE-wide pages."""
    crops = []
    for row, anim, i, f in order:
        px = C.load_rgba(os.path.join(d, f"f_{f:04d}.png"))
        if mask:
            m = C.load_rgba(os.path.join(d, f"m_{f:04d}.png"))[..., 3]
            plate = (m > 0.5) & (px[..., 3] > 0.99)
            px[..., 3] = np.where(plate, marker / 255.0, px[..., 3])
        if cutoff > 0.004:  # faint ground-shadow haze: drop it so the frame trims tight
            px[..., 3] = np.where(px[..., 3] < cutoff, 0.0, px[..., 3])
        a = px[..., 3] > 0.004
        if not a.any():
            crops.append((row, anim, i, None, 0, 0))
            continue
        ys, xs = np.where(a)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crops.append((row, anim, i, px[y0:y1, x0:x1], int(x0 - anchor[0]), int(y0 - anchor[1])))
    pages, x, y, shelf = [[]], 0, 0, 0
    placed = []
    for row, anim, i, img, ox, oy in crops:
        if img is None:
            placed.append((row, anim, i, [0, 0, 0, 0, 0, 0, 0]))
            continue
        h, w = img.shape[:2]
        if x + w + 2 > PAGE:
            x, y, shelf = 0, y + shelf + 2, 0
        if y + h > PAGE:
            pages.append([])
            x, y, shelf = 0, 0, 0
        pages[-1].append((x, y, img))
        placed.append((row, anim, i, [len(pages) - 1, x, y, w, h, ox, oy]))
        x += w + 2
        shelf = max(shelf, h)
    names, masks = [], []
    for k, items in enumerate(pages):
        H_ = max(yy + im.shape[0] for xx, yy, im in items) if items else 1
        sheet = np.zeros((H_, PAGE, 4), dtype=np.float32)
        for xx, yy, im in items:
            sheet[yy:yy + im.shape[0], xx:xx + im.shape[1]] = im
        fn = f"{name}.png" if k == 0 else f"{name}_{k}.png"
        C.save_rgba(sheet, os.path.join(out_dir, fn))
        names.append(fn)
        if marker == 253:  # the marked pixels alone, so the game can restore them after blending
            mk = np.zeros_like(sheet)
            mk[..., 3] = np.where(np.abs(sheet[..., 3] * 255.0 - 253.0) < 0.5, 1.0, 0.0)
            mfn = f"{name}_mask.png" if k == 0 else f"{name}_mask_{k}.png"
            C.save_rgba(mk, os.path.join(out_dir, mfn))
            masks.append(mfn)
    anims = {}
    for row, anim, i, e in placed:
        rows = anims.setdefault(anim, [[] for _ in range(8)])
        rows[row].append(e)
    with open(os.path.join(out_dir, f"{name}.json"), "w") as fh:
        json.dump(dict({"scale": 2, "pages": names, "anims": anims}, **({"masks": masks} if masks else {})), fh, separators=(",", ":"))
    print(f"layer {name}: {len(order)} frames, {len(names)} page(s)", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    dirs = list(range(8))
    only = None
    names, masks = [], []
    for a in argv[2:]:
        if a.startswith("--anims="):
            only = a.split("=")[1].split(",")
        elif a.startswith("--dirs="):
            dirs = [int(x) for x in a.split("=")[1].split(",")]
        else:
            names.append(a)
    os.makedirs(out_dir, exist_ok=True)
    J = jobs()
    if names == ["list"]:
        print("LAYERS", " ".join(J), flush=True)
        return
    for name in names or list(J):
        job = dict(J[name])
        if only:
            job["anims"] = [a for a in job["anims"] if a in only]
        render_layer(name, job, out_dir, work, dirs)


if not os.environ.get("RL_NO_MAIN"):
    main()
