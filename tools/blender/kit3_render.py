"""Kit v3 sheet renderer (docs/art/building_kit_v3.md): every piece of a kit v2 sheet rebuilt at density a and
rendered at art scale 2.0 with real Cycles lighting, approach C (its standard neighbours visible, the sprite keeps
the pixels it owns by an object-index pass), plus a multiply shadow sprite per casting piece and a
share-normalised additive glow sprite per lit piece.

    blender -b --python tools/blender/kit3_render.py -- <sheet> <out_dir> [--samples=48] [--only=id,id] [--dry]
        [--work=<dir>] [--noshadow] [--noglow]

Writes <out_dir>/<sheet>.png/.json, <sheet>_glow.png/.json, <sheet>_shadow.png/.json and
<work>/<sheet>_times.json (measured seconds per piece and pass).
"""
import json
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import common as C  # noqa: E402
import kit3_pieces as P  # noqa: E402
import kit3_families as F3  # noqa: E402
import kit3_style as ST  # noqa: E402

S = P.S2
PX = 64.0 / math.sqrt(2.0) * S
ROT = mathutils.Euler((math.pi / 2.0 - C.ELEVATION, 0.0, math.radians(45.0)), "XYZ")
TO_LIGHT = (ROT.to_matrix() @ mathutils.Vector((-0.75, 0.55, 0.55))).normalized()
MOD = np.array((0.65, 0.665, 0.796), np.float32)   # dusk CanvasModulate of the day sheet (G8)
GROUND_RGB = (0.36, 0.35, 0.33)
GLOW_E = 1.1           # pane / lamp-core emission strength in the glow pass
GLOW_PAD = 150         # spill margin of glow windows (sheet px)
GLOW_PAD_HOT = 240     # ... of lanterns, braziers, forges (boosted lamps reach further)
MARGIN = 3
MAX_W, MAX_H = 2048, 2048
PAD = 1
LAB_BOX, LAB_GROUND = 250, 251
SHADOW_MIN = 0.03


def proj(x, y, z):
    """World -> sheet px offset from the origin (right, down)."""
    return P.RX * (x + y), -(P.RY * (y - x) + P.RZ * z)


def lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(l):
    l = np.clip(np.asarray(l, np.float32), 0, None)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(l, 1 / 2.4) - 0.055)


def q8(px):
    return np.round(np.clip(px, 0, 1) * 255) / 255


# --------------------------------------------------------------------------------------------------------------
# Scene, shaders, rig
# --------------------------------------------------------------------------------------------------------------
SH = {}
RIG = {}


def _principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.25
    if os.environ.get("KIT3_RICH") == "1":
        # rounded voxel edges that catch the light, grime in the crevices, bright worn edges (stations)
        bev = nt.nodes.new("ShaderNodeBevel")
        bev.inputs["Radius"].default_value = float(os.environ.get("KIT3_BEVEL", "0.012"))
        bev.samples = 6
        nt.links.new(bev.outputs["Normal"], b.inputs["Normal"])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        nt.links.new(bev.outputs["Normal"], dot.inputs[0])
        nt.links.new(geo.outputs["Normal"], dot.inputs[1])
        edge = nt.nodes.new("ShaderNodeMapRange")
        edge.inputs["From Min"].default_value = 0.985
        edge.inputs["From Max"].default_value = 0.80
        nt.links.new(dot.outputs["Value"], edge.inputs["Value"])
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.inputs["Distance"].default_value = float(os.environ.get("KIT3_AO_DIST", "0.10"))
        ao.samples = 8
        ao.inputs["Color"].default_value = (1, 1, 1, 1)
        at = [n for n in nt.nodes if n.bl_idname == "ShaderNodeAttribute"][0]
        nt.links.new(at.outputs["Color"], ao.inputs["Color"])
        # grain: fine + broad world-position noise lightens/darkens the base colour, and a height gradient
        # darkens low parts (soft contact shadow / grime near the floor)
        gp = nt.nodes.new("ShaderNodeNewGeometry")
        nz1 = nt.nodes.new("ShaderNodeTexNoise")
        nz1.inputs["Scale"].default_value = float(os.environ.get("KIT3_GRAIN", "22"))
        nz1.inputs["Detail"].default_value = 3.0
        nt.links.new(gp.outputs["Position"], nz1.inputs["Vector"])
        nz2 = nt.nodes.new("ShaderNodeTexNoise")
        nz2.inputs["Scale"].default_value = 3.5
        nt.links.new(gp.outputs["Position"], nz2.inputs["Vector"])
        nsum = nt.nodes.new("ShaderNodeMath")
        nsum.operation = "ADD"
        nt.links.new(nz1.outputs["Fac"], nsum.inputs[0])
        nt.links.new(nz2.outputs["Fac"], nsum.inputs[1])
        nmap = nt.nodes.new("ShaderNodeMapRange")
        nmap.inputs["From Min"].default_value = 0.6
        nmap.inputs["From Max"].default_value = 1.4
        nmap.inputs["To Min"].default_value = 0.72
        nmap.inputs["To Max"].default_value = 1.25
        nt.links.new(nsum.outputs[0], nmap.inputs["Value"])
        sepz = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(gp.outputs["Position"], sepz.inputs[0])
        hmap = nt.nodes.new("ShaderNodeMapRange")
        hmap.inputs["From Min"].default_value = 0.0
        hmap.inputs["From Max"].default_value = 0.5
        hmap.inputs["To Min"].default_value = 0.6
        hmap.inputs["To Max"].default_value = 1.0
        nt.links.new(sepz.outputs["Z"], hmap.inputs["Value"])
        gmul = nt.nodes.new("ShaderNodeMath")
        gmul.operation = "MULTIPLY"
        nt.links.new(nmap.outputs["Result"], gmul.inputs[0])
        nt.links.new(hmap.outputs["Result"], gmul.inputs[1])
        grain = nt.nodes.new("ShaderNodeMix")
        grain.data_type = "RGBA"
        grain.blend_type = "MULTIPLY"
        grain.inputs["Factor"].default_value = 1.0
        nt.links.new(at.outputs["Color"], grain.inputs["A"])
        nt.links.new(gmul.outputs[0], grain.inputs["B"])
        # rust on iron: cool, dark base colours pick up orange-brown patches where a noise is high
        sc = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(at.outputs["Color"], sc.inputs["Color"])
        cool = nt.nodes.new("ShaderNodeMath")
        cool.operation = "SUBTRACT"
        nt.links.new(sc.outputs["Blue"], cool.inputs[0])
        nt.links.new(sc.outputs["Red"], cool.inputs[1])
        coolm = nt.nodes.new("ShaderNodeMapRange")
        coolm.inputs["From Min"].default_value = 0.0
        coolm.inputs["From Max"].default_value = 0.012
        nt.links.new(cool.outputs[0], coolm.inputs["Value"])
        dkm = nt.nodes.new("ShaderNodeMapRange")
        dkm.inputs["From Min"].default_value = 0.12
        dkm.inputs["From Max"].default_value = 0.05
        nt.links.new(sc.outputs["Red"], dkm.inputs["Value"])
        nm = nt.nodes.new("ShaderNodeMapRange")
        nm.inputs["From Min"].default_value = 0.5
        nm.inputs["From Max"].default_value = 0.62
        nt.links.new(nz1.outputs["Fac"], nm.inputs["Value"])
        rm1 = nt.nodes.new("ShaderNodeMath")
        rm1.operation = "MULTIPLY"
        nt.links.new(coolm.outputs["Result"], rm1.inputs[0])
        nt.links.new(dkm.outputs["Result"], rm1.inputs[1])
        rm2 = nt.nodes.new("ShaderNodeMath")
        rm2.operation = "MULTIPLY"
        rm2.inputs[1].default_value = float(os.environ.get("KIT3_RUST", "0.75"))
        nt.links.new(rm1.outputs[0], rm2.inputs[0])
        rm3 = nt.nodes.new("ShaderNodeMath")
        rm3.operation = "MULTIPLY"
        nt.links.new(rm2.outputs[0], rm3.inputs[0])
        nt.links.new(nm.outputs["Result"], rm3.inputs[1])
        rust = nt.nodes.new("ShaderNodeMix")
        rust.data_type = "RGBA"
        rust.blend_type = "MIX"
        rust.inputs["B"].default_value = (0.20, 0.075, 0.03, 1)
        nt.links.new(rm3.outputs[0], rust.inputs["Factor"])
        nt.links.new(grain.outputs["Result"], rust.inputs["A"])
        nt.links.new(rust.outputs["Result"], ao.inputs["Color"])
        dark = nt.nodes.new("ShaderNodeMix")
        dark.data_type = "RGBA"
        dark.blend_type = "MULTIPLY"
        dark.inputs["Factor"].default_value = 1.0
        nt.links.new(rust.outputs["Result"], dark.inputs["A"])
        nt.links.new(ao.outputs["AO"], dark.inputs["B"])      # B = grey from the AO scalar
        # grime: crevices (low AO) are stained dark brown-black
        gr = nt.nodes.new("ShaderNodeMath")
        gr.operation = "SUBTRACT"
        gr.inputs[0].default_value = 1.0
        nt.links.new(ao.outputs["AO"], gr.inputs[1])
        gr2 = nt.nodes.new("ShaderNodeMath")
        gr2.operation = "MULTIPLY"
        gr2.inputs[1].default_value = float(os.environ.get("KIT3_GRIME", "0.8"))
        nt.links.new(gr.outputs[0], gr2.inputs[0])
        grime = nt.nodes.new("ShaderNodeMix")
        grime.data_type = "RGBA"
        grime.blend_type = "MIX"
        grime.inputs["B"].default_value = (0.03, 0.022, 0.016, 1)
        nt.links.new(gr2.outputs[0], grime.inputs["Factor"])
        nt.links.new(dark.outputs["Result"], grime.inputs["A"])
        lite = nt.nodes.new("ShaderNodeMix")
        lite.data_type = "RGBA"
        lite.blend_type = "SCREEN"
        lite.inputs["B"].default_value = (0.55, 0.5, 0.45, 1)
        nt.links.new(grime.outputs["Result"], lite.inputs["A"])
        nt.links.new(edge.outputs["Result"], lite.inputs["Factor"])
        nt.links.new(lite.outputs["Result"], b.inputs["Base Color"])
    return m, nt, b


def shaders():
    SH["solid"] = _principled("solid")[0]
    for nm, strength in (("glow_off", 0.0), ("glow_on", GLOW_E)):
        m, nt, b = _principled(nm)
        b.inputs["Roughness"].default_value = 0.4
        if strength > 0:
            at = nt.nodes.new("ShaderNodeAttribute")
            at.attribute_name = "Em"
            nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = strength
        SH[nm] = m
    # white catcher (shadow pass override)
    m = bpy.data.materials.new("white")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.1
    SH["white"] = m
    # id + position passes: R = object index / 255, G = (world x, y or z + 8) / 16 (16-bit PNG)
    for ax in ("x", "y", "z"):
        m = bpy.data.materials.new("id_" + ax)
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(n)
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        dv = nt.nodes.new("ShaderNodeMath")
        dv.operation = "DIVIDE"
        dv.inputs[1].default_value = 255.0
        nt.links.new(oi.outputs["Object Index"], dv.inputs[0])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"], sep.inputs[0])
        mp = nt.nodes.new("ShaderNodeMapRange")
        mp.inputs["From Min"].default_value = -8.0
        mp.inputs["From Max"].default_value = 8.0
        nt.links.new(sep.outputs[ax.upper()], mp.inputs["Value"])
        cc = nt.nodes.new("ShaderNodeCombineColor")
        nt.links.new(dv.outputs[0], cc.inputs[0])
        nt.links.new(mp.outputs[0], cc.inputs[1])
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(cc.outputs[0], em.inputs["Color"])
        nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        SH["id_" + ax] = m


def setup(samples):
    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 3
    scene.render.filter_size = 0.6
    scene.render.use_persistent_data = False
    shaders()
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.clip_start, cd.clip_end = 0.1, 300.0
    cam = bpy.data.objects.new("Cam", cd)
    cam.rotation_euler = ROT
    cam.location = ROT.to_matrix() @ mathutils.Vector((0.0, 0.0, 100.0))
    scene.collection.objects.link(cam)
    scene.camera = cam
    sun = bpy.data.lights.new("Sun", "SUN")
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (-TO_LIGHT).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(so)
    RIG["sun"] = sun
    for nm, rgb, cam_vis in (("bounce", (0.22, 0.21, 0.19), False), ("ground", GROUND_RGB, True)):
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
        gp = bpy.context.active_object
        gp.name = nm
        gm = bpy.data.materials.new(nm)
        gm.use_nodes = True
        bb = gm.node_tree.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = rgb + (1,)
        bb.inputs["Roughness"].default_value = 0.95
        gp.data.materials.append(gm)
        gp.visible_camera = cam_vis
        gp.pass_index = LAB_GROUND
        RIG[nm] = gp
    RIG["ground"].hide_render = True
    return scene


def window(scene, win):
    x0, y0, w, h = win
    big = max(w, h)
    scene.render.resolution_x, scene.render.resolution_y = w, h
    cd = scene.camera.data
    cd.ortho_scale = big / PX
    cd.shift_x = (x0 + w / 2.0) / big
    cd.shift_y = -(y0 + h / 2.0) / big


def set_mode(scene, mode, objs, lamps, on=()):
    """day | glow (emission + lamps of the labels in `on` only; no sun, no sky)."""
    bg = scene.world.node_tree.nodes["Background"]
    sun = RIG["sun"]
    if mode == "day":
        sun.energy, sun.color, sun.angle = 2.4, (1.0, 0.92, 0.78), math.radians(5)
        bg.inputs["Color"].default_value = (0.56, 0.64, 0.80, 1)
        bg.inputs["Strength"].default_value = 0.75
    else:
        sun.energy = 0.0
        bg.inputs["Strength"].default_value = 0.0
    for ob in objs:
        if ob.get("glow"):
            ob.data.materials[0] = SH["glow_on"] if (mode == "glow" and ob.pass_index in on) else SH["glow_off"]
    for (lo, w, lab) in lamps:
        o = mode == "glow" and lab in on
        lo.data.energy = w if o else 0.0
        lo.hide_render = not o


TIMES = []


def rnd(scene, path, seed=0, tag=""):
    scene.cycles.seed = seed
    t = time.time()
    C.render(path)
    dt = time.time() - t
    TIMES.append((tag, round(dt, 2), scene.render.resolution_x * scene.render.resolution_y))
    return C.load_rgba(path), dt


def id_render(scene, path, axis="x"):
    vl = scene.view_layers[0]
    vl.material_override = SH["id_" + axis]
    s0, d0, f0, b0 = scene.cycles.samples, scene.cycles.use_denoising, scene.render.filter_size, scene.cycles.max_bounces
    scene.cycles.samples, scene.cycles.use_denoising, scene.render.filter_size, scene.cycles.max_bounces = 1, False, 0.01, 0
    scene.render.dither_intensity = 0.0
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.color_depth = "16"
    t = time.time()
    C.render(path)
    TIMES.append(("id", round(time.time() - t, 2), scene.render.resolution_x * scene.render.resolution_y))
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"      # 16-bit PNGs load as float buffers: no sRGB decode
    w, h = im.size
    img = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Standard"
    vl.material_override = None
    scene.cycles.samples, scene.cycles.use_denoising, scene.render.filter_size, scene.cycles.max_bounces = s0, d0, f0, b0
    scene.render.dither_intensity = 1.0
    lab = np.round(img[..., 0] * 255).astype(np.int32)
    lab[img[..., 3] < 0.5] = 0
    pos = img[..., 1] * 16.0 - 8.0
    return lab, pos


def owners_ext(own, alpha):
    o = own.copy()
    need = (o == 0) & (alpha > 0.002)
    for _ in range(4):
        if not need.any():
            break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(o, dy, 0), dx, 1)
            m = need & (o == 0) & (sh > 0)
            o[m] = sh[m]
        need = (o == 0) & (alpha > 0.002)
    return o


# --------------------------------------------------------------------------------------------------------------
# One piece
# --------------------------------------------------------------------------------------------------------------
def make_objects(F):
    objs = []
    nf = 0
    for (lab, cls), (q, alb, em) in P.faces(F).items():
        n = len(q)
        nf += n
        mesh = bpy.data.meshes.new(f"pc_{lab}_{cls}")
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
        at = mesh.attributes.new("Em", "FLOAT_COLOR", "FACE")
        at.data.foreach_set("color", np.concatenate([em, one], 1).reshape(-1))
        glow = cls >= P.CLS_GLOW
        mesh.materials.append(SH["glow_off"] if glow else SH["solid"])
        ob = bpy.data.objects.new(mesh.name, mesh)
        ob.pass_index = lab
        ob["glow"] = bool(glow)
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs, nf


def clear(objs, lamps):
    for ob in objs:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    for (lo, _w, _l) in lamps:
        ld = lo.data
        bpy.data.objects.remove(lo)
        bpy.data.lights.remove(ld)


def make_lamps(F, labels, facing, boost, color=(1.0, 0.66, 0.34)):
    out = []
    for lab in labels:
        for (x, y, z, w) in F.glow_points(lab, facing):
            ld = bpy.data.lights.new("L", "POINT")
            ld.color = color
            ld.shadow_soft_size = 0.06
            lo = bpy.data.objects.new("L", ld)
            lo.location = (x, y, z)
            bpy.context.scene.collection.objects.link(lo)
            out.append((lo, w * boost, lab))
    return out


def win_of(pts):
    xs, ys = zip(*[proj(*p) for p in pts])
    x0, y0 = int(math.floor(min(xs))) - MARGIN, int(math.floor(min(ys))) - MARGIN
    x1, y1 = int(math.ceil(max(xs))) + MARGIN, int(math.ceil(max(ys))) + MARGIN
    return [x0, y0, x1 - x0, y1 - y0]


def corners(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def trim(img, win, thr=0.004):
    a = img[..., 3]
    ys, xs = np.nonzero(a > thr)
    if len(xs) == 0:
        return None
    x0, x1 = max(0, xs.min() - PAD), min(img.shape[1], xs.max() + 1 + PAD)
    y0, y1 = max(0, ys.min() - PAD), min(img.shape[0], ys.max() + 1 + PAD)
    return img[y0:y1, x0:x1].copy(), (-win[0] - x0, -win[1] - y0)


def field_for(sheet, pid, ctx, glow=False):
    """(Field, roles by label). glow: the glow context (copies of the piece instead of the run neighbours)."""
    S0 = F3.scene(sheet, pid)
    parts, roles = [], {}
    lab = 2
    if glow:
        for (dx, dy) in ctx.glow_copies:
            parts.append((lab, S0, dx, dy, 0.0))
            roles[lab] = "copy"
            lab += 1
    for (sh, cid, dx, dy, dz, role) in ctx.parts:
        if glow and role == "n":
            continue
        parts.append((lab, F3.scene(sh, cid), dx, dy, dz))
        roles[lab] = role
        lab += 1
    parts.append((1, S0, 0.0, 0.0, 0.0))
    boxes = [(LAB_BOX,) + b for b in ctx.boxes]
    if boxes:
        roles[LAB_BOX] = "c"
    return P.Field(parts, boxes), roles


def render_piece(scene, sheet, pid, meta, opts, tmp):
    ctx = F3.context(sheet, pid, meta)
    ctx.meta, ctx.sheet, ctx.pid = meta, sheet, pid
    tm = {}
    t = time.time()
    F, roles = field_for(sheet, pid, ctx)
    b = F.bounds([1])
    if b is None:
        return None
    tm["field"] = time.time() - t
    t = time.time()
    objs, nf = make_objects(F)
    tm["mesh"] = time.time() - t
    tm["faces"] = nf
    RIG["bounce"].location.z = ctx.ground
    RIG["ground"].location.z = ctx.ground
    lo, hi = b
    win = win_of(corners(lo, hi))
    out = {"times": tm}
    # ---- day sprite (approach C) ------------------------------------------------------------------------------
    set_mode(scene, "day", objs, [])
    dlamps = []
    if os.environ.get("KIT3_DAY_FIRE") == "1" and (F.cls >= P.CLS_GLOW)[F.lab == 1].any():
        # real firelight in the main render: a warm point light per lit cluster (hearth, smelter, cauldron, oven)
        _fc = os.environ.get("KIT3_FIRE_CELL")
        os.environ["KIT3_FIRE_CELL"] = os.environ.get("KIT3_DAY_FIRE_CELL", "0.3")        # a few big clusters, not hundreds
        dlamps = make_lamps(F, [1], ctx.facing, float(os.environ.get("KIT3_DAY_FIRE_BOOST", "0.35")))
        if _fc is None:
            del os.environ["KIT3_FIRE_CELL"]
        else:
            os.environ["KIT3_FIRE_CELL"] = _fc
        for (lo_, w_, _l) in dlamps:
            lo_.data.energy = w_
            lo_.hide_render = False
    RIG["ground"].hide_render, RIG["bounce"].hide_render = True, False
    window(scene, win)
    img, tm["base"] = rnd(scene, tmp, seed=hash(pid) % 1000, tag="base")
    if dlamps:
        clear([], dlamps)
    t = time.time()
    lab, _pos = id_render(scene, tmp)
    tm["id"] = time.time() - t
    own = owners_ext(lab, img[..., 3]) == 1
    if meta.get("kind") == "roof_slice":
        own &= ~roof_hidden(scene, tmp, meta)
    spr = img.copy()
    spr[..., 3] *= own
    out["day"] = trim(spr, win)
    # ---- shadow sprite -----------------------------------------------------------------------------------------
    if ctx.shadow and "noshadow" not in opts and out["day"] is not None:
        t = time.time()
        out["shadow"] = shadow_pass(scene, ctx, objs, roles, lo, hi, tmp, pid)
        out["ground_z"] = ctx.ground
        tm["shadow"] = time.time() - t
    clear(objs, [])
    # ---- glow sprite -------------------------------------------------------------------------------------------
    if "noglow" not in opts and out["day"] is not None and (F.cls >= P.CLS_GLOW)[F.lab == 1].any():
        t = time.time()
        out["glow"] = glow_pass(scene, sheet, pid, meta, ctx, win, tmp)
        tm["glow"] = time.time() - t
    return out


def roof_hidden(scene, tmp, meta):
    """Pixels of a roof slice on its far slope side (behind the ridge as the camera sees it). With only the +-1
    slices in the context the far eave and wall top are not covered and the slice would own them; in a real roof the
    slices in front hide them, so drawn in game they showed as dark fins over the roof in front. The near slice keeps
    its gable and verge zone. Ridge y: far side -x; ridge x (turned CCW): +y."""
    _l, px = id_render(scene, tmp, "x")
    _l, py = id_render(scene, tmp, "y")
    return far_side(px, py, meta)


TO_CAM = ROT.to_matrix() @ mathutils.Vector((0.0, 0.0, 1.0))


def under_roof(px, py, pz, cand, meta, sheet, pid):
    """True where the ray from a catcher point toward the camera goes up through the slab of the (long) roof the
    slice belongs to, instead of escaping under its eave: wall the roof hides in game."""
    out = np.zeros(px.shape, bool)
    idx = np.nonzero(cand)
    if not len(idx[0]):
        return out
    cfg = "barn" if pid.startswith("barn_") else F3.district(sheet)[1]
    c = P.CAT.DISTRICTS[cfg]
    ze, sl = c["zeave"], c["slope"]
    hw = int(meta["span"]) / 2.0 + 0.45
    T = ST.STYLE.get(cfg, {}).get("T", 0.16)
    x, y, z = px[idx], py[idx], pz[idx]
    dx, dy, dz = TO_CAM.x, TO_CAM.y, TO_CAM.z
    if meta.get("ridge") == "x":                       # to the ridge-y model frame: (x, y) -> (y, -x)
        x, y = y, -x
        dx, dy = dy, -dx
    y_end = -0.5 - 2.0 / 22.0 - 0.35 if meta.get("part") == "near" else -99.0
    hid = np.zeros(len(x), bool)
    for t in np.arange(0.02, 6.0, 0.02):
        a = np.abs(x + t * dx)
        h = ze + (hw - a) * sl
        zz = z + t * dz
        hid |= (a <= hw) & (zz >= h - T) & (zz <= h + 0.15) & (y + t * dy >= y_end)
    out[idx] = hid
    return out


def far_side(px, py, meta):
    near = meta.get("part") == "near"
    zone = 0.5 - 2.0 / 22.0 - 0.02
    if meta.get("ridge") == "y":
        return (px < -0.07) & ~((py < -zone) & near)
    return (py > 0.07) & ~((px > zone) & near)


def feather(a, n=12):
    """Fade the last n px of a window to 0 (no hard rectangle where a soft sprite meets the render window)."""
    h, w = a.shape
    ry = np.clip(np.minimum(np.arange(h), h - 1 - np.arange(h)) / n, 0, 1)
    rx = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / n, 0, 1)
    return a * ry[:, None] * rx[None, :]


def spill_fade(win0, win, pad):
    """G9 fix (spill clipped to hard rectangles near strong lanterns): the glow sprite's light spill fades to zero
    smoothly inside its padded window. 1 over the piece's own window and its first quarter pad, then a smoothstep
    on the distance outside the piece window (round, not rectangular), 0 from 0.95 pad on."""
    h, w = win[3], win[2]
    X = np.arange(w)[None, :] + win[0] + 0.5
    Y = np.arange(h)[:, None] + win[1] + 0.5
    x0, y0, ww, hh = win0
    dx = np.maximum(np.maximum(x0 - X, X - (x0 + ww)), 0.0)
    dy = np.maximum(np.maximum(y0 - Y, Y - (y0 + hh)), 0.0)
    t = np.clip((np.hypot(dx, dy) - 0.25 * pad) / (0.7 * pad), 0.0, 1.0)
    return (1.0 - t * t * (3.0 - 2.0 * t)).astype(np.float32)


def ground_shift():
    """Sheet px the ground shadow moves per sheet px of extra lift (see the doc: ground shadows)."""
    e = 1.0 / P.RZ
    dx, dy = -TO_LIGHT.x / TO_LIGHT.z * e, -TO_LIGHT.y / TO_LIGHT.z * e
    return [round(v, 4) for v in proj(dx, dy, 0.0)]


def shadow_pass(scene, ctx, objs, roles, lo, hi, tmp, pid):
    """Two multiply sprites: on the building's own surfaces (catchers: walls under eaves / jetties, roofs under
    chimneys) and on the ground plane. Returns {"body": (img, anchor) | None, "ground": ... }.
    Wall runs (ctx.body_part): the ground sprite is cast by the piece alone (vertical planes tile), the body sprite
    with the run neighbours casting too and partitioned to the piece's own cell, so the ends of proud bands, rails
    and cornices do not cast sideways notches onto the wall below where the run continues."""
    bp = getattr(ctx, "body_part", None)
    if ctx.part_axis is None and bp is not None:
        out = _shadow_pass(scene, ctx, objs, roles, lo, hi, tmp, None, ("ground",))
        out["body"] = _shadow_pass(scene, ctx, objs, roles, lo, hi, tmp, bp, ("body",))["body"]
        return out
    return _shadow_pass(scene, ctx, objs, roles, lo, hi, tmp, ctx.part_axis)


def _shadow_pass(scene, ctx, objs, roles, lo, hi, tmp, part_axis, only=("body", "ground")):
    # run neighbours cast only when the shadow is partitioned along the run; otherwise they are hidden
    nbrs = {l for l, r in roles.items() if r == "n"}
    casters = {1} | (nbrs if part_axis is not None else set())
    hidden = set() if part_axis is not None else nbrs
    for ob in objs:
        ob.hide_render = ob.pass_index in hidden
    g = ctx.ground
    pts = corners(lo, hi)
    sh = []
    for (x, y, z) in pts:
        tt = (z - g) / max(TO_LIGHT.z, 1e-3)
        sh.append((x - TO_LIGHT.x * tt, y - TO_LIGHT.y * tt, g))
    win = win_of(pts + sh)
    # shadows are soft: rendered and stored at half resolution (shadow sheets have "scale": 1.0)
    x0, y0 = (win[0] - 16) // 2 * 2, (win[1] - 16) // 2 * 2
    win = [x0, y0, (win[0] + win[2] + 16 - x0 + 1) // 2 * 2, (win[1] + win[3] + 16 - y0 + 1) // 2 * 2]
    scene.render.resolution_percentage = 50
    vl = scene.view_layers[0]
    RIG["ground"].hide_render, RIG["bounce"].hide_render = False, True
    window(scene, win)
    set_mode(scene, "day", objs, [])
    s0 = scene.cycles.samples
    # id over casters + catchers (keep only the catcher pixels the casters do not cover)
    axis = "x" if (part_axis or (0,))[0] == 0 else "y"
    lab, pos = id_render(scene, tmp, axis)
    part = np.ones(lab.shape, bool)
    if part_axis is not None:
        _ax, a0, a1 = part_axis
        part = (pos >= a0 - 1e-3) & (pos < a1)
    keeps = {"ground": (lab == LAB_GROUND) & part,
             "body": np.isin(lab, [l for l, r in roles.items() if r == "c"]) & part}
    keeps = {k: v for k, v in keeps.items() if k in only}
    if "body" in keeps and ctx.meta.get("kind") == "roof_slice":
        # the eave shadow on the proxy wall under the far, hidden eave is not seen in game either (roof_hidden);
        # nor is wall that the rest of a long roof hides (the slices beyond +-1, drawn before this sprite in game)
        px = pos if axis == "x" else id_render(scene, tmp, "x")[1]
        py = pos if axis == "y" else id_render(scene, tmp, "y")[1]
        pz = id_render(scene, tmp, "z")[1]
        keeps["body"] &= ~far_side(px, py, ctx.meta)
        keeps["body"] &= ~under_roof(px, py, pz, keeps["body"], ctx.meta, ctx.sheet, ctx.pid)
    out = {"body": None, "ground": None}
    if not any(k.any() for k in keeps.values()):
        RIG["ground"].hide_render, RIG["bounce"].hide_render = True, False
        scene.render.resolution_percentage = 100
        return out
    vl.material_override = SH["white"]
    scene.cycles.samples = int(OPTS.get("shadow_samples", 24))
    for ob in objs:
        if ob.pass_index in casters:
            ob.visible_camera = False
    i1, _ = rnd(scene, tmp, seed=3, tag="shadow")
    for ob in objs:
        if ob.pass_index in casters:
            ob.hide_render = True
    i0, _ = rnd(scene, tmp, seed=3, tag="shadow0")
    for ob in objs:
        ob.hide_render, ob.visible_camera = False, True
    vl.material_override = None
    scene.cycles.samples = s0
    scene.render.resolution_percentage = 100
    RIG["ground"].hide_render, RIG["bounce"].hide_render = True, False
    half = [win[0] // 2, win[1] // 2, win[2] // 2, win[3] // 2]
    f0 = np.clip(lin(i1[..., :3]) / np.maximum(lin(i0[..., :3]), 1e-4), 0, 1)
    f0 = np.power(f0, 1 / 2.2)   # the factor applies to sRGB canvas values (Godot 2D blends in sRGB)
    for k, keep in keeps.items():
        if not keep.any():
            continue
        f = np.where(keep[..., None] & (i0[..., 3:4] > 0.5), f0, 1.0)
        a = 1.0 - f.min(-1)
        a = feather(np.clip((a - 0.025) / 0.975, 0, 1), 6)      # noise floor of the two renders, soft window edge
        if a.max() < SHADOW_MIN:
            continue
        a = np.where(a < 2 / 255, 0.0, a)
        # hue of the factor in rgb, strength in a: mix(1, rgb, a) = f where a = 1 - min(f)
        rgb = np.where(a[..., None] > 0, 1.0 - (1.0 - f) / np.maximum(1.0 - f.min(-1, keepdims=True), 1e-6), 1.0)
        img = np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1).astype(np.float32)
        out[k] = trim(img, half, thr=1.5 / 255)
    return out


def glow_pass(scene, sheet, pid, meta, ctx, win0, tmp):
    F, roles = field_for(sheet, pid, ctx, glow=True)
    objs, _nf = make_objects(F)
    labs = [1] + [l for l, r in roles.items() if r == "copy"]
    boost = ctx.glow_boost if getattr(ctx, "glow_boost", None) is not None else (
        3.0 if "torch" in pid else (4.0 if any(k in pid for k in ("lantern", "brazier", "forge", "pole")) else 1.0)
    )
    boost *= float(os.environ.get("KIT3_FIRE_BOOST", "1"))
    lamp_color = getattr(ctx, "lamp_color", None) or (1.0, 0.66, 0.34)
    lamps = make_lamps(F, labs, ctx.facing, boost, color=lamp_color)
    x0, y0, w, h = win0
    pad = GLOW_PAD_HOT if boost > 1 else GLOW_PAD
    win = [x0 - pad, y0 - pad, w + 2 * pad, h + 2 * pad]
    window(scene, win)
    RIG["ground"].hide_render, RIG["bounce"].hide_render = False, True
    # pixels where a context copy of the piece is the front surface: the copies only stand in for lit neighbours
    # (share normalisation); light painted on them would show as ghost walls or haze over roofs where the real
    # neighbour is something else, so the sprite keeps nothing there
    copies = [l for l, r in roles.items() if r == "copy"]
    ghost = np.isin(id_render(scene, tmp)[0], copies) if copies else None
    s0 = scene.cycles.samples
    scene.cycles.samples = int(OPTS.get("glow_samples", 32))
    set_mode(scene, "glow", objs, lamps, on={1})
    lp, _ = rnd(scene, tmp, seed=5, tag="glow")
    Lp = lin(lp[..., :3]) * lp[..., 3:4]
    if len(labs) > 1:
        set_mode(scene, "glow", objs, lamps, on=set(labs))
        ls, _ = rnd(scene, tmp, seed=6, tag="glow_all")
        Ls = lin(ls[..., :3]) * ls[..., 3:4]
    else:
        Ls = Lp
    set_mode(scene, "day", objs, lamps)
    dc, _ = rnd(scene, tmp, seed=7, tag="glow_dc")
    scene.cycles.samples = s0
    RIG["ground"].hide_render, RIG["bounce"].hide_render = True, False
    clear(objs, lamps)
    Dc = q8(dc[..., :3] * dc[..., 3:4] * MOD)
    gtot = np.clip(srgb(lin(Dc) + Ls) - Dc, 0, 1)
    gsp = q8(gtot * Lp / np.maximum(Ls, 1e-6))
    a = gsp.max(-1) * spill_fade(win0, win, pad)
    if ghost is not None:
        a = np.where(ghost, 0.0, a)
    a = np.where(a < 2 / 255, 0.0, a)
    rgb = gsp / np.maximum(gsp.max(-1, keepdims=True), 1e-6)
    img = np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1).astype(np.float32)
    return trim(img, win, thr=1.5 / 255)


# --------------------------------------------------------------------------------------------------------------
# Packing
# --------------------------------------------------------------------------------------------------------------
def pack(crops, sheet, out_dir, aliases=(), extra=None):
    """Shelf-pack crops [(id, img, anchor, meta)] into <sheet>.png (+ _2 ...) and write <sheet>.json."""
    order = sorted(range(len(crops)), key=lambda k: -crops[k][1].shape[0])
    pages = [[]]
    x = y = row_h = 0
    for k in order:
        h, w = crops[k][1].shape[:2]
        if x + w > MAX_W:
            x, y, row_h = 0, y + row_h, 0
        if y + h > MAX_H:
            pages.append([])
            x = y = row_h = 0
        pages[-1].append((k, x, y))
        x += w
        row_h = max(row_h, h)
    index = {"sheet": sheet, "scale": S, "kit": 3, "voxel_units": round(P.GV, 6), "z_voxel_units": round(P.VZ, 6),
             "pages": [], "pieces": {}}
    index.update(extra or {})
    total = 0
    for pi, page in enumerate(pages):
        if not page:
            continue
        pw = max(x + crops[k][1].shape[1] for k, x, _y in page)
        ph = max(y + crops[k][1].shape[0] for k, _x, y in page)
        canvas = np.zeros((ph, pw, 4), dtype=np.float32)
        name = f"{sheet}.png" if pi == 0 else f"{sheet}_{pi + 1}.png"
        for k, x, y in page:
            pid, img, anc, meta = crops[k]
            h, w = img.shape[:2]
            canvas[y:y + h, x:x + w] = img
            index["pieces"][pid] = {"page": name, "rect": [x, y, w, h], "anchor": [int(anc[0]), int(anc[1])], **meta}
        C.save_rgba(canvas, os.path.join(out_dir, name))
        index["pages"].append([name, pw, ph])
        total += pw * ph
    for (pid, target, meta) in aliases:
        if target in index["pieces"]:
            src = index["pieces"][target]
            m2 = dict(meta)
            if src.get("shadow"):
                m2["shadow"] = True
            index["pieces"][pid] = {**{k: src[k] for k in ("page", "rect", "anchor")}, **m2, "alias_of": target}
        else:
            print(f"ALIAS MISSING {pid} -> {target}", flush=True)
    with open(os.path.join(out_dir, f"{sheet}.json"), "w") as fh:
        json.dump(index, fh, indent=1, sort_keys=True)
    return index, total


OPTS = {}


def load_sheet(out_dir, sheet, skip=(), half=False):
    """Crops [(id, img, anchor, meta)] of an existing sheet (not aliases, not ids in skip). half: bring a
    scale-2.0 sheet down to scale 1.0 (area average; the crop is padded so the anchor lands on an even pixel)."""
    p = os.path.join(out_dir, sheet + ".json")
    if not os.path.exists(p):
        return []
    idx = json.load(open(p))
    pages = {}
    out = []
    for pid, m in idx["pieces"].items():
        if pid in skip or "alias_of" in m:
            continue
        pg = m["page"]
        if pg not in pages:
            pages[pg] = C.load_rgba(os.path.join(out_dir, pg))
        x, y, w, h = m["rect"]
        img = pages[pg][y:y + h, x:x + w].copy()
        anc = list(m["anchor"])
        meta = {k: v for k, v in m.items() if k not in ("page", "rect", "anchor")}
        if half and float(idx.get("scale", 2.0)) == 2.0:
            px, py = anc[0] % 2, anc[1] % 2
            ph, pw = img.shape[0] + py, img.shape[1] + px
            ph, pw = ph + ph % 2, pw + pw % 2
            big = np.zeros((ph, pw, 4), np.float32)
            big[..., :3] = 1.0
            big[py:py + img.shape[0], px:px + img.shape[1]] = img
            img = big.reshape(ph // 2, 2, pw // 2, 2, 4).mean((1, 3))
            anc = [(anc[0] + px) // 2, (anc[1] + py) // 2]
            if "ground_z_px" in meta:
                meta["ground_z"] = int(round(meta.pop("ground_z_px") / 2))
        out.append((pid, img, anc, meta))
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    sheet, out_dir = argv[0], os.path.abspath(argv[1])
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[2:] if a.startswith("--"))
    OPTS.update(opts)
    only = set(opts["only"].split(",")) if "only" in opts else None
    samples = int(opts.get("samples", 48))
    work = opts.get("work", os.path.join(os.path.normpath(os.path.join(HERE, "..", "..")), "build", "kit3_work"))
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    pieces = F3.pieces(sheet)
    aliases = [(p[0], p[1][1:], p[2]) for p in pieces if isinstance(p[1], str)]
    pieces = [p for p in pieces if not isinstance(p[1], str)]
    if only:
        pieces = [p for p in pieces if p[0] in only]
        aliases = [a for a in aliases if a[0] in only]
    t0 = time.time()
    if "dry" in opts:
        for pid, _b, meta in pieces:
            t = time.time()
            ctx = F3.context(sheet, pid, meta)
            F, roles = field_for(sheet, pid, ctx)
            fc = sum(len(v[0]) for v in P.faces(F).values())
            b = F.bounds([1])
            win = win_of(corners(*b)) if b else [0, 0, 0, 0]
            print(f"DRY {pid}: field {F.n} faces {fc} win {win[2]}x{win[3]} ctx {len(ctx.parts)}+{len(ctx.boxes)} "
                  f"shadow {ctx.shadow} part {ctx.part_axis} glowcopies {len(ctx.glow_copies)} {time.time() - t:.1f}s",
                  flush=True)
        print(f"DRY {sheet} Time {time.time() - t0:.0f}s", flush=True)
        return
    scene = setup(samples)
    tmp = os.path.join(work, f"_{sheet}_tmp.png")
    crops, glows, shadows, ptimes = [], [], [], {}
    for i, (pid, _b, meta) in enumerate(pieces):
        tp = time.time()
        try:
            r = render_piece(scene, sheet, pid, meta, opts, tmp)
        except Exception as e:  # report and go on, so one run lists every broken piece
            import traceback
            traceback.print_exc()
            print(f"PIECE ERROR {pid}: {type(e).__name__}: {e}", flush=True)
            continue
        if r is None or r["day"] is None:
            print(f"EMPTY {pid}", flush=True)
            continue
        m = dict(meta)
        sm = r.get("shadow") or {}
        base_m = {k: meta[k] for k in ("kind", "facing", "span", "cells") if k in meta}
        if sm.get("body"):
            shadows.append((pid, sm["body"][0], sm["body"][1], base_m | {"of": pid, "blend": "multiply"}))
        if sm.get("ground"):
            shadows.append((pid + "_ground", sm["ground"][0], sm["ground"][1],
                            base_m | {"of": pid, "blend": "multiply", "ground": True,
                                      "ground_z": int(round(r["ground_z"] * P.RZ / S))}))
        if sm.get("body") or sm.get("ground"):
            m["shadow"] = True
        if r.get("glow"):
            glows.append((pid + "_glow", r["glow"][0], r["glow"][1], dict(meta, overlay=True, of=pid)))
        crops.append((pid, r["day"][0], r["day"][1], m))
        tm = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r["times"].items()}
        tm["total"] = round(time.time() - tp, 2)
        ptimes[pid] = tm
        print(f"piece {i + 1}/{len(pieces)} {pid} {r['day'][0].shape[1]}x{r['day'][0].shape[0]} {tm} "
              f"{time.time() - t0:.0f}s", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    if "merge" in opts:
        done = {c[0] for c in crops}
        rendered = {p[0] for p in pieces}
        crops += load_sheet(out_dir, sheet, skip=rendered)
        # --noglow / --noshadow with --merge: the re-rendered pieces keep their old glow / shadow sprites
        glows += load_sheet(out_dir, sheet + "_glow", skip=set() if "noglow" in opts else {p + "_glow" for p in rendered})
        shadows += load_sheet(out_dir, sheet + "_shadow", half=True,
                              skip=set() if "noshadow" in opts else rendered | {p + "_ground" for p in rendered})
        if "noshadow" in opts:
            sp_ = os.path.join(out_dir, sheet + "_shadow.json")
            old = json.load(open(sp_))["pieces"] if os.path.exists(sp_) else {}
            for c in crops:
                if c[0] in rendered and (c[0] in old or c[0] + "_ground" in old):
                    c[3]["shadow"] = True
        aliases = [(p[0], p[1][1:], p[2]) for p in F3.pieces(sheet) if isinstance(p[1], str)]
        print(f"merged: {len(done)} new, {len(crops)} total", flush=True)
    extra = {"omitted": F3.omitted(sheet)} if F3.omitted(sheet) else {}
    index, total = pack(crops, sheet, out_dir, aliases, extra=extra)
    msg = f"saved {sheet}: {len(crops)} pieces + {len(aliases)} aliases, pages {index['pages']}, {total} sheet px"
    if glows:
        _g, gt = pack(glows, sheet + "_glow", out_dir, extra={"overlay": "additive, night and interiors",
                                                              "of_sheet": sheet, "encoding": "dst += rgb * a"})
        msg += f"; {sheet}_glow: {len(glows)}, {gt} px"
    if shadows:
        _s, st = pack(shadows, sheet + "_shadow", out_dir, extra={"of_sheet": sheet, "blend": "multiply",
                                                                  "encoding": "factor = mix(vec3(1), rgb, a)",
                                                                  "ground_shift": ground_shift(), "scale": 1.0})
        msg += f"; {sheet}_shadow: {len(shadows)}, {st} px"
    json.dump({"sheet": sheet, "samples": samples, "total_s": round(time.time() - t0, 1), "pieces": ptimes,
               "renders": TIMES}, open(os.path.join(work, f"{sheet}_times.json"), "w"), indent=1)
    print(msg + f", Time {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
