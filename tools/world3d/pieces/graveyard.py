#!/usr/bin/env python3
"""Blender 5.3 + Cycles gothic graveyard hero & prop kit generator (S5-15).

Matches the owner's graveyard reference art (sunken bevelled-stone arched crypt stairway pouring rich warm orange
dungeon glow up weathered steps, stone-and-iron fence piers, open dug graves, gnarled leafless dead trees, crooked
wooden crosses, gravedigger's lantern post, votive candles, and perched crows) — paired at runtime with the owner's
finished TRELLIS models (st_mausoleum, st_tomb_round, st_tomb_cross, st_fence_iron, st_fence_iron_gate, st_cage,
st_brazier, st_standing_stone, st_statue_knight, st_statue_scholar, st_street_light).

Run from repo root:
  blender -b --python tools/world3d/pieces/graveyard.py -- --spp=16
"""
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT_DIR = os.path.join(ROOT, "assets", "world3d", "pieces")
BLEND_PATH = os.path.join(ROOT, "tools", "world3d", "pieces", "graveyard.blend")
CAT_PATH = os.path.join(ROOT, "data", "world3d", "pieces", "graveyard.json")


def _setup_cycles_ao(spp: int = 16) -> None:
    import bpy
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = spp
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs[1].default_value = 1.0


def _bake_ao_into_vcol(obj) -> None:
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mesh = obj.data
    col_attr = mesh.color_attributes.get("Color")
    if col_attr is None:
        return
    saved = [tuple(c.color) for c in col_attr.data]
    ao_attr = mesh.color_attributes.new(name="_ao_tmp", type="FLOAT_COLOR", domain="CORNER")
    mesh.color_attributes.active_color = ao_attr
    mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(ao_attr)
    bpy.context.scene.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.bake(type="AO")
    for i, c in enumerate(col_attr.data):
        ao = max(0.24, min(1.0, float(ao_attr.data[i].color[0])))
        r, g, b, a = saved[i]
        if a >= 0.74:
            c.color = (r, g, b, a)
        else:
            shade = 0.36 + 0.64 * (ao ** 0.85)
            c.color = (r * shade, g * shade, b * shade, a)
    mesh.color_attributes.remove(ao_attr)
    mesh.color_attributes.active_color = col_attr
    mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(col_attr)


def _export_glb(obj, path: str) -> int:
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_materials="PLACEHOLDER",
        export_vertex_color="ACTIVE",
        export_texcoords=True,
        export_normals=True,
        export_yup=True,
        export_apply=True,
        export_animations=False,
    )
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


class _Builder:
    def __init__(self, name: str, seed: int = 1):
        import bmesh
        self.name = name
        self.rng = random.Random(seed)
        self.bm = bmesh.new()
        self.col_layer = self.bm.loops.layers.color.new("Color")
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

    def _paint(self, verts, color):
        vset = set(verts)
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                for lp in f.loops:
                    lp[self.col_layer] = color
                    co = lp.vert.co
                    lp[self.uv_layer].uv = (co.x + co.y, co.z)

    def add_box(self, center, size, color, bevel: float = 0.016, jitter: float = 0.0, rot_xyz=(0.0, 0.0, 0.0)):
        import bmesh
        from mathutils import Euler
        sx, sy, sz = size
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret["verts"]
        for v in verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
            if jitter > 0.0:
                v.co.x += self.rng.uniform(-jitter, jitter)
                v.co.y += self.rng.uniform(-jitter, jitter)
                v.co.z += self.rng.uniform(-jitter, jitter)
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            res = bmesh.ops.bevel(self.bm, geom=edges, offset=min(bevel, min(sx, sy, sz) * 0.28),
                                  segments=1, affect="EDGES", clamp_overlap=True)
            seed_v = list(res.get("verts", []))
            seen = set(seed_v)
            stack = list(seed_v)
            while stack:
                cur = stack.pop()
                for e in cur.link_edges:
                    o = e.other_vert(cur)
                    if o not in seen:
                        seen.add(o)
                        stack.append(o)
            verts = list(seen)
        if any(abs(a) > 1e-5 for a in rot_xyz):
            bmesh.ops.transform(self.bm, matrix=Euler(rot_xyz, "XYZ").to_matrix().to_4x4(), verts=verts)
        bmesh.ops.translate(self.bm, vec=center, verts=verts)
        self._paint(verts, color)

    def add_cyl(self, center, r_bot, r_top, height, segs, color, rot_xyz=(0.0, 0.0, 0.0)):
        import bmesh
        from mathutils import Euler
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                    radius1=r_bot, radius2=r_top, depth=height)
        verts = ret["verts"]
        if any(abs(a) > 1e-5 for a in rot_xyz):
            bmesh.ops.transform(self.bm, matrix=Euler(rot_xyz, "XYZ").to_matrix().to_4x4(), verts=verts)
        bmesh.ops.translate(self.bm, vec=center, verts=verts)
        self._paint(verts, color)

    def add_branch(self, p0, p1, r0, r1, segs, color):
        """Creates a tapered gnarled wood cylinder connecting p0 -> p1."""
        import bmesh
        from mathutils import Vector
        a, b = Vector(p0), Vector(p1)
        d = b - a
        L = d.length
        if L < 1e-4:
            return
        mid = (a + b) * 0.5
        quat = Vector((0, 0, 1)).rotation_difference(d.normalized())
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                    radius1=r0, radius2=r1, depth=L)
        verts = ret["verts"]
        bmesh.ops.transform(self.bm, matrix=quat.to_matrix().to_4x4(), verts=verts)
        bmesh.ops.translate(self.bm, vec=mid, verts=verts)
        self._paint(verts, color)

    def add_sphere(self, center, radii, color, segs=8, rings=6):
        import bmesh
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=1.0)
        verts = ret["verts"]
        for v in verts:
            v.co.x *= radii[0]
            v.co.y *= radii[1]
            v.co.z *= radii[2]
        bmesh.ops.translate(self.bm, vec=center, verts=verts)
        self._paint(verts, color)

    def add_candle(self, pos, h=0.14, r=0.022):
        cx, cy, cz = pos
        self.add_cyl((cx, cy, cz + h * 0.5), r * 1.1, r * 0.9, h, 7, (0.76, 0.70, 0.56, 0.20))
        self.add_cyl((cx, cy, cz + h + 0.024), r * 0.65, 0.003, 0.052, 6, (1.0, 0.64, 0.18, 0.92))

    def finish(self, smooth: bool = False):
        import bpy
        import bmesh
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        for p in mesh.polygons:
            p.use_smooth = smooth
        return obj


def build_graveyard_kit(spp: int = 16) -> dict:
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _setup_cycles_ao(spp)

    pieces = {}
    # Calibrated to match owner TRELLIS st_mausoleum / st_tomb_cross / st_fence_iron linear albedo range!
    STONE_DARK = (0.24, 0.26, 0.29, 0.18)
    STONE_MID  = (0.34, 0.36, 0.39, 0.18)
    STONE_HI   = (0.43, 0.45, 0.48, 0.18)
    MOSS_STONE = (0.22, 0.29, 0.20, 0.18)
    EARTH_DARK = (0.24, 0.19, 0.15, 0.18)
    EARTH_MID  = (0.34, 0.27, 0.21, 0.18)
    BARK_DARK  = (0.28, 0.24, 0.21, 0.18)
    BARK_MID   = (0.39, 0.34, 0.30, 0.18)
    WOOD_CROSS = (0.40, 0.32, 0.24, 0.18)
    IRON_DARK  = (0.18, 0.19, 0.22, 0.44)
    CROW_BLK   = (0.12, 0.14, 0.18, 0.22)
    # Rich molten orange dungeon glow radiating up the weathered steps (matches graveyard_ref_crypt_glow.jpg!)
    GLOW_BRIGHT = (1.00, 0.54, 0.10, 0.96)
    GLOW_CORE   = (1.00, 0.36, 0.04, 0.92)
    GLOW_WARM   = (0.86, 0.26, 0.03, 0.82)
    WARM_STONE  = (0.58, 0.34, 0.18, 0.24)
    LANTERN_GL  = (1.00, 0.64, 0.18, 0.94)

    def make_and_export(name: str, bld: _Builder, smooth: bool = False, bake: bool = True):
        obj = bld.finish(smooth=smooth)
        if bake:
            _bake_ao_into_vcol(obj)
        out_p = os.path.join(OUT_DIR, f"{name}.glb")
        tris = _export_glb(obj, out_p)
        bb = [v.co for v in obj.data.vertices]
        xs = [p.x for p in bb]; ys = [p.y for p in bb]; zs = [p.z for p in bb]
        pieces[name] = {
            "source": "script:graveyard.py",
            "tris": tris,
            "size": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)],
        }
        print(f"Built & Cycles-AO baked {name}.glb ({tris} tris)")
        return obj

    # --- 1. HERO SHOWSTOPPER: gy_crypt_entrance (graveyard_ref_crypt_glow.jpg!) ---
    # Front faces -Y in Blender == +Z (south toward camera/door_front!) in Godot!
    # All stair treads stay cleanly ABOVE z=0.045 so flat ground NEVER pokes through, and back mound stays at y>=0.70
    # strictly behind the molten-orange vaulted throat (zero dark-box occlusion!).
    b = _Builder("gy_crypt_entrance", seed=801)
    # Flanking stepped bevelled stone retaining walls sweeping down toward the south entrance (-Y)
    for sx in (-1.0, 1.0):
        # Outer front lantern pier at y = -1.32
        b.add_box((sx * 1.16, -1.32, 0.36), (0.48, 0.48, 0.72), STONE_MID, bevel=0.024, jitter=0.008)
        b.add_box((sx * 1.16, -1.32, 0.76), (0.56, 0.56, 0.12), STONE_HI, bevel=0.020, jitter=0.006)
        # 5 ascending stepped cheek wall courses rising up toward the main stone arch facade
        for st_i in range(5):
            yy = -1.04 + st_i * 0.27
            hh = 0.68 + st_i * 0.23
            # Broken multi-course stone blocks along cheek walls for authentic masonry depth
            col_lo = WARM_STONE if st_i >= 3 else STONE_DARK
            col_hi = MOSS_STONE if (st_i == 2) else STONE_MID
            b.add_box((sx * 1.16, yy, hh * 0.28), (0.44, 0.28, hh * 0.56), col_lo, bevel=0.020, jitter=0.008)
            b.add_box((sx * 1.16, yy, hh * 0.78), (0.43, 0.28, hh * 0.44), col_hi, bevel=0.020, jitter=0.008)
            b.add_box((sx * 1.16, yy, hh + 0.05), (0.49, 0.32, 0.10), STONE_HI, bevel=0.016, jitter=0.005)
        # Heavy arched facade buttress piers at y = 0.38 (seals cleanly against cheek wall so zero inner glow leaks!)
        b.add_box((sx * 1.24, 0.36, 0.94), (0.68, 0.88, 1.88), STONE_DARK, bevel=0.024, jitter=0.010)
        b.add_box((sx * 1.24, 0.36, 1.94), (0.74, 0.90, 0.14), STONE_HI, bevel=0.020, jitter=0.006)
        # Stepped wing walls sloping down outside the arch (like reference!)
        for wi in range(3):
            wx = sx * (1.65 + wi * 0.34)
            wh = 1.44 - wi * 0.32
            b.add_box((wx, 0.44, wh * 0.5), (0.35, 0.56, wh), STONE_MID if wi != 1 else MOSS_STONE, bevel=0.020, jitter=0.008)
            b.add_box((wx, 0.44, wh + 0.05), (0.40, 0.62, 0.10), STONE_HI, bevel=0.016, jitter=0.005)

    # Grand gothic stone voussoir arch spanning across the stair mouth (x in [-0.94..+0.94], y = 0.26)
    for ai in range(9):
        ang = math.radians(10.0 + ai * 20.0)
        ax = -math.cos(ang) * 0.92
        az = 0.86 + math.sin(ang) * 0.76
        b.add_box((ax, 0.26, az), (0.27, 0.70, 0.24), STONE_HI if ai == 4 else STONE_MID,
                  bevel=0.018, jitter=0.006, rot_xyz=(0.0, ang - math.pi * 0.5, 0.0))
    # Heavy mossy bevelled ashlar arch lintel & broken weathered parapet stones above the arch
    for bi in range(5):
        bx = -1.04 + bi * 0.52
        col = MOSS_STONE if bi in (1, 3) else STONE_MID
        b.add_box((bx, 0.34, 1.78), (0.50, 0.66, 0.30), col, bevel=0.020, jitter=0.009)
        b.add_box((bx, 0.34, 1.98), (0.47, 0.72, 0.13), STONE_HI, bevel=0.018, jitter=0.007)

    # Massive turf-and-stone earthen burial mound hood strictly BEHIND the glowing vault (y = 0.72..1.66, zero clipping!)
    b.add_box((0.0, 1.18, 0.92), (2.78, 0.90, 1.84), STONE_DARK, bevel=0.06, jitter=0.025)
    b.add_box((0.0, 1.24, 1.72), (2.54, 0.96, 0.42), MOSS_STONE, bevel=0.08, jitter=0.03)
    # Stone backing slabs behind cheek/wing walls
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.12, 0.92, 0.64), (0.54, 0.58, 1.28), STONE_DARK, bevel=0.03, jitter=0.01)

    # Weathered bevelled ashlar stone apron & descending stairwell treads — ALL cleanly ABOVE z=0.045!
    # Outer threshold flags at south entrance (y = -1.52 -> -1.24), stepping down inward toward glowing vault mouth!
    for bi in range(4):
        bx = -0.78 + bi * 0.52
        b.add_box((bx, -1.52, 0.045), (0.50, 0.34, 0.09), STONE_MID if bi % 2 == 0 else STONE_HI, bevel=0.014, jitter=0.006)
    for si in range(7):
        sy = -1.22 + si * 0.25
        # Smooth weathered descent from threshold (z=0.22) down to glowing dungeon sill (z=0.065) — NEVER below ground!
        sz = 0.22 - si * 0.026
        for bi in range(3):
            bx = -0.62 + bi * 0.62 + b.rng.uniform(-0.015, 0.015)
            if si >= 6:
                scol = GLOW_BRIGHT
            elif si == 5:
                scol = GLOW_WARM
            elif si >= 3:
                scol = WARM_STONE
            else:
                scol = STONE_HI if (si + bi) % 2 == 0 else STONE_MID
            # Thick stone block reaches down to z=0.0 so zero gap beneath any step!
            b.add_box((bx, sy, sz * 0.5), (0.60, 0.24, sz), scol, bevel=0.014, jitter=0.005)
    # Recessed glowing ORANGE DUNGEON INTERIOR VAULT (tucked strictly inside x in [-0.88..+0.88], y in [0.22..0.64]!)
    b.add_box((0.0, 0.60, 0.38), (1.72, 0.14, 0.66), GLOW_BRIGHT, bevel=0.010)
    b.add_box((0.0, 0.58, 0.96), (1.72, 0.14, 0.58), GLOW_CORE, bevel=0.010)
    # Glowing vaulted throat floor apron inside the arch
    b.add_box((0.0, 0.42, 0.045), (1.72, 0.42, 0.08), GLOW_BRIGHT, bevel=0.008)
    # Warm-lit bevelled inner stairwell masonry lining both sides of the glowing arch throat
    for sx in (-0.83, 0.83):
        b.add_box((sx, 0.42, 0.36), (0.10, 0.40, 0.64), GLOW_CORE, bevel=0.010)
        b.add_box((sx, 0.42, 0.94), (0.10, 0.40, 0.56), GLOW_WARM, bevel=0.010)
    b.add_box((0.0, 0.42, 1.24), (1.72, 0.42, 0.14), GLOW_WARM, bevel=0.010)
    # Votive wax candles sitting atop both front lantern piers
    b.add_candle((-1.16, -1.32, 0.82), h=0.16, r=0.024)
    b.add_candle((1.16, -1.32, 0.82), h=0.16, r=0.024)
    make_and_export("gy_crypt_entrance", b)

    # --- 2. OPEN DUG GRAVE (freshly excavated dark earth pit + dirt mound + coffin edge + shovel + tilted headstone!) ---
    b = _Builder("gy_open_grave", seed=810)
    b.add_box((0.0, 0.0, 0.015), (0.96, 1.62, 0.04), (0.10, 0.08, 0.07, 0.18), bevel=0.008)
    for sx in (-0.54, 0.54):
        b.add_box((sx, 0.0, 0.09), (0.20, 1.72, 0.18), EARTH_DARK, bevel=0.04, jitter=0.018)
    for sy in (-0.84, 0.84):
        b.add_box((0.0, sy, 0.08), (1.22, 0.22, 0.16), EARTH_DARK, bevel=0.04, jitter=0.016)
    b.add_sphere((0.72, 0.08, 0.14), (0.38, 0.62, 0.22), EARTH_MID, segs=10, rings=7)
    b.add_sphere((0.64, -0.34, 0.10), (0.28, 0.36, 0.16), EARTH_DARK, segs=8, rings=6)
    b.add_box((0.0, 0.02, 0.06), (0.58, 1.24, 0.08), WOOD_CROSS, bevel=0.012)
    b.add_box((0.0, 0.96, 0.44), (0.56, 0.14, 0.82), STONE_MID, bevel=0.022, rot_xyz=(0.08, 0.05, 0.04))
    b.add_cyl((0.0, 0.96, 0.84), 0.27, 0.27, 0.14, 12, STONE_HI, rot_xyz=(math.pi * 0.5, 0.0, 0.04))
    b.add_cyl((0.76, -0.14, 0.54), 0.022, 0.020, 0.96, 6, WOOD_CROSS, rot_xyz=(0.14, -0.18, 0.2))
    b.add_box((0.83, -0.06, 0.16), (0.18, 0.03, 0.24), IRON_DARK, bevel=0.006, rot_xyz=(0.14, -0.18, 0.2))
    make_and_export("gy_open_grave", b)

    # --- 3. GNARLED LEAFLESS DEAD TREES (gy_dead_tree_a, gy_dead_tree_b — gothic silhouette against moonlit mist!) ---
    for ti, nm in enumerate(("gy_dead_tree_a", "gy_dead_tree_b")):
        b = _Builder(nm, seed=820 + ti * 31)
        # Sleek curved gnarled roots gripping cleanly into the earth (zero clunky base skirt!)
        for ri in range(5):
            ang = ri * math.tau / 5.0 + ti * 0.45
            k_pt = (math.cos(ang) * 0.22, math.sin(ang) * 0.22, 0.08)
            e_pt = (math.cos(ang + 0.22) * 0.46, math.sin(ang + 0.22) * 0.46, -0.04)
            b.add_branch((0.0, 0.0, 0.28), k_pt, 0.085, 0.055, 6, BARK_DARK)
            b.add_branch(k_pt, e_pt, 0.055, 0.020, 5, BARK_DARK)
        # Crooked leaning multi-segment trunk (slimmer, more organic gothic silhouette!)
        lean_x = 0.28 if ti == 0 else -0.28
        lean_y = -0.16 if ti == 0 else 0.18
        p0 = (0.0, 0.0, -0.02)
        p1 = (lean_x * 0.42, lean_y * 0.42, 0.92)
        p2 = (lean_x * 0.96, lean_y * 0.85, 1.78)
        p3 = (lean_x * 0.62, lean_y * 0.52, 2.48)
        b.add_branch(p0, p1, 0.18, 0.145, 8, BARK_DARK)
        b.add_branch(p1, p2, 0.145, 0.11, 8, BARK_MID)
        b.add_branch(p2, p3, 0.11, 0.068, 7, BARK_MID)

        # Sweeping gnarled primary limbs + twisted secondary twigs reaching wide!
        limbs = [
            (p1, (p1[0] + 0.82, p1[1] + 0.35, 1.85), 0.082, 0.032),
            (p2, (p2[0] + 1.05, p2[1] - 0.58, 2.82), 0.088, 0.034),
            (p2, (p2[0] - 0.98, p2[1] - 0.36, 2.94), 0.085, 0.032),
            (p2, (p2[0] + 0.30, p2[1] + 1.04, 2.74), 0.080, 0.030),
            (p3, (p3[0] - 0.72, p3[1] + 0.68, 3.38), 0.068, 0.024),
            (p3, (p3[0] + 0.78, p3[1] + 0.30, 3.48), 0.064, 0.022),
            (p3, (p3[0] - 0.22, p3[1] - 0.84, 3.28), 0.060, 0.022),
        ]
        for li, (la, lb, lr0, lr1) in enumerate(limbs):
            mid = (0.5 * (la[0] + lb[0]) + b.rng.uniform(-0.20, 0.20),
                   0.5 * (la[1] + lb[1]) + b.rng.uniform(-0.20, 0.20),
                   0.5 * (la[2] + lb[2]) + 0.16)
            b.add_branch(la, mid, lr0, (lr0 + lr1) * 0.5, 6, BARK_DARK)
            b.add_branch(mid, lb, (lr0 + lr1) * 0.5, lr1, 5, BARK_MID)
            for tw in range(2):
                tx = lb[0] + b.rng.uniform(-0.52, 0.52)
                ty = lb[1] + b.rng.uniform(-0.52, 0.52)
                tz = lb[2] + b.rng.uniform(0.16, 0.56)
                b.add_branch(mid if tw == 0 else lb, (tx, ty, tz), lr1 * 0.82, 0.010, 4, BARK_MID)
        make_and_export(nm, b, smooth=True)

    # --- 4. CROOKED WEATHERED WOODEN CROSSES (gy_wood_cross_a/b) ---
    for ci, nm in enumerate(("gy_wood_cross_a", "gy_wood_cross_b")):
        b = _Builder(nm, seed=850 + ci * 13)
        tilt = 0.14 if ci == 0 else -0.18
        b.add_box((0.0, 0.0, 0.52), (0.10, 0.08, 1.08), WOOD_CROSS, bevel=0.012, jitter=0.008, rot_xyz=(0.06, tilt, 0.0))
        b.add_box((0.02, 0.0, 0.78), (0.58, 0.07, 0.09), WOOD_CROSS, bevel=0.010, jitter=0.006, rot_xyz=(0.06, tilt + (-0.10 if ci else 0.08), 0.0))
        b.add_box((0.02, 0.0, 0.78), (0.13, 0.11, 0.12), IRON_DARK, bevel=0.010)
        b.add_sphere((0.0, -0.32, 0.06), (0.34, 0.54, 0.12), EARTH_MID, segs=8, rings=5)
        b.add_box((-0.24, -0.58, 0.06), (0.16, 0.14, 0.10), STONE_MID, bevel=0.02, jitter=0.01)
        b.add_box((0.20, -0.18, 0.05), (0.14, 0.12, 0.09), STONE_DARK, bevel=0.02, jitter=0.01)
        make_and_export(nm, b)

    # --- 5. CHUNKY BEVELLED STONE FENCE PIER (gy_stone_pier — matching graveyard_ref_crypt_glow.jpg!) ---
    b = _Builder("gy_stone_pier", seed=860)
    b.add_box((0.0, 0.0, 0.12), (0.56, 0.56, 0.24), STONE_DARK, bevel=0.022)
    for r in range(5):
        v = 0.34 + b.rng.uniform(-0.04, 0.05)
        col = MOSS_STONE if r == 3 else (v, v + 0.01, v + 0.03, 0.18)
        b.add_box((0.0, 0.0, 0.24 + (r + 0.5) * 0.24), (0.44, 0.44, 0.225), col, bevel=0.020, jitter=0.006)
    b.add_box((0.0, 0.0, 1.50), (0.56, 0.56, 0.12), STONE_HI, bevel=0.020)
    b.add_cyl((0.0, 0.0, 1.66), 0.26, 0.04, 0.22, 4, STONE_HI, rot_xyz=(0.0, 0.0, math.pi * 0.25))
    make_and_export("gy_stone_pier", b)

    # --- 6. GRAVEDIGGER'S CROOKED IRON LANTERN POST (gy_lantern_post — rank-1 warm light vs blue mist!) ---
    b = _Builder("gy_lantern_post", seed=870)
    b.add_box((0.0, 0.0, 0.10), (0.34, 0.34, 0.20), STONE_DARK, bevel=0.018)
    b.add_cyl((0.0, 0.0, 1.05), 0.055, 0.036, 1.92, 7, IRON_DARK)
    # Crooked shepherd-hook arm extending forward (-Y)
    b.add_branch((0.0, 0.0, 1.95), (0.0, -0.34, 2.12), 0.032, 0.024, 6, IRON_DARK)
    b.add_branch((0.0, -0.34, 2.12), (0.0, -0.44, 1.96), 0.022, 0.014, 5, IRON_DARK)
    # Hanging caged wrought-iron lantern with glowing golden amber core (glow C!)
    b.add_cyl((0.0, -0.44, 1.88), 0.12, 0.03, 0.10, 6, IRON_DARK)
    b.add_cyl((0.0, -0.44, 1.72), 0.095, 0.095, 0.22, 6, LANTERN_GL)
    b.add_cyl((0.0, -0.44, 1.58), 0.11, 0.08, 0.06, 6, IRON_DARK)
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        b.add_cyl((math.cos(ang) * 0.105, -0.44 + math.sin(ang) * 0.105, 1.72), 0.010, 0.010, 0.24, 4, IRON_DARK)
    make_and_export("gy_lantern_post", b)

    # --- 7. VOTIVE GRAVEYARD CANDLES & PERCHED CROW ---
    b = _Builder("gy_candles", seed=880)
    b.add_candle((0.0, 0.0, 0.0), h=0.16, r=0.024)
    b.add_candle((-0.07, -0.04, 0.0), h=0.11, r=0.020)
    b.add_candle((0.07, -0.03, 0.0), h=0.13, r=0.020)
    b.add_candle((0.01, 0.06, 0.0), h=0.09, r=0.018)
    make_and_export("gy_candles", b)

    b = _Builder("gy_crow", seed=890)
    # Perched matte-black graveyard crow (body, folded wings, tail feathers, head, sharp beak, legs!)
    b.add_sphere((0.0, 0.0, 0.17), (0.075, 0.14, 0.082), CROW_BLK, segs=8, rings=6)
    b.add_sphere((0.0, -0.11, 0.25), (0.052, 0.058, 0.055), CROW_BLK, segs=7, rings=5)
    b.add_cyl((0.0, -0.18, 0.24), 0.018, 0.003, 0.075, 5, (0.14, 0.14, 0.16, 0.22), rot_xyz=(math.pi * 0.55, 0.0, 0.0))
    b.add_box((0.0, 0.15, 0.12), (0.09, 0.16, 0.022), CROW_BLK, bevel=0.005, rot_xyz=(-0.38, 0.0, 0.0))
    for sx in (-0.03, 0.03):
        b.add_cyl((sx, 0.0, 0.06), 0.008, 0.008, 0.12, 4, IRON_DARK)
    make_and_export("gy_crow", b, smooth=True)

    # Add referenced owner TRELLIS graveyard pieces to graveyard.json catalogue too
    for st_id in [
        "st_mausoleum", "st_tomb_round", "st_tomb_cross", "st_fence_iron",
        "st_fence_iron_gate", "st_cage", "st_brazier", "st_standing_stone",
        "st_statue_knight", "st_statue_scholar", "st_street_light",
    ]:
        pieces[st_id] = {"source": f"owner:{st_id}", "shared_piece": True}

    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    os.makedirs(os.path.dirname(CAT_PATH), exist_ok=True)
    with open(CAT_PATH, "w", encoding="utf-8") as f:
        json.dump(pieces, f, indent=2, sort_keys=True)
    print(f"Saved {BLEND_PATH} and {CAT_PATH} ({len(pieces)} entries).")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    spp = 16
    for a in argv:
        if a.startswith("--spp="):
            spp = int(a.split("=", 1)[1])
    build_graveyard_kit(spp=spp)


if __name__ == "__main__":
    main()
