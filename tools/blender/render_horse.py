"""The horse in game: the voxel sculpt of horse_mockup.py posed by its joints. Anims stand (1), walk (8) and
gallop (12) in 8 directions, one sheet "horse_voxel" for every horse: coat pixels are marked alpha 254 and mane
and tail 247, so the game tints them to the horse's colour.
KIT_ART_SCALE=1 blender -b --python tools/blender/render_horse.py -- assets/rendered/layers <work dir> [--strip]"""
import copy
import math
import os
import shutil
import sys

import bpy
import numpy as np
from mathutils import Matrix

os.environ["RL_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import horse_mockup as H  # noqa: E402
import render_characters as R  # noqa: E402
import render_layers as RL  # noqa: E402

CW, CH, BASE = 448, 448, 120
# sheet -> the part of the sculpt it holds (more manes and saddles can be added here: pose() already makes them)
LAYERS = {"horse_voxel": "base", "horse_mane": "mane_flowing", "horse_saddle": "saddle_leather"}
GALLOP_N, WALK_N = 12, 8
HAIR = set(H.COLOURS["chestnut"]["hair"])
COAT = set(H.COLOURS["chestnut"]["coat"])
COAT_DARK = H.COLOURS["chestnut"]["coat"][2]

# Keyframes over one stride, (phase, angle in degrees from straight down, + = towards the head).
FRONT = {  # upper arm, forearm, cannon, pastern
    "gallop": [(0.0, (-6, 44, 44, 58)), (0.15, (-18, 10, 6, 38)), (0.35, (-30, -26, -34, -38)), (0.55, (-4, 18, -86, -120)),
               (0.75, (20, 74, 14, 0)), (0.9, (12, 66, 62, 66))],
    "walk": [(0.0, (-20, 16, 16, 34)), (0.3, (-22, 0, 0, 30)), (0.6, (-24, -16, -16, 6)), (0.75, (-18, 2, -42, -55)),
             (0.9, (-17, 20, 6, 20))],
    "stand": [(0.0, (-20, 3, 0, 28))],
}
HIND = {  # thigh, gaskin, cannon, pastern
    "gallop": [(0.0, (70, -22, 34, 50)), (0.15, (46, -52, 20, 44)), (0.35, (22, -70, -2, -10)), (0.55, (32, -106, -44, -74)),
               (0.72, (78, -90, 24, 6)), (0.88, (90, -38, 40, 44))],
    "walk": [(0.0, (46, -28, 18, 36)), (0.3, (36, -38, 4, 32)), (0.6, (24, -48, -14, 8)), (0.75, (38, -52, -18, -30)),
             (0.9, (48, -34, 14, 18))],
    "stand": [(0.0, (40, -36, 4, 30))],
}
# When each leg comes down, as a share of the stride: (near?, front?) -> offset.
# (In the gallop the near legs lead: they land just after the far ones and always reach a little further.)
LEAD = (15.0, 19.0, 14.0, 10.0)  # degrees added to the leading leg, taken from the other
BEAT = {"gallop": {(1, False): 0.0, (-1, False): 0.05, (1, True): 0.38, (-1, True): 0.43},
        "walk": {(-1, False): 0.0, (-1, True): 0.25, (1, False): 0.5, (1, True): 0.75},
        "stand": {(1, False): 0.0, (-1, False): 0.0, (1, True): 0.0, (-1, True): 0.0}}


def at(keys, p):
    """Smooth (Catmull-Rom) value of cyclic keyframes at phase p."""
    n = len(keys)
    if n == 1:
        return keys[0][1]
    p %= 1.0
    i = max(k for k in range(n) if keys[k][0] <= p)
    t0, t1 = keys[i][0], keys[(i + 1) % n][0] + (1.0 if i == n - 1 else 0.0)
    u = (p - t0) / (t1 - t0)
    a, b, c, d = (keys[(i + k) % n][1] for k in (-1, 0, 1, 2))
    return tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u
                        + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u ** 3) for j in range(4))


def chain(top, angles, lengths, radii):
    """Joint points (photo pixels; the horse faces left, y downwards) from the shoulder or hip down."""
    out = [(top[0], top[1], radii[0])]
    x, y = top
    for a, ln, r in zip(angles, lengths, radii[1:]):
        x -= math.sin(math.radians(a)) * ln
        y += math.cos(math.radians(a)) * ln
        out.append((x, y, r))
    return out


def limb(front, angles):
    """A whole leg from high on the body: shoulder blade and upper arm, or the thigh from the hip, then the
    lower leg. Returns (top joint, angles, lengths, radii, joint where the free leg begins)."""
    if front:
        swing = angles[1] * 0.45
        return (452, 352), (26 + swing * 0.55, -32 + swing, *angles[1:]), (112, 112, 140, 108, 54), (40, 62, 40, 19, 17, 27), 2
    return (826, 380), angles, (132, 196, 164, 58), (56, 46, 26, 17, 27), 1


def turned(points, pivot, deg, dy):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    px, py = pivot
    return [(px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c + dy) for x, y in points]


def pose(anim, phase):
    """The traced horse posed for one frame."""
    T = copy.deepcopy(H.GALLOP)
    T["legs"] = []
    ground = T["ground"]
    run = anim == "gallop"
    wave = math.sin(phase * 6.2832)
    pitch = wave * (3.0 if run else 0.6) if anim != "stand" else 0.0
    nod = math.sin(phase * 6.2832 + 1.2) * (6.0 if run else 3.0 * (anim == "walk"))
    chains, upper, hocks = [], [], []
    for (side, front), offset in BEAT[anim].items():
        table = FRONT if front else HIND
        angles = at(table[anim], phase - offset)
        if run:
            angles = tuple(a - side * b * (0.6 if i > 1 else 1.0) for i, (a, b) in enumerate(zip(angles, LEAD)))
        top, full, lengths, radii, split = limb(front, angles)
        top = turned([top], (600, 440), pitch, 0)[0]
        joints = chain(top, full, lengths, radii)
        chains.append((side, joints[split:]))
        if not front:  # the point of the hock, standing out behind so the joint reads
            (kx, ky, _r), (ex, ey, _e) = joints[2], joints[1]
            back = math.atan2(ky - ey, kx - ex)
            hocks.append((side, [(kx + math.cos(back) * 26, ky + math.sin(back) * 26, 13), (kx, ky, 27)]))
        upper.append((side, joints[:split + 1]))
    # Set the whole horse down so its lowest hoof meets the ground; the gallop's flight lifts it clear.
    low = max(j[-1][1] + j[-1][2] for _s, j in chains)
    lift = max(0.0, math.sin((phase - 0.62) / 0.38 * math.pi)) * 34 if run and phase > 0.62 else 0.0
    dy = ground - low - lift
    T["chains"] = [(s, [(x, y + dy, r) for x, y, r in j], "hoof") for s, j in chains]
    T["chains"] += [(s, [(x, y + dy, r) for x, y, r in j], COAT_DARK) for s, j in hocks]
    T["upper"] = [(s, [(x, y + dy, r) for x, y, r in j]) for s, j in upper]
    pivot, withers = (600, 440), (450, 380)

    def trunk(points):
        return turned(points, pivot, pitch, dy)

    def fore(points):  # head and neck nod about the withers
        out = []
        for x, y in points:
            w = min(1.0, max(0.0, (470 - x) / 150.0))
            nx, ny = turned([(x, y)], withers, nod * w, 0)[0]
            out.append((nx, ny))
        return trunk(out)

    T["body"] = fore(T["body"])
    T["mane"] = T["mane"][:-1]  # (clear of the saddle)
    for key in ("mane", "forelock", "blaze"):
        T[key] = fore(T[key])
    T["tail"] = trunk(T["tail"])
    for key in ("eye", "nostril"):
        T[key] = fore([T[key]])[0]
    T["muzzle"] = (*fore([T["muzzle"][:2]])[0], T["muzzle"][2])
    # (the shoulder and haunch masses belong to the legs now; only the barrel's own shape stays)
    T["muscles"] = [(*trunk([(x, y)])[0], r, h) for x, y, r, h in T["muscles"] if h < 0.03]
    seat = trunk([(535, 290), (560, 286), (600, 312), (660, 308), (692, 284), (708, 290), (704, 330), (545, 330)])
    girth = [(trunk([(600, 330), (606, 585)]), 9, "leather_hi"), (trunk([(640, 330), (646, 440)]), 6, "leather_hi")]
    stirrup = [(trunk([(628, 440), (660, 440), (656, 472), (632, 472), (628, 440)]), 6, "steel")]
    T["saddles"] = {
        "leather": {"seat": seat, "lines": girth + stirrup + [(trunk([(570, 330), (578, 430), (660, 430), (672, 330)]), 8, "leather")]},
        "riding": {"cloth": trunk([(520, 306), (700, 306), (712, 440), (600, 452), (528, 432)]), "colour": "blue", "trim": "gold",
                   "seat": seat, "lines": girth + stirrup},
        "royal": {"cloth": trunk([(500, 304), (730, 304), (752, 480), (610, 492), (512, 466)]), "colour": "red", "trim": "gold",
                  "trim_wide": 20, "seat": seat, "lines": girth + stirrup,
                  "pennant": trunk([(668, 330), (716, 330), (720, 600), (694, 566), (668, 600)])},
    }
    T["sock"], T["hoof"] = [], []
    if anim == "stand":
        T["tail_flow"], T["tail_droop"], T["tail_len"], T["mane_flow"] = (0.2, 1.0), 0, 300, (0.35, 1.0)
    elif anim == "walk":
        T["tail_flow"], T["tail_droop"], T["tail_len"], T["mane_flow"] = (0.5, 0.8), 40, 300, (0.8, 0.6)
    # Mane and tail stream and lift with the stride.
    beat = phase * 6.2832
    if anim != "stand":
        big = 1.0 if run else 0.5
        T["tail_flow"] = (T["tail_flow"][0], T["tail_flow"][1] + math.sin(beat - 1.0) * 0.2 * big - 0.12 * run)
        T["tail_droop"] = T["tail_droop"] + math.sin(beat - 2.2) * 40 * big - 50 * run
        T["mane_flow"] = (T["mane_flow"][0], T["mane_flow"][1] + math.sin(beat - 0.4) * 0.34 * big)
        T["forelock_flow"] = (T["forelock_flow"][0], T["forelock_flow"][1] + math.sin(beat) * 0.3 * big)
        T["ripple"] = 15.0 * big
        T["tail_len"] = 290 if run else T["tail_len"]
    flow = T["mane_flow"]
    T["manes"] = {
        "flowing": {},
        "cropped": {"flow": (0.25, -1.0), "len": 46, "n": 1000, "spread": 0.12, "droop": 0, "forelock": (-0.5, -0.8),
                    "forelock_len": 30},
        "long": {"flow": (flow[0] * 0.55, flow[1] + 1.15), "len": 215, "n": 2600, "spread": 0.2, "droop": 30, "forelock_len": 95},
    }
    T["phase"] = phase

    def rest(X, Y):
        """Where each cell of the posed trunk, neck and head was on the unposed horse."""
        c, s_ = math.cos(math.radians(-pitch)), math.sin(math.radians(-pitch))
        x, y = X - pivot[0], Y - dy - pivot[1]
        x, y = pivot[0] + x * c - y * s_, pivot[1] + x * s_ + y * c
        a = np.radians(-nod * np.clip((470 - x) / 150.0, 0, 1))
        u, w = x - withers[0], y - withers[1]
        return withers[0] + u * np.cos(a) - w * np.sin(a), withers[1] + u * np.sin(a) + w * np.cos(a)

    T["rest"] = rest
    return T


def build(anim, phase):
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(CW, CH, base_from_bottom=BASE, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    H.build(pose(anim, phase), "chestnut", False)
    return scene, cam


def zone_materials():
    """Flat marker colours for the id pass (render_layers.zone_alpha)."""
    made = {}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        name = o.name.split(".")[0].split("|")[-1]
        key = "vox_z0" if name in COAT else "vox_z3" if name in HAIR else "none"
        if key not in made:
            m = bpy.data.materials.new("id_" + key)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            e = nt.nodes.new("ShaderNodeEmission")
            e.inputs[0].default_value = (*RL.ZONE_RGB.get(key, (0, 0, 0)), 1)
            nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
            made[key] = m
        o.data.materials[0] = made[key]
    sc = bpy.context.scene
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.pixel_filter_type, sc.cycles.max_bounces = 1, False, "BOX", 0
    sc.view_settings.view_transform = "Standard"


def show(parts):
    """Renders only these parts; the others are gone (the bare horse is always there)."""
    for o in bpy.data.objects:
        if o.type == "MESH" and "|" in o.name:
            o.hide_render = o.name.split("|")[0] not in parts


def variants(out_dir, work):
    scene, cam = build("gallop", 0.25)
    turn = Matrix.Rotation(R.row_yaws(cam)[3] + math.pi / 2, 4, "Z")
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.matrix_world = turn
    for name, parts in (("bare", ()), ("mane_flowing", ("mane_flowing",)), ("mane_cropped", ("mane_cropped",)),
                        ("mane_long", ("mane_long",)), ("saddle_leather", ("saddle_leather",)),
                        ("saddle_riding", ("saddle_riding",)), ("saddle_royal", ("saddle_royal",)),
                        ("dressed", ("mane_long", "saddle_royal"))):
        show(("base",) + parts)
        scene.render.filepath = os.path.join(out_dir, "variant_" + name + ".png")
        bpy.ops.render.render(write_still=True)
        print("saved", name, flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    strip = "--strip" in argv
    if "--variants" in argv:
        variants(out_dir, work)
        return
    if strip:
        H.V = 0.016
    frames = [("stand", 0, 0.0)] + [("walk", i, i / WALK_N) for i in range(WALK_N)] + [("gallop", i, i / GALLOP_N) for i in range(GALLOP_N)]
    if strip:
        frames = [f for f in frames if f[0] == "gallop"]
    dirs = {name: os.path.join(work, name) for name in LAYERS}
    for d in dirs.values():
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    order, f = [], 0
    for anim, i, phase in frames:
        scene, cam = build(anim, phase)
        yaws = R.row_yaws(cam)
        horse = [o for o in bpy.data.objects if o.type == "MESH"]
        parts = {name: [o for o in horse if o.name.split("|")[0] == part] for name, part in LAYERS.items()}

        def turn(row):
            for o in horse:
                o.matrix_world = Matrix.Rotation(yaws[row] + math.pi / 2, 4, "Z")  # (the sculpt faces +X, characters +Y)

        def only(name):
            """This layer alone; behind the bare horse it is cut away (the horse as a holdout)."""
            for o in horse:
                o.hide_render = o not in parts[name] and o not in parts["horse_voxel"]
                o.is_holdout = name != "horse_voxel" and o in parts["horse_voxel"]

        if strip:
            show(("base", "mane_flowing", "saddle_leather"))
            f += 1
            turn(3)
            scene.render.filepath = os.path.join(dirs["horse_voxel"], f"f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
            order.append((3, anim, i, f))
            continue
        shots = []
        for row in range(8):
            f += 1
            shots.append((row, f))
            order.append((row, anim, i, f))
        for prefix in ("f", "m"):
            if prefix == "m":
                zone_materials()
            for name in LAYERS:
                if prefix == "m" and name == "horse_saddle":
                    continue
                only(name)
                for row, n in shots:
                    turn(row)
                    scene.render.filepath = os.path.join(dirs[name], f"{prefix}_{n:04d}.png")
                    bpy.ops.render.render(write_still=True)
        print("horse frame", anim, i, flush=True)
    if strip:
        tiles = [C.load_rgba(os.path.join(dirs["horse_voxel"], f"f_{n:04d}.png")) for _r, _a, _i, n in order]
        C.save_rgba(np.concatenate([np.concatenate(tiles[k:k + 4], axis=1) for k in range(0, 12, 4)], axis=0),
                    os.path.join(out_dir, "gallop_strip.png"))
        print("strip saved", flush=True)
        return
    for name in LAYERS:
        zones = None if name == "horse_saddle" else "zones"
        RL.pack(name, order, dirs[name], out_dir, (CW // 2, CH - BASE), zones, cutoff=0.05, masks_too=zones is not None)


main()
