"""blender -b --python render.py -- <outdir> [male|female|both] [ref,face,facef,front,back,side,game]"""
import json
import math
import os
import sys

import bpy
import mathutils
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [D, os.path.dirname(D)]
HI = "--hi" in sys.argv
if HI:
    import build_hi as BH  # noqa: E402
import build as B  # noqa: E402
import common as C  # noqa: E402
import render_characters as R  # noqa: E402

H = 112.0
A = [a for a in sys.argv[sys.argv.index("--") + 1:] if a != "--hi"]
OUT = A[0]
WHO = [] if len(A) > 1 and A[1] == "none" else ["male", "female"] if len(A) < 2 or A[1] == "both" else [A[1]]
VIEWS = A[2].split(",") if len(A) > 2 else ["ref", "face", "facef", "front", "back", "side", "game"]
VS = 1.65 / H
BG = np.array((.19, .19, .20))
os.makedirs(OUT, exist_ok=True)


def mat():
    m = bpy.data.materials.new("vox")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = .72
    b.inputs["Specular IOR Level"].default_value = .2
    at = n.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    l.new(at.outputs["Color"], b.inputs["Base Color"])
    return m


def mesh(m):
    q, c, raw = B.greedy(m)
    n = len(q)
    me = bpy.data.meshes.new("hero")
    me.from_pydata((q.reshape(-1, 3) * VS).tolist(), [], np.arange(n * 4).reshape(-1, 4).tolist())
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    ca.data.foreach_set("color", np.repeat(np.c_[c, np.ones(n)], 4, 0).astype(np.float32).ravel())
    me.materials.append(mat())
    o = bpy.data.objects.new("hero", me)
    bpy.context.scene.collection.objects.link(o)
    return o, raw, n


def sun(e, col, ang, ray):
    d = bpy.data.lights.new("s", "SUN")
    d.energy, d.color, d.angle = e, col, math.radians(ang)
    o = bpy.data.objects.new("s", d)
    o.rotation_euler = mathutils.Vector(ray).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def studio():
    s = C.reset()
    s.cycles.samples = 24
    s.render.film_transparent = True
    s.render.filter_size = .8
    s.view_settings.view_transform = "Standard"
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.62, .60, .66, 1)
    bg.inputs[1].default_value = .34
    sun(2.7, (1, .94, .86), 32 if HI else 22, (.30, .72, -.8))
    sun(.5, (1, .88, .8), 30, (-.8, .4, -.2))
    sun(.5, (.85, .9, 1), 20, (-.3, -.8, -.4))
    bpy.ops.mesh.primitive_plane_add(size=14)
    bpy.context.active_object.is_shadow_catcher = True
    return s


def flat(px, bg):
    al = px[..., 3:4]
    px[..., :3] = px[..., :3] * al + np.array(bg) * (1 - al)
    px[..., 3] = 1
    return px


def shot(s, name, az, el, cz, ow, res):
    a, e = math.radians(az), math.radians(el)
    d = mathutils.Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    c = bpy.data.cameras.new("c")
    c.type, c.ortho_scale = "ORTHO", ow * VS
    o = bpy.data.objects.new("c", c)
    s.collection.objects.link(o)
    o.location = mathutils.Vector((0, 0, cz * VS)) + d * 8
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    px = flat(C.load_rgba(s.render.filepath), BG)
    C.save_rgba(px, s.render.filepath)
    return px


info = {}
for who in WHO:
    m = (BH if HI else B).build(who == "female")
    occ = m.mat > 0
    zz = np.nonzero(occ)
    inner = occ.copy()
    for _ in range(2):
        e = inner.copy()
        for ax in range(3):
            for sg in (1, -1):
                e &= np.roll(inner, sg, ax)
        inner = e
    info[who] = dict(voxels=int(occ.sum()), shell2=int((occ & ~inner).sum()), height=int(zz[2].max() + 1), width=int(np.ptp(zz[0]) + 1), depth=int(np.ptp(zz[1]) + 1))
    s = studio()
    o, raw, n = mesh(m)
    info[who].update(faces=raw, quads=n)
    BODY = (58, 126, (480, 960))
    spec = dict(ref=(-34, 20, *BODY), front=(0, 5, *BODY), side=(-90, 5, *BODY), back=(150, 18, *BODY),
                face=(-34, 14, 101, 46, (760, 760)), facef=(0, 5, 101, 46, (760, 760)))
    v = {k: shot(s, f"{who}_{k}", *a) for k, a in spec.items() if k in VIEWS}
    if "game" in VIEWS:
        g = C.reset()
        g.cycles.samples = 48
        g.render.film_transparent = True
        cam = C.camera(256, 256, base_from_bottom=44, ss=1)
        C.lights()
        o, _, _ = mesh(m)
        yaws = R.row_yaws(cam)
        fr = []
        for r in range(8):
            o.rotation_euler = (0, 0, yaws[r] + math.pi)
            p = os.path.join(OUT, "_t.png")
            g.render.filepath = p
            bpy.ops.render.render(write_still=True)
            fr.append(flat(C.load_rgba(p)[50:236, 70:186], (.30, .38, .22)))
        os.remove(p)
        C.save_rgba(np.concatenate(fr, 1), os.path.join(OUT, who + "_game.png"))
        big = np.repeat(np.repeat(np.concatenate(fr[3:7], 1), 3, 0), 3, 1)
        C.save_rgba(big, os.path.join(OUT, who + "_game3x.png"))
    for nm, keys in (("board", ("ref", "front", "side", "back")), ("faces", ("face", "facef"))):
        ims = [v[k] for k in keys if k in v]
        if ims:
            C.save_rgba(np.concatenate(ims, 1), os.path.join(OUT, f"{who}_{nm}.png"))
if WHO == ["male", "female"]:
    for k in ("game3x", "game"):
        if "game" in VIEWS:
            C.save_rgba(np.concatenate([C.load_rgba(os.path.join(OUT, f"{w}_{k}.png")) for w in ("female", "male")], 0), os.path.join(OUT, f"both_{k}.png"))
    # the pair next to the reference at the same height
    def ref(n, x0, x1, y0, y1, h):
        px = C.load_rgba(os.path.join(os.path.dirname(OUT), n))[y0:y1, x0:x1]
        yi = (np.arange(h) * px.shape[0] / h).astype(int)
        xi = (np.arange(int(px.shape[1] * h / px.shape[0])) * px.shape[0] / h).astype(int)
        return px[yi][:, xi]
    row = []
    for w, y0, y1 in (("male", 0, 440), ("female", 440, 882)):
        im = C.load_rgba(os.path.join(OUT, w + "_ref.png"))
        row += [ref("2.png", 0, 196, y0, y1, 960), im]
        old = os.path.join(os.path.dirname(OUT), "r5_1.3", w + "_ref.png")
        if HI and os.path.exists(old):
            row.append(C.load_rgba(old))
    C.save_rgba(np.concatenate(row, 1), os.path.join(OUT, "compare.png"))
print("INFO", json.dumps(info))
json.dump(info, open(os.path.join(OUT, "info.json"), "w"), indent=1)
