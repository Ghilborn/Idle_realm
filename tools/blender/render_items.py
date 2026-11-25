"""Renders item icons for the Bag tab and paperdoll (original, procedural art).

    blender -b --python tools/blender/render_items.py -- <out_dir> [only_name]

Each icon is a 96x96 transparent PNG named after the item (or gear base): logs and ores
per material, weapons, armour, clothing, jewelry, tools and supplies. Same light as the
terrain (upper left), seen from a 3/4 angle.
"""
import math
import os
import sys

import bpy
import mathutils

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import weapon_models as WM  # noqa: E402

SIZE = 96
VOXEL = 0.0

ORES = {
    "copper_ore": [(0.0, "#4a2614"), (0.5, "#9a5226"), (1.0, "#d98a4a")],
    "iron_ore": [(0.0, "#2a2422"), (0.5, "#5e4a42"), (1.0, "#8a6a5a")],
    "silver_ore": [(0.0, "#4a4c52"), (0.5, "#a0a4ac"), (1.0, "#e6e8ee")],
    "gold_ore": [(0.0, "#5a3e10"), (0.5, "#c08a20"), (1.0, "#f2d060")],
    "mithril_ore": [(0.0, "#1e3a44"), (0.5, "#4a8a9a"), (1.0, "#a6e2ee")],
    "starsteel_ore": [(0.0, "#24203a"), (0.5, "#5a4e9a"), (1.0, "#c8b8ff")],
    "voidstone": [(0.0, "#080610"), (0.5, "#2a1838"), (1.0, "#7a3aa0")],
}
WOODS = {
    "logs": ("#4a3420", "#c8a878"),
    "oak_logs": ("#3e2a18", "#b08a58"),
    "ash_logs": ("#6a5e50", "#e0d2b8"),
    "ironbark_logs": ("#2a2622", "#7a6a5a"),
    "heartwood_logs": ("#4a1414", "#c85a3a"),
}
METAL = [(0.0, "#3a3c42"), (0.5, "#8a8e98"), (1.0, "#d8dce4")]
LEATHER = [(0.0, "#3a2414"), (0.5, "#6e4626"), (1.0, "#9a6a40")]
CLOTH = [(0.0, "#4a3a2a"), (0.5, "#8a7458"), (1.0, "#b8a07a")]
WOOD = [(0.0, "#3a2614"), (0.5, "#6a4a2a"), (1.0, "#9a7448")]
GOLDM = [(0.0, "#6a4a10"), (0.5, "#c8962a"), (1.0, "#f6dc7a")]


def icon_camera():
    scene = bpy.context.scene
    scene.render.resolution_x = SIZE
    scene.render.resolution_y = SIZE
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.3
    cam = bpy.data.objects.new("Cam", cam_data)
    rot = mathutils.Euler((math.radians(58), 0.0, math.radians(30)), "XYZ")
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0.0, 0.0, 30.0))
    scene.collection.objects.link(cam)
    scene.camera = cam


def mat(name, ramp, scale=4.0, bump=0.4, rough=0.6, spec=0.4, seed=0):
    return C.noise_material(name, ramp, scale=scale, fine_scale=scale * 5, bump=bump, roughness=rough, specular=spec, seed=seed)


def box(size, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    return o


def lay_flat(objs, length=2.0, angle=None, tilt=None):
    """Group a long item (built along +Z, broad face toward -Y) and turn it to lie along
    the icon's diagonal, broad face to the camera, scaled to fill the icon."""
    empty = bpy.data.objects.new("Group", None)
    bpy.context.scene.collection.objects.link(empty)
    for o in objs:
        o.parent = empty
    cam = bpy.context.scene.camera.matrix_world.to_3x3()
    along = (cam @ mathutils.Vector((1.0, 1.0, 0.0))).normalized()
    toward = (cam @ mathutils.Vector((0.0, 0.0, 1.0))).normalized()
    side = toward.cross(along).normalized()
    basis = mathutils.Matrix((side, -toward, along)).transposed()
    empty.matrix_world = basis.to_4x4() @ mathutils.Matrix.Scale(2.5 / max(length, 0.5), 4)
    return empty


# --- Builders -------------------------------------------------------------------------

def blade_weapon(length, width, guard=0.32, grip=0.28):
    steel = mat("steel", METAL, scale=10.0, bump=0.15, rough=0.25, spec=0.9)
    hilt = mat("hilt", LEATHER, scale=8.0)
    brass = mat("brass", GOLDM, scale=6.0, rough=0.3, spec=0.8)
    parts = []
    if VOXEL > 0.0:
        width *= 0.32  # voxels widen thin blades; keep swords slender
    blade = C.cone(width, width * 0.15, length, (0, 0, length / 2.0 + 0.05), verts=4)
    blade.scale = (1.0, 0.18, 1.0)
    parts.append(C.assign(blade, steel))
    parts.append(C.assign(box((guard, 0.07, 0.06), (0, 0, 0.03)), brass))
    parts.append(C.assign(C.cylinder(0.045, grip, (0, 0, -grip / 2.0)), hilt))
    parts.append(C.assign(C.ico(0.07, (0, 0, -grip - 0.03), 2), brass))
    return lay_flat(parts, length=max(length + grip, 1.6))


def build_weapon(base):
    if base == "dagger":
        return blade_weapon(0.75, 0.11, 0.22, 0.24)
    if base == "shortsword":
        return blade_weapon(1.0, 0.12)
    if base == "longsword":
        return blade_weapon(1.35, 0.13)
    if base == "greatsword":
        return blade_weapon(1.7, 0.17, 0.45, 0.45)
    wood = mat("wood", WOOD, scale=6.0, bump=0.5)
    steel = mat("steel", METAL, scale=10.0, bump=0.2, rough=0.3, spec=0.9)
    if base in ("staff", "greatstaff"):
        parts = [C.assign(C.cylinder(0.05, 1.9, (0, 0, 0)), wood)]
        C.roughen(parts[0], amount=0.012, scale=8.0, seed=3, levels=1)
        if base == "greatstaff":
            gem = C.ico(0.13, (0, 0, 1.0), 1)
            parts.append(C.assign(gem, C.flat_material("gem", "#5aa0ff", 0.1)))
            for i in range(3):
                a = i * math.tau / 3
                parts.append(C.branch((0, 0, 0.82), (math.cos(a) * 0.12, math.sin(a) * 0.12, 1.08), 0.03, 0.01, wood))
        return lay_flat(parts, length=2.0)
    if base == "hatchet":
        parts = [C.assign(C.cylinder(0.045, 1.2, (0, 0, 0)), wood)]
        head = box((0.36, 0.08, 0.26), (0.16, 0, 0.48))
        parts.append(C.assign(head, steel))
        return lay_flat(parts, length=1.75)
    if base == "mace":
        parts = [C.assign(C.cylinder(0.045, 1.1, (0, 0, 0)), wood)]
        head = C.ico(0.2, (0, 0, 0.62), 2)
        C.roughen(head, amount=0.06, scale=6.0, seed=7, levels=1, ridged=True)
        parts.append(C.assign(head, steel))
        return lay_flat(parts, length=1.75)
    if base == "longbow":
        curve = bpy.data.curves.new("bow", "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.035
        sp = curve.splines.new("BEZIER")
        sp.bezier_points.add(2)
        pts = [(0, 0, -0.95), (0.32, 0, 0), (0, 0, 0.95)]
        for p, co in zip(sp.bezier_points, pts):
            p.co = co
            p.handle_left_type = p.handle_right_type = "AUTO"
        bow = bpy.data.objects.new("bow", curve)
        bpy.context.scene.collection.objects.link(bow)
        bow.data.materials.append(wood)
        string = C.assign(C.cylinder(0.006, 1.9, (0, 0, 0)), C.flat_material("string", "#d8d0b8"))
        return lay_flat([bow, string], length=2.0)
    if base == "pickaxe":
        parts = [C.assign(C.cylinder(0.045, 1.2, (0, 0, 0)), wood)]
        for s in (-1, 1):
            parts.append(C.assign(C.cone(0.07, 0.01, 0.45, (s * 0.22, 0, 0.55), verts=6, rotation=(0, s * math.radians(100), 0)), steel))
        return lay_flat(parts, length=1.75)
    return None


def torso(colors, plate=False, robe=False):
    m = mat("torso", colors, scale=6.0 if not plate else 12.0, bump=0.4, rough=0.6 if not plate else 0.25, spec=0.4 if not plate else 0.9)
    parts = []
    if not robe:
        body = C.cylinder(0.42, 0.95, (0, 0, 0.1), verts=24)
        body.scale = (1.0, 0.62, 1.0)
    else:
        body = C.cone(0.62, 0.36, 1.45, (0, 0, -0.05), verts=24)
        body.scale = (1.0, 0.62, 1.0)
    C.roughen(body, amount=0.02, scale=5.0, seed=4, levels=1)
    parts.append(C.assign(body, m))
    for s in (-1, 1):
        sh = C.ico(0.22, (s * 0.46, 0, 0.5), 2)
        sh.scale = (1.0, 0.8, 0.7)
        parts.append(C.assign(sh, m))
        sleeve = C.cylinder(0.12, 0.55, (s * 0.55, 0, 0.18), rotation=(0, s * math.radians(12), 0))
        parts.append(C.assign(sleeve, m))
    return parts


def build_armor(base):
    if base == "cloth_armor":
        return torso(CLOTH, robe=True)
    if base == "leather_armor":
        return torso(LEATHER)
    if base == "steel_armor":
        return torso(METAL, plate=True)
    return None


def build_accessory(base):
    leather = mat("leather", LEATHER, scale=8.0)
    cloth = mat("cloth", [(0.0, "#2a3a5a"), (0.5, "#3e5480"), (1.0, "#6a80a8")], scale=8.0)
    gold = mat("gold", GOLDM, scale=6.0, rough=0.25, spec=0.9)
    if base == "gloves":
        parts = []
        for s in (-1, 1):
            hand = box((0.32, 0.14, 0.4), (s * 0.3, 0, 0))
            C.roughen(hand, amount=0.02, scale=6.0, seed=s + 5, levels=2)
            parts.append(C.assign(hand, leather))
            for f in range(4):
                parts.append(C.assign(C.cylinder(0.04, 0.22, (s * 0.3 + (f - 1.5) * 0.075, 0, 0.3)), leather))
            parts.append(C.assign(C.cylinder(0.04, 0.18, (s * 0.3 - s * 0.19, 0, 0.08), rotation=(0, s * 0.8, 0)), leather))
        return parts
    if base == "cap":
        top = C.ico(0.45, (0, 0, 0), 3)
        top.scale = (1.0, 1.0, 0.75)
        brim = C.cylinder(0.58, 0.04, (0, 0, -0.1), verts=24)
        return [C.assign(top, leather), C.assign(brim, leather)]
    if base == "boots":
        parts = []
        for s in (-1, 1):
            parts.append(C.assign(box((0.22, 0.24, 0.55), (s * 0.22, 0, 0.1)), leather))
            parts.append(C.assign(box((0.22, 0.45, 0.16), (s * 0.22, -0.13, -0.18)), leather))
        return parts
    if base == "cloak":
        c = C.cone(0.7, 0.18, 1.5, (0, 0, 0), verts=24)
        c.scale = (1.0, 0.45, 1.0)
        C.roughen(c, amount=0.04, scale=4.0, seed=9, levels=2)
        clasp = C.ico(0.07, (0, -0.15, 0.7), 2)
        return [C.assign(c, cloth), C.assign(clasp, gold)]
    if base == "sash":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.07, location=(0, 0, 0))
        t = bpy.context.active_object
        t.scale = (1.0, 0.7, 1.4)
        return [C.assign(C.smooth(t), mat("sash", [(0.0, "#5a1414"), (1.0, "#b83a2a")], scale=8.0))]
    if base == "ring":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.07, location=(0, 0, 0), rotation=(math.radians(70), 0, 0))
        band = C.smooth(bpy.context.active_object)
        gem = C.ico(0.12, (0, -0.05, 0.38), 1)
        return [C.assign(band, gold), C.assign(gem, C.flat_material("ruby", "#c41a2a", 0.05))]
    if base == "necklace":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.025, location=(0, 0, 0.1), rotation=(math.radians(80), 0, 0))
        chain = bpy.context.active_object
        pend = C.ico(0.13, (0, -0.05, -0.5), 1)
        return [C.assign(chain, gold), C.assign(pend, C.flat_material("sapphire", "#2a5ac8", 0.05))]
    if base == "bracelet":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.09, location=(0, 0, 0), rotation=(math.radians(65), 0, 0))
        return [C.assign(C.smooth(bpy.context.active_object), gold)]
    return None


def build_ore(item):
    r = C.rng(hash(item) % 1000)
    m = C.noise_material(item, ORES[item], scale=5.0, fine_scale=30.0, bump=0.9, roughness=0.4, specular=0.7)
    parts = []
    for i in range(5):
        a = i * math.tau / 5 + r.uniform(-0.3, 0.3)
        d = 0.3 if i else 0.0
        rad = r.uniform(0.2, 0.3)
        o = C.ico(rad, (math.cos(a) * d, math.sin(a) * d, rad * 0.6 + (0.15 if i == 0 else 0)), 2)
        C.roughen(o, amount=rad * 0.35, scale=2.0 / rad, seed=i, levels=1, ridged=True)
        parts.append(C.assign(o, m))
    return parts


INGOT_METAL = {"copper_ingot": "copper_ore", "iron_ingot": "iron_ore", "silver_ingot": "silver_ore",
               "gold_ingot": "gold_ore", "mithril_ingot": "mithril_ore", "starsteel_ingot": "starsteel_ore",
               "voidsteel_ingot": "voidstone"}


def build_ingot(item):
    """A small stack of cast bars (trapezoid blocks) in the metal's colours."""
    ramp = ORES[INGOT_METAL[item]]
    m = mat(item, [(0.0, ramp[1][1]), (0.6, ramp[2][1]), (1.0, "#ffffff")], scale=8.0, bump=0.2, rough=0.28, spec=0.9)
    parts = []
    for (x, y, z, a) in ((-0.28, 0.0, 0.0, 0.0), (0.28, 0.0, 0.0, 0.0), (0.0, 0.0, 0.26, 90.0)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, z + 0.13))
        o = bpy.context.active_object
        o.scale = (0.5, 0.95, 0.26)
        o.rotation_euler = (0, 0, math.radians(a))
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        for v in o.data.vertices:  # narrower on top: a cast bar
            if v.co.z > 0:
                v.co.x *= 0.72
                v.co.y *= 0.86
        bev = o.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.03
        bev.segments = 2
        parts.append(C.assign(o, m))
    return parts


def build_logs(item):
    bark_c, end_c = WOODS[item]
    bark = C.noise_material(item, [(0.0, "#140c06"), (0.5, bark_c), (1.0, end_c)], scale=6.0, fine_scale=40.0, bump=0.8)
    end = C.flat_material(item + "_end", end_c, 0.8)
    parts = []
    for (x, z) in ((-0.2, 0.0), (0.2, 0.0), (0.0, 0.3)):
        log = C.cylinder(0.19, 1.3, (x, 0, z), rotation=(math.radians(90), 0, 0))
        C.roughen(log, amount=0.01, scale=10.0, seed=int(x * 10), levels=1)
        parts.append(C.assign(log, bark))
        cap = C.cylinder(0.17, 0.02, (x, -0.66, z), rotation=(math.radians(90), 0, 0))
        parts.append(C.assign(cap, end))
    return parts


def build_misc(item):
    if item == "bandage":
        o = C.cylinder(0.32, 0.4, (0, 0, 0), rotation=(math.radians(80), 0, 0), verts=24)
        tail = box((0.25, 0.02, 0.4), (0.2, 0.0, -0.35))
        m = C.noise_material("band", [(0.0, "#c8c0b0"), (1.0, "#f4f0e8")], scale=20.0, bump=0.3)
        return [C.assign(o, m), C.assign(tail, m)]
    if item == "cloth":
        o = box((0.9, 0.6, 0.35), (0, 0, 0))
        C.roughen(o, amount=0.02, scale=4.0, seed=2, levels=2)
        return [C.assign(o, mat("bolt", [(0.0, "#3a4a6a"), (0.5, "#5a6e98"), (1.0, "#8aa0c8")], scale=14.0))]
    if item == "leather":
        bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0, 0, 0))
        o = bpy.context.active_object
        C.roughen(o, amount=0.15, scale=2.0, seed=5, levels=3)
        return [C.assign(o, mat("hide", LEATHER, scale=6.0, bump=0.6))]
    if item.startswith("deed"):
        roll = C.cylinder(0.18, 1.2, (0, 0, 0), rotation=(0, math.radians(90), math.radians(-30)))
        ribbon = C.cylinder(0.19, 0.08, (0, 0, 0), rotation=(0, math.radians(90), math.radians(-30)))
        seal = C.ico(0.09, (0.02, -0.18, 0.05), 2)
        return [C.assign(roll, mat("parch", [(0.0, "#a08a5a"), (1.0, "#e8d8a8")], scale=8.0)),
                C.assign(ribbon, C.flat_material("ribbon", "#8a1a1a", 0.6)), C.assign(seal, C.flat_material("seal", "#a01818", 0.3))]
    if item == "quest_keepsake":
        gold = mat("locket", GOLDM, scale=10.0, rough=0.25, spec=1.0)
        body = C.ico(0.42, (0, 0, 0), 3)
        body.scale = (1.0, 0.34, 1.25)
        ring = C.cylinder(0.12, 0.05, (0, 0, 0.62), rotation=(math.radians(90), 0, 0), verts=20)
        gem = C.ico(0.1, (0, -0.16, 0.0), 2)
        return [C.assign(body, gold), C.assign(ring, gold), C.assign(gem, C.flat_material("lgem", "#b01830", 0.2))]
    if item == "quest_package":
        paper = mat("parcel", [(0.0, "#6a4a2a"), (1.0, "#b08a5a")], scale=9.0)
        ribbon = C.flat_material("pribbon", "#a01820", 0.5)
        parts = [C.assign(box((0.95, 0.7, 0.55), (0, 0, 0)), paper)]
        parts.append(C.assign(box((0.1, 0.72, 0.57), (0, 0, 0)), ribbon))
        parts.append(C.assign(box((0.97, 0.1, 0.57), (0, 0, 0)), ribbon))
        parts.append(C.assign(C.ico(0.12, (0, -0.02, 0.32), 2), ribbon))
        return parts
    if item == "quest_remains":
        bone = mat("bone", [(0.0, "#8a806a"), (1.0, "#e8dfc8")], scale=14.0)
        dark = C.flat_material("sock", "#17130f", 0.9)
        skull = C.ico(0.42, (0, 0, 0.12), 3)
        skull.scale = (1.0, 0.95, 1.05)
        jaw = box((0.42, 0.34, 0.16), (0, -0.04, -0.34))
        parts = [C.assign(skull, bone), C.assign(jaw, bone)]
        parts.append(C.assign(C.ico(0.11, (-0.17, -0.36, 0.16), 2), dark))
        parts.append(C.assign(C.ico(0.11, (0.17, -0.36, 0.16), 2), dark))
        parts.append(C.assign(box((0.07, 0.05, 0.1), (0, -0.4, -0.04)), dark))
        return parts
    if item == "gold":
        parts = []
        coin = mat("coin", GOLDM, scale=10.0, rough=0.2, spec=1.0)
        r = C.rng(7)
        for i in range(9):
            parts.append(C.assign(C.cylinder(0.16, 0.04, (r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), i * 0.035), verts=20), coin))
        return parts
    return None




# --- Fishing ---------------------------------------------------------------------------

# (body ramp, length, height, thickness, fin colour, extras)
FISH = {
    "sardine": ([(0.0, "#3f5f7f"), (0.5, "#8fb0c8"), (1.0, "#dfeaf0")], 1.0, 0.16, 0.11, "#9ab4c4", ()),
    "perch": ([(0.0, "#2f4a22"), (0.5, "#6f8a3a"), (1.0, "#c8c070")], 1.0, 0.25, 0.14, "#d9742a", ("stripes",)),
    "trout": ([(0.0, "#4a4a2a"), (0.5, "#8a8a50"), (1.0, "#e0d4a0")], 1.2, 0.22, 0.14, "#b89a5a", ("spots",)),
    "salmon": ([(0.0, "#8a5a5a"), (0.5, "#c88a82"), (1.0, "#f0cfc6")], 1.4, 0.26, 0.16, "#b86a62", ()),
    "tuna": ([(0.0, "#16223f"), (0.5, "#3a5278"), (1.0, "#b8c8d8")], 1.5, 0.36, 0.22, "#2a3a5a", ("finlets",)),
    "swordfish": ([(0.0, "#1f3050"), (0.5, "#4a6a90"), (1.0, "#c8d4e0")], 1.5, 0.3, 0.18, "#2a3a5a", ("bill",)),
    "moonpike": ([(0.0, "#8aa0c8"), (0.5, "#d0e0f4"), (1.0, "#ffffff")], 1.6, 0.2, 0.13, "#7fb0ff", ("glow",)),
}


def build_fish(name):
    ramp, length, height, thick, fin, extras = FISH[name]
    skin = mat("skin_" + name, ramp, scale=18.0, bump=0.25, rough=0.35, spec=0.7)
    fins = C.flat_material("fin_" + name, fin, 0.5)
    L = length
    parts = []
    body = C.ico(0.5, (0, 0, 0), 3)
    body.scale = (height * 2.0, thick * 2.0, L)
    parts.append(C.assign(body, skin))
    tail = C.cone(height * 1.5, 0.02, L * 0.3, (0, 0, -L * 0.62), verts=12, rotation=(0, 0, 0))
    tail.scale = (1.0, 0.18, 1.0)
    parts.append(C.assign(tail, fins))
    dorsal = box((height * 0.55, 0.025, L * 0.28), (height * 0.95, 0, L * 0.05))
    parts.append(C.assign(dorsal, fins))
    belly = box((height * 0.4, 0.025, L * 0.16), (-height * 0.8, 0, -L * 0.12))
    parts.append(C.assign(belly, fins))
    eye_z = L * 0.34
    parts.append(C.assign(C.ico(0.05, (height * 0.2, -thick * 0.95, eye_z), 2), C.flat_material("eyew", "#f4f4ee", 0.3)))
    parts.append(C.assign(C.ico(0.028, (height * 0.2, -thick * 1.02, eye_z), 2), C.flat_material("eyep", "#101010", 0.2)))
    if "stripes" in extras:
        for i in range(4):
            s = box((height * 1.9, 0.01, 0.05), (0, -thick * 0.96, L * (0.2 - i * 0.14)))
            parts.append(C.assign(s, C.flat_material("stripe", "#1c2a14", 0.7)))
    if "spots" in extras:
        r = C.rng(5)
        for i in range(9):
            sp = C.ico(0.025, (r.uniform(-height * 0.5, height * 0.8), -thick * 0.97, r.uniform(-L * 0.3, L * 0.3)), 1)
            parts.append(C.assign(sp, C.flat_material("spot", "#2a1c12", 0.8)))
    if "finlets" in extras:
        for i in range(4):
            parts.append(C.assign(box((0.05, 0.02, 0.1), (height * 0.5, 0, -L * (0.3 + i * 0.05))), C.flat_material("finlet", "#e8c030", 0.5)))
    if "bill" in extras:
        bill = C.cone(0.04, 0.005, L * 0.55, (0, 0, L * 0.74), verts=8, rotation=(math.pi, 0, 0))
        parts.append(C.assign(bill, C.flat_material("bill", "#7a8aa0", 0.3)))
    if "glow" in extras:
        halo = C.ico(0.52, (0, 0, 0), 2)
        halo.scale = (height * 2.16, thick * 2.3, L * 1.08)
        parts.append(C.assign(halo, C.flat_material("halo", "#bcd8ff", 0.9)))
    return lay_flat(parts, length=L + 0.4)


def build_pearl():
    pearl = C.ico(0.4, (0, 0, 0), 4)
    shine = C.ico(0.08, (-0.14, -0.3, 0.2), 2)
    shell = C.ico(0.55, (0, 0, -0.45), 2)
    shell.scale = (1.0, 1.0, 0.35)
    return [C.assign(pearl, C.flat_material("pearl", "#14141c", 0.08)), C.assign(shine, C.flat_material("shine", "#ffffff", 0.2)),
            C.assign(shell, mat("shell", [(0.0, "#6a5a6a"), (1.0, "#d8c8d8")], scale=12.0))]


def build_rod():
    bamboo = mat("bamboo", [(0.0, "#7a5a2a"), (0.5, "#b8924a"), (1.0, "#e0c070")], scale=14.0, bump=0.3)
    cork = C.flat_material("cork", "#6a4a2a", 0.8)
    metalm = mat("reel", METAL, scale=10.0, bump=0.1, rough=0.3, spec=0.9)
    pole = C.cone(0.05, 0.012, 2.0, (0, 0, 0.1), verts=10)
    parts = [C.assign(pole, bamboo)]
    for k in range(5):
        parts.append(C.assign(C.cylinder(0.055 - k * 0.006, 0.04, (0, 0, -0.6 + k * 0.45), verts=10), cork if k == 0 else bamboo))
    parts.append(C.assign(C.cylinder(0.3, 0.5, (0, 0, -0.55), verts=10), cork) if False else C.assign(C.cylinder(0.065, 0.45, (0, 0, -0.78), verts=10), cork))
    reel = C.cylinder(0.16, 0.12, (0.0, -0.1, -0.35), rotation=(math.pi / 2, 0, 0), verts=18)
    parts.append(C.assign(reel, metalm))
    line = C.cylinder(0.008, 0.9, (0.02, 0.0, 1.55), verts=4)
    parts.append(C.assign(line, C.flat_material("line", "#e8e4d4", 0.6)))
    return lay_flat(parts, length=2.3)


VOX_ICON_SPECS = {
    # id -> (rot_deg (rx, ry, rz) in icon camera space so every icon reads cleanly!)
    "sword":        (-90,  40,  76),
    "dagger":       (-90,  40,  76),
    "battle_axe":   ( 90, -38,  80),
    "spear":        (  0,  42,  82),
    "mace":         ( 90, -38,  22),
    "quarterstaff": (  0,  42,  18),
    "mage_staff":   (  0,  40,  22),
    "bardiche":     (  0,  38, -82),
    "bow":          (  0,  34,  86),
    "shield":       (  0,   0, 174),
    "quiver":       (  0, -24,  12),
    "spell_focus":  ( 14, -10,  30),
    "spellbook":    ( 52, -14,  18),
}


def build_vox_weapon_icon(wid):
    """Build an A 2.0 fine-voxel weapon/offhand icon centered and framed for the 96x96 icon camera."""
    sc = bpy.context.scene
    # Use a crisp front-3/4 studio camera aligned to the item's best silhouette
    cam = sc.camera
    cam.rotation_euler = mathutils.Euler((math.radians(82), 0.0, 0.0), "XYZ")
    cam.location = cam.rotation_euler.to_matrix() @ mathutils.Vector((0.0, 0.0, 10.0))

    piv = bpy.data.objects.new(f"icon_{wid}", None)
    sc.collection.objects.link(piv)
    if wid == "shield":
        objs = WM.build_shield_objects(f"ic_{wid}", parent=piv)
    else:
        objs = WM.GRIDS[wid]().to_blender(f"ic_{wid}", parent=piv)
    rx, ry, rz = VOX_ICON_SPECS[wid]
    piv.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    bpy.context.view_layer.update()

    # Center bounding box at origin and scale ortho camera cleanly to fill 96x96 with crisp margin
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    cz = 0.5 * (min(p.z for p in pts) + max(p.z for p in pts))
    piv.location = (-cx, -cy, -cz)
    bpy.context.view_layer.update()

    inv = cam.matrix_world.inverted()
    reach = 0.0
    for o in objs:
        for v in o.data.vertices:
            p = inv @ (o.matrix_world @ v.co)
            reach = max(reach, abs(p.x), abs(p.y))
    cam.data.ortho_scale = max(0.1, reach * 2.0 * 1.12)
    return piv


def items():
    """(name, builder) for every icon."""
    out = []
    for o in ORES:
        out.append((o, lambda o=o: build_ore(o)))
    for i in INGOT_METAL:
        out.append((i, lambda i=i: build_ingot(i)))
    for w in WOODS:
        out.append((w, lambda w=w: build_logs(w)))
    for wid in VOX_ICON_SPECS:
        out.append((wid, lambda wid=wid: build_vox_weapon_icon(wid)))
    for b in ("shortsword", "longsword", "greatsword", "staff", "greatstaff", "longbow", "hatchet", "pickaxe"):
        out.append((b, lambda b=b: build_weapon(b)))
    for b in ("cloth_armor", "leather_armor", "steel_armor"):
        out.append((b, lambda b=b: build_armor(b)))
    for b in ("gloves", "cap", "boots", "cloak", "sash", "ring", "necklace", "bracelet"):
        out.append((b, lambda b=b: build_accessory(b)))
    for m in ("bandage", "cloth", "leather", "deed", "gold", "quest_keepsake", "quest_package", "quest_remains"):
        out.append((m, lambda m=m: build_misc(m)))
    for n in FISH:
        out.append((n, lambda n=n: build_fish(n)))
    out.append(("pearl", build_pearl))
    out.append(("fishing_rod", build_rod))
    return out


def _fit(cam):
    """Zooms out just enough that every part of the item is inside the icon."""
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    reach = 0.0
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        for v in o.data.vertices:
            p = inv @ (o.matrix_world @ v.co)
            reach = max(reach, abs(p.x), abs(p.y))
    cam.data.ortho_scale = max(cam.data.ortho_scale, reach * 2.0 * 1.06)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    global VOXEL
    voxel = 0.0
    for a in [a for a in argv[1:] if a.startswith("--voxel=")]:
        voxel = VOXEL = float(a.split("=")[1])
    rest = [a for a in argv[1:] if not a.startswith("--")]
    only = set(rest)
    os.makedirs(out_dir, exist_ok=True)
    for name, fn in items():
        if only and name not in only:
            continue
        C.reset()
        bpy.context.scene.cycles.samples = 24 if name in VOX_ICON_SPECS else 32
        bpy.context.scene.render.use_persistent_data = False
        icon_camera()
        if voxel > 0.0 and name not in VOX_ICON_SPECS:
            bpy.context.scene.camera.data.ortho_scale *= 1.2  # voxels add bulk; keep everything in frame
        C.lights(strength=3.4)
        fn()
        if voxel > 0.0 and name not in VOX_ICON_SPECS:
            import voxelize
            voxelize.voxelize([o for o in bpy.data.objects if o.type == "MESH"], voxel)
            _fit(bpy.context.scene.camera)
        C.render(os.path.join(out_dir, f"{name}.png"))
        print("icon", name, flush=True)


main()
