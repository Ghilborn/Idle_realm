"""Concept mock-up of a mountain with a mineable cave mouth, in the game's iso camera and
at the game's scale (1 unit = 1 tile), with the hero composited in for scale.

  blender -b -P tools/blender/mockup_mountain.py -- <out.png>

Not a game asset: a picture to agree the look before rendering mountain tiles."""

import math
import os
import sys

import bpy
import mathutils
import mathutils.noise as mn
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "//mockup_mountain.png"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
W, H = 720, 620


def blob(x, y):
    """0..1 mountain mask: a few overlapping ridges, ragged with noise."""
    m = 0.0
    for cx, cy, rx, ry, h in [(-1.5, -3.2, 4.6, 2.8, 1.0), (2.6, -1.8, 2.4, 3.6, 0.85), (-4.8, 0.2, 2.2, 3.2, 0.7)]:
        d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
        m = max(m, h * max(0.0, 1.0 - d))
    m += 0.07 * mn.fractal(mathutils.Vector((x * 0.5, y * 0.5, 0.0)), 0.7, 2.0, 4)
    return max(0.0, m)


def mountain():
    n = 140
    size = 18.0
    verts, faces = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x = -size / 2 + size * i / n
            y = -size / 2 + size * j / n
            m = blob(x, y)
            # Steep sides, rounded broken tops: a cliff where the mask passes ~0.15.
            h = 0.0 if m < 0.12 else (min(1.0, (m - 0.12) / 0.1) ** 0.5) * (1.6 + 2.6 * m)
            h += 0.6 * mn.ridged_multi_fractal(mathutils.Vector((x * 1.0, y * 1.0, 1.3)), 1.0, 2.0, 4, 0.0, 1.5) * (h > 0.1)
            # Jitter sideways too, so cliff walls break into jagged facets.
            jx = 0.28 * mn.noise(mathutils.Vector((x * 1.3, y * 1.3, 4.0)))
            jy = 0.28 * mn.noise(mathutils.Vector((x * 1.3, y * 1.3, 9.0)))
            verts.append((x + jx, y + jy, h if h > 0.02 else -0.3))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new("Mountain")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("Mountain", me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = False  # faceted, craggy rock
    C.assign(ob, C.noise_material("Rock", [(0.0, "#3b3833"), (0.35, "#6a645a"), (0.7, "#8f877a"), (1.0, "#b9b1a2")],
                                  scale=2.2, fine_scale=24.0, fine_mix=0.45, bump=1.0, seed=3))
    return ob


def cave(at):
    """A dark arched mouth set into the cliff, with a lip of broken stone."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0, location=at)
    hole = bpy.context.active_object
    hole.scale = (0.75, 0.45, 1.05)
    hole.rotation_euler = (0, 0, math.radians(-45.0))
    C.assign(hole, C.flat_material("Dark", "#050404", roughness=1.0))
    for k, (dx, dz, r) in enumerate([(-1.6, 0.3, 0.55), (1.5, 0.2, 0.6), (-1.2, 1.9, 0.5), (1.1, 2.0, 0.45), (0.0, 2.5, 0.6)]):
        s = C.ico(r * 0.5, (at[0] + dx * 0.35, at[1] + dx * 0.35, at[2] + dz * 0.5))
        C.roughen(s, amount=0.18, scale=2.0, seed=k + 7, levels=1)
        C.assign(s, C.mossy_rock_material("Lip%d" % k, seed=k, moss=0.05))


def ground(cave_at, hero_at):
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    g = bpy.context.active_object
    C.assign(g, C.noise_material("Grass", [(0.0, "#24361a"), (0.35, "#33491f"), (0.7, "#466026"), (1.0, "#5b7330")], scale=3.0, bump=0.3))
    # Trodden dirt path up to the cave.
    mid = (cave_at + hero_at) * 0.5 + mathutils.Vector((0.7071, -0.7071, 0.0)) * 0.6
    bpy.ops.mesh.primitive_plane_add(size=1, location=(mid.x, mid.y, 0.01))
    p = bpy.context.active_object
    p.scale = (1.4, 4.5, 1.0)
    p.rotation_euler = (0, 0, math.radians(45.0))
    C.roughen(p, amount=0.0, levels=0)
    C.assign(p, C.noise_material("Dirt", [(0.0, "#3a2c1e"), (0.35, "#4d3b28"), (0.7, "#5e4a33"), (1.0, "#6d5a40")], scale=5.0, bump=0.4))


def composite_hero(img_path, at_px):
    """Pastes the hero (clothes, head, pickaxe; facing south) onto the render."""
    base = C.load_rgba(img_path)
    for layer in ["clothes", "male_head1", "pickaxe"]:
        sheet = C.load_rgba(os.path.join(ROOT, "assets", "rendered", "characters", layer + ".png"))
        frame = sheet[6 * 128:7 * 128, 0:128]
        x0, y0 = at_px[0] - 64, at_px[1] - 98
        region = base[y0:y0 + 128, x0:x0 + 128]
        a = frame[..., 3:4]
        region[..., :3] = frame[..., :3] * a + region[..., :3] * (1 - a)
        region[..., 3:4] = np.maximum(region[..., 3:4], a)
    C.save_rgba(base, img_path)


def main():
    C.reset()
    C.camera(W, H, base_from_bottom=230)
    C.lights(3.4)
    scene = bpy.context.scene
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("Sky")
    world.color = (0.05, 0.06, 0.05)
    scene.world = world
    # The cave sits in the face toward the viewer (+x, -y), the hero two tiles out.
    d = mathutils.Vector((0.7071, -0.7071, 0.0))
    p = mathutils.Vector((-1.5, -3.2, 0.0))
    while blob(p.x, p.y) > 0.13:
        p += d * 0.1
    face = p - d * 0.35
    hero_at = p + d * 2.2
    ground(p, hero_at)
    mountain()
    cave((face.x, face.y, 0.8))
    C.render(OUT)
    # The hero stands on the path in front of the cave: world (4.6, 4.6) -> screen.
    cam = scene.camera
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(scene, cam, hero_at)
    composite_hero(OUT, (int(v.x * W), int((1.0 - v.y) * H)))


main()
