# Lightweight Blender Workbench preview generator for approved pieces, outfit run GIFs, and missing anim GIFs.
# Usage: A:/Tools/blender/blender.exe --background --python tools/blender/char_pipeline/preview_outfits.py
import os
import re
import glob
import math
import bpy
from mathutils import Vector

ROOT = "A:/IdleRealm"
OUT = os.path.join(ROOT, "build", "anim_new", "previews")
os.makedirs(os.path.join(OUT, "pieces"), exist_ok=True)
os.makedirs(os.path.join(OUT, "outfits_run"), exist_ok=True)
os.makedirs(os.path.join(OUT, "anims"), exist_ok=True)


def setup_workbench():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 8
    scene.render.resolution_x = 256
    scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    if not scene.world:
        scene.world = bpy.data.worlds.new("W")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[1].default_value = 2.0


def ensure_camera():
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.2
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def point_camera(cam, angle_deg, target=Vector((0, 0, 0.9)), dist=3.0):
    rad = math.radians(angle_deg)
    cam.location = Vector((target.x + dist * math.sin(rad), target.y - dist * math.cos(rad), target.z))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def parse_approved():
    path = os.path.join(ROOT, "docs", "plans", "hero_overhaul_approved_pieces.md")
    rows = []
    sex = "female"
    for line in open(path, encoding="utf-8"):
        if line.startswith("## Male"):
            sex = "male"
        elif line.startswith("## Female"):
            sex = "female"
        if line.startswith("|") and "`meshy_" in line:
            cols = [c.strip().strip("`") for c in line.split("|")[1:-1]]
            if len(cols) >= 6:
                model, src = cols[4], cols[5].replace("?", "").strip()
                rows.append((sex, model, src))
    return rows


def find_blend(sex, outfit):
    folder = "working_longarm" if sex == "female" else "working"
    base = os.path.join(ROOT, "art_src", "characters", sex, folder)
    for suffix in ("_rigged.blend", "_fit.blend", "_split.blend"):
        p = os.path.join(base, f"outfit_{outfit}{suffix}")
        if os.path.exists(p):
            return p
    return None


def make_gif(png_paths, out_gif, duration=80):
    from PIL import Image
    frames = [Image.open(p).convert("RGBA") for p in png_paths if os.path.exists(p)]
    if frames:
        frames[0].save(out_gif, save_all=True, append_images=frames[1:], duration=duration, loop=0, disposal=2)


def render_pieces_and_outfits():
    rows = parse_approved()
    by_blend = {}
    for sex, model, src in rows:
        parts = model.split("_")
        outfit = parts[2] if len(parts) >= 3 else "common"
        by_blend.setdefault((sex, outfit), []).append((model, src))

    for (sex, outfit), items in sorted(by_blend.items()):
        blend_path = find_blend(sex, outfit)
        if not blend_path:
            print(f"SKIP missing blend: {sex} {outfit}")
            continue
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        setup_workbench()
        cam = ensure_camera()
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]

        # 1. Front / Side / Back per piece
        for model, src in items:
            for o in meshes:
                o.hide_render = True
            matched = [o for o in meshes if src.split(".")[0] in o.name]
            if not matched:
                print(f"SKIP no mesh match for {model} ({src}) in {blend_path}")
                continue
            for o in matched:
                o.hide_render = False
            for view_name, ang in (("front", 0), ("side", 90), ("back", 180)):
                out_png = os.path.join(OUT, "pieces", f"{model}_{view_name}.png")
                if not os.path.exists(out_png):
                    point_camera(cam, ang)
                    bpy.context.scene.render.filepath = out_png
                    bpy.ops.render.render(write_still=True)

        # 2. Outfit run GIF
        run_gif = os.path.join(OUT, "outfits_run", f"{sex}_{outfit}_run.gif")
        if not os.path.exists(run_gif):
            for o in meshes:
                o.hide_render = False
            arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
            run_act = next((a for a in bpy.data.actions if "run" in a.name.lower()), None)
            if arm and run_act:
                arm.animation_data_create()
                arm.animation_data.action = run_act
                f_start, f_end = int(run_act.frame_range[0]), int(run_act.frame_range[1])
                step = max(1, (f_end - f_start) // 10)
                tmp_pngs = []
                point_camera(cam, 35)
                for f in range(f_start, f_end + 1, step):
                    bpy.context.scene.frame_set(f)
                    p = os.path.join(OUT, "outfits_run", f"_tmp_{sex}_{outfit}_{f}.png")
                    bpy.context.scene.render.filepath = p
                    bpy.ops.render.render(write_still=True)
                    tmp_pngs.append(p)
                # GIF assembly is done by system python after Blender finishes


if __name__ == "__main__":
    render_pieces_and_outfits()
    print("PREVIEWS_DONE")
