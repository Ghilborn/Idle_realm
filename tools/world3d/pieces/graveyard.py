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

    # 1. Weathered Mossy Gothic Cathedral Ashlar Stone (deep charcoal-slate coursed stonework + dark mortar + cracks + damp olive moss on ledges!)
    m, nt, bsdf, tc = _new_mat("Mat_MossStone")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    # Real coursed stone brick mortar projected across object space
    brk_s = nt.nodes.new("ShaderNodeTexBrick")
    brk_s.inputs["Scale"].default_value = 2.8
    brk_s.inputs["Mortar Size"].default_value = 0.028
    brk_s.inputs["Mortar Smooth"].default_value = 0.15
    brk_s.inputs["Color1"].default_value = (0.145, 0.152, 0.160, 1.0)
    brk_s.inputs["Color2"].default_value = (0.078, 0.084, 0.092, 1.0)
    brk_s.inputs["Mortar"].default_value = (0.022, 0.024, 0.026, 1.0)
    nt.links.new(tc.outputs["Object"], brk_s.inputs["Vector"])

    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 2.4
    n_big.inputs["Detail"].default_value = 9.0
    n_big.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], n_big.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 16.0
    n_fine.inputs["Detail"].default_value = 10.0
    n_fine.inputs["Roughness"].default_value = 0.76
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 6.5
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    ramp_st = nt.nodes.new("ShaderNodeValToRGB")
    ramp_st.color_ramp.elements[0].position = 0.22
    ramp_st.color_ramp.elements[0].color = (0.42, 0.44, 0.46, 1.0)
    ramp_st.color_ramp.elements[1].position = 0.80
    ramp_st.color_ramp.elements[1].color = (1.18, 1.16, 1.12, 1.0)
    nt.links.new(n_big.outputs["Fac"], ramp_st.inputs["Fac"])

    mix_blk = nt.nodes.new("ShaderNodeMix")
    mix_blk.data_type = "RGBA"
    mix_blk.blend_type = "MULTIPLY"
    mix_blk.inputs["Factor"].default_value = 0.85
    nt.links.new(brk_s.outputs["Color"], mix_blk.inputs["A"])
    nt.links.new(ramp_st.outputs["Color"], mix_blk.inputs["B"])

    mix_grit = nt.nodes.new("ShaderNodeMix")
    mix_grit.data_type = "RGBA"
    mix_grit.blend_type = "MULTIPLY"
    mix_grit.inputs["Factor"].default_value = 0.52
    nt.links.new(mix_blk.outputs["Result"], mix_grit.inputs["A"])
    nt.links.new(n_fine.outputs["Color"], mix_grit.inputs["B"])

    # Upward-facing damp olive moss & lichen on ledges & plinths
    moss_mul = nt.nodes.new("ShaderNodeMath")
    moss_mul.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Z"], moss_mul.inputs[0])
    nt.links.new(n_big.outputs["Fac"], moss_mul.inputs[1])

    moss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_ramp.color_ramp.elements[0].position = 0.22
    moss_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_ramp.color_ramp.elements[1].position = 0.46
    moss_ramp.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    nt.links.new(moss_mul.outputs["Value"], moss_ramp.inputs["Fac"])

    mix_moss = nt.nodes.new("ShaderNodeMix")
    mix_moss.data_type = "RGBA"
    mix_moss.inputs["B"].default_value = (0.068, 0.125, 0.042, 1.0)
    nt.links.new(moss_ramp.outputs["Color"], mix_moss.inputs["Factor"])
    nt.links.new(mix_grit.outputs["Result"], mix_moss.inputs["A"])
    nt.links.new(mix_moss.outputs["Result"], bsdf.inputs["Base Color"])

    b_add = nt.nodes.new("ShaderNodeMath")
    b_add.operation = "ADD"
    nt.links.new(brk_s.outputs["Fac"], b_add.inputs[0])
    nt.links.new(vor.outputs["Distance"], b_add.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.82
    bump.inputs["Distance"].default_value = 0.036
    nt.links.new(b_add.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["moss_stone"] = m

    # 1b. Carved Gothic Limestone Trim (weathered dark ashlar trim with dark grime crevices & chiseled relief!)
    m, nt, bsdf, tc = _new_mat("Mat_CarvedTrim")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.8
    n1.inputs["Detail"].default_value = 9.0
    n1.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 20.0
    n2.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    vor_t = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_t.feature = "DISTANCE_TO_EDGE"
    vor_t.inputs["Scale"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], vor_t.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.24
    rmp.color_ramp.elements[0].color = (0.068, 0.072, 0.078, 1.0)
    rmp.color_ramp.elements[1].position = 0.80
    rmp.color_ramp.elements[1].color = (0.205, 0.210, 0.206, 1.0)
    nt.links.new(n1.outputs["Fac"], rmp.inputs["Fac"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.55
    nt.links.new(rmp.outputs["Color"], mx.inputs["A"])
    nt.links.new(n2.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])
    b_t = nt.nodes.new("ShaderNodeMath")
    b_t.operation = "ADD"
    nt.links.new(n2.outputs["Fac"], b_t.inputs[0])
    nt.links.new(vor_t.outputs["Distance"], b_t.inputs[1])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.72
    bmp.inputs["Distance"].default_value = 0.028
    nt.links.new(b_t.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.84
    mats["carved_trim"] = m

    # 1c. Dark Weathered Gothic Slate Roof Shingles (brooding charcoal-blue slate + moss flecks + split-slate bump!)
    m, nt, bsdf, tc = _new_mat("Mat_SlateRoof")
    ns1 = nt.nodes.new("ShaderNodeTexNoise")
    ns1.inputs["Scale"].default_value = 4.6
    ns1.inputs["Detail"].default_value = 9.0
    ns1.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], ns1.inputs["Vector"])
    ns2 = nt.nodes.new("ShaderNodeTexNoise")
    ns2.inputs["Scale"].default_value = 26.0
    ns2.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], ns2.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.24
    rmp.color_ramp.elements[0].color = (0.032, 0.038, 0.048, 1.0)
    rmp.color_ramp.elements[1].position = 0.80
    rmp.color_ramp.elements[1].color = (0.125, 0.135, 0.152, 1.0)
    nt.links.new(ns1.outputs["Fac"], rmp.inputs["Fac"])
    lich = nt.nodes.new("ShaderNodeValToRGB")
    lich.color_ramp.elements[0].position = 0.56
    lich.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    lich.color_ramp.elements[1].position = 0.78
    lich.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1.0)
    nt.links.new(ns1.outputs["Fac"], lich.inputs["Fac"])
    mxl = nt.nodes.new("ShaderNodeMix")
    mxl.data_type = "RGBA"
    mxl.inputs["B"].default_value = (0.072, 0.118, 0.052, 1.0)
    nt.links.new(lich.outputs["Color"], mxl.inputs["Factor"])
    nt.links.new(rmp.outputs["Color"], mxl.inputs["A"])
    nt.links.new(mxl.outputs["Result"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.75
    bmp.inputs["Distance"].default_value = 0.025
    nt.links.new(ns2.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.76
    mats["slate_roof"] = m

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
    """Monumental Gothic Cathedral Crypt Entrance built 100% from true 3D individual beveled fieldstone building bricks!

    Uses Idle Realm's EXACT `fieldstone` building library vertex-color layers & palette (`set_lit.gdshader` + `library`):
      - Layer 26 (`26.5/64.0` = `face_stone`): individual 3D beveled fieldstone bricks with warm/cool weathered grey tint
        (0.26..0.48), damp mossy foot weathering, and crisp chamfered stone faces protruding from dark recessed mortar!
      - Layer 27 (`27.5/64.0` = mortar/dark stone): recessed dark mortar core & interior crypt stonework!
      - Layer 18 (`18.5/64.0` = `slate`): steep overlapping 3D weathered dark slate roof shingles!
      - Layer 28 (`28.5/64.0` = `face_timber`): massive wide-open arch-topped oak plank cathedral doors!
      - Layer 50 (`50.5/64.0` = wrought iron): forged black wrought-iron door hinge straps, pull rings & lancet window bars!
    """
    import bpy
    import bmesh
    from mathutils import Euler, Vector

    rng = random.Random(909)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    col_layer = bm.loops.layers.float_color.new("Color")

    L_STONE = 26.5 / 64.0
    L_MORTAR = 23.5 / 64.0
    L_SLATE = 31.5 / 64.0
    L_OAK = 28.5 / 64.0
    L_IRON = 50.5 / 64.0
    SPAN = 1.45

    def stone_tint(z_h: float, is_trim: bool = False):
        # Exact weathered fieldstone building brick palette (matching fieldstone_wall_a.glb & castle_house.py!)
        base = (0.43, 0.41, 0.37) if is_trim else (0.35, 0.33, 0.30)
        v = rng.uniform(0.76, 1.22)
        r, g, b_c = base[0] * v, base[1] * v, base[2] * v
        pick = rng.random()
        if pick < 0.14:
            r *= 1.12; b_c *= 0.85  # warm weathered ochre-stone brick
        elif pick < 0.26:
            r *= 0.72; g *= 0.73; b_c *= 0.75  # dark ironstone brick
        elif pick < 0.36:
            r *= 0.94; b_c *= 1.08  # cool blue-grey slate brick
        # Subtle damp darkening & muted olive moss near ground/terrace foot (z < 0.85m)
        if z_h < 0.85:
            damp = max(0.0, 1.0 - z_h / 0.85)
            r *= (1.0 - 0.24 * damp)
            g *= (1.0 - 0.14 * damp)
            b_c *= (1.0 - 0.28 * damp)
            if rng.random() < 0.45 * damp:
                r = r * 0.72 + 0.06
                g = g * 0.85 + 0.09
                b_c = b_c * 0.65 + 0.03
        return (r, g, b_c, L_STONE)

    def add_box_uv(center, size, rgba, bevel=0.018, jitter=0.004, rot_xyz=(0.0, 0.0, 0.0), uv_span=SPAN):
        sx, sy, sz = size
        if sx < 0.015 or sy < 0.015 or sz < 0.015:
            return
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        for v in verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
            if jitter > 0.0:
                v.co.x += rng.uniform(-jitter, jitter)
                v.co.y += rng.uniform(-jitter, jitter)
                v.co.z += rng.uniform(-jitter * 0.6, jitter * 0.6)
        if bevel > 0.0:
            vset = set(verts)
            edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
            res = bmesh.ops.bevel(
                bm, geom=edges, offset=min(bevel, min(sx, sy, sz) * 0.28),
                segments=1, affect="EDGES", clamp_overlap=True,
            )
            verts = [v for v in (set(verts) | set(res.get("verts", []))) if v.is_valid]
        if rot_xyz != (0.0, 0.0, 0.0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        u_off = rng.random() * 0.7
        v_off = rng.random() * 0.7
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        vset = set(verts)
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.normal_update()
                n = f.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                for lp in f.loops:
                    co = lp.vert.co
                    if az >= ax and az >= ay:
                        u, vv = co.x / uv_span + u_off, co.y / uv_span + v_off
                    elif ax >= ay:
                        u, vv = co.y / uv_span + u_off, co.z / uv_span + v_off
                    else:
                        u, vv = co.x / uv_span + u_off, co.z / uv_span + v_off
                    lp[uv_layer].uv = (u, vv)
                    lp[col_layer] = rgba

    def add_cyl_uv(center, r_bot, r_top, height, segs, rgba, rot_xyz=(0.0, 0.0, 0.0), uv_span=SPAN):
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r_bot, radius2=r_top, depth=height,
        )
        verts = ret["verts"]
        if rot_xyz != (0.0, 0.0, 0.0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        u_off = rng.random()
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        vset = set(verts)
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                for lp in f.loops:
                    co = lp.vert.co
                    ang = math.atan2(co.y - cy, co.x - cx)
                    lp[uv_layer].uv = (ang * r_bot / uv_span + u_off, co.z / uv_span)
                    lp[col_layer] = rgba

    # Helper: builds a REAL 3D coursed fieldstone brick wall face (dark mortar core + staggered protruding beveled stone bricks!)
    def add_brick_wall_y(x0: float, x1: float, y_face: float, y_dir: float, z0: float, z1: float, core_t: float = 0.28, row_h: float = 0.24, cut_arch=None):
        # Solid dark recessed mortar backing behind bricks
        w = x1 - x0
        h = z1 - z0
        if w < 0.08 or h < 0.08:
            return
        if cut_arch is None:
            add_box_uv(((x0 + x1) * 0.5, y_face - y_dir * core_t * 0.5, (z0 + z1) * 0.5), (w, core_t, h), (0.16, 0.15, 0.14, L_MORTAR), bevel=0.0, jitter=0.0)
        n_rows = max(1, int(round(h / row_h)))
        rh = h / n_rows
        for ri in range(n_rows):
            zc = z0 + (ri + 0.5) * rh
            x_cur = x0 + (0.16 if ri % 2 == 1 else 0.0)
            if x_cur > x0 + 0.06:
                bw0 = x_cur - x0
                if cut_arch is None or cut_arch((x0 + x_cur) * 0.5, zc):
                    d_out = rng.uniform(0.032, 0.056)
                    add_box_uv(((x0 + x_cur) * 0.5, y_face + y_dir * (d_out * 0.5 - 0.01), zc), (bw0 - 0.016, d_out + 0.04, rh - 0.016), stone_tint(zc), bevel=0.020, jitter=0.005)
            while x_cur < x1 - 0.04:
                bw = min(x1 - x_cur, rng.uniform(0.30, 0.52))
                if x1 - (x_cur + bw) < 0.14:
                    bw = x1 - x_cur
                xc = x_cur + bw * 0.5
                if cut_arch is None or cut_arch(xc, zc):
                    d_out = rng.uniform(0.032, 0.056)
                    add_box_uv((xc, y_face + y_dir * (d_out * 0.5 - 0.01), zc), (bw - 0.016, d_out + 0.04, rh - 0.016), stone_tint(zc), bevel=0.020, jitter=0.005)
                x_cur += bw

    def add_brick_wall_x(y0: float, y1: float, x_face: float, x_dir: float, z0: float, z1: float, core_t: float = 0.28, row_h: float = 0.24, skip_holes=()):
        l = y1 - y0
        h = z1 - z0
        if l < 0.08 or h < 0.08:
            return
        add_box_uv((x_face - x_dir * core_t * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), (core_t, l, h), (0.16, 0.15, 0.14, L_MORTAR), bevel=0.0, jitter=0.0)
        n_rows = max(1, int(round(h / row_h)))
        rh = h / n_rows
        for ri in range(n_rows):
            zc = z0 + (ri + 0.5) * rh
            y_cur = y0 + (0.18 if ri % 2 == 1 else 0.0)
            if y_cur > y0 + 0.06:
                yc = (y0 + y_cur) * 0.5
                if not any(hy0 < yc < hy1 and hz0 < zc < hz1 for hy0, hy1, hz0, hz1 in skip_holes):
                    d_out = rng.uniform(0.032, 0.056)
                    add_box_uv((x_face + x_dir * (d_out * 0.5 - 0.01), yc, zc), (d_out + 0.04, (y_cur - y0) - 0.016, rh - 0.016), stone_tint(zc), bevel=0.020, jitter=0.005)
            while y_cur < y1 - 0.04:
                bw = min(y1 - y_cur, rng.uniform(0.32, 0.54))
                if y1 - (y_cur + bw) < 0.14:
                    bw = y1 - y_cur
                yc = y_cur + bw * 0.5
                if not any(hy0 < yc < hy1 and hz0 < zc < hz1 for hy0, hy1, hz0, hz1 in skip_holes):
                    d_out = rng.uniform(0.032, 0.056)
                    add_box_uv((x_face + x_dir * (d_out * 0.5 - 0.01), yc, zc), (d_out + 0.04, bw - 0.016, rh - 0.016), stone_tint(zc), bevel=0.020, jitter=0.005)
                y_cur += bw

    # Helper: 3D coursed fieldstone brick square pier (each course is stacked beveled fieldstone blocks!)
    def add_brick_pier(cx: float, cy: float, z0: float, z1: float, w: float, d: float, row_h: float = 0.26, is_trim: bool = False):
        h = z1 - z0
        n_rows = max(1, int(round(h / row_h)))
        rh = h / n_rows
        for ri in range(n_rows):
            zc = z0 + (ri + 0.5) * rh
            # Alternating 2-block / single-quoin courses so every pier face shows real interlocking 3D fieldstone bricks!
            if ri % 2 == 0 and w > 0.42:
                add_box_uv((cx - w * 0.24, cy, zc), (w * 0.48, d + rng.uniform(-0.012, 0.016), rh - 0.014), stone_tint(zc, is_trim), bevel=0.020, jitter=0.005)
                add_box_uv((cx + w * 0.24, cy, zc), (w * 0.48, d + rng.uniform(-0.012, 0.016), rh - 0.014), stone_tint(zc, is_trim), bevel=0.020, jitter=0.005)
            elif ri % 2 == 1 and d > 0.42:
                add_box_uv((cx, cy - d * 0.24, zc), (w + rng.uniform(-0.012, 0.016), d * 0.48, rh - 0.014), stone_tint(zc, is_trim), bevel=0.020, jitter=0.005)
                add_box_uv((cx, cy + d * 0.24, zc), (w + rng.uniform(-0.012, 0.016), d * 0.48, rh - 0.014), stone_tint(zc, is_trim), bevel=0.020, jitter=0.005)
            else:
                add_box_uv((cx, cy, zc), (w + rng.uniform(-0.01, 0.014), d + rng.uniform(-0.01, 0.014), rh - 0.014), stone_tint(zc, is_trim), bevel=0.020, jitter=0.005)

    def add_spire_pinnacle(cx: float, cy: float, z0: float, base_w: float, shaft_h: float, spire_h: float):
        add_box_uv((cx, cy, z0 + 0.08), (base_w * 1.18, base_w * 1.18, 0.16), stone_tint(z0, True), bevel=0.018, jitter=0.004)
        add_brick_pier(cx, cy, z0 + 0.16, z0 + 0.16 + shaft_h, base_w, base_w, row_h=0.24)
        z_corn = z0 + 0.16 + shaft_h
        add_box_uv((cx, cy, z_corn + 0.07), (base_w * 1.24, base_w * 1.24, 0.14), stone_tint(z_corn, True), bevel=0.018, jitter=0.004)
        # Tapered octagonal stone spire with carved octagonal stone ring molding & finial
        add_cyl_uv((cx, cy, z_corn + 0.14 + spire_h * 0.5), base_w * 0.56, 0.032, spire_h, 8, stone_tint(z_corn + 0.4, True))
        add_cyl_uv((cx, cy, z_corn + 0.14 + spire_h * 0.46), base_w * 0.35, base_w * 0.31, 0.065, 8, stone_tint(z_corn + 0.5, True))
        add_cyl_uv((cx, cy, z_corn + 0.14 + spire_h + 0.09), 0.055, 0.012, 0.18, 6, stone_tint(z_corn + 0.8, True))

    def add_gothic_cross(cx: float, cy: float, z0: float, scale: float = 1.0):
        c_tr = stone_tint(z0, True)
        add_box_uv((cx, cy, z0 + 0.08 * scale), (0.34 * scale, 0.28 * scale, 0.16 * scale), c_tr, bevel=0.014)
        add_box_uv((cx, cy, z0 + 0.46 * scale), (0.14 * scale, 0.14 * scale, 0.72 * scale), c_tr, bevel=0.012)
        add_box_uv((cx, cy, z0 + 0.56 * scale), (0.48 * scale, 0.13 * scale, 0.13 * scale), c_tr, bevel=0.012)

    def gothic_arch_pt(u: float, half_w: float, z_spring: float, arch_h: float):
        s = abs(u - 0.5) * 2.0
        x = (u - 0.5) * 2.0 * half_w
        z = z_spring + arch_h * ((1.0 - s * s) ** 0.78) * (1.0 - 0.14 * s)
        return x, z

    # 1. COURSED 3D FIELDSTONE BRICK NAVE WALLS & STEPPED PLINTHS (X = -2.15..+2.15, Y = -2.35..+2.75, Z = 0..3.22m)
    nave_hw = 2.15
    y_front = -2.35
    y_back = 2.75
    eave_z = 3.22
    ridge_z = 5.45

    win_ys = (-1.52, -0.22, 1.08, 2.15)
    win_holes = [(wy - 0.32, wy + 0.32, 1.06, 2.78) for wy in win_ys]

    for sgn in (-1.0, 1.0):
        # Stepped 3D fieldstone brick plinth along full side wall (Z = 0..0.52)
        add_brick_wall_x(y_front - 0.12, y_back + 0.12, sgn * (nave_hw + 0.10), sgn, 0.0, 0.48, core_t=0.40, row_h=0.22)
        # Beveled stone plinth coping blocks
        for ci in range(10):
            cy_c = y_front + 0.25 + ci * 0.50
            add_box_uv((sgn * (nave_hw + 0.04), cy_c, 0.52), (0.34, 0.48, 0.12), stone_tint(0.52, True), bevel=0.016)
        # Main 3D coursed fieldstone brick nave side wall (with clean openings around the 4 gothic lancet windows!)
        add_brick_wall_x(y_front + 0.02, y_back - 0.02, sgn * (nave_hw - 0.02), sgn, 0.56, eave_z - 0.14, core_t=0.34, row_h=0.24, skip_holes=win_holes)
        # Molded stone eave cornice blocks & corbels
        for ci in range(11):
            cy_c = -2.05 + ci * 0.45
            add_box_uv((sgn * (nave_hw + 0.06), cy_c, eave_z - 0.06), (0.44, 0.43, 0.16), stone_tint(eave_z, True), bevel=0.016)
            add_box_uv((sgn * (nave_hw + 0.14), cy_c, eave_z - 0.22), (0.18, 0.14, 0.18), stone_tint(eave_z, True), bevel=0.012)

    # Rear North 3D fieldstone brick wall + brick triangular gable!
    add_brick_wall_y(-nave_hw - 0.08, nave_hw + 0.08, y_back + 0.10, 1.0, 0.0, 0.48, core_t=0.40, row_h=0.22)
    add_brick_wall_y(-nave_hw, nave_hw, y_back, 1.0, 0.50, eave_z, core_t=0.36, row_h=0.24)
    for gz in range(8):
        t = (gz + 0.5) / 8.0
        zc = eave_z + t * (ridge_z - eave_z)
        hw_g = max(0.24, (1.0 - t) * nave_hw)
        add_brick_wall_y(-hw_g, hw_g, y_back, 1.0, zc - 0.14, zc + 0.14, core_t=0.32, row_h=0.28)
    add_gothic_cross(0.0, y_back - 0.04, ridge_z + 0.04, scale=0.92)

    # 2. RECESSED GOTHIC LANCET SIDE WINDOWS WITH FIELDSTONE QUOIN JAMBS & FORGED IRON TRACERY
    for sgn in (-1.0, 1.0):
        for wy in win_ys:
            add_box_uv((sgn * (nave_hw + 0.06), wy, 1.04), (0.28, 0.80, 0.12), stone_tint(1.04, True), bevel=0.014)
            # Alternating stone jamb quoins framing each lancet window
            for dy in (-0.35, 0.35):
                for jz in range(5):
                    add_box_uv((sgn * (nave_hw + 0.04), wy + dy, 1.22 + jz * 0.24), (0.20, 0.14 if jz % 2 == 0 else 0.18, 0.22), stone_tint(1.5, True), bevel=0.014)
            # Dark recessed window backing + wrought-iron Y-tracery bars
            add_box_uv((sgn * (nave_hw - 0.06), wy, 1.80), (0.08, 0.58, 1.48), (0.05, 0.05, 0.06, L_IRON), bevel=0.0, jitter=0.0)
            for ai in range(7):
                u = (ai + 0.5) / 7.0
                ly, lz = gothic_arch_pt(u, 0.34, 2.26, 0.52)
                rot_x = (u - 0.5) * 1.45
                add_box_uv((sgn * (nave_hw + 0.06), wy + ly, lz), (0.22, 0.14, 0.14), stone_tint(lz, True), bevel=0.010, rot_xyz=(rot_x, 0.0, 0.0))
            add_box_uv((sgn * (nave_hw + 0.01), wy, 1.86), (0.045, 0.045, 1.56), (0.14, 0.14, 0.16, L_IRON), bevel=0.004, jitter=0.0)
            for hz in (1.42, 1.88, 2.26):
                add_box_uv((sgn * (nave_hw + 0.01), wy, hz), (0.04, 0.56, 0.04), (0.14, 0.14, 0.16, L_IRON), bevel=0.004, jitter=0.0)

    # 3. 4 SOARING COURSED-BRICK CORNER TURRET SPIRES + 6 STEPPED FLYING BUTTRESSES!
    for sx in (-1.0, 1.0):
        for sy_pos in (y_front - 0.04, y_back + 0.02):
            px = sx * (nave_hw + 0.16)
            add_brick_pier(px, sy_pos, 0.0, 1.10, 0.78, 0.78, row_h=0.25)
            add_box_uv((px, sy_pos, 1.14), (0.86, 0.86, 0.12), stone_tint(1.14, True), bevel=0.018)
            add_brick_pier(px, sy_pos, 1.20, 3.28, 0.64, 0.64, row_h=0.26)
            add_box_uv((px, sy_pos, 2.22), (0.74, 0.74, 0.12), stone_tint(2.22, True), bevel=0.016)
            add_spire_pinnacle(px, sy_pos, 3.30, 0.56, 0.80, 1.26)
            add_spire_pinnacle(px + sx * 0.24, sy_pos + (-0.22 if sy_pos < 0 else 0.22), 2.38, 0.26, 0.42, 0.66)

    for sx in (-1.0, 1.0):
        add_spire_pinnacle(sx * (nave_hw + 0.36), y_front - 0.18, 2.75, 0.24, 0.34, 0.54)

    for sgn in (-1.0, 1.0):
        for by in (-0.86, 0.44, 1.66):
            bx = sgn * (nave_hw + 0.58)
            add_brick_pier(bx, by, 0.0, 1.10, 0.56, 0.52, row_h=0.25)
            add_box_uv((bx, by, 1.14), (0.64, 0.58, 0.11), stone_tint(1.14, True), bevel=0.016)
            add_brick_pier(bx - sgn * 0.06, by, 1.20, 2.58, 0.44, 0.44, row_h=0.25)
            add_box_uv((bx - sgn * 0.06, by, 2.62), (0.52, 0.50, 0.10), stone_tint(2.62, True), bevel=0.016)
            add_spire_pinnacle(bx - sgn * 0.06, by, 2.68, 0.36, 0.44, 0.86)
            # Two-tier sloped flying-buttress stone arches leaping across open air!
            add_box_uv((sgn * (nave_hw + 0.28), by, 2.74), (0.72, 0.24, 0.22), stone_tint(2.74, True), bevel=0.016, rot_xyz=(0.0, sgn * 0.48, 0.0))
            add_box_uv((sgn * (nave_hw + 0.28), by, 1.98), (0.72, 0.24, 0.20), stone_tint(1.98, False), bevel=0.016, rot_xyz=(0.0, sgn * 0.42, 0.0))
            add_brick_pier(sgn * (nave_hw + 0.04), by, 0.48, 3.16, 0.24, 0.32, row_h=0.26, is_trim=True)

    # 4. FRONT FACADE: WATERTIGHT COURSED 3D FIELDSTONE BRICK WALLS, ARCH SPANDRELS, 4-ORDER ARCHIVOLTS & GABLE!
    def _outside_portal(x_pt: float, z_pt: float) -> bool:
        if z_pt < 1.66:
            return abs(x_pt) > 1.14
        u_ht = min(1.0, max(0.0, (z_pt - 1.66) / 1.48))
        x_in = 1.12 * ((1.0 - u_ht) ** 0.56)
        return abs(x_pt) > x_in

    # Solid watertight mortar spandrel backing sealing above & beside the pointed gothic archway!
    for sx in (-1.0, 1.0):
        add_box_uv((sx * 1.72, y_front + 0.02, 1.65), (1.06, 0.58, 3.30), (0.16, 0.15, 0.14, L_MORTAR), bevel=0.0, jitter=0.0)
        add_brick_pier(sx * 1.76, y_front - 0.14, 0.0, 0.48, 1.10, 0.68, row_h=0.24, is_trim=True)
    for si in range(9):
        t_s = (si + 0.5) / 9.0
        sz = 1.66 + t_s * 1.62
        u_ht = min(1.0, max(0.0, (sz - 1.66) / 1.48))
        x_in = 1.06 * ((1.0 - u_ht) ** 0.55)
        for sx in (-1.0, 1.0):
            w_sp = max(0.18, 1.92 - x_in)
            add_box_uv((sx * (x_in + w_sp * 0.5), y_front + 0.02, sz), (w_sp + 0.06, 0.52, 0.22), (0.16, 0.15, 0.14, L_MORTAR), bevel=0.0, jitter=0.0)
    add_box_uv((0.0, y_front + 0.02, 3.18), (3.88, 0.54, 0.30), (0.16, 0.15, 0.14, L_MORTAR), bevel=0.0, jitter=0.0)

    # Full 3D coursed fieldstone bricks cladding the entire front facade around & above the gothic archway!
    add_brick_wall_y(-2.12, 2.12, y_front - 0.26, -1.0, 0.48, 3.24, core_t=0.08, row_h=0.23, cut_arch=_outside_portal)

    # Coursed 3D fieldstone brick triangular front gable pediment!
    for gz in range(8):
        t = (gz + 0.5) / 8.0
        zc = 3.26 + t * (ridge_z - 3.26)
        hw_g = max(0.26, (1.0 - t) * nave_hw)
        add_brick_wall_y(-hw_g, hw_g, y_front - 0.20, -1.0, zc - 0.14, zc + 0.14, core_t=0.38, row_h=0.26)
    # Individual beveled stringcourse stone blocks across the gable base
    for ci in range(9):
        add_box_uv((-2.00 + ci * 0.50, y_front - 0.28, 3.30), (0.48, 0.34, 0.18), stone_tint(3.30, True), bevel=0.016)
    # 5 Recessed dark gothic lancet niches framed by carved stone mullions across the gable!
    for bx_n in (-1.02, -0.51, 0.0, 0.51, 1.02):
        nh = 1.15 - abs(bx_n) * 0.48
        if nh < 0.35:
            continue
        add_box_uv((bx_n, y_front - 0.25, 3.42 + nh * 0.46), (0.24, 0.08, nh * 0.86), (0.06, 0.06, 0.07, L_IRON), bevel=0.005, jitter=0.0)
        for dx_m in (-0.16, 0.16):
            add_box_uv((bx_n + dx_m, y_front - 0.29, 3.42 + nh * 0.48), (0.09, 0.12, nh * 0.94), stone_tint(3.9, True), bevel=0.008)

    # Steep raking stone bargeboards (laid in individual beveled stone blocks!) + gable spirelets + apex cross!
    rake_len = math.hypot(nave_hw + 0.18, ridge_z - eave_z + 0.18)
    rake_ang = math.atan2(ridge_z - eave_z + 0.18, nave_hw + 0.18)
    for y_g in (y_front - 0.22, y_back + 0.10):
        for sx in (-1.0, 1.0):
            for ri in range(6):
                tr = (ri + 0.5) / 6.0
                rx = sx * ((1.0 - tr) * (nave_hw + 0.14) + tr * 0.06)
                rz = (1.0 - tr) * (eave_z + 0.04) + tr * (ridge_z + 0.14)
                add_box_uv((rx, y_g, rz), (rake_len / 6.0 - 0.016, 0.36, 0.26), stone_tint(rz, True), bevel=0.018, rot_xyz=(0.0, sx * rake_ang, 0.0))
        for sx in (-1.0, 1.0):
            add_spire_pinnacle(sx * 1.18, y_g, 4.18, 0.30, 0.40, 0.70)
    add_gothic_cross(0.0, y_front - 0.22, ridge_z + 0.12, scale=1.08)

    # 4 CONCENTRIC RECESSED POINTED GOTHIC STONE ARCHIVOLTS & CLUSTERED JAMB COLONNETTES!
    arch_orders = [
        (1.42, 1.62, y_front - 0.48, 0.26, 0.26, 0.24, True),
        (1.30, 1.48, y_front - 0.34, 0.24, 0.26, 0.22, False),
        (1.18, 1.36, y_front - 0.20, 0.22, 0.24, 0.20, True),
        (1.06, 1.24, y_front - 0.06, 0.20, 0.24, 0.19, False),
    ]
    z_spring = 1.66
    for hw, ah, ay, bw, bd, bh, is_tr in arch_orders:
        for sx in (-1.0, 1.0):
            add_cyl_uv((sx * hw, ay, z_spring * 0.5), 0.095, 0.088, z_spring, 8, stone_tint(0.9, is_tr))
            add_box_uv((sx * hw, ay, z_spring - 0.04), (0.22, 0.22, 0.14), stone_tint(z_spring, True), bevel=0.014)
            add_box_uv((sx * hw, ay, 0.12), (0.24, 0.24, 0.24), stone_tint(0.12, True), bevel=0.014)
        n_v = 16
        for vi in range(n_v):
            u0 = vi / n_v
            u1 = (vi + 1) / n_v
            um = (u0 + u1) * 0.5
            x0, z0 = gothic_arch_pt(u0, hw, z_spring, ah)
            x1, z1 = gothic_arch_pt(u1, hw, z_spring, ah)
            xm, zm = gothic_arch_pt(um, hw, z_spring, ah)
            rot_y = -math.atan2(z1 - z0, x1 - x0)
            add_box_uv((xm, ay, zm), (bw, bd, bh), stone_tint(zm, is_tr), bevel=0.016, rot_xyz=(0.0, rot_y, 0.0))
    add_box_uv((0.0, y_front - 0.50, z_spring + 1.72), (0.26, 0.28, 0.34), stone_tint(3.4, True), bevel=0.018)

    # 5. TRUE OPEN HOLLOWED RIBBED FIELDSTONE INTERIOR VAULT WITH DESCENDING STEPS INSIDE THE DOORWAY!
    for sx in (-1.0, 1.0):
        add_box_uv((sx * 1.18, -0.15, 1.20), (0.24, 4.10, 3.56), (0.24, 0.22, 0.20, L_STONE), bevel=0.010)
    # 6 Chiseled fieldstone steps descending DOWN North (+Y in Blender) inside the cathedral doorway!
    for s in range(6):
        sy_step = -2.02 + s * 0.44
        sz_top = -0.02 - s * 0.095
        for k in range(4):
            bx = -0.84 + k * 0.56
            add_box_uv((bx, sy_step, sz_top - 0.12), (0.54, 0.46, 0.24), stone_tint(0.4, s % 2 == 0), bevel=0.014)
    add_box_uv((0.0, 1.10, -0.62), (2.36, 1.90, 0.14), (0.18, 0.16, 0.15, L_MORTAR), bevel=0.0)
    add_box_uv((0.0, 1.85, 1.24), (2.40, 0.24, 3.68), (0.12, 0.08, 0.06, L_MORTAR), bevel=0.0)
    for ry in (-1.65, -0.65, 0.35, 1.35):
        for vi in range(12):
            u0 = vi / 12.0
            u1 = (vi + 1) / 12.0
            um = (u0 + u1) * 0.5
            x0, z0 = gothic_arch_pt(u0, 1.12, 1.66, 1.28)
            x1, z1 = gothic_arch_pt(u1, 1.12, 1.66, 1.28)
            xm, zm = gothic_arch_pt(um, 1.12, 1.66, 1.28)
            rot_y = -math.atan2(z1 - z0, x1 - x0)
            add_box_uv((xm, ry, zm), (0.26, 0.24, 0.20), (0.24, 0.22, 0.20, L_STONE), bevel=0.010, rot_xyz=(0.0, rot_y, 0.0))
    add_box_uv((0.0, -0.15, 2.98), (2.48, 4.15, 0.18), (0.16, 0.15, 0.14, L_MORTAR), bevel=0.0)

    # 6. TWO MASSIVE WIDE-OPEN OAK (`face_timber` layer 28) & FORGED WROUGHT-IRON (`layer 50`) CATHEDRAL DOORS!
    for sx, swing_deg in ((-1.0, -128.0), (1.0, 132.0)):
        hinge = Vector((sx * 1.12, y_front - 0.48, 0.04))
        ang = math.radians(swing_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        door_w = 0.98
        n_planks = 10
        pw = door_w / n_planks

        def door_pt(local_d: float, local_t: float, local_z: float):
            dx_base = -sx * local_d
            rx = dx_base * ca - local_t * sa
            ry = dx_base * sa + local_t * ca
            return (hinge.x + rx, hinge.y + ry, hinge.z + local_z)

        for pi in range(n_planks):
            d_mid = (pi + 0.5) * pw
            u_arch = 0.5 - 0.5 * (1.0 - d_mid / door_w)
            _, z_top = gothic_arch_pt(u_arch, 1.02, 1.62, 1.02)
            ph = max(1.54, z_top - 0.06)
            ov = rng.uniform(0.84, 1.14)
            oak_c = (0.20 * ov, 0.18 * ov, 0.17 * ov, L_OAK)
            add_box_uv(door_pt(d_mid, 0.0, ph * 0.5), (pw - 0.008, 0.10, ph), oak_c, bevel=0.008, jitter=0.002, rot_xyz=(0.0, 0.0, ang), uv_span=1.6)

        iron_c = (0.16, 0.16, 0.18, L_IRON)
        for hz in (0.30, 0.90, 1.48):
            strap_len = door_w * 0.94
            d_str = strap_len * 0.5 + 0.02
            for t_side in (-0.056, 0.056):
                add_box_uv(door_pt(d_str, t_side, hz), (strap_len, 0.024, 0.075), iron_c, bevel=0.004, jitter=0.0, rot_xyz=(0.0, 0.0, ang))
        for t_ring in (-0.078, 0.078):
            add_cyl_uv(door_pt(door_w * 0.78, t_ring, 1.16), 0.085, 0.085, 0.028, 8, iron_c, rot_xyz=(math.pi * 0.5, 0.0, ang))

    # 7. STEEP LAYERED 3D WEATHERED SLATE-SHINGLE GABLE ROOF (`layer 18` library slate!) & STONE RIDGE CRESTING
    slope_w = math.hypot(nave_hw + 0.28, ridge_z - eave_z + 0.14)
    slope_ang = math.atan2(ridge_z - eave_z + 0.14, nave_hw + 0.28)
    for sx in (-1.0, 1.0):
        rcx = sx * (nave_hw + 0.22) * 0.5
        rcz = (eave_z + ridge_z) * 0.5 + 0.02
        add_box_uv((rcx, 0.20, rcz), (slope_w, 5.28, 0.16), (0.14, 0.16, 0.21, L_SLATE), bevel=0.0, jitter=0.0, rot_xyz=(0.0, sx * slope_ang, 0.0))

    n_courses = 8
    n_cols = 11
    for sx in (-1.0, 1.0):
        nx = sx * math.sin(slope_ang)
        nz = math.cos(slope_ang)
        for ci in range(n_courses):
            t_c = (ci + 0.5) / n_courses
            sx_pos = sx * ((1.0 - t_c) * (nave_hw + 0.24) + t_c * 0.08)
            sz_pos = (1.0 - t_c) * (eave_z - 0.06) + t_c * (ridge_z + 0.06)
            stagger = 0.22 if (ci % 2 == 1) else 0.0
            for ri in range(n_cols):
                sy_pos = -2.26 + ri * 0.465 + stagger
                if sy_pos > 2.66 or rng.random() < 0.04:
                    continue
                tw = (slope_w / n_courses) * 1.18 + rng.uniform(-0.02, 0.02)
                tl = 0.43 + rng.uniform(-0.025, 0.015)
                th = 0.058 + rng.uniform(-0.012, 0.016)
                tilt_j = rng.uniform(-0.045, 0.045)
                off_n = 0.095 + rng.uniform(-0.012, 0.018)
                sv = rng.uniform(0.80, 1.24)
                scol = (0.19 * sv, 0.22 * sv, 0.27 * sv, L_SLATE)
                if rng.random() < 0.07:
                    scol = (0.16 * sv, 0.21 * sv, 0.16 * sv, L_SLATE)  # subtle weathered lichen slate shingle!
                add_box_uv(
                    (sx_pos + nx * off_n, sy_pos, sz_pos + nz * off_n),
                    (tw, tl, th),
                    scol,
                    bevel=0.0,
                    jitter=0.008,
                    rot_xyz=(tilt_j, sx * (slope_ang - 0.04 + rng.uniform(-0.025, 0.025)), 0.0),
                    uv_span=1.6,
                )

    for ki in range(10):
        ky = -2.05 + ki * 0.48
        add_box_uv((0.0, ky, ridge_z + 0.14), (0.28, 0.46, 0.24), stone_tint(ridge_z, True), bevel=0.016)
    for k in range(9):
        ky = -1.80 + k * 0.50
        add_cyl_uv((0.0, ky, ridge_z + 0.38), 0.085, 0.022, 0.28, 4, stone_tint(ridge_z, True))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("gy_crypt_entrance")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("gy_crypt_entrance", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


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
    only_crypt = False
    for arg in sys.argv:
        if arg.startswith("--spp="):
            spp = int(arg.split("=", 1)[1])
        elif arg == "--only-crypt":
            only_crypt = True

    _clear_scene()
    mats = _make_pbr_materials()

    # 1. Bespoke 3D Fieldstone-Brick Gothic Cathedral Crypt Entrance (uses Idle Realm's native `library` set_lit shader!)
    crypt_obj = _build_crypt_entrance(mats)

    if only_crypt:
        path = os.path.join(OUT_DIR, f"{crypt_obj.name}.glb")
        tris = _export_glb(crypt_obj, path)
        print(f"EXPORTED {crypt_obj.name}.glb ({tris} tris, fieldstone 3D brick library)")
        if os.path.exists(CAT_PATH):
            with open(CAT_PATH, "r", encoding="utf-8") as f:
                cat = json.load(f)
            cat[crypt_obj.name] = {"tris": tris, "atlas": "library", "source": "tools/world3d/pieces/graveyard.py"}
            with open(CAT_PATH, "w", encoding="utf-8") as f:
                json.dump(cat, f, indent=2, sort_keys=True)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        return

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
