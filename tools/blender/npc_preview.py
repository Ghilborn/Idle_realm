"""Preview: row 1 the heroine in each outfit and hairstyle (front, plus a back view);
rows 2-3 sixteen rolled NPCs (role order printed); row 4 plate armour in every ore colour.

    blender -b --python tools/blender/npc_preview.py -- <out.png> <work_dir> [rows]
"""
import json
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import hero_model as M  # noqa: E402
import npc_model as N  # noqa: E402
import render_characters as R  # noqa: E402
import voxelize as V  # noqa: E402

F = 256
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def render(make, row, path):
    R._mats.clear()
    M._mats.clear()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(F, F, base_from_bottom=F - 196, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    rig = make()
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.0225)
    rig.pose(H.ANIMS["stance"][1](rig.b, 0), R.row_yaws(cam)[row])
    M.drive_robe(rig)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return C.load_rgba(path)


def heroine(body, head):
    def make():
        M.CUR["skin"], M.CUR["hair"] = M.SKIN, N.HAIRS["auburn"]
        M.set_metal(None)
        rig = R.Rig(N.HERO_F)
        M.BODIES[body](rig)
        N.reshape(rig)
        N.HEADS_F[head](rig)
        return rig
    return make


def plated(ore, color, color2, female=False):
    def make():
        M.CUR["skin"], M.CUR["hair"] = M.SKIN, M.HAIR
        M.set_metal(color, color2)
        rig = R.Rig(N.HERO_F if female else M.HERO)
        M.body_steel(rig)
        N.reshape(rig)
        (N.head_f_braid if female else M.head_hair)(rig)
        return rig
    return make


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = argv[0], argv[1]
    which = argv[2].split(",") if len(argv) > 2 else ["women", "npc", "metal"]
    os.makedirs(work, exist_ok=True)
    rows = []
    if "women" in which:
        looks = [("clothes", "f_long", 5), ("clothes", "f_long", 1), ("leather_armor", "f_ponytail", 5), ("leather_armor", "f_ponytail", 1),
                 ("steel_armor", "f_braid", 5), ("robe_mage", "f_bun", 5), ("robe_priest", "f_kerchief", 5), ("robe_mage", "f_bun", 1)]
        rows.append([render(heroine(b, h), r, os.path.join(work, f"w{k}.png")) for k, (b, h, r) in enumerate(looks)])
    if "npc" in which:
        roles = ["farmer", "farmer", "blacksmith", "carpenter", "innkeeper", "innkeeper", "merchant", "banker",
                 "tailor", "healer", "hermit", "herbalist", "woodcutter", "guard", "resident", "resident"]
        imgs = []
        for k, role in enumerate(roles):
            spec = N.npc_spec(role, 1000 + k, sex="mf"[k % 2])
            print("npc", k, role, spec["sex"], spec["build"], spec["outfit"], spec["head"], spec["hat"], flush=True)
            imgs.append(render(lambda s=spec: N.build(s), 5, os.path.join(work, f"n{k}.png")))
        rows += [imgs[:8], imgs[8:]]
    if "metal" in which:
        mats = json.load(open(os.path.join(ROOT, "data", "gear.json")))["materials"]
        ores = [(k, v) for k, v in mats.items() if isinstance(v, dict) and v.get("family") == "metal" and "color" in v]
        imgs = [render(plated(k, v["color"], v.get("color2"), female=i % 2 == 1), 5, os.path.join(work, f"m{i}.png"))
                for i, (k, v) in enumerate(ores)]
        print("metals", [k for k, _ in ores], flush=True)
        rows.append(imgs)
    w = max(len(r) for r in rows)
    sheet = np.zeros((F * len(rows), F * w, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for y, row in enumerate(rows):
        for i, img in enumerate(row):
            reg = sheet[y * F:(y + 1) * F, i * F:(i + 1) * F]
            a = img[..., 3:4]
            reg[..., 0:3] = img[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("npc ->", out, flush=True)


main()
