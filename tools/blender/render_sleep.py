"""The hero asleep, as sprites for the game's own house bed (voxel_props_interior.bed, head at +Y) and for the
floor when there is no bed. Same camera as render_props.py, so the pieces drop onto the bed's cell.
KIT_ART_SCALE=1 blender -b --python tools/blender/render_sleep.py -- assets/rendered/layers <work dir>

Sheet "sleep": <sex>_bed, <sex>_quilt, <sex>_ground (with a rolled pack), <sex>_hair_<style>_{bed,ground}.
Draw order in game: body, quilt, hair."""
import math
import os
import random
import shutil
import sys

import bpy
from mathutils import Matrix

os.environ["RL_NO_MAIN"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
sys.path.append(os.path.join(HERE, "hero_base"))
import common as C  # noqa: E402
import render_characters as R  # noqa: E402
import render_layers as RL  # noqa: E402
import hero_model as OLD  # noqa: E402
import rig as HR  # noqa: E402
import build as B  # noqa: E402
import sleep_mockup as S  # noqa: E402

CW, CH, BASE = 448, 640, 120
TOP = 0.56  # the bed's own cover
STYLES = {"m": ["tousled", "short", "shoulder", "topknot"], "f": ["ponytail", "bob", "long", "braid"]}
GROUND_POSE = {"chest": (-14, 0, 0), "neck": (-12, 0, 0),
               "shoulder_l": (68, 4, 0), "elbow_l": (105, 0, 0), "hand_l": (-20, 0, 0),
               "shoulder_r": (48, -4, 0), "elbow_r": (80, 0, 0),
               "hip_l": (48, 2, 0), "knee_l": (-78, 0, 0), "hip_r": (72, -2, 0), "knee_r": (-96, 0, 0),
               "ankle_l": (10, 0, 0), "ankle_r": (10, 0, 0)}
BED_POSE = {"shoulder_l": (4, 6, 0), "shoulder_r": (4, -6, 0), "elbow_l": (12, 0, 0), "elbow_r": (12, 0, 0),
            "hip_l": (2, 2, 0), "hip_r": (2, -2, 0), "neck": (-8, 0, 12)}
TURN = Matrix.Rotation(math.pi, 4, "Z")  # head towards +Y


def close_eyes(sex):
    """Lids over the eyes: the painted eye cells (build.py face_fine: columns 3-7, rows 133-137) take the cheek's
    colour, with a dark lash line across them."""
    m = HR._model(sex, "clothes")
    if getattr(m, "lidded", False):
        return
    skin = m.rgb[m.front(5, 131)].copy()
    n = 0
    for side in (-1, 1):
        for x in range(3, 8):
            for z in range(133, 138):
                q = m.front(side * x, z)
                if q:
                    m.mat[q] = B.SKIN
                    m.rgb[q] = skin * 0.4 if z == 135 else skin
                    n += 1
    m.lidded = True
    print("sleep: lidded", n, flush=True)


def setup():
    R._mats.clear()
    OLD._mats.clear()
    S._mats.clear()
    if hasattr(HR.M, "_mats"):
        HR.M._mats.clear()
    C.reset()
    bpy.context.scene.cycles.samples = 24
    cam = C.camera(CW, CH, base_from_bottom=BASE, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    OLD.set_metal(None)
    bpy.context.scene.render.film_transparent = True


def low_point(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    return min((o.evaluated_get(deps).matrix_world @ v.co).z for o in objs for v in o.evaluated_get(deps).data.vertices)


def rest_on_floor(rig, body):
    """Curled on one side (the look the owner picked): each arm and leg is turned at its shoulder or hip to bring
    its far end towards the floor."""
    pose = dict(GROUND_POSE)

    def place():
        S.lay(rig, pose, TURN, 90.0, (0.0, 0.68, root_z[0]))

    root_z = [0.17]
    for joint, end, lowest in (("shoulder_l", "hand_l", 0.07), ("shoulder_r", "hand_r", 0.07),
                               ("hip_l", "ankle_l", 0.09), ("hip_r", "ankle_r", 0.09)) * 2:
        base = GROUND_POSE[joint]

        def off(a):
            pose[joint] = (base[0], a, base[2])
            place()
            bpy.context.view_layer.update()
            return abs(rig.j[end].matrix_world.translation.z - lowest)

        off(min(range(-60, 61, 3), key=off))
    place()
    root_z[0] -= low_point(body)
    place()


def meshes():
    return {o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher}


def build(sex, where, style):
    """The scene of one pose; returns the object sets {body, hair, quilt, extra}."""
    rig = HR.hero_rig(sex)
    HR.show(rig, sex, "clothes")
    body = meshes()
    HR.hair(rig, sex, style, "show")
    hair = meshes() - body
    rng = random.Random(3)
    before = meshes()
    if where == "bed":
        S.lay(rig, BED_POSE, TURN, 0.0, (0.0, 0.85, TOP + 0.09))
        pts = []
        deps = bpy.context.evaluated_depsgraph_get()
        for o in body:
            e = o.evaluated_get(deps)
            pts += [e.matrix_world @ v.co for v in e.data.vertices]
        S.blanket(pts, TURN, TOP, 0.44, -0.5, 1.05, rng)  # (down over the foot of the bed)
        return {"body": body, "hair": hair, "quilt": meshes() - before, "extra": set()}
    rest_on_floor(rig, body)
    S.block(-0.3, 0.3, -1.1, -0.74, 0.0, 0.14, ["7a5c38", "6b4f30", "876844"], TURN, rng)
    return {"body": body, "hair": hair, "quilt": set(), "extra": meshes() - before}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    d = os.path.join(work, "sleep")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    order = []
    shots = []  # (name, sex, pose, style, what)
    for sex in "mf":
        for where in ("bed", "ground"):
            shots.append((f"{sex}_{where}", sex, where, STYLES[sex][0], "body"))
            for st in STYLES[sex]:
                shots.append((f"{sex}_hair_{st}_{where}", sex, where, st, "hair"))
        shots.append((f"{sex}_quilt", sex, "bed", STYLES[sex][0], "quilt"))
    for f, (name, sex, where, style, what) in enumerate(shots, start=1):
        setup()
        close_eyes(sex)
        if what == "body" and where == "ground":
            C.shadow_catcher(size=4.0)
        parts = build(sex, where, style)
        if what == "body":
            show, hold, gone = parts["body"] | parts["extra"], set(), parts["hair"] | parts["quilt"]
        elif what == "quilt":
            show, hold, gone = parts["quilt"], parts["body"], parts["hair"]
        else:
            show, hold, gone = parts["hair"], parts["body"] | parts["quilt"] | parts["extra"], set()
        for o in gone:
            o.hide_render = True
        for o in hold:
            o.is_holdout = True
        sc = bpy.context.scene
        sc.render.filepath = os.path.join(d, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        RL.id_pass()
        sc.render.filepath = os.path.join(d, f"m_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        order.append((0, name, 0, f))
        print("sleep", name, flush=True)
    RL.pack("sleep", order, d, out_dir, (CW // 2, CH - BASE), "zones", cutoff=0.05)


main()
