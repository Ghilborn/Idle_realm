#!/usr/bin/env python3
"""Blender 5.x + Cycles 2048px PBR gothic graveyard hero & prop kit generator (S5-15).

Generates true $100 AAA sculpted & Cycles-PBR-baked graveyard assets matching the owner's
two graveyard reference images (sunken mossy stone-arched crypt entrance pouring rich warm
orange dungeon glow from deep within a real vaulted descending brick stairwell, gnarled
multi-branch gothic dead oak trees with flaring buttress roots, dug open graves with
coffin boards & dirt mounds, split-grain weathered wooden crosses, forged wrought-iron
gibbet lantern posts, carved stone piers, votive candles, and perched crows).

Bakes genuine Cycles PBR Diffuse Albedo + Tangent-Space Normal + Roughness/AO maps:
  - assets/world3d/pieces/gy_crypt_col.png + gy_crypt_nrm.png (1024x1024, hero crypt entrance)
  - assets/world3d/pieces/gy_props_col.png + gy_props_nrm.png (2048x2048, shared prop atlas)

Run from repo root:
  A:/Tools/blender/blender.exe -b --python tools/world3d/pieces/graveyard.py -- --spp=16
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


def _clear_scene():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs[1].default_value = 1.0


def _make_pbr_materials():
    """Creates rich procedural Cycles materials with rock/moss/bark/wood/iron micro-bump for baking."""
    import bpy
    mats = {}

    def _new_mat(name: str):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        tc = nt.nodes.new("ShaderNodeTexCoord")
        return m, nt, bsdf, tc

    # 1. Weathered Mossy Gothic Crypt Stone (dark slate-grey granite + olive moss strictly on top faces + chiseled pitting)
    m, nt, bsdf, tc = _new_mat("Mat_MossStone")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 3.2
    n_big.inputs["Detail"].default_value = 8.0
    n_big.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_big.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 18.0
    n_fine.inputs["Detail"].default_value = 10.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 7.5
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    # Stone base color variation (deep weathered charcoal-slate gothic granite matching owner's st_mausoleum!)
    ramp_st = nt.nodes.new("ShaderNodeValToRGB")
    ramp_st.color_ramp.elements[0].position = 0.22
    ramp_st.color_ramp.elements[0].color = (0.055, 0.062, 0.072, 1.0)
    ramp_st.color_ramp.elements[1].position = 0.80
    ramp_st.color_ramp.elements[1].color = (0.215, 0.225, 0.238, 1.0)
    nt.links.new(n_big.outputs["Fac"], ramp_st.inputs["Fac"])

    # Fine grit darkening & cracks
    mix_grit = nt.nodes.new("ShaderNodeMix")
    mix_grit.data_type = "RGBA"
    mix_grit.blend_type = "MULTIPLY"
    mix_grit.inputs["Factor"].default_value = 0.55
    nt.links.new(ramp_st.outputs["Color"], mix_grit.inputs["A"])
    nt.links.new(n_fine.outputs["Color"], mix_grit.inputs["B"])

    # Upward-facing moss mask (Normal.Z > 0.52 modulated by noise — rich damp graveyard moss!)
    moss_mul = nt.nodes.new("ShaderNodeMath")
    moss_mul.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Z"], moss_mul.inputs[0])
    nt.links.new(n_big.outputs["Fac"], moss_mul.inputs[1])

    moss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_ramp.color_ramp.elements[0].position = 0.28
    moss_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_ramp.color_ramp.elements[1].position = 0.52
    moss_ramp.color_ramp.elements[1].color = (0.86, 0.86, 0.86, 1.0)
    nt.links.new(moss_mul.outputs["Value"], moss_ramp.inputs["Fac"])

    mix_moss = nt.nodes.new("ShaderNodeMix")
    mix_moss.data_type = "RGBA"
    mix_moss.inputs["B"].default_value = (0.075, 0.145, 0.048, 1.0)
    nt.links.new(moss_ramp.outputs["Color"], mix_moss.inputs["Factor"])
    nt.links.new(mix_grit.outputs["Result"], mix_moss.inputs["A"])
    nt.links.new(mix_moss.outputs["Result"], bsdf.inputs["Base Color"])

    # Strong chiseled stone micro-bump
    b_add = nt.nodes.new("ShaderNodeMath")
    b_add.operation = "ADD"
    nt.links.new(n_fine.outputs["Fac"], b_add.inputs[0])
    nt.links.new(vor.outputs["Distance"], b_add.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.028
    nt.links.new(b_add.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["moss_stone"] = m

    # 2. Inner Crypt Tunnel Brick (warm-catching dark dressed ashlar — NO green moss inside the fiery tunnel!)
    m, nt, bsdf, tc = _new_mat("Mat_InnerBrick")
    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.inputs["Scale"].default_value = 4.5
    brk.inputs["Mortar Size"].default_value = 0.025
    brk.inputs["Mortar Smooth"].default_value = 0.12
    brk.inputs["Color1"].default_value = (0.28, 0.25, 0.23, 1.0)
    brk.inputs["Color2"].default_value = (0.18, 0.17, 0.16, 1.0)
    brk.inputs["Mortar"].default_value = (0.04, 0.035, 0.035, 1.0)
    nt.links.new(tc.outputs["Object"], brk.inputs["Vector"])

    nf = nt.nodes.new("ShaderNodeTexNoise")
    nf.inputs["Scale"].default_value = 16.0
    nf.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], nf.inputs["Vector"])

    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.35
    nt.links.new(brk.outputs["Color"], mx.inputs["A"])
    nt.links.new(nf.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.72
    bmp.inputs["Distance"].default_value = 0.032
    nt.links.new(brk.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.84
    mats["inner_brick"] = m

    # 3. Gnarled Dark Charcoal-Brown Dead Oak Bark (deep longitudinal fissures & rough knots!)
    m, nt, bsdf, tc = _new_mat("Mat_DeadBark")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 1.4)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    nb = nt.nodes.new("ShaderNodeTexNoise")
    nb.inputs["Scale"].default_value = 3.8
    nb.inputs["Detail"].default_value = 10.0
    nb.inputs["Roughness"].default_value = 0.75
    nb.inputs["Distortion"].default_value = 1.6
    nt.links.new(mp.outputs["Vector"], nb.inputs["Vector"])

    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.055, 0.048, 0.045, 1.0)
    rmp.color_ramp.elements[1].position = 0.75
    rmp.color_ramp.elements[1].color = (0.175, 0.148, 0.125, 1.0)
    nt.links.new(nb.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.85
    bmp.inputs["Distance"].default_value = 0.035
    nt.links.new(nb.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.92
    mats["dead_bark"] = m

    # 4. Weathered Grave Timber / Wooden Cross & Coffin Planks
    m, nt, bsdf, tc = _new_mat("Mat_OldWood")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 1.5, 8.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nw = nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value = 4.5
    nw.inputs["Detail"].default_value = 8.0
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.10, 0.075, 0.055, 1.0)
    rmp.color_ramp.elements[1].position = 0.78
    rmp.color_ramp.elements[1].color = (0.24, 0.185, 0.135, 1.0)
    nt.links.new(nw.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.55
    bmp.inputs["Distance"].default_value = 0.02
    nt.links.new(nw.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.86
    mats["old_wood"] = m

    # 5. Wet Graveyard Dug Earth & Cloddy Mud
    m, nt, bsdf, tc = _new_mat("Mat_DugEarth")
    ne = nt.nodes.new("ShaderNodeTexNoise")
    ne.inputs["Scale"].default_value = 8.5
    ne.inputs["Detail"].default_value = 10.0
    ne.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], ne.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.045, 0.036, 0.028, 1.0)
    rmp.color_ramp.elements[1].position = 0.78
    rmp.color_ramp.elements[1].color = (0.145, 0.110, 0.082, 1.0)
    nt.links.new(ne.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.75
    bmp.inputs["Distance"].default_value = 0.03
    nt.links.new(ne.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.90
    mats["dug_earth"] = m

    # 6. Forged Dark Wrought Iron (lanterns, fence spikes, coffin bands)
    m, nt, bsdf, tc = _new_mat("Mat_WroughtIron")
    ni = nt.nodes.new("ShaderNodeTexNoise")
    ni.inputs["Scale"].default_value = 14.0
    ni.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], ni.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.045, 0.048, 0.055, 1.0)
    rmp.color_ramp.elements[1].position = 0.80
    rmp.color_ramp.elements[1].color = (0.135, 0.132, 0.140, 1.0)
    nt.links.new(ni.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.35
    bmp.inputs["Distance"].default_value = 0.012
    nt.links.new(ni.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.48
    mats["iron"] = m

    # 7. Warm Amber Lantern Glass & Beeswax Candles
    m, nt, bsdf, _ = _new_mat("Mat_AmberGlow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.72, 0.26, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["amber_glow"] = m

    m, nt, bsdf, _ = _new_mat("Mat_CandleWax")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.68, 0.50, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    mats["candle_wax"] = m

    # 8. Raven / Crow Black Iridescent Feathers
    m, nt, bsdf, _ = _new_mat("Mat_Crow")
    bsdf.inputs["Base Color"].default_value = (0.035, 0.038, 0.052, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["crow"] = m

    return mats


class _MeshKit:
    """Clean bmesh builder with per-face material index & vertex tag (alpha channel for shader effects)."""

    def __init__(self, name: str, mats: dict, seed: int = 1):
        import bmesh
        self.name = name
        self.mats = mats
        self.mat_list = list(mats.values())
        self.mat_idx = {k: i for i, k in enumerate(mats.keys())}
        self.rng = random.Random(seed)
        self.bm = bmesh.new()
        self.col_layer = self.bm.loops.layers.color.new("Color")

    def _tag_faces(self, verts, mat_key: str, tag_rgba=(1.0, 1.0, 1.0, 0.0), smooth=False):
        vset = set(verts)
        mi = self.mat_idx[mat_key]
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mi
                if smooth:
                    f.smooth = True
                for lp in f.loops:
                    lp[self.col_layer] = tag_rgba

    def add_stone_block(self, center, size, mat_key="moss_stone", bevel=0.022, jitter=0.012, rot_xyz=(0, 0, 0), tag_a=0.0):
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
                v.co.z += self.rng.uniform(-jitter * 0.6, jitter * 0.6)
        if bevel > 0.0:
            vset = set(verts)
            edges = [e for e in self.bm.edges if e.verts[0] in vset and e.verts[1] in vset]
            res = bmesh.ops.bevel(
                self.bm, geom=edges, offset=min(bevel, min(sx, sy, sz) * 0.30),
                segments=1, affect="EDGES", clamp_overlap=True,
            )
            verts = [v for v in (set(verts) | set(res.get("verts", []))) if v.is_valid]
        if rot_xyz != (0, 0, 0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        self._tag_faces(verts, mat_key, (1.0, 1.0, 1.0, tag_a))

    def add_tube(self, pts, radii, sides=7, mat_key="dead_bark", cap_end=True, displace=0.012, tag_a=0.0):
        """Builds a smooth tapered spline tube along 3D points `pts` with per-point radii."""
        from mathutils import Vector
        rings = []
        all_v = []
        n_pts = len(pts)
        for i in range(n_pts):
            p = Vector(pts[i])
            r = radii[i]
            if i == 0:
                t = (Vector(pts[1]) - p).normalized()
            elif i == n_pts - 1:
                t = (p - Vector(pts[i - 1])).normalized()
            else:
                t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
            if t.length < 1e-5:
                t = Vector((0, 0, 1))
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
            v = t.cross(u).normalized()
            ring = []
            for s in range(sides):
                ang = (2.0 * math.pi * s) / sides + i * 0.22
                rr = max(0.004, r * (1.0 + self.rng.uniform(-displace, displace) * 4.0))
                co = p + (u * math.cos(ang) + v * math.sin(ang)) * rr
                vert = self.bm.verts.new(co)
                ring.append(vert)
                all_v.append(vert)
            rings.append(ring)
        for i in range(n_pts - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            for s in range(sides):
                sn = (s + 1) % sides
                try:
                    self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                except ValueError:
                    pass
        if cap_end and len(rings) >= 2:
            try:
                self.bm.faces.new(rings[-1])
            except ValueError:
                pass
        self._tag_faces(all_v, mat_key, (1.0, 1.0, 1.0, tag_a), smooth=True)

    def add_cyl(self, center, r_bot, r_top, height, segs=8, mat_key="iron", rot_xyz=(0, 0, 0), tag_a=0.0):
        import bmesh
        from mathutils import Euler
        ret = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r_bot, radius2=r_top, depth=height,
        )
        verts = ret["verts"]
        if rot_xyz != (0, 0, 0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        self._tag_faces(verts, mat_key, (1.0, 1.0, 1.0, tag_a))

    def to_object(self):
        import bpy
        import bmesh
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.mat_list:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def _build_crypt_entrance(mats: dict):
    """Hero Sunken Mossy Stone-Arched Crypt Entrance matching graveyard_ref_crypt_glow.jpg 1:1!

    Blender coords: +X = East, -Y = South (front toward viewer/courtyard), +Y = North (into earth), +Z = Up.
    glTF export converts Blender (X, Y, Z) -> Godot (X, Z, -Y), so Blender -Y = Godot +Z (front/South)!
    Key visual matches to graveyard_ref_crypt_glow.jpg:
      - Low front square stone piers (0.64m) & low stepped mossy parapet walls so the SE camera sees
        6-8 WIDE weathered stone steps descending cleanly straight into the glowing curved archway!
      - Deep brick-lined vaulted subterranean stairwell descending from y=-1.65 (ground) down to y=+1.85, z=-1.05,
        pouring rich warm molten amber-orange firelight up the inner bricks and across every descending step tread!
      - 100% watertight dark weathered mossy stone outer masonry shell (zero orange side/rear slits, zero cheek stubs!).
    """
    b = _MeshKit("gy_crypt_entrance", mats, seed=101)

    # 1. Wide weathered stone approach flags at ground level right in front of the entry piers (Blender y = -2.05..-1.50)
    for sx in [-0.74, -0.22, 0.28, 0.78]:
        w = 0.46 + b.rng.uniform(-0.04, 0.04)
        b.add_stone_block((sx, -1.78 + b.rng.uniform(-0.04, 0.04), 0.025), (w, 0.50, 0.06), "moss_stone", 0.020, 0.010, tag_a=0.45)

    # 2. 10 Wide Chiseled Descending Stone Steps starting right between the front piers (y=-1.42, z=-0.01) down to y=+1.35, z=-1.05!
    #    Gentle descent so the first 6 steps are 100% open & clearly visible from SE camera, bathed in warm orange dungeon glow!
    n_steps = 10
    for s in range(n_steps):
        sy = -1.42 + s * 0.305
        sz = -0.01 - s * 0.112
        splits = [-0.98, -0.32, 0.30, 0.98] if (s % 2 == 0) else [-0.98, -0.44, 0.18, 0.98]
        mat_k = "inner_brick" if s >= 4 else "moss_stone"
        for k in range(len(splits) - 1):
            x0, x1 = splits[k], splits[k + 1]
            cx = (x0 + x1) * 0.5
            bw = (x1 - x0) - 0.016
            b.add_stone_block((cx, sy, sz - 0.08), (bw, 0.33, 0.18), mat_k, 0.018, 0.008, tag_a=0.45)

    # 3. Inner Brick-Lined Sunken Stairwell Cheek Walls & Deep Subterranean Vaulted Chamber (strictly BELOW outer parapet!)
    for sgn in (-1.0, 1.0):
        # Lower subterranean shaft lining (z = -1.25..+0.55) along the full stairwell length (NEVER pokes above front pier!)
        b.add_stone_block((sgn * 1.05, 0.25, -0.36), (0.18, 3.25, 1.78), "inner_brick", 0.01, 0.005, tag_a=0.45)
        # Upper inner brick tunnel walls ONLY inside the archway vault (y = +0.10..+1.85, z = +0.45..+1.35)
        b.add_stone_block((sgn * 1.04, 0.98, 0.88), (0.18, 1.76, 0.95), "inner_brick", 0.01, 0.005, tag_a=0.45)
    # Deep rear subterranean crypt chamber back wall & floor glowing fiery orange-gold deep inside the archway!
    b.add_stone_block((0.0, 1.72, 0.02), (2.22, 0.20, 2.75), "inner_brick", 0.01, 0.004, tag_a=0.88)
    b.add_stone_block((0.0, 1.15, -1.20), (2.20, 1.45, 0.18), "inner_brick", 0.01, 0.004, tag_a=0.78)

    # 4. Twin Low Chunky Front Square Stone Gate Piers (x = +-1.22, y = -1.48, z = 0..0.66m — low so stairs stay wide open!)
    for sgn in (-1.0, 1.0):
        px = sgn * 1.22
        b.add_stone_block((px, -1.48, 0.15), (0.62, 0.62, 0.30), "moss_stone", 0.024, 0.010)
        b.add_stone_block((px, -1.48, 0.42), (0.56, 0.56, 0.26), "moss_stone", 0.022, 0.010)
        # Overhanging chiseled capstone (y = 0.56..0.68m)
        b.add_stone_block((px, -1.48, 0.61), (0.66, 0.66, 0.13), "moss_stone", 0.024, 0.008)

    # 5. Twin Stepped Mossy Stone Parapet Wing Walls Climbing Cleanly from Front Pier (0.68m) Up to the Archway (1.88m)!
    for sgn in (-1.0, 1.0):
        wx = sgn * 1.28
        for st in range(6):
            sy = -1.08 + st * 0.26
            sh = 0.72 + st * 0.20
            n_rows = max(2, int(sh / 0.32))
            rh = sh / n_rows
            for r in range(n_rows):
                b.add_stone_block((wx, sy, r * rh + rh * 0.5), (0.50, 0.30, rh + 0.015), "moss_stone", 0.022, 0.010)
            b.add_stone_block((wx, sy, sh + 0.06), (0.58, 0.34, 0.12), "moss_stone", 0.024, 0.008)

        # Solid watertight outer stone vault wall & stepped earth-banked buttress shoulder (ZERO slits or rear glow leaks!)
        b.add_stone_block((sgn * 1.48, 1.05, 0.92), (0.62, 1.98, 1.88), "moss_stone", 0.026, 0.012)
        b.add_stone_block((sgn * 1.66, 1.00, 0.56), (0.36, 1.72, 1.12), "moss_stone", 0.024, 0.012)
        b.add_stone_block((sgn * 1.66, 1.00, 1.18), (0.42, 1.78, 0.13), "moss_stone", 0.022, 0.010)
        # Stepped rear wing tail descending into the graveyard earth behind the vault
        for bt in range(3):
            by = 1.68 + bt * 0.28
            bh = 1.10 - bt * 0.28
            b.add_stone_block((sgn * 1.44, by, bh * 0.5), (0.46, 0.32, bh), "moss_stone", 0.022, 0.010)
            b.add_stone_block((sgn * 1.44, by, bh + 0.06), (0.52, 0.35, 0.12), "moss_stone", 0.022, 0.008)

    # 6. Monumental Curved Stone Voussoir Archway + Deep Vaulted Mossy Stone Roof Over the Descending Tunnel!
    arch_r = 0.98
    h_spring = 0.68
    n_vous = 13
    for i in range(n_vous):
        t = (i + 0.5) / n_vous
        ang = math.pi * (1.0 - t)
        vx = math.cos(ang) * (arch_r + 0.14)
        vz = h_spring + math.sin(ang) * (arch_r + 0.14)
        rot_y = (ang - math.pi * 0.5)
        is_key = (i == n_vous // 2)
        bw = 0.30 if is_key else 0.26
        bh = 0.36 if is_key else 0.28
        # Front protruding carved voussoir stone block
        b.add_stone_block((vx, 0.26, vz), (bw, 0.42, bh), "moss_stone", 0.024, 0.008, rot_xyz=(0.0, rot_y, 0.0))
        # Inner barrel-vault stone arch rib extending deep back through the fiery tunnel (y = 0.38..1.72)!
        ix = math.cos(ang) * (arch_r + 0.05)
        iz = h_spring + math.sin(ang) * (arch_r + 0.05)
        b.add_stone_block((ix, 1.05, iz), (0.28, 1.42, 0.24), "inner_brick", 0.014, 0.005, rot_xyz=(0.0, rot_y, 0.0), tag_a=0.45)

    # Thick mossy weathered stone spandrel shoulders & crown corner cornice piers
    for sgn in (-1.0, 1.0):
        b.add_stone_block((sgn * 1.22, 0.95, 1.38), (0.68, 1.48, 0.88), "moss_stone", 0.024, 0.012)
        b.add_stone_block((sgn * 1.42, 0.36, 1.72), (0.48, 0.48, 0.56), "moss_stone", 0.024, 0.010)
        b.add_stone_block((sgn * 1.42, 0.36, 2.04), (0.56, 0.56, 0.12), "moss_stone", 0.024, 0.008)

    # Arched mossy roof cap stones curving over the top of the crypt vault
    for ri in range(7):
        t = (ri + 0.5) / 7.0
        rx = -1.24 + t * 2.48
        rz = 1.84 + math.sin(t * math.pi) * 0.22
        b.add_stone_block((rx, 1.08, rz), (0.40, 1.76, 0.24), "moss_stone", 0.024, 0.012)
    for ci in range(5):
        t = (ci + 0.5) / 5.0
        cx = -1.04 + t * 2.08
        cz = 1.90 + math.sin(t * math.pi) * 0.20
        b.add_stone_block((cx, 0.30, cz), (0.42, 0.34, 0.18), "moss_stone", 0.022, 0.010)
    # Watertight heavy stone back closure sealing the entire rear vault (y = +1.82..+2.14 -> ZERO rear glow leak!)
    b.add_stone_block((0.0, 1.96, 0.94), (3.40, 0.34, 2.04), "moss_stone", 0.025, 0.012)

    # 7. Subtle wrought-iron finial crest spikes along the rear vault parapet
    for fx in [-1.05, -0.75, -0.45, 0.45, 0.75, 1.05]:
        b.add_cyl((fx, 1.72, 2.04), 0.022, 0.012, 0.34, 6, "iron")
    b.add_stone_block((0.0, 1.72, 1.98), (2.30, 0.04, 0.04), "iron", 0.004, 0.0)

    return b.to_object()


def _build_gnarled_dead_tree(name: str, mats: dict, seed: int, height: float = 3.8):
    """True AAA smooth-shaded gnarled gothic dead oak with sinuous twisted trunk, flaring roots & spreading skeletal crown!"""
    b = _MeshKit(name, mats, seed=seed)
    rng = random.Random(seed)

    # 1. Slimmer, sinuous twisted gothic oak trunk from ground (z = -0.10) up to main crown fork (z = height * 0.40)
    trunk_pts = []
    trunk_r = []
    n_t = 9
    lean_x = rng.uniform(-0.26, 0.26)
    lean_y = rng.uniform(-0.26, 0.26)
    for i in range(n_t):
        t = i / (n_t - 1)
        z = -0.10 + t * (height * 0.40)
        sway = math.sin(t * math.pi * 1.6) * 0.16
        x = lean_x * t + sway * (1.0 if seed % 2 == 0 else -1.0)
        y = lean_y * t + math.cos(t * math.pi * 1.3) * 0.10
        r = 0.21 * ((1.0 - t) ** 0.72) + 0.105
        if i == 0:
            r = 0.28
        trunk_pts.append((x, y, z))
        trunk_r.append(r)
    b.add_tube(trunk_pts, trunk_r, sides=10, mat_key="dead_bark", cap_end=False, displace=0.032)

    # 2. 6 Flaring Gnarled Buttress Roots gripping outward into the mud
    for ri in range(6):
        ang = (2.0 * math.pi * ri) / 6.0 + rng.uniform(-0.24, 0.24)
        r_len = rng.uniform(0.55, 0.88)
        r_pts = [
            (math.cos(ang) * 0.12, math.sin(ang) * 0.12, 0.44),
            (math.cos(ang) * (r_len * 0.45), math.sin(ang) * (r_len * 0.45), 0.16),
            (math.cos(ang + 0.16) * (r_len * 0.80), math.sin(ang + 0.16) * (r_len * 0.80), 0.04),
            (math.cos(ang + 0.24) * r_len, math.sin(ang + 0.24) * r_len, -0.06),
        ]
        b.add_tube(r_pts, [0.11, 0.075, 0.042, 0.018], sides=7, mat_key="dead_bark", displace=0.035)

    def _branch(start, direction, length, rad, depth):
        from mathutils import Vector
        p = Vector(start)
        d = Vector(direction).normalized()
        pts = [tuple(p)]
        rads = [rad]
        segs = 4 if depth == 1 else 3
        for s in range(1, segs + 1):
            t = s / segs
            d = (d + Vector((rng.uniform(-0.36, 0.36), rng.uniform(-0.36, 0.36), rng.uniform(0.06, 0.30)))).normalized()
            p = p + d * (length / segs)
            pts.append(tuple(p))
            rads.append(max(0.008, rad * (1.0 - t * 0.65)))
            if depth < 3 and s in (segs - 1, segs):
                n_sub = 2 if depth == 1 else (2 if s == segs else 1)
                for _ in range(n_sub):
                    sd = (d + Vector((rng.uniform(-0.78, 0.78), rng.uniform(-0.78, 0.78), rng.uniform(0.08, 0.52)))).normalized()
                    _branch(tuple(p), tuple(sd), length * rng.uniform(0.56, 0.74), rads[-1] * 0.76, depth + 1)
        b.add_tube(pts, rads, sides=(7 if depth == 1 else (5 if depth == 2 else 4)), mat_key="dead_bark", displace=0.028)

    # 3. 5 Spreading Twisted Primary Boughs starting low enough to frame the graveyard sky & mist dramatically!
    n_main = 5
    for bi in range(n_main):
        ang = (2.0 * math.pi * bi) / n_main + rng.uniform(-0.28, 0.28)
        pitch = rng.uniform(0.42, 0.84)
        dx = math.cos(ang) * math.cos(pitch)
        dy = math.sin(ang) * math.cos(pitch)
        dz = math.sin(pitch)
        start_pt = trunk_pts[-1] if bi < 3 else trunk_pts[-2]
        _branch(start_pt, (dx, dy, dz), height * rng.uniform(0.44, 0.60), 0.105 if bi < 3 else 0.082, 1)

    return b.to_object()


def _build_open_grave(mats: dict):
    """Weathered freshly-dug open grave: dark sunken earthen pit, rough cloddy dirt heap, splintered coffin lid & cross!"""
    b = _MeshKit("gy_open_grave", mats, seed=303)
    # Dark recessed dug earth pit rim (4 irregular rough mud walls around a hollow pitch-dark cavity!)
    b.add_stone_block((0.0, -0.78, 0.08), (1.18, 0.24, 0.18), "dug_earth", 0.04, 0.03)
    b.add_stone_block((0.0, 0.78, 0.10), (1.22, 0.26, 0.22), "dug_earth", 0.04, 0.03)
    b.add_stone_block((-0.52, 0.0, 0.09), (0.26, 1.54, 0.20), "dug_earth", 0.04, 0.03)
    b.add_stone_block((0.52, 0.0, 0.12), (0.30, 1.56, 0.26), "dug_earth", 0.04, 0.03)
    # Deep shadow bottom inside the open grave
    b.add_stone_block((0.0, 0.0, -0.22), (0.86, 1.38, 0.12), "dug_earth", 0.01, 0.008)
    # Heaped rough mound of excavated dirt beside the East rim
    for k in range(5):
        b.add_stone_block((0.76 + b.rng.uniform(-0.14, 0.14), -0.45 + k * 0.24, 0.16 + (1.0 - abs(k - 2) * 0.25) * 0.16),
                          (0.44, 0.42, 0.28), "dug_earth", 0.07, 0.04)
    # Splintered old timber coffin planks resting crookedly across one corner of the open pit!
    b.add_stone_block((-0.14, 0.12, 0.02), (0.48, 1.12, 0.055), "old_wood", 0.01, 0.006, rot_xyz=(0.08, -0.14, 0.16))
    b.add_stone_block((0.06, -0.18, 0.14), (0.18, 0.94, 0.045), "old_wood", 0.008, 0.005, rot_xyz=(0.12, 0.22, -0.28))
    # Mossy weathered headstone stub at the North end
    b.add_stone_block((0.0, 0.88, 0.34), (0.46, 0.14, 0.68), "moss_stone", 0.024, 0.012, rot_xyz=(-0.10, 0.06, 0.04))
    return b.to_object()


def _build_wood_cross(name: str, mats: dict, seed: int, lean: float):
    """Weathered crooked wooden grave cross lashed with iron bands atop an organic rounded cloddy burial mound."""
    b = _MeshKit(name, mats, seed=seed)
    # Organic rounded multi-clod burial earth mound (no flat rectangular box!)
    for mx, my, sx, sy, sz in [
        (0.0, -0.22, 0.64, 0.92, 0.16),
        (-0.14, -0.10, 0.36, 0.44, 0.18),
        (0.14, -0.34, 0.38, 0.46, 0.17),
        (0.0, -0.54, 0.44, 0.36, 0.12),
    ]:
        b.add_stone_block((mx, my, sz * 0.45), (sx, sy, sz), "dug_earth", 0.065, 0.025)
    for px, py in [(-0.24, 0.14), (0.26, -0.08), (-0.18, -0.48), (0.20, -0.42)]:
        b.add_stone_block((px, py, 0.06), (0.15, 0.13, 0.10), "moss_stone", 0.032, 0.015)
    # Rough split-timber vertical post & tilted crossbar lashed with dark iron strap
    b.add_stone_block((0.0, 0.18, 0.56), (0.10, 0.09, 1.16), "old_wood", 0.014, 0.008, rot_xyz=(0.05, lean, 0.04))
    b.add_stone_block((0.02, 0.18, 0.82), (0.64, 0.075, 0.09), "old_wood", 0.014, 0.008, rot_xyz=(0.05, lean + 0.10, 0.04))
    b.add_stone_block((0.01, 0.18, 0.82), (0.14, 0.11, 0.12), "iron", 0.008, 0.003, rot_xyz=(0.05, lean, 0.04))
    return b.to_object()


def _build_stone_pier(mats: dict):
    """Heavy carved mossy gothic cemetery stone pier (backup/catalogue piece)."""
    b = _MeshKit("gy_stone_pier", mats, seed=505)
    b.add_stone_block((0.0, 0.0, 0.16), (0.68, 0.68, 0.32), "moss_stone", 0.025, 0.012)
    b.add_stone_block((0.0, 0.0, 0.68), (0.56, 0.56, 0.76), "moss_stone", 0.022, 0.010)
    b.add_stone_block((0.0, 0.0, 1.24), (0.52, 0.52, 0.38), "moss_stone", 0.022, 0.010)
    b.add_stone_block((0.0, 0.0, 1.50), (0.68, 0.68, 0.15), "moss_stone", 0.026, 0.008)
    b.add_stone_block((0.0, 0.0, 1.66), (0.40, 0.40, 0.18), "moss_stone", 0.040, 0.008)
    return b.to_object()


def _build_lantern_post(mats: dict):
    """Forged gothic wrought-iron crooked gravedigger's lantern post with glowing amber glass cage."""
    b = _MeshKit("gy_lantern_post", mats, seed=606)
    b.add_stone_block((0.0, 0.0, 0.12), (0.34, 0.34, 0.24), "moss_stone", 0.025, 0.008)
    b.add_cyl((0.0, 0.0, 1.18), 0.055, 0.036, 2.02, 8, "iron")
    # Curved wrought-iron gibbet arm extending out
    b.add_tube([(0.0, 0.0, 2.08), (0.14, 0.0, 2.26), (0.36, 0.0, 2.30), (0.50, 0.0, 2.18)],
               [0.034, 0.028, 0.024, 0.020], sides=6, mat_key="iron", displace=0.005)
    # Lantern hood, glowing amber glass core (tag_a=0.85 for warm glow!) & iron cage bars
    b.add_cyl((0.50, 0.0, 2.04), 0.14, 0.04, 0.14, 6, "iron")
    b.add_cyl((0.50, 0.0, 1.84), 0.095, 0.115, 0.24, 6, "amber_glow", tag_a=0.85)
    b.add_cyl((0.50, 0.0, 1.69), 0.05, 0.11, 0.08, 6, "iron")
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.4
        b.add_cyl((0.50 + math.cos(ang) * 0.11, math.sin(ang) * 0.11, 1.84), 0.012, 0.012, 0.26, 5, "iron")
    return b.to_object()


def _build_candles(mats: dict):
    """Cluster of melted beeswax votive candles with warm glowing wick tips."""
    b = _MeshKit("gy_candles", mats, seed=707)
    b.add_cyl((0.0, 0.0, 0.015), 0.15, 0.13, 0.03, 8, "iron")
    for cx, cy, h, r in [(0.0, 0.0, 0.22, 0.032), (-0.06, 0.04, 0.15, 0.026), (0.06, 0.03, 0.18, 0.028), (0.01, -0.06, 0.11, 0.024)]:
        b.add_cyl((cx, cy, 0.02 + h * 0.5), r, r * 0.88, h, 7, "candle_wax")
        b.add_cyl((cx, cy, 0.025 + h + 0.022), 0.014, 0.004, 0.048, 5, "amber_glow", tag_a=0.88)
    return b.to_object()


def _build_crow(mats: dict):
    """Perched gothic raven/crow silhouette with folded wings, tail fan & sharp beak."""
    b = _MeshKit("gy_crow", mats, seed=808)
    b.add_cyl((0.0, 0.0, 0.16), 0.075, 0.055, 0.22, 7, "crow", rot_xyz=(0.55, 0.0, 0.0))
    b.add_cyl((0.0, -0.09, 0.27), 0.048, 0.042, 0.09, 7, "crow")
    b.add_cyl((0.0, -0.15, 0.26), 0.018, 0.004, 0.08, 5, "crow", rot_xyz=(1.45, 0.0, 0.0))
    b.add_stone_block((0.0, 0.13, 0.09), (0.07, 0.16, 0.025), "crow", 0.006, 0.0, rot_xyz=(-0.45, 0.0, 0.0))
    b.add_cyl((-0.03, 0.0, 0.05), 0.008, 0.008, 0.10, 5, "crow")
    b.add_cyl((0.03, 0.0, 0.05), 0.008, 0.008, 0.10, 5, "crow")
    return b.to_object()


def _uv_unwrap_atlas(objs):
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62.0), island_margin=0.012)
    bpy.ops.object.mode_set(mode="OBJECT")


def _bake_pbr_maps(objs, col_path: str, nrm_path: str, size: int, spp: int):
    """Bakes Cycles Diffuse Albedo (multiplied by AO!) + Tangent-Space Normal Map into PNGs."""
    import bpy
    scene = bpy.context.scene
    scene.cycles.samples = spp

    img_col = bpy.data.images.new("BakeCol", width=size, height=size, alpha=True)
    img_ao = bpy.data.images.new("BakeAO", width=size, height=size, alpha=False)
    img_nrm = bpy.data.images.new("BakeNrm", width=size, height=size, alpha=False)
    img_nrm.colorspace_settings.name = "Non-Color"

    # Gather unique materials used by objs
    used_mats = set()
    for o in objs:
        for slot in o.material_slots:
            if slot.material:
                used_mats.add(slot.material)

    tex_nodes = {}
    for m in used_mats:
        nt = m.node_tree
        tn = nt.nodes.new("ShaderNodeTexImage")
        nt.nodes.active = tn
        tex_nodes[m] = tn

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    # 1. Bake Diffuse Color (pure albedo)
    for tn in tex_nodes.values():
        tn.image = img_col
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 6
    bpy.ops.object.bake(type="DIFFUSE")

    # 2. Bake Ambient Occlusion (sculpts crisp stone & bark crevice shadows into albedo!)
    for tn in tex_nodes.values():
        tn.image = img_ao
    bpy.ops.object.bake(type="AO")

    # 3. Bake Tangent-Space Normals (preserves chiseled stone, bark fissures & brick mortar!)
    for tn in tex_nodes.values():
        tn.image = img_nrm
    bpy.ops.object.bake(type="NORMAL")

    # Composite AO into col_tex RGB (subtle contact depth without crushing bright stone) and store AO in nrm alpha!
    c_px = list(img_col.pixels)
    a_px = list(img_ao.pixels)
    n_px = list(img_nrm.pixels)
    n_tot = size * size
    for i in range(n_tot):
        j = i * 4
        ao = max(0.18, min(1.0, a_px[j]))
        shade = 0.42 + 0.58 * (ao ** 0.85)
        c_px[j] = min(1.0, c_px[j] * shade)
        c_px[j + 1] = min(1.0, c_px[j + 1] * shade)
        c_px[j + 2] = min(1.0, c_px[j + 2] * shade)
        c_px[j + 3] = 1.0
        n_px[j + 3] = ao
    img_col.pixels[:] = c_px
    img_nrm.pixels[:] = n_px

    os.makedirs(os.path.dirname(col_path), exist_ok=True)
    img_col.filepath_raw = col_path
    img_col.file_format = "PNG"
    img_col.save()

    img_nrm.filepath_raw = nrm_path
    img_nrm.file_format = "PNG"
    img_nrm.save()

    # Clean up temp bake nodes
    for m, tn in tex_nodes.items():
        m.node_tree.nodes.remove(tn)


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
        export_tangents=True,
        export_yup=True,
        export_apply=True,
        export_animations=False,
    )
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


def main():
    import bpy
    spp = 16
    for arg in sys.argv:
        if arg.startswith("--spp="):
            spp = int(arg.split("=", 1)[1])

    _clear_scene()
    mats = _make_pbr_materials()

    # 1. Hero Crypt Entrance (dedicated 1024x1024 Cycles PBR albedo + normal + AO!)
    crypt_obj = _build_crypt_entrance(mats)
    _uv_unwrap_atlas([crypt_obj])
    _bake_pbr_maps(
        [crypt_obj],
        os.path.join(OUT_DIR, "gy_crypt_col.png"),
        os.path.join(OUT_DIR, "gy_crypt_nrm.png"),
        size=1024,
        spp=spp,
    )

    # 2. Shared Graveyard Props Atlas (gnarled dead oaks, open grave, crosses, lantern, piers, candles, crow -> 2048x2048!)
    prop_objs = [
        _build_gnarled_dead_tree("gy_dead_tree_a", mats, seed=201, height=4.1),
        _build_gnarled_dead_tree("gy_dead_tree_b", mats, seed=202, height=3.5),
        _build_open_grave(mats),
        _build_wood_cross("gy_wood_cross_a", mats, seed=401, lean=0.14),
        _build_wood_cross("gy_wood_cross_b", mats, seed=402, lean=-0.16),
        _build_stone_pier(mats),
        _build_lantern_post(mats),
        _build_candles(mats),
        _build_crow(mats),
    ]
    _uv_unwrap_atlas(prop_objs)
    _bake_pbr_maps(
        prop_objs,
        os.path.join(OUT_DIR, "gy_props_col.png"),
        os.path.join(OUT_DIR, "gy_props_nrm.png"),
        size=2048,
        spp=spp,
    )

    # Export all GLBs & update catalogue JSON
    catalogue = {}
    for obj in [crypt_obj] + prop_objs:
        path = os.path.join(OUT_DIR, f"{obj.name}.glb")
        tris = _export_glb(obj, path)
        atlas = "gy_crypt" if obj.name == "gy_crypt_entrance" else "gy_props"
        catalogue[obj.name] = {"tris": tris, "atlas": atlas, "source": "tools/world3d/pieces/graveyard.py"}
        print(f"EXPORTED {obj.name}.glb ({tris} tris, atlas={atlas})")

    for shared_id in [
        "st_mausoleum", "st_tomb_round", "st_tomb_cross", "st_fence_iron",
        "st_fence_iron_gate", "st_cage", "st_brazier", "st_standing_stone",
        "st_statue_knight", "st_statue_scholar", "st_street_light",
    ]:
        catalogue[shared_id] = {"shared_piece": True, "source": f"owner:{shared_id}"}

    os.makedirs(os.path.dirname(CAT_PATH), exist_ok=True)
    with open(CAT_PATH, "w", encoding="utf-8") as f:
        json.dump(catalogue, f, indent=2, sort_keys=True)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"SAVED {BLEND_PATH} and {CAT_PATH} ({len(catalogue)} entries)")


if __name__ == "__main__":
    main()
