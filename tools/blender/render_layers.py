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
import weapon_models as WM  # noqa: E402
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hero_base"))
import rig as HR  # noqa: E402

PAGE = 4096
BODY_ANIMS = ["stance", "run", "die", "block", "throw", "slash", "stab", "heavy", "chop", "mine", "bash", "shoot", "fish", "sit"]
WALK_ANIMS = ["stance", "run"]


def weapon_anims(w):
    a = ["stance", "run", "die", "block", "throw"]
    atk = H.WEAPON_ANIM.get(w, "slash")
    if atk not in a:
        a.append(atk)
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
VOX_METAL_WEAPONS = ("dagger", "dagger_offhand", "sword", "battle_axe", "mace", "spear", "bardiche")
VOX_OFFHAND_ANIMS = {
    "torch": ["stance", "run", "die", "block", "throw", "slash", "stab", "chop", "mine", "bash", "heavy"],
    "quiver": ["stance", "run", "die", "block", "throw", "shoot"],
    "dagger_offhand": ["stance", "run", "die", "block", "throw", "stab"],
    "shield": ["stance", "run", "die", "block", "throw", "slash", "stab", "chop"],
    "spellbook": ["stance", "run", "die", "block", "throw", "slash", "stab", "chop"],
}


def _vox_weap_parts(wid):
    return [
        lambda rig: HR.body(rig, "m", "clothes", "hold"),
        lambda rig: HR.hair(rig, "m", "tousled", "hold"),
        lambda rig, wid=wid: WM.WEAPONS[wid](rig, "show"),
    ]


def jobs():
    """name -> dict(build, parts=[(fn, role)], anims, weapon (for posing), mask)."""
    J = {}
    hero = M.HERO
    for name, fn in M.BODIES.items():
        J[name] = dict(build=hero, parts=[(fn, "show")], anims=BODY_ANIMS, mask=name == "steel_armor")
    for name, fn in M.HEADS.items():
        J[name] = dict(build=hero, parts=[(M.body_clothes, "hold"), (fn, "show")], anims=BODY_ANIMS)
    for name, fn in R.WEAPONS.items():
        if name in WM.WEAPONS:
            continue
        J[name] = dict(build=hero, parts=[(M.body_clothes, "hold"), (M.head_hair, "hold"), (fn, "show")], anims=weapon_anims(name),
                       mask=WEAPON_METAL if name in METAL_WEAPONS else False,
                       weapon=name)
    # Redesigned A 2.0 fine-voxel weapons & offhands (14 layers on hero_base male holdout rig)
    for wid in WM.WEAPONS:
        anims = VOX_OFFHAND_ANIMS.get(wid, weapon_anims(wid))
        J[wid] = dict(
            vox="m",
            parts=_vox_weap_parts(wid),
            anims=anims,
            mask=WM.METAL_MATS if wid in VOX_METAL_WEAPONS else False,
            weapon=wid,
        )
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


def fish_rod_variant(rig, bend):
    """The cane rod in the right grip's frame, built bent toward the water (`bend` radians at the tip), as a list of objects.
    One per distinct bend of H.FISH_BEND; each frame of a fishing-pose animation shows the one it names."""
    g = rig.j["grip_r"]
    cane = C.bark_material("cane", ("#6a4a1e", "#9a7438", "#c09a52", "#d8b870"))
    objs = [R.cyl(g, 0.026, 0.2, R.cloth("grip", R.BELT), loc=(0, 0.04, 0), rot=(math.radians(-90), 0, 0), tag="weapon"),
            R.cyl(g, 0.036, 0.045, R.metal("reel", "#8a8e94", roughness=0.35), loc=(0.045, 0.14, 0), rot=(0, math.radians(90), 0), tag="weapon")]
    n, y, z, total = 14, 0.15, 0.0, 1.78
    seg = total / n
    for k in range(n):
        t = (k + 0.5) / n
        th = -bend * t * t * 1.6  # the bend grows toward the tip, drooping to the water
        rad = 0.018 - 0.008 * t
        cy, cz = math.cos(th), math.sin(th)
        objs.append(R.cyl(g, rad, seg * 1.08, cane, loc=(0, y + cy * seg / 2, z + cz * seg / 2), rot=(th - math.radians(90), 0, 0), tag="weapon", verts=8))
        y += cy * seg
        z += cz * seg
    for o in objs:
        o["role"] = "show"
    return objs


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


def is_black(px):
    """A failed render: the shape is there, but every pixel is black (the GPU denoiser does this now and then)."""
    o = px[..., 3] > 0.8
    return o.sum() > 15 and px[..., :3][o].mean() < 0.012


def on_cpu():
    scene = bpy.context.scene
    scene.cycles.device = "CPU"
    scene.cycles.denoising_use_gpu = False
    scene.render.use_persistent_data = False


def redo_black(d, frames):
    """Renders the black ones of `frames` again, on the CPU."""
    for _ in range(3):
        bad = [f for f in frames if is_black(C.load_rgba(os.path.join(d, f"f_{f:04d}.png")))]
        if not bad:
            return
        print(f"redoing {len(bad)} black frames", flush=True)
        on_cpu()
        render_frames(d, bad)
    raise RuntimeError(f"still black after three tries: {d}")


def render_frames(d, frames):
    scene = bpy.context.scene
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(d, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def fix_layer(name, order, d, out_dir, anchor):
    """--fix: renders only the black frames of an existing sheet and puts them in place (alpha stays)."""
    with open(os.path.join(out_dir, f"{name}.json")) as fh:
        meta = json.load(fh)
    pages = [C.load_rgba(os.path.join(out_dir, p)) for p in meta["pages"]]
    bad = []
    for row, anim, i, f in order:
        k, x, y, w, h, ox, oy = meta["anims"][anim][row][i]
        if w and is_black(pages[k][y:y + h, x:x + w]):
            bad.append((f, k, x, y, w, h, ox + anchor[0], oy + anchor[1]))
    print(f"fix {name}: {len(bad)} black frames", flush=True)
    if not bad:
        return
    on_cpu()
    render_frames(d, [b[0] for b in bad])
    redo_black(d, [b[0] for b in bad])
    worst = 0.0
    for f, k, x, y, w, h, fx, fy in bad:
        px = C.load_rgba(os.path.join(d, f"f_{f:04d}.png"))[fy:fy + h, fx:fx + w]
        old = pages[k][y:y + h, x:x + w]
        worst = max(worst, float((np.abs(px[..., 3] - old[..., 3]) > 0.25).mean()))
        old[..., :3] = np.where(px[..., 3:] > 0, px[..., :3], old[..., :3])
    print(f"fix {name}: worst outline difference {worst:.4f}", flush=True)
    if worst > 0.02:
        raise RuntimeError("the model has changed since the sheet was made: render the whole layer")
    for k, p in enumerate(meta["pages"]):
        C.save_rgba(pages[k], os.path.join(out_dir, p))


ZONE_RGB = {"vox_z0": (1, 0, 0), "vox_z1": (0, 1, 0), "vox_z2": (0, 0, 1), "vox_z3": (1, 1, 0), "vox_z4": (0, 1, 1)}


def id_pass():
    """Flat colours per colour zone (hero_base/rig.py MARKERS), one sharp sample: which zone each pixel shows."""
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.data.materials:
            continue
        key = o.data.materials[0].name
        nm = "id_" + (key if key in ZONE_RGB else "none")
        mt = bpy.data.materials.get(nm)
        if mt is None:
            mt = bpy.data.materials.new(nm)
            mt.use_nodes = True
            nt = mt.node_tree
            nt.nodes.clear()
            e = nt.nodes.new("ShaderNodeEmission")
            e.inputs[0].default_value = (*ZONE_RGB.get(key, (0, 0, 0)), 1)
            nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        o.data.materials[0] = mt
    sc = bpy.context.scene
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.pixel_filter_type, sc.cycles.max_bounces = 1, False, "BOX", 0
    sc.cycles.filter_width = 0.01
    sc.view_settings.view_transform = "Standard"


def zone_alpha(path):
    """Marker alpha (0: none) of every pixel of an id_pass frame."""
    q = C.load_rgba(path)
    out = np.zeros(q.shape[:2], np.float32)
    on = q[..., :3] > .5
    for k, c in ZONE_RGB.items():
        out[(on == np.array(c, bool)).all(-1) & (q[..., 3] > .5)] = HR.MARKERS[k]
    return out


def remark_layer(name, order, d, out_dir, anchor):
    """--remark: adds the colour zone markers to an existing sheet (its pixels stay)."""
    with open(os.path.join(out_dir, f"{name}.json")) as fh:
        meta = json.load(fh)
    meta["masks"] = []
    pages = [C.load_rgba(os.path.join(out_dir, p)) for p in meta["pages"]]
    masks = [np.zeros_like(p) for p in pages]
    off = n = 0
    for row, anim, i, f in order:
        k, x, y, w, h, ox, oy = meta["anims"][anim][row][i]
        if not w:
            continue
        z = zone_alpha(os.path.join(d, f"m_{f:04d}.png"))[oy + anchor[1]:oy + anchor[1] + h, ox + anchor[0]:ox + anchor[0] + w]
        old = pages[k][y:y + h, x:x + w]
        sel = (z > 0) & (old[..., 3] > .95)
        off += int(((z > 0) & (old[..., 3] < .05)).sum())
        n += int((z > 0).sum())
        old[..., 3] = np.where(sel, z / 255.0, np.where(old[..., 3] > .9, 1.0, old[..., 3]))
        masks[k][y:y + h, x:x + w, 3] = sel
    print(f"remark {name}: {n} marked, {off} outside the old outline", flush=True)
    if off > n * .01:
        raise RuntimeError("the model has changed since the sheet was made: render the whole layer")
    for k, p in enumerate(meta["pages"]):
        C.save_rgba(pages[k], os.path.join(out_dir, p))
        meta["masks"].append(f"{name}_mask.png" if k == 0 else f"{name}_mask_{k}.png")
        C.save_rgba(masks[k], os.path.join(out_dir, meta["masks"][-1]))
    with open(os.path.join(out_dir, f"{name}.json"), "w") as fh:
        json.dump(meta, fh, separators=(",", ":"))


def render_layer(name, job, out_dir, work, dirs, fix=False, remark=False):
    R._mats.clear()
    M._mats.clear()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    scene.render.use_persistent_data = False
    big = ("fish" in job["anims"] or bool(job.get("rod_bends"))) and job.get("weapon") == "fishing_rod"
    F = 512 if big else 256
    cam = C.camera(F, F, base_from_bottom=120 if big else 60, ss=1)
    cam.data.ortho_scale *= C.ART_SCALE / 2.0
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
    lines = add_fish_lines(rig, H.ANIMS["fish"][0]) if big and "fish" in job["anims"] else {}
    rods = {}
    if job.get("rod_bends"):  # fishing-pose rod: one bent variant per distinct bend, shown by the frame that names it
        for bend in sorted({b for a in job["anims"] for b in H.FISH_BEND.get(a, [])}):
            rods[bend] = fish_rod_variant(rig, bend)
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
                for bend, objs in rods.items():
                    want = H.FISH_BEND.get(anim, [None] * 99)[i] == bend
                    for o in objs:
                        o.hide_render = not want
                        o.keyframe_insert("hide_render", frame=f)
                order.append((row, anim, i, f))
                f += 1
    scene.frame_start, scene.frame_end = 1, f - 1
    d = os.path.join(work, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    if fix:
        fix_layer(name, order, d, out_dir, (F // 2, F - (120 if big else 60)))
        return
    if remark:
        id_pass()
        scene.render.filepath = os.path.join(d, "m_")
        bpy.ops.render.render(animation=True)
        remark_layer(name, order, d, out_dir, (F // 2, F - 60))
        return
    scene.render.filepath = os.path.join(d, "f_")
    bpy.ops.render.render(animation=True)
    redo_black(d, [o[3] for o in order])
    if job.get("mask"):  # second pass: only the plate shows, everything else held out
        for o in bpy.data.objects:
            if o.type == "MESH":
                keys = job["mask"] if isinstance(job["mask"], tuple) else ("plate", "mail", "sabaton")
                plate = any(m and any(k in m.name for k in keys) for m in o.data.materials)
                o.is_holdout = not plate
        scene.render.filepath = os.path.join(d, "m_")
        bpy.ops.render.render(animation=True)
    if job.get("zones"):
        id_pass()
        scene.render.filepath = os.path.join(d, "m_")
        bpy.ops.render.render(animation=True)
        pack(name, order, d, out_dir, (F // 2, F - 60), "zones", masks_too=True)
        return
    anchor = (F // 2, F - (120 if big else 60))
    pack(name, order, d, out_dir, anchor, job.get("mask"), job.get("marker") or (253 if isinstance(job.get("mask"), tuple) else 254), masks_too=isinstance(job.get("mask"), tuple))


def pack(name, order, d, out_dir, anchor, mask, marker=254, cutoff=0.004, masks_too=False):
    """Trims every frame and shelf-packs them into PAGE-wide pages."""
    crops = []
    for row, anim, i, f in order:
        px = C.load_rgba(os.path.join(d, f"f_{f:04d}.png"))
        if mask == "zones":
            z = zone_alpha(os.path.join(d, f"m_{f:04d}.png"))
            px[..., 3] = np.where((z > 0) & (px[..., 3] > .95), z / 255.0, np.where(px[..., 3] > .9, 1.0, px[..., 3]))
        elif mask:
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
        if masks_too:  # the marked pixels alone, so the game can restore them after blending
            mk = np.zeros_like(sheet)
            mk[..., 3] = (np.isin(np.round(sheet[..., 3] * 255.0), list(HR.MARKERS.values())) if mask == "zones" else np.abs(sheet[..., 3] * 255.0 - marker) < 0.5)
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
    fix = "--fix" in argv
    remark = "--remark" in argv
    argv = [a for a in argv if a not in ("--fix", "--remark")]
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
        job = dict(J["fishing_rod" if name == "fishing_rod_f" else name])
        if only:
            job["anims"] = [a for a in job["anims"] if a in only] + [a for a in only if a in H.FISH_POSE_ANIMS and a not in job["anims"]]
        if name in ("fishing_rod", "fishing_rod_f") and any(a in H.FISH_POSE_ANIMS for a in job["anims"]):
            sex = "f" if name.endswith("_f") else "m"  # the fishing-pose rod: bent variants held by that sex's hand, body held out
            job = dict(vox=sex, anims=job["anims"], weapon="fishing_rod", rod_bends=True,
                       parts=[lambda rig, sex=sex: HR.body(rig, sex, "clothes", "hold"), lambda rig, sex=sex: HR.hair(rig, sex, "tousled", "hold")])
        render_layer(name, job, out_dir, work, dirs, fix, remark)


if not os.environ.get("RL_NO_MAIN"):
    main()
