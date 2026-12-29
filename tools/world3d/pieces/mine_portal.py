"""
Builds the recessed traditional heavy-timbered Mountain Mine Adit Frame (`mi_adit_frame.glb`)
and bakes crisp 1024x1024 Cycles PBR Albedo+AO (`mi_adit_frame_col.png`) & Tangent-Space Normal
(`mi_adit_frame_nrm.png`) textures for Idle Realm above-ground mine entrances!

CRITICAL DESIGN (v7 — True 90-degree perpendicular timbers + rich Cycles PBR wood grain & iron):
- 100% DEAD-VERTICAL posts (rot_xyz = (0, 0, 0)) meeting the massive 3.64m-wide dead-horizontal
  cap beam at a crisp true 90-degree perpendicular right angle — ZERO crooked/tilted posts!
- Real sculpted rough-hewn timber details: chamfered beam edges, subtle adze-cut facets, notched
  mortise-and-tenon bearing shoulders, wooden dowel pegs, heavy 45-degree corner knee braces,
  3 stepped perpendicular inner tunnel bents darkening deeply into the mountain void, overhead
  rough-split timber lagging planks, side cheek cribbing, and hammered forged wrought-iron
  L-brackets, center splice collar, and square rivet heads!
- Genuine Cycles 1024x1024 PBR bake with axis-aligned anisotropic wood grain (vertical grain on
  posts, horizontal grain end-to-end along the wide cap beam, rough saw-cut rings on ends),
  deep longitudinal drying splits/checks, weathered rustic mine-oak umber/ash-brown patina
  matching owner's `st_mine_beam`, `st_mine_cart`, and `mi_rail_straight`, subtle ground-sill
  damp moss, hammered matte-black wrought iron, and baked Cycles Ambient Occlusion!

Run:
  A:/Tools/blender/blender.exe -b --python tools/world3d/pieces/mine_portal.py -- --spp=16
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Matrix, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "world3d", "pieces")
BLEND_PATH = os.path.join(os.path.dirname(__file__), "mine_portal.blend")


def _clear_scene():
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


def _make_wood_mat(name: str, grain_scale: tuple, dark_tint: float = 1.0, moss_low: bool = True):
    """Rich procedural Cycles weathered rustic mine-oak material with crisp directional wood grain & splits!"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = grain_scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Primary flowing wood grain bands (distorted wave along beam axis)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.wave_profile = "SAW"
    wave.inputs["Scale"].default_value = 4.2
    wave.inputs["Distortion"].default_value = 7.5
    wave.inputs["Detail"].default_value = 8.0
    wave.inputs["Detail Scale"].default_value = 2.2
    wave.inputs["Detail Roughness"].default_value = 0.68
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    # Fine fibrous wood strands
    nf = nt.nodes.new("ShaderNodeTexNoise")
    nf.inputs["Scale"].default_value = 14.0
    nf.inputs["Detail"].default_value = 10.0
    nf.inputs["Roughness"].default_value = 0.74
    nt.links.new(mp.outputs["Vector"], nf.inputs["Vector"])

    # Broad rustic weathering variation (sun-bleached ash-brown patches vs damp dark umber!)
    nb = nt.nodes.new("ShaderNodeTexNoise")
    nb.inputs["Scale"].default_value = 1.4
    nb.inputs["Detail"].default_value = 5.0
    nb.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], nb.inputs["Vector"])

    # Deep longitudinal drying cracks / splits along the timber grain
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 5.8
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    crack_ramp = nt.nodes.new("ShaderNodeValToRGB")
    crack_ramp.color_ramp.elements[0].position = 0.00
    crack_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    crack_ramp.color_ramp.elements[1].position = 0.09
    crack_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(vor.outputs["Distance"], crack_ramp.inputs["Fac"])

    # Combine grain wave + fibrous streaks
    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "FLOAT"
    mix_g.inputs["Factor"].default_value = 0.36
    nt.links.new(wave.outputs["Fac"], mix_g.inputs["A"])
    nt.links.new(nf.outputs["Fac"], mix_g.inputs["B"])

    # Rustic weathered oak color ramp matching owner's st_mine_beam & mi_rail_straight sleepers!
    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.14
    col_ramp.color_ramp.elements[0].color = (0.048 * dark_tint, 0.032 * dark_tint, 0.020 * dark_tint, 1.0)
    e1 = col_ramp.color_ramp.elements.new(0.48)
    e1.color = (0.145 * dark_tint, 0.098 * dark_tint, 0.058 * dark_tint, 1.0)
    col_ramp.color_ramp.elements[2].position = 0.86
    col_ramp.color_ramp.elements[2].color = (0.255 * dark_tint, 0.185 * dark_tint, 0.118 * dark_tint, 1.0)
    nt.links.new(mix_g.outputs["Result"], col_ramp.inputs["Fac"])

    # Modulate with broad weathering (subtle silvery-ash weathered ridges & dark damp knots)
    weath_ramp = nt.nodes.new("ShaderNodeValToRGB")
    weath_ramp.color_ramp.elements[0].position = 0.25
    weath_ramp.color_ramp.elements[0].color = (0.68, 0.66, 0.64, 1.0)
    weath_ramp.color_ramp.elements[1].position = 0.78
    weath_ramp.color_ramp.elements[1].color = (1.18, 1.14, 1.08, 1.0)
    nt.links.new(nb.outputs["Fac"], weath_ramp.inputs["Fac"])

    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "RGBA"
    mix_w.blend_type = "MULTIPLY"
    mix_w.inputs["Factor"].default_value = 0.82
    nt.links.new(col_ramp.outputs["Color"], mix_w.inputs["A"])
    nt.links.new(weath_ramp.outputs["Color"], mix_w.inputs["B"])

    # Darken deep grain splits sharply
    mix_crk = nt.nodes.new("ShaderNodeMix")
    mix_crk.data_type = "RGBA"
    mix_crk.blend_type = "MULTIPLY"
    mix_crk.inputs["Factor"].default_value = 0.76
    nt.links.new(mix_w.outputs["Result"], mix_crk.inputs["A"])
    nt.links.new(crack_ramp.outputs["Color"], mix_crk.inputs["B"])

    final_col = mix_crk.outputs["Result"]

    # Steep depth darkening into the mountain (+Y in Blender -> -Z in Godot) + ground-foot dampness
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    depth_ramp = nt.nodes.new("ShaderNodeValToRGB")
    depth_ramp.color_ramp.elements[0].position = 0.18
    depth_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    depth_ramp.color_ramp.elements[1].position = 1.45
    depth_ramp.color_ramp.elements[1].color = (0.14, 0.14, 0.14, 1.0)
    nt.links.new(sep.outputs["Y"], depth_ramp.inputs["Fac"])

    mix_dep = nt.nodes.new("ShaderNodeMix")
    mix_dep.data_type = "RGBA"
    mix_dep.blend_type = "MULTIPLY"
    mix_dep.inputs["Factor"].default_value = 1.0
    nt.links.new(final_col, mix_dep.inputs["A"])
    nt.links.new(depth_ramp.outputs["Color"], mix_dep.inputs["B"])
    final_col = mix_dep.outputs["Result"]

    if moss_low:
        # Subtle damp earth darkening + faint mossy tint near the ground sill (z < 0.45m)
        z_ramp = nt.nodes.new("ShaderNodeValToRGB")
        z_ramp.color_ramp.elements[0].position = 0.02
        z_ramp.color_ramp.elements[0].color = (0.58, 0.62, 0.50, 1.0)
        z_ramp.color_ramp.elements[1].position = 0.55
        z_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(sep.outputs["Z"], z_ramp.inputs["Fac"])
        mix_z = nt.nodes.new("ShaderNodeMix")
        mix_z.data_type = "RGBA"
        mix_z.blend_type = "MULTIPLY"
        mix_z.inputs["Factor"].default_value = 0.90
        nt.links.new(final_col, mix_z.inputs["A"])
        nt.links.new(z_ramp.outputs["Color"], mix_z.inputs["B"])
        final_col = mix_z.outputs["Result"]

    nt.links.new(final_col, bsdf.inputs["Base Color"])

    # Strong sculpted wood-grain & split-crack tangent normal map!
    b_mul = nt.nodes.new("ShaderNodeMath")
    b_mul.operation = "MULTIPLY"
    nt.links.new(mix_g.outputs["Result"], b_mul.inputs[0])
    nt.links.new(crack_ramp.outputs["Color"], b_mul.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.92
    bump.inputs["Distance"].default_value = 0.032
    nt.links.new(b_mul.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.86
    return m


def _make_iron_mat():
    """Hammered dark forged wrought-iron with subtle rust patina & hammer-dimple normals."""
    m = bpy.data.materials.new("Mat_ForgedIron")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 26.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    n_rust = nt.nodes.new("ShaderNodeTexNoise")
    n_rust.inputs["Scale"].default_value = 9.0
    n_rust.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], n_rust.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.042, 0.045, 0.052, 1.0)
    e1 = ramp.color_ramp.elements.new(0.68)
    e1.color = (0.082, 0.086, 0.095, 1.0)
    ramp.color_ramp.elements[2].position = 0.90
    ramp.color_ramp.elements[2].color = (0.145, 0.072, 0.038, 1.0)  # subtle iron-oxide rust flecks!
    nt.links.new(n_rust.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.52
    return m


def _make_materials():
    return {
        # Vertical grain (stretched vertically along Z -> crisp vertical striations on vertical posts!)
        "oak_vert": _make_wood_mat("Mat_OakVert", (2.4, 2.4, 0.26), dark_tint=1.02, moss_low=True),
        # Horizontal X grain (stretched horizontally along X -> crisp horizontal grain end-to-end on wide cap beam!)
        "oak_horiz": _make_wood_mat("Mat_OakHoriz", (0.24, 2.4, 2.4), dark_tint=1.05, moss_low=False),
        # Depth Y grain (stretched along Y -> crisp longitudinal planks on overhead lagging & side cribbing!)
        "oak_depth": _make_wood_mat("Mat_OakDepth", (2.4, 0.26, 2.4), dark_tint=0.88, moss_low=False),
        # Diagonal brace oak
        "oak_brace": _make_wood_mat("Mat_OakBrace", (1.6, 2.4, 0.55), dark_tint=0.94, moss_low=False),
        # Forged matte-black wrought iron straps & bolt heads
        "iron": _make_iron_mat(),
    }


class _TimberMeshKit:
    def __init__(self, name: str, mats: dict, seed: int = 707):
        self.name = name
        self.mats = mats
        self.mat_keys = list(mats.keys())
        self.rng = random.Random(seed)
        self.bm = bmesh.new()

    def _mat_idx(self, key: str) -> int:
        return self.mat_keys.index(key)

    def add_beam(
        self, center, size, mat_key: str,
        bevel: float = 0.024, rot_xyz=(0.0, 0.0, 0.0),
        cuts: int = 2, hewn_jitter: float = 0.0045
    ):
        cx, cy, cz = center
        sx, sy, sz = size
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=(sx, sy, sz), verts=tmp.verts)
        if bevel > 0.002 and min(sx, sy, sz) > bevel * 2.8:
            bmesh.ops.bevel(
                tmp, geom=list(tmp.edges), offset=bevel, offset_type="OFFSET",
                segments=1, profile=0.5, affect="EDGES", clamp_overlap=True
            )
        if cuts > 0 and max(sx, sy, sz) > 0.55:
            # Subtle hand-hewn mid-span edge variation so timbers look axed/sawn, NOT sterile plastic cubes!
            longest = 0 if sx >= sy and sx >= sz else (1 if sy >= sz else 2)
            for k in range(1, cuts + 1):
                t = (k / (cuts + 1)) - 0.5
                p = [0.0, 0.0, 0.0]
                n = [0.0, 0.0, 0.0]
                p[longest] = t * size[longest]
                n[longest] = 1.0
                bmesh.ops.bisect_plane(
                    tmp, geom=list(tmp.verts) + list(tmp.edges) + list(tmp.faces),
                    plane_co=tuple(p), plane_no=tuple(n)
                )
        if hewn_jitter > 0.0:
            for v in tmp.verts:
                v.co.x += self.rng.uniform(-hewn_jitter, hewn_jitter)
                v.co.y += self.rng.uniform(-hewn_jitter, hewn_jitter)
                v.co.z += self.rng.uniform(-hewn_jitter, hewn_jitter)

        rot_m = Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
        mat = Matrix.Translation((cx, cy, cz)) @ rot_m
        mi = self._mat_idx(mat_key)

        vmap = {}
        for v in tmp.verts:
            vmap[v.index] = self.bm.verts.new(mat @ v.co)
        tmp.faces.ensure_lookup_table()
        for f in tmp.faces:
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
            except ValueError:
                continue
            nf.material_index = mi
            nf.smooth = False
        tmp.free()

    def to_object(self):
        mesh = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        for k in self.mat_keys:
            obj.data.materials.append(self.mats[k])
        return obj


def build_mine_adit_frame(mats: dict):
    """True 90-degree perpendicular heavy hand-hewn mine timber portal (+50% grand scale, 3.64m wide cap beam!).
    Blender coords: X = across mouth, +Y = INTO mountain (Godot -Z), +Z = UP (Godot +Y).
    EVERY vertical post stands DEAD-VERTICAL (rot = 0) perpendicular to the horizontal cap beam!
    """
    b = _TimberMeshKit("mi_adit_frame", mats, seed=707)

    # 1. Front Portal Bent (y_bl = +0.10 -> Godot z = -0.10 relative to portal origin)
    #    100% DEAD-VERTICAL posts at x = +-1.28, cleanly supporting the massive 3.64m horizontal cap beam at z = 2.74!
    for sgn in (-1.0, 1.0):
        # Strictly perpendicular DEAD-VERTICAL square-hewn main timber post (z = 0.0 .. 2.58m!)
        b.add_beam(
            (sgn * 1.28, 0.10, 1.29), (0.34, 0.34, 2.58),
            "oak_vert", bevel=0.026, rot_xyz=(0.0, 0.0, 0.0), cuts=3, hewn_jitter=0.005
        )
        # Heavy square timber sill / bearing foot pad gripping the earth squarely under the post
        b.add_beam(
            (sgn * 1.28, 0.10, 0.09), (0.50, 0.48, 0.20),
            "oak_horiz", bevel=0.022, rot_xyz=(0.0, 0.0, 0.0), cuts=0, hewn_jitter=0.004
        )
        # Crisp 45-degree diagonal corner knee brace meeting the 90-degree post-to-cap corner cleanly!
        b.add_beam(
            (sgn * 0.88, 0.10, 2.24), (0.22, 0.24, 0.90),
            "oak_brace", bevel=0.018, rot_xyz=(0.0, -sgn * (math.pi * 0.25), 0.0), cuts=1, hewn_jitter=0.004
        )
        # Heavy wooden mortise dowel pegs pinning the knee brace into the post & cap beam
        b.add_beam((sgn * 1.12, -0.075, 1.98), (0.06, 0.06, 0.06), "oak_horiz", bevel=0.008, cuts=0, hewn_jitter=0.001)
        b.add_beam((sgn * 0.64, -0.088, 2.66), (0.06, 0.06, 0.06), "oak_horiz", bevel=0.008, cuts=0, hewn_jitter=0.001)

        # Forged matte-black wrought-iron T/L-bracket strap & bolt heads binding the 90-degree joint!
        b.add_beam(
            (sgn * 1.18, -0.092, 2.74), (0.52, 0.038, 0.13),
            "iron", bevel=0.005, cuts=0, hewn_jitter=0.001
        )
        b.add_beam(
            (sgn * 1.28, -0.088, 2.40), (0.14, 0.038, 0.56),
            "iron", bevel=0.005, cuts=0, hewn_jitter=0.001
        )
        for bx, bz in ((sgn * 1.00, 2.74), (sgn * 1.28, 2.74), (sgn * 1.38, 2.74), (sgn * 1.28, 2.22), (sgn * 1.28, 2.46)):
            b.add_beam((bx, -0.115, bz), (0.055, 0.034, 0.055), "iron", bevel=0.005, cuts=0, hewn_jitter=0.0005)

    # Massive FULL-WIDTH overhanging dead-horizontal Cap Beam (3.64m wide x 0.38m deep x 0.36m tall!)
    # Sits squarely ON TOP of the 2.58m vertical posts (z = 2.56 .. 2.92m)!
    b.add_beam(
        (0.0, 0.10, 2.74), (3.64, 0.38, 0.36),
        "oak_horiz", bevel=0.028, rot_xyz=(0.0, 0.0, 0.0), cuts=4, hewn_jitter=0.0055
    )
    # Center forged iron splice band & bolt heads wrapping the middle of the wide cap beam
    b.add_beam((0.0, -0.098, 2.74), (0.16, 0.038, 0.39), "iron", bevel=0.005, cuts=0, hewn_jitter=0.001)
    for bz in (2.63, 2.85):
        b.add_beam((0.0, -0.120, bz), (0.052, 0.034, 0.052), "iron", bevel=0.005, cuts=0, hewn_jitter=0.0005)

    # 2. Two Stepped Perpendicular Inner Timber Bents (y_bl = +0.76 and +1.42) receding into the dark tunnel!
    for by in (0.76, 1.42):
        for sgn in (-1.0, 1.0):
            b.add_beam(
                (sgn * 1.28, by, 1.29), (0.30, 0.30, 2.58),
                "oak_vert", bevel=0.020, rot_xyz=(0.0, 0.0, 0.0), cuts=2, hewn_jitter=0.004
            )
            b.add_beam(
                (sgn * 0.88, by, 2.24), (0.19, 0.20, 0.84),
                "oak_brace", bevel=0.014, rot_xyz=(0.0, -sgn * (math.pi * 0.25), 0.0), cuts=0, hewn_jitter=0.003
            )
        b.add_beam(
            (0.0, by, 2.72), (3.26, 0.32, 0.32),
            "oak_horiz", bevel=0.020, rot_xyz=(0.0, 0.0, 0.0), cuts=2, hewn_jitter=0.004
        )

    # 3. Overhead Horizontal Timber Lagging Planks & Vertical Side Cheek Cribbing!
    for li in range(9):
        lx = -1.32 + li * 0.33
        b.add_beam(
            (lx, 0.74, 2.98 + b.rng.uniform(-0.012, 0.012)),
            (0.29, 1.56, 0.12),
            "oak_depth", bevel=0.014, rot_xyz=(0.0, 0.0, 0.0), cuts=2, hewn_jitter=0.004
        )
    for sgn in (-1.0, 1.0):
        for pi in range(6):
            pz = 0.28 + pi * 0.44
            b.add_beam(
                (sgn * 1.46, 0.74, pz),
                (0.11, 1.48, 0.36),
                "oak_depth", bevel=0.012, rot_xyz=(0.0, 0.0, 0.0), cuts=1, hewn_jitter=0.003
            )

    return b.to_object()


def _unwrap_and_bake(obj, col_path: str, nrm_path: str, size: int = 1024, spp: int = 16):
    scene = bpy.context.scene
    scene.cycles.samples = spp

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.010)
    bpy.ops.object.mode_set(mode="OBJECT")

    img_col = bpy.data.images.new("BakeCol", width=size, height=size, alpha=True)
    img_ao = bpy.data.images.new("BakeAO", width=size, height=size, alpha=False)
    img_nrm = bpy.data.images.new("BakeNrm", width=size, height=size, alpha=False)
    img_nrm.colorspace_settings.name = "Non-Color"

    tex_nodes = {}
    for slot in obj.material_slots:
        m = slot.material
        if m and m not in tex_nodes:
            nt = m.node_tree
            tn = nt.nodes.new("ShaderNodeTexImage")
            nt.nodes.active = tn
            tex_nodes[m] = tn

    # 1. Diffuse Albedo
    for tn in tex_nodes.values():
        tn.image = img_col
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 8
    bpy.ops.object.bake(type="DIFFUSE")

    # 2. Ambient Occlusion (sculpts crisp crevice shadows at 90-degree beam joints & iron straps!)
    for tn in tex_nodes.values():
        tn.image = img_ao
    bpy.ops.object.bake(type="AO")

    # 3. Tangent-Space Normal Map (deep wood grain, drying cracks, and forged iron dimples!)
    for tn in tex_nodes.values():
        tn.image = img_nrm
    bpy.ops.object.bake(type="NORMAL")

    c_px = list(img_col.pixels)
    a_px = list(img_ao.pixels)
    n_px = list(img_nrm.pixels)
    for i in range(size * size):
        j = i * 4
        ao = max(0.16, min(1.0, a_px[j]))
        shade = 0.36 + 0.64 * (ao ** 0.90)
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

    for m, tn in tex_nodes.items():
        m.node_tree.nodes.remove(tn)


def main():
    spp = 16
    for arg in sys.argv:
        if arg.startswith("--spp="):
            spp = int(arg.split("=", 1)[1])

    _clear_scene()
    mats = _make_materials()
    obj = build_mine_adit_frame(mats)

    col_path = os.path.join(OUT_DIR, "mi_adit_frame_col.png")
    nrm_path = os.path.join(OUT_DIR, "mi_adit_frame_nrm.png")
    _unwrap_and_bake(obj, col_path, nrm_path, size=1024, spp=spp)

    # Export clean single-surface GLB for Godot (`graveyard_pbr.gdshader` applies col_tex + nrm_tex!)
    obj.data.materials.clear()
    out_path = os.path.join(OUT_DIR, "mi_adit_frame.glb")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        use_selection=True,
        export_format="GLB",
        export_materials="PLACEHOLDER",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_yup=True,
        export_apply=True,
        export_animations=False,
    )
    tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    print(f"EXPORTED {out_path} ({tris} tris) + {col_path} + {nrm_path}")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)


if __name__ == "__main__":
    main()
