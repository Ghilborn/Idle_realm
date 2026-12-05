"""Mock-up stills of the hero asleep (for approval only): under the covers in a bed, and on the ground.
blender -b --python tools/blender/sleep_mockup.py -- <out dir>"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hero_base"))
import common as C  # noqa: E402
import render_characters as R  # noqa: E402
import hero_model as OLD  # noqa: E402
import rig as HR  # noqa: E402
VOX = 0.0225
_mats = {}


def mat(hex_, rough=0.85):
    if hex_ not in _mats:
        m = bpy.data.materials.new(hex_)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        lin = [((int(hex_[i:i + 2], 16) / 255.0) ** 2.2) for i in (0, 2, 4)]
        b.inputs["Base Color"].default_value = (*lin, 1.0)
        b.inputs["Roughness"].default_value = rough
        _mats[hex_] = m
    return _mats[hex_]


def cubes(cells, size, hex_, turn):
    """One mesh of small cubes at `cells` (centres), turned by `turn`."""
    verts, faces = [], []
    h = size / 2.0
    for c in cells:
        n = len(verts)
        for dz in (-h, h):
            for dx, dy in ((-h, -h), (h, -h), (h, h), (-h, h)):
                verts.append(turn @ Vector((c[0] + dx, c[1] + dy, c[2] + dz)))
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(n + i for i in f))
    me = bpy.data.meshes.new("c")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat(hex_))
    o = bpy.data.objects.new("c", me)
    bpy.context.collection.objects.link(o)
    return o


def block(x0, x1, y0, y1, z0, z1, shades, turn, rng, size=VOX * 2):
    """A voxel box (only its shell), each voxel in one of a few tones of the same colour."""
    by = {s: [] for s in shades}
    nx, ny, nz = (max(1, round((b - a) / size)) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                if i in (0, nx - 1) or j in (0, ny - 1) or k in (0, nz - 1):
                    tone = shades[0] if rng.random() < 0.7 else rng.choice(shades)
                    by[tone].append((x0 + (i + 0.5) * size, y0 + (j + 0.5) * size, z0 + (k + 0.5) * size))
    for s, cells in by.items():
        if cells:
            cubes(cells, size, s, turn)


def body_points():
    deps = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is not None:
            e = o.evaluated_get(deps)
            out += [e.matrix_world @ v.co for v in e.data.vertices]
    return out


def blanket(points, turn, top, half_w, from_y, to_y, rng):
    """A quilt draped over the sleeper: its height follows what lies under it, the sides hang."""
    size = VOX * 2
    inv = turn.inverted()
    local = [inv @ p for p in points]
    nx, ny = round((half_w * 2 + 0.12) / size), round((to_y - from_y) / size)
    h = [[top + 0.035] * ny for _ in range(nx)]
    for p in local:
        i, j = int((p.x + half_w + 0.06) / size), int((p.y - from_y) / size)
        if 0 <= i < nx and 0 <= j < ny:
            h[i][j] = max(h[i][j], p.z + 0.035)
    for _ in range(5):  # cloth bridges the gaps and falls away softly
        new = [row[:] for row in h]
        for i in range(nx):
            for j in range(ny):
                near = [h[a][b] for a in range(max(0, i - 1), min(nx, i + 2)) for b in range(max(0, j - 1), min(ny, j + 2))]
                new[i][j] = max(h[i][j], sum(near) / len(near), max(near) - size * 0.7)
        h = new
    tones = {"8f2f2c": [], "9c3a33": [], "7e2725": [], "d9c9a4": [], "b8963f": []}
    for i in range(nx):
        for j in range(ny):
            x, y = -half_w - 0.06 + (i + 0.5) * size, from_y + (j + 0.5) * size
            edge = i in (0, 1, nx - 2, nx - 1) or j >= ny - 2  # (sides and foot hang down)
            z = h[i][j]
            low = top - 0.2 if edge else top - size * 2  # (solid to the bed: nothing shows under it)
            if j < 3:
                tone = "d9c9a4"  # the sheet turned down over the top
            elif j in (3, 4) or j in (ny - 5, ny - 4):
                tone = "b8963f"
            else:
                tone = ("8f2f2c", "9c3a33", "7e2725")[0 if rng.random() < 0.75 else rng.randint(1, 2)]
            k = low
            while k < z:
                tones[tone].append((x, y, k + size / 2))
                k += size
            tones[tone].append((x, y, z))
    for s, cells in tones.items():
        cubes(cells, size, s, turn)


def lay(rig, pose, turn, roll, at):
    """Poses the rig lying down: head towards local -Y, rolled about its own length (0 = on the back)."""
    rig.pose(pose, 0.0)
    root = rig.j["root"]
    root.matrix_basis = Matrix.Translation(turn @ Vector(at)) @ turn @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Z")
    bpy.context.view_layer.update()


def scene(out, name, build):
    R._mats.clear()
    OLD._mats.clear()
    HR.M._mats.clear() if hasattr(HR.M, "_mats") else None
    _mats.clear()
    C.reset()
    s = bpy.context.scene
    s.cycles.samples = 32
    cam = C.camera(384, 320, base_from_bottom=130, ss=2)
    cam.data.ortho_scale *= C.ART_SCALE / 2.0
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    OLD.set_metal(None)
    rng = random.Random(3)
    # The map axis that puts the head end (local -Y) up and to the right of the screen, as the game's beds lie.
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view as view
    def head_at(a):
        p = view(bpy.context.scene, cam, Matrix.Rotation(a, 4, "Z") @ Vector((0, -1, 0)))
        o = view(bpy.context.scene, cam, Vector((0, 0, 0)))
        return (p.x - o.x) + (p.y - o.y) * 1.5
    turn = Matrix.Rotation(max((k * math.pi / 2 for k in range(4)), key=head_at), 4, "Z")
    build(turn, rng)
    s.render.filepath = os.path.join(out, name + ".png")
    s.render.film_transparent = True
    bpy.ops.render.render(write_still=True)
    print("saved", s.render.filepath)


def sleeper(sex="m"):
    rig = HR.hero_rig(sex)
    HR.show(rig, sex, "clothes")
    HR.hair(rig, sex, list(HR.M.HAIRS)[0], "show")
    return rig


def in_bed(turn, rng):
    wood = ["5a3a22", "4c301c", "66452a"]
    top = 0.46
    for x in (-0.52, 0.43):
        block(x, x + 0.09, -1.14, -1.05, 0.0, 0.92, wood, turn, rng)
        block(x, x + 0.09, 0.96, 1.05, 0.0, 0.64, wood, turn, rng)
    block(-0.45, 0.45, -1.12, -1.05, 0.34, 0.84, wood, turn, rng)  # headboard
    block(-0.45, 0.45, 0.97, 1.04, 0.2, 0.56, wood, turn, rng)  # footboard
    block(-0.48, 0.48, -1.06, 0.98, 0.14, 0.32, wood, turn, rng)
    block(-0.45, 0.45, -1.04, 0.96, 0.32, top, ["cdbd98", "c2b08a", "d6c8a6"], turn, rng)
    block(-0.31, 0.31, -1.02, -0.66, top, top + 0.1, ["e8e0cc", "ded5be"], turn, rng)  # pillow
    rig = sleeper()
    pose = {"shoulder_l": (4, 6, 0), "shoulder_r": (4, -6, 0), "elbow_l": (12, 0, 0), "elbow_r": (12, 0, 0),
            "hip_l": (2, 2, 0), "hip_r": (2, -2, 0), "neck": (-8, 0, 12)}
    lay(rig, pose, turn, 0.0, (0.0, 0.7, top + 0.11))
    blanket(body_points(), turn, top, 0.45, -0.52, 0.98, rng)


def on_ground(turn, rng):
    # A rough bed of earth and grass under them, so the shadow has somewhere to fall.
    tones = {"4d6b2f": [], "587836": [], "425d29": []}
    size = VOX * 2
    for i in range(-24, 25):
        for j in range(-30, 31):
            x, y = i * size, j * size
            if (x / 0.9) ** 2 + (y / 1.2) ** 2 < 1.0 + rng.uniform(-0.12, 0.08):
                tones[rng.choice(list(tones))].append((x, y, -size / 2 + (size if rng.random() < 0.05 else 0)))
    for s, cells in tones.items():
        cubes(cells, size, s, turn)
    block(-0.2, 0.2, -1.04, -0.76, 0.0, 0.14, ["7a5c38", "6b4f30", "876844"], turn, rng)  # a rolled pack for a pillow
    rig = sleeper()
    pose = {"chest": (-14, 0, 0), "neck": (-12, 0, 0),
            "shoulder_l": (68, 4, 0), "elbow_l": (105, 0, 0), "hand_l": (-20, 0, 0),
            "shoulder_r": (48, -4, 0), "elbow_r": (80, 0, 0),
            "hip_l": (48, 2, 0), "knee_l": (-78, 0, 0), "hip_r": (72, -2, 0), "knee_r": (-96, 0, 0),
            "ankle_l": (10, 0, 0), "ankle_r": (10, 0, 0)}
    lay(rig, pose, turn, 90.0, (0.0, 0.68, 0.17))


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    scene(out, "sleep_bed", in_bed)
    scene(out, "sleep_ground", on_ground)
