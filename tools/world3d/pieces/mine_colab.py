#!/usr/bin/env python3
"""AAA High-to-Low Cycles baker for S5-11 Mine Torches and Cart Rails from the owner's Google Colab TRELLIS sources.

Reworks three hero pieces from the original high-res Google Colab GLBs into phone-ready, hole-free,
seamless AAA 3D assets with dedicated 1024x1024 Cycles-baked PBR maps (albedo + tangent normal/roughness/AO):
  1. mi_torch_wall     <- Tavern/Wall Torch.glb       (removes plastic painted flame, keeps forged iron sconce + cup,
                                                       adds glowing charred ember bed inside brazier cup, flush wall backplate)
  2. mi_rail_straight  <- Mines/Mine Cart Straight.glb (exact 1.000m cell length, exact +-0.198m rail gauge, 0.088m rail height)
  3. mi_rail_turn      <- Mines/Mine Rail Turn.glb     (exact polar 90-deg arc centered at (+0.5,+0.5), R=0.500m,
                                                       exact +-0.198m rail gauge & 0.088m height -> millimeter-flush seam!)

Reuses the owner's already-upgraded latest world3d pieces UNTOUCHED at runtime:
  - st_mine_beam, st_mine_cart, st_rock_pile_a, st_rock_pile_b, st_dirt_pile.

Run from repo root:
  blender -b --python tools/world3d/pieces/mine_colab.py -- [--quick] [--preview]
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import time

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT_DIR = os.path.join(ROOT, "assets", "world3d", "pieces")
BLEND_PATH = os.path.join(ROOT, "tools", "world3d", "pieces", "mine_colab.blend")
CAT_PATH = os.path.join(ROOT, "data", "world3d", "pieces", "mine.json")
COLAB_REL = os.path.join("3d assets", "Google Colab Assets", "Outputs")

# Standard exact track dimensions matching st_mine_cart (scale 0.78 -> wheel half-gauge = 0.254 * 0.78 = 0.198m)
RAIL_HALF_GAUGE = 0.198
RAIL_TOP_Z = 0.088

t0 = time.time()


def say(*a):
    print(f"[mine_colab {time.time() - t0:6.1f}s]", *a, flush=True)


def _find_colab_source(rel_subpath: str) -> str:
    """Finds the owner's Google Colab source GLB across W3_MODELS, worktree, sibling main checkout, or git show."""
    candidates = []
    env_dir = os.environ.get("W3_MODELS", "")
    if env_dir:
        candidates.append(os.path.join(env_dir, rel_subpath))
    candidates.append(os.path.join(ROOT, COLAB_REL, rel_subpath))
    # Worktree sits beside main checkout (e.g., ../IdleRealm/3d assets/...)
    parent_dir = os.path.dirname(ROOT)
    for sib in ("IdleRealm", "Idle_realm"):
        candidates.append(os.path.join(parent_dir, sib, COLAB_REL, rel_subpath))
    for p in candidates:
        if os.path.exists(p):
            return p
    # Fallback to git show HEAD:3d assets/... (mirrors tools/world3d/fine/owned.py)
    git_rel = "3d assets/Google Colab Assets/Outputs/" + rel_subpath.replace("\\", "/")
    tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(rel_subpath))
    with open(tmp, "wb") as f:
        subprocess.run(["git", "-C", ROOT, "show", "HEAD:" + git_rel], stdout=f, check=True)
    return tmp


def _fetch_hi(rel_subpath: str):
    path = _find_colab_source(rel_subpath)
    say("Importing high-res Colab source:", rel_subpath)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=path)
    o = [x for x in bpy.context.selected_objects if x.type == "MESH"][0]
    o.data.transform(o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix()
    # Keep diffuse/roughness clean for Cycles baking (clear metallic/alpha links just like owned.py)
    if o.data.materials:
        m = o.data.materials[0]
        if m and m.use_nodes:
            p = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if p:
                for inp in ("Metallic", "Alpha"):
                    for lnk in list(p.inputs[inp].links):
                        m.node_tree.links.remove(lnk)
                p.inputs["Metallic"].default_value = 0.0
                p.inputs["Alpha"].default_value = 1.0
    return o


def _loose_parts(bm):
    todo = set(bm.verts)
    out = []
    while todo:
        part = []
        front = [todo.pop()]
        while front:
            v = front.pop()
            part.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in todo:
                    todo.remove(w)
                    front.append(w)
        out.append(part)
    return out


def _remove_crumbs(o, min_size: float = 0.025):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    gone = []
    for part in _loose_parts(bm):
        sz = [max(v.co[k] for v in part) - min(v.co[k] for v in part) for k in range(3)]
        if max(sz) < min_size or len(part) < 16:
            gone += part
    if gone:
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def _seen_faces(bm, include_under: bool = False):
    tree = BVHTree.FromBMesh(bm)
    elevs = ((0.10, 16), (0.50, 16), (1.00, 8), (1.50, 1))
    if include_under:
        elevs = ((-0.35, 12),) + elevs
    ways = [
        Vector((math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h)))
        for h, n in elevs
        for a in (math.tau * (k + 0.5 * (n == 16)) / n for k in range(n))
    ]
    out = set()
    for f in bm.faces:
        at = f.calc_center_median()
        n = f.normal
        if any(w.dot(n) > 0.02 and tree.ray_cast(at + n * 1e-4 + w * 1e-3, w)[0] is None for w in ways):
            out.add(f)
    return out


def _make_closed_low(hi, name: str, skin: float, target_tris: int, smooth_iters: int = 2,
                     cull_unseen: bool = True, include_under: bool = False, extra_meshes=()):
    """Closed-skin voxel remesh + smooth + seen-only cull + decimate (exact owned.py AAA methodology!)."""
    o = hi.copy()
    o.data = hi.data.copy()
    o.name = o.data.name = name
    o.data.materials.clear()
    bpy.context.scene.collection.objects.link(o)

    if extra_meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for ex in extra_meshes:
            bm.from_mesh(ex.data)
        bm.to_mesh(o.data)
        bm.free()

    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

    # Solidify + Voxel Remesh closes every hole/slit in the TRELLIS source cleanly
    ms = o.modifiers.new("sol", "SOLIDIFY")
    ms.thickness = skin * 2.0
    ms.offset = -0.5
    bpy.ops.object.modifier_apply(modifier="sol")

    mr = o.modifiers.new("rem", "REMESH")
    mr.mode = "VOXEL"
    mr.voxel_size = skin
    bpy.ops.object.modifier_apply(modifier="rem")

    if smooth_iters > 0:
        msm = o.modifiers.new("sm", "SMOOTH")
        msm.factor = 0.45
        msm.iterations = smooth_iters
        bpy.ops.object.modifier_apply(modifier="sm")

    have = len(o.data.polygons)
    if have > 45000:
        md0 = o.modifiers.new("d0", "DECIMATE")
        md0.ratio = 45000.0 / (have * 2.0)
        bpy.ops.object.modifier_apply(modifier="d0")

    if cull_unseen:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.normal_update()
        keep = _seen_faces(bm, include_under=include_under)
        keep |= {g for f in keep for e in f.edges for g in e.link_faces}
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context="FACES")
        bmesh.ops.delete(bm, geom=[v for part in _loose_parts(bm) if len(part) < 12 for v in part], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()

    now = sum(p.loop_total - 2 for p in o.data.polygons)
    if now > target_tris:
        md = o.modifiers.new("d1", "DECIMATE")
        md.ratio = max(0.01, float(target_tris) / float(now))
        bpy.ops.object.modifier_apply(modifier="d1")

    final_tris = sum(p.loop_total - 2 for p in o.data.polygons)
    say(f"{name}: remesh={have} seen={now} final={final_tris} tris")
    return o


def _bake_pbr(his, lo, name: str, tile: int = 1024, quick: bool = False,
              cage: float = 0.014, reach: float = 0.045, calm: float = 0.25,
              light_k: float = 0.92, shade_floor: float = 0.14, add_floor: bool = True,
              smooth_deg: float = 48.0):
    """Unwraps lo, bakes Diffuse + Tangent Normal + Roughness + AO from his -> lo via Cycles, saves col & nrm PNGs."""
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    S.cycles.device = "CPU"
    S.cycles.use_denoising = False
    S.cycles.max_bounces = 2
    if S.world is None:
        S.world = bpy.data.worlds.new("World")
    S.world.use_nodes = True
    bg = S.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs[1].default_value = 1.0

    floor_obj = None
    if add_floor:
        bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, -0.004))
        floor_obj = bpy.context.active_object
        floor_obj.name = "_bake_floor"

    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    lm = lo.data
    while lm.uv_layers:
        lm.uv_layers.remove(lm.uv_layers[0])
    lm.uv_layers.new(name="UVMap")

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(58.0), island_margin=0.0, area_weight=0.2)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin_method="ADD", margin=4.0 / tile, rotate=True, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_deg))

    b = S.render.bake
    b.use_selected_to_active = True
    b.margin = 10
    b.margin_type = "EXTEND"
    b.cage_extrusion = cage
    b.max_ray_distance = reach

    mat = bpy.data.materials.new("mat_" + name)
    mat.use_nodes = True
    lm.materials.clear()
    lm.materials.append(mat)
    img_node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.nodes.active = img_node

    def _run_bake(kind: str, samples: int, is_col: bool = False):
        im = bpy.data.images.new(f"{name}_{kind}", tile, tile, alpha=False, float_buffer=not is_col)
        im.colorspace_settings.name = "sRGB" if is_col else "Non-Color"
        img_node.image = im
        S.cycles.samples = max(2, samples // 3) if quick else samples
        bpy.ops.object.select_all(action="DESELECT")
        for h in his:
            h.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        if is_col:
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
        else:
            bpy.ops.object.bake(type=kind)
        px = np.empty(tile * tile * 4, np.float32)
        im.pixels.foreach_get(px)
        say(f"  baked {name} {kind} ({tile}px)")
        return px.reshape(tile, tile, 4)

    col = _run_bake("COLOUR", 8, True)
    nrm = _run_bake("NORMAL", 6, False)
    rough = _run_bake("ROUGHNESS", 4, False)
    ao = _run_bake("AO", 16, False)

    if floor_obj is not None:
        bpy.data.objects.remove(floor_obj, do_unlink=True)

    # Color calibration (mirrors bake.py so dark iron & aged wood never blow out warm under torchlight)
    c = col.copy()
    c[:, :, :3] = np.clip(c[:, :, :3] * light_k, 0.0, 1.0)
    if calm > 0.0:
        lum = (c[:, :, :3] @ np.array([0.30, 0.55, 0.15], np.float32))[:, :, None]
        c[:, :, :3] = c[:, :, :3] * (1.0 - calm) + lum * calm

    # Pack tangent normal X, Y + roughness + baked cavity AO into nrm RGBA
    n_out = nrm.copy()
    n_out[:, :, 2] = np.clip(rough[:, :, 0], 0.15, 0.96)
    n_out[:, :, 3] = shade_floor + (1.0 - shade_floor) * ao[:, :, :3].mean(axis=2)

    os.makedirs(OUT_DIR, exist_ok=True)
    col_path = os.path.join(OUT_DIR, f"{name}_col.png")
    nrm_path = os.path.join(OUT_DIR, f"{name}_nrm.png")

    def _save_png(arr, path, alpha):
        im = bpy.data.images.new(os.path.basename(path), tile, tile, alpha=alpha)
        im.colorspace_settings.name = "Non-Color" if alpha else "sRGB"
        im.alpha_mode = "CHANNEL_PACKED" if alpha else "NONE"
        im.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
        im.filepath_raw = path
        im.file_format = "PNG"
        im.save()

    _save_png(c, col_path, False)
    _save_png(n_out, nrm_path, True)

    # Export clean GLB
    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    glb_path = os.path.join(OUT_DIR, f"{name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_materials="PLACEHOLDER",
        export_texcoords=True,
        export_normals=True,
        export_yup=True,
        export_apply=True,
        export_animations=False,
    )
    tris = sum(max(0, len(p.vertices) - 2) for p in lo.data.polygons)
    vs = [v.co for v in lo.data.vertices]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    say(f"Exported {name}.glb ({tris} tris, tile_used={100.0 * float((col[:, :, :3].max(axis=2) > 0.004).mean()):.0f}%)")
    return {
        "source": f"colab_rework:{name}",
        "tris": tris,
        "size": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)],
        "albedo": f"{name}_col.png",
        "nrm": f"{name}_nrm.png",
    }


def _make_char_ember_material():
    """Procedural blackened charred pitch-wood & glowing crimson-orange ember cracks for the torch brazier cup."""
    mat = bpy.data.materials.new("CharEmbers")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 32.0
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.72
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.58
    ramp.color_ramp.elements[0].color = (0.015, 0.011, 0.009, 1.0)
    ramp.color_ramp.elements[1].position = 0.74
    ramp.color_ramp.elements[1].color = (0.32, 0.05, 0.006, 1.0)
    e2 = ramp.color_ramp.elements.new(0.84)
    e2.color = (0.85, 0.22, 0.015, 1.0)
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _enhance_rail_iron_vs_wood(o):
    """Enhances the original Google Colab rail material node tree using exact Z height so:
    - Top iron rail heads (Z > 0.048m) read as dark weathered gunmetal steel with low roughness (0.24) & bright worn top sheen!
    - Hand-hewn timber sleepers (Z <= 0.048m) stay rich dark creosote oak with matte roughness (0.88)!
    Preserves 100% of the owner's original Colab texture detail & wood grain!
    """
    if not o.data.materials:
        return
    m = o.data.materials[0]
    if not m or not m.use_nodes:
        return
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs["Base Color"].links:
        return
    src_sock = bsdf.inputs["Base Color"].links[0].from_socket

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Smooth height mask: 0.0 on wooden sleepers (z < 0.044), 1.0 on iron rails (z > 0.056)
    mr_rail = nt.nodes.new("ShaderNodeMapRange")
    mr_rail.clamp = True
    mr_rail.inputs["From Min"].default_value = 0.044
    mr_rail.inputs["From Max"].default_value = 0.056
    nt.links.new(sep.outputs["Z"], mr_rail.inputs["Value"])

    # Worn metallic running top of the steel rail (z > 0.074)
    mr_top = nt.nodes.new("ShaderNodeMapRange")
    mr_top.clamp = True
    mr_top.inputs["From Min"].default_value = 0.072
    mr_top.inputs["From Max"].default_value = 0.086
    nt.links.new(sep.outputs["Z"], mr_top.inputs["Value"])

    # Dark cool forged gunmetal iron body + crisp cold steel running crown (separates sharply from warm oak sleepers!)
    hsv_iron = nt.nodes.new("ShaderNodeHueSaturation")
    hsv_iron.inputs["Saturation"].default_value = 0.08
    hsv_iron.inputs["Value"].default_value = 0.28
    nt.links.new(src_sock, hsv_iron.inputs["Color"])

    mix_steel = nt.nodes.new("ShaderNodeMix")
    mix_steel.data_type = "RGBA"
    mix_steel.inputs["B"].default_value = (0.048, 0.058, 0.078, 1.0)
    mix_steel.inputs["Factor"].default_value = 0.68
    nt.links.new(hsv_iron.outputs["Color"], mix_steel.inputs["A"])

    # Burnished cold steel-blue top crown where mine cart wheels polish the iron rail
    mix_worn = nt.nodes.new("ShaderNodeMix")
    mix_worn.data_type = "RGBA"
    mix_worn.inputs["B"].default_value = (0.14, 0.165, 0.21, 1.0)
    nt.links.new(mr_top.outputs["Result"], mix_worn.inputs["Factor"])
    nt.links.new(mix_steel.outputs["Result"], mix_worn.inputs["A"])

    # Rich dark creosote weathered umber timber sleepers (warm matte brown vs cold dark steel!)
    hsv_wood = nt.nodes.new("ShaderNodeHueSaturation")
    hsv_wood.inputs["Saturation"].default_value = 1.05
    hsv_wood.inputs["Value"].default_value = 0.68
    nt.links.new(src_sock, hsv_wood.inputs["Color"])

    # Final Base Color mix: warm dark oak sleepers -> cold gunmetal steel rails
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(mr_rail.outputs["Result"], mix_col.inputs["Factor"])
    nt.links.new(hsv_wood.outputs["Color"], mix_col.inputs["A"])
    nt.links.new(mix_worn.outputs["Result"], mix_col.inputs["B"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness: 0.92 on rough matte timber sleepers -> 0.22 on forged steel rails (triggers crisp metallic specular in shader!)
    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.clamp = True
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.92
    mr_rough.inputs["To Max"].default_value = 0.22
    nt.links.new(mr_rail.outputs["Result"], mr_rough.inputs["Value"])
    for lnk in list(bsdf.inputs["Roughness"].links):
        nt.links.remove(lnk)
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])


def _darken_torch_iron_bracket(o):
    """Cools and darkens the iron backplate & brazier metal of Wall Torch.glb into authentic blackened forged iron."""
    if not o.data.materials:
        return
    m = o.data.materials[0]
    if not m or not m.use_nodes:
        return
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs["Base Color"].links:
        return
    src_sock = bsdf.inputs["Base Color"].links[0].from_socket
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.42
    hsv.inputs["Value"].default_value = 0.68
    nt.links.new(src_sock, hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    for lnk in list(bsdf.inputs["Roughness"].links):
        nt.links.remove(lnk)
    bsdf.inputs["Roughness"].default_value = 0.42


def build_torch_wall(tile: int = 1024, quick: bool = False):
    """Reworks owner's Google Colab Tavern/Wall Torch.glb:
    - Removes the jagged solid painted-fire lump & floating ash crumbs above the iron brazier cup (Z > 0.598).
    - Narrows the flat rectangular wall backplate into a compact forged-iron mount so it NEVER juts into air off curved rocks.
    - Applies a natural 12-deg outward medieval sconce tilt to the handle & cup while keeping the backplate vertical/flush!
    - Adds a blackened charred coal & glowing crimson-orange ember bed inside the brazier cup for our live Fx3D flame.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hi = _fetch_hi(os.path.join("Tavern", "Wall Torch.glb"))
    _darken_torch_iron_bracket(hi)

    # Normalize to unit height Z=[0, 1] centered in X/Y first (exact slice coordinates!)
    vs = np.array([[v.co.x, v.co.y, v.co.z] for v in hi.data.vertices])
    cx = 0.5 * (vs[:, 0].min() + vs[:, 0].max())
    cy = 0.5 * (vs[:, 1].min() + vs[:, 1].max())
    cz = vs[:, 2].min()
    h0 = vs[:, 2].max() - cz
    hi.data.transform(Matrix.Scale(1.0 / h0, 4) @ Matrix.Translation((-cx, -cy, -cz)))

    # Slice off the jagged plastic painted flame cleanly at Z = 0.598 (0.0% flame paint — 100% pure dark iron brazier cup!)
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0.0, 0.0, 0.598),
        plane_no=(0.0, 0.0, 1.0),
        clear_outer=True,
    )
    bm.to_mesh(hi.data)
    bm.free()
    _remove_crumbs(hi, min_size=0.025)

    # Compact the overly wide rectangular backplate (y > 0.055) in X by 52% so it mounts flush on curved cave rocks!
    # Tilt the torch shaft & brazier cup (y <= 0.055) OUTWARD by +20 deg around the lower bracket pivot (piv_z=0.18):
    # positive tilt rotates +Z (top fire cup) toward -Y (OUTWARD into chamber / Godot +Z) and tucks bottom handle against wall!
    tilt = math.radians(20.0)
    ct, st = math.cos(tilt), math.sin(tilt)
    piv_y, piv_z = 0.02, 0.18
    for v in hi.data.vertices:
        if v.co.y > 0.058:
            v.co.x *= 0.46
        else:
            dy = v.co.y - piv_y
            dz = v.co.z - piv_z
            w_t = max(0.0, min(1.0, (0.058 - v.co.y) / 0.042))
            ny = piv_y + dy * ct - dz * st
            nz = piv_z + dy * st + dz * ct
            v.co.y = v.co.y * (1.0 - w_t) + ny * w_t
            v.co.z = v.co.z * (1.0 - w_t) + nz * w_t
    hi.data.update()

    # Measure tilted cup center & wall backplate Y_max
    vs = np.array([[v.co.x, v.co.y, v.co.z] for v in hi.data.vertices])
    cup_verts = vs[vs[:, 2] > 0.52]
    cup_cx = float(0.5 * (cup_verts[:, 0].min() + cup_verts[:, 0].max()))
    cup_cy = float(0.5 * (cup_verts[:, 1].min() + cup_verts[:, 1].max()))
    cup_cz = float(cup_verts[:, 2].max()) - 0.016
    cup_r = float(0.5 * (cup_verts[:, 0].max() - cup_verts[:, 0].min())) * 0.78
    back_y = float(vs[:, 1].max())

    # Sculpt a recessed blackened charred-coal & glowing ember bed nestled snugly inside the tilted iron brazier cup!
    bm_e = bmesh.new()
    bmesh.ops.create_icosphere(bm_e, subdivisions=3, radius=1.0)
    rng = np.random.default_rng(77)
    for v in bm_e.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        bump = 1.0 + 0.14 * math.sin(nx * 10.0 + ny * 8.0) * math.cos(nz * 11.0) + float(rng.uniform(-0.07, 0.07))
        v.co.x = cup_cx + nx * cup_r * bump
        v.co.y = cup_cy + ny * cup_r * bump
        v.co.z = cup_cz + max(-0.022, nz * 0.024 * bump)
    me_e = bpy.data.meshes.new("hi_embers")
    bm_e.to_mesh(me_e)
    bm_e.free()
    for p in me_e.polygons:
        p.use_smooth = True
    hi_embers = bpy.data.objects.new("hi_embers", me_e)
    hi_embers.data.materials.append(_make_char_ember_material())
    bpy.context.scene.collection.objects.link(hi_embers)

    # Scale sconce body (0.598 normalized -> 0.72m real height; runtime scales to 0.78 -> crisp 0.56m medieval sconce!)
    # Shift origin so wall backplate sits at Y = 0.000 (Godot Z = 0.000, extending out to +Z) and Z = 0.0 is bracket center!
    sc = 0.72 / 0.598
    xf = Matrix.Scale(sc, 4) @ Matrix.Translation((-cup_cx, -back_y, -0.35))
    hi.data.transform(xf)
    hi_embers.data.transform(xf)

    lo = _make_closed_low(hi, "mi_torch_wall", skin=0.0045, target_tris=1600, smooth_iters=2,
                          cull_unseen=False, extra_meshes=(hi_embers,))
    info = _bake_pbr(
        [hi, hi_embers], lo, "mi_torch_wall", tile=tile, quick=quick,
        cage=0.012, reach=0.035, calm=0.22, light_k=1.05, shade_floor=0.16, add_floor=False, smooth_deg=46.0
    )
    # Record exact flame anchor in Godot coords (Blender (x, y, z) -> Godot (x, z, -y))!
    cup_top_b = xf @ Vector((cup_cx, cup_cy, cup_cz + 0.024))
    info["flame_local_godot"] = [round(cup_top_b.x, 4), round(cup_top_b.z, 4), round(-cup_top_b.y, 4)]
    say("mi_torch_wall flame_local_godot =", info["flame_local_godot"])
    return lo, info


def build_rail_straight(tile: int = 1024, quick: bool = False):
    """Reworks owner's Google Colab Mines/Mine Cart Straight.glb:
    - Exact cell length Y=[-0.500, +0.500] (1.000m)
    - Exact rail half-gauge X=+-0.198m (matches st_mine_cart at scale 0.78!)
    - Exact rail top height Z=0.088m
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hi = _fetch_hi(os.path.join("Mines", "Mine Cart Straight.glb"))
    hi.data.transform(Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4())
    _remove_crumbs(hi, min_size=0.025)

    vs = np.array([[v.co.x, v.co.y, v.co.z] for v in hi.data.vertices])
    cx = 0.5 * (vs[:, 0].min() + vs[:, 0].max())
    cy = 0.5 * (vs[:, 1].min() + vs[:, 1].max())
    cz = vs[:, 2].min()
    hi.data.transform(Matrix.Translation((-cx, -cy, -cz)))

    vs = np.array([[v.co.x, v.co.y, v.co.z] for v in hi.data.vertices])
    max_z = float(vs[:, 2].max())
    top = vs[vs[:, 2] > max_z * 0.78]
    l_x = float(top[top[:, 0] < 0][:, 0].mean())
    r_x = float(top[top[:, 0] > 0][:, 0].mean())
    g0 = 0.5 * (r_x - l_x)
    len_y = float(vs[:, 1].max() - vs[:, 1].min())

    sx = RAIL_HALF_GAUGE / g0
    sy = 1.000 / len_y
    sz = RAIL_TOP_Z / max_z
    hi.data.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))

    # Clamp extreme Y endpoints cleanly to [-0.500, +0.500] and pull outer sleeper tips clear of tile edges
    # so adjacent straight/turn sleepers NEVER collide or cross!
    for v in hi.data.vertices:
        v.co.y = max(-0.500, min(0.500, v.co.y))
        if v.co.z < 0.044 and abs(v.co.y) > 0.435:
            v.co.y = math.copysign(0.435, v.co.y)
        if v.co.z < 0.0:
            v.co.z = 0.0
    hi.data.update()
    _enhance_rail_iron_vs_wood(hi)

    lo = _make_closed_low(hi, "mi_rail_straight", skin=0.0055, target_tris=1800, smooth_iters=2, cull_unseen=True)
    # Snap final low-poly bounds flush to Z=0 and Y=[-0.502, +0.502] (2mm overlap eliminates any hairline pixel crack!)
    vs_l = np.array([[v.co.x, v.co.y, v.co.z] for v in lo.data.vertices])
    lo_min_z = float(vs_l[:, 2].min())
    lo_max_z = float(vs_l[:, 2].max())
    lo_len_y = float(vs_l[:, 1].max() - vs_l[:, 1].min())
    lo.data.transform(Matrix.Translation((0.0, -0.5 * (vs_l[:, 1].min() + vs_l[:, 1].max()), -lo_min_z)))
    lo.data.transform(Matrix.Diagonal((1.0, 1.004 / lo_len_y, RAIL_TOP_Z / (lo_max_z - lo_min_z), 1.0)))

    info = _bake_pbr(
        [hi], lo, "mi_rail_straight", tile=tile, quick=quick,
        cage=0.012, reach=0.040, calm=0.22, light_k=0.90, shade_floor=0.14, add_floor=True, smooth_deg=45.0
    )
    return lo, info


def build_rail_turn(tile: int = 1024, quick: bool = False):
    """Reworks owner's Google Colab Mines/Mine Rail Turn.glb into an EXACT seamless 90-degree cell turn:
    - Polar-remaps every high-res vertex from the original Colab arc (center (0.45,0.45), R0=0.706, G0=0.162)
      onto the exact cell-corner circular arc centered at (+0.500, +0.500), centerline radius R=0.500m,
      rail half-gauge +-0.198m, rail top height Z=0.088m!
    - Entry at North edge (Blender Y=+0.500, X=+-0.198 == Godot Z=-0.500, X=+-0.198)
    - Exit  at East  edge (Blender X=+0.500, Y=+-0.198 == Godot X=+0.500, Z=+-0.198)
    -> Joins mi_rail_straight millimeter-flush on ALL four 90-degree rotations!
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hi = _fetch_hi(os.path.join("Mines", "Mine Rail Turn.glb"))
    hi.data.transform(Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4())
    _remove_crumbs(hi, min_size=0.025)

    vs = np.array([[v.co.x, v.co.y, v.co.z] for v in hi.data.vertices])
    cx = 0.5 * (vs[:, 0].min() + vs[:, 0].max())
    cy = 0.5 * (vs[:, 1].min() + vs[:, 1].max())
    cz = vs[:, 2].min()
    hi.data.transform(Matrix.Translation((-cx, -cy, -cz)))

    # Measure exact original arc centerline R(u) and half-gauge G(u) around (0.45, 0.45) at 9 angular bins!
    # Smoothly interpolating R(u) & G(u) guarantees 0.00mm flush rail alignment at BOTH North and East ends!
    vs = np.array([[v.co.x, v.co.y, v.co.z] for v in hi.data.vertices])
    max_z = float(vs[:, 2].max())
    top = vs[vs[:, 2] > max_z * 0.78]
    cx0, cy0 = 0.45, 0.45
    r_top = np.sqrt((top[:, 0] - cx0) ** 2 + (top[:, 1] - cy0) ** 2)
    a_top = np.arctan2(top[:, 1] - cy0, top[:, 0] - cx0)
    a_top = np.where(a_top > 0.0, a_top - math.tau, a_top)
    a_min = float(np.quantile(a_top, 0.003))
    a_max = float(np.quantile(a_top, 0.997))

    # Measure inner & outer rail radius cleanly in angular slices along the curve
    n_bins = 7
    u_bins = np.linspace(0.0, 1.0, n_bins)
    R_bins = np.zeros(n_bins)
    G_bins = np.zeros(n_bins)
    for bi in range(n_bins):
        u_c = u_bins[bi]
        a_lo = a_min + max(0.0, u_c - 0.11) * (a_max - a_min)
        a_hi = a_min + min(1.0, u_c + 0.11) * (a_max - a_min)
        sl = r_top[(a_top >= a_lo) & (a_top <= a_hi)]
        # Inner rail sits near r ~ 0.54, outer rail near r ~ 0.87 -> split cleanly at 0.70!
        ri = sl[sl < 0.70]; ro = sl[sl >= 0.70]
        R_bins[bi] = 0.5 * (float(ri.mean()) + float(ro.mean()))
        G_bins[bi] = 0.5 * (float(ro.mean()) - float(ri.mean()))
    say(f"Colab Turn profile: R={np.round(R_bins, 3).tolist()} G={np.round(G_bins, 3).tolist()} ang=[{math.degrees(a_min):.1f}, {math.degrees(a_max):.1f}]")

    # Smooth polar remap of EVERY vertex onto exact cell corner arc (center (+0.5,+0.5), R=0.500, half-gauge=0.198)!
    z_scale = RAIL_TOP_Z / max_z
    for v in hi.data.vertices:
        dx = v.co.x - cx0
        dy = v.co.y - cy0
        r = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        if ang > 0.0:
            ang -= math.tau
        u = (ang - a_min) / max(a_max - a_min, 1e-4)
        u_cl = max(0.0, min(1.0, u))
        R_loc = float(np.interp(u_cl, u_bins, R_bins))
        G_loc = float(np.interp(u_cl, u_bins, G_bins))
        u_out = max(-0.006, min(1.006, u))
        ang_new = -math.pi + u_out * (math.pi * 0.5)
        dr = (r - R_loc) * (RAIL_HALF_GAUGE / max(G_loc, 0.05))
        if dr < -RAIL_HALF_GAUGE - 0.022:
            dr = (-RAIL_HALF_GAUGE - 0.022) + (dr - (-RAIL_HALF_GAUGE - 0.022)) * 0.52
        r_new = max(0.15, 0.500 + dr)
        v.co.x = 0.500 + r_new * math.cos(ang_new)
        v.co.y = 0.500 + r_new * math.sin(ang_new)
        v.co.z = max(0.0, v.co.z * z_scale)
    hi.data.update()

    # Delete ALL thin/skinny original wooden slats from Mine Rail Turn.glb (z < 0.044 and away from rail stems),
    # keeping 100% of the owner's curved steel rail geometry, then place 3 radial chunky oak sleepers cloned
    # directly from the owner's Mine Cart Straight.glb at u = 0.20, 0.50, 0.80 -> 100% identical sleeper plank width,
    # height, oak grain, and spacing cadence across every straight-to-turn seam!
    bm_t = bmesh.new()
    bm_t.from_mesh(hi.data)
    del_vs = []
    for v in bm_t.verts:
        if v.co.z < 0.044:
            r_v = math.hypot(v.co.x - 0.500, v.co.y - 0.500)
            near_rail = abs(abs(r_v - 0.500) - RAIL_HALF_GAUGE) < 0.036
            if not near_rail:
                del_vs.append(v)
    if del_vs:
        bmesh.ops.delete(bm_t, geom=del_vs, context="VERTS")
    bm_t.to_mesh(hi.data)
    bm_t.free()
    _enhance_rail_iron_vs_wood(hi)

    # Extract ONE chunky oak sleeper from owner's Mine Cart Straight.glb (exact width, thickness & oak wood texture!)
    hi_str = _fetch_hi(os.path.join("Mines", "Mine Cart Straight.glb"))
    hi_str.data.transform(Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4())
    _remove_crumbs(hi_str, min_size=0.025)
    vs_s = np.array([[v.co.x, v.co.y, v.co.z] for v in hi_str.data.vertices])
    hi_str.data.transform(Matrix.Translation((
        -0.5 * (vs_s[:, 0].min() + vs_s[:, 0].max()),
        -0.5 * (vs_s[:, 1].min() + vs_s[:, 1].max()),
        -vs_s[:, 2].min(),
    )))
    vs_s = np.array([[v.co.x, v.co.y, v.co.z] for v in hi_str.data.vertices])
    mz_s = float(vs_s[:, 2].max())
    top_s = vs_s[vs_s[:, 2] > mz_s * 0.78]
    g0_s = 0.5 * (float(top_s[top_s[:, 0] > 0][:, 0].mean()) - float(top_s[top_s[:, 0] < 0][:, 0].mean()))
    len_s = float(vs_s[:, 1].max() - vs_s[:, 1].min())
    hi_str.data.transform(Matrix.Diagonal((RAIL_HALF_GAUGE / g0_s, 1.000 / len_s, RAIL_TOP_Z / mz_s, 1.0)))
    # Isolate the center chunky oak sleeper (|y| <= 0.145, z <= 0.047) cleanly
    bm_sl = bmesh.new()
    bm_sl.from_mesh(hi_str.data)
    sl_del = [v for v in bm_sl.verts if abs(v.co.y) > 0.145 or v.co.z > 0.047]
    if sl_del:
        bmesh.ops.delete(bm_sl, geom=sl_del, context="VERTS")
    bm_sl.to_mesh(hi_str.data)
    bm_sl.free()
    vs_sl = np.array([[v.co.x, v.co.y, v.co.z] for v in hi_str.data.vertices])
    hi_str.data.transform(Matrix.Translation((0.0, -0.5 * (vs_sl[:, 1].min() + vs_sl[:, 1].max()), -vs_sl[:, 2].min())))
    _enhance_rail_iron_vs_wood(hi_str)

    # Place 3 radial copies along the R=0.500 quarter-circle arc (u = 0.20, 0.50, 0.80 -> exact ~0.26m cadence!)
    sleeper_objs = []
    for u_sl in (0.20, 0.50, 0.80):
        ang_sl = -math.pi + u_sl * (math.pi * 0.5)
        so = hi_str.copy()
        so.data = hi_str.data.copy()
        bpy.context.scene.collection.objects.link(so)
        # Align sleeper's X-axis along radial direction (cos, sin) and center at R=0.500 arc!
        rot_z = Matrix.Rotation(ang_sl, 4, "Z")
        tr = Matrix.Translation((0.500 + 0.500 * math.cos(ang_sl), 0.500 + 0.500 * math.sin(ang_sl), 0.0))
        so.data.transform(tr @ rot_z)
        sleeper_objs.append(so)
    bpy.data.objects.remove(hi_str, do_unlink=True)

    lo = _make_closed_low(hi, "mi_rail_turn", skin=0.0055, target_tris=2400, smooth_iters=2,
                          cull_unseen=True, extra_meshes=tuple(sleeper_objs))
    # Normalize Z of low-poly cleanly to [0, RAIL_TOP_Z]
    vs_l = np.array([[v.co.x, v.co.y, v.co.z] for v in lo.data.vertices])
    lo_min_z = float(vs_l[:, 2].min())
    lo_max_z = float(vs_l[:, 2].max())
    lo.data.transform(Matrix.Translation((0.0, 0.0, -lo_min_z)))
    lo.data.transform(Matrix.Diagonal((1.0, 1.0, RAIL_TOP_Z / max(lo_max_z - lo_min_z, 1e-4), 1.0)))

    info = _bake_pbr(
        [hi] + sleeper_objs, lo, "mi_rail_turn", tile=tile, quick=quick,
        cage=0.012, reach=0.040, calm=0.22, light_k=0.90, shade_floor=0.14, add_floor=True, smooth_deg=45.0
    )
    return lo, info


def _render_seam_preview(out_dir: str):
    """Renders close-up Blender Cycles verification shots of:
    1) Reworked mi_torch_wall (showing iron sconce + cup + embers, ZERO painted flame!)
    2) Seamless straight -> 90-deg turn -> straight rail assembly WITH st_mine_cart (scale 0.78) sitting ON the rails!
    """
    os.makedirs(out_dir, exist_ok=True)

    def _load_baked(name: str):
        bpy.ops.import_scene.gltf(filepath=os.path.join(OUT_DIR, f"{name}.glb"))
        o = [x for x in bpy.context.selected_objects if x.type == "MESH"][0]
        mat = bpy.data.materials.new("prev_" + name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        col_im = bpy.data.images.load(os.path.join(OUT_DIR, f"{name}_col.png"))
        nrm_im = bpy.data.images.load(os.path.join(OUT_DIR, f"{name}_nrm.png"))
        nrm_im.colorspace_settings.name = "Non-Color"
        tc = nt.nodes.new("ShaderNodeTexImage"); tc.image = col_im
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nrm_im
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        comb = nt.nodes.new("ShaderNodeCombineColor")
        comb.inputs["Blue"].default_value = 1.0
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tn.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Red"], comb.inputs["Red"])
        nt.links.new(sep.outputs["Green"], comb.inputs["Green"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Roughness"])
        nt.links.new(comb.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        o.data.materials.clear()
        o.data.materials.append(mat)
        return o

    # 1. Torch close-up WITH vertical wall reference plane at Y=0.000 (verifies backplate flush & cup leaning OUTWARD!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t_obj = _load_baked("mi_torch_wall")
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.12, 0.0))
    wall = bpy.context.active_object
    wall.scale = (1.6, 0.24, 1.8)
    wmat = bpy.data.materials.new("WallRef"); wmat.use_nodes = True
    next(n for n in wmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.18, 0.19, 0.21, 1.0)
    wall.data.materials.append(wmat)
    S = bpy.context.scene
    S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 24
    S.render.resolution_x = 640; S.render.resolution_y = 640
    S.world = bpy.data.worlds.new("W"); S.world.use_nodes = True
    S.world.node_tree.nodes["Background"].inputs[0].default_value = (0.14, 0.16, 0.20, 1.0)
    S.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    l1 = bpy.data.lights.new("FlameKey", "POINT"); l1.energy = 35.0; l1.color = (1.0, 0.62, 0.28)
    o1 = bpy.data.objects.new("FlameKey", l1); o1.location = (0.15, -0.35, 0.44); S.collection.objects.link(o1)
    l2 = bpy.data.lights.new("Fill", "SUN"); l2.energy = 2.0; l2.color = (0.85, 0.90, 1.0)
    o2 = bpy.data.objects.new("Fill", l2); o2.rotation_euler = (math.radians(48), 0, math.radians(-35)); S.collection.objects.link(o2)
    cam_d = bpy.data.cameras.new("Cam"); cam_o = bpy.data.objects.new("Cam", cam_d); S.collection.objects.link(cam_o); S.camera = cam_o
    mid = Vector((0.0, -0.14, 0.04))
    cam_o.location = mid + Vector((0.78, -0.25, 0.06))  # near side-profile showing outward +20 deg tilt clearly!
    cam_o.rotation_euler = (mid - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    S.render.filepath = os.path.join(out_dir, "rework_torch_closeup.png")
    bpy.ops.render.render(write_still=True)

    # 2. Seamless Straight -> Turn -> Straight + Cart on top!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    r_turn = _load_baked("mi_rail_turn")
    r_turn.rotation_mode = "XYZ"
    r_turn.location = (0.0, 0.0, 0.0)
    r_s1 = _load_baked("mi_rail_straight")
    r_s1.rotation_mode = "XYZ"
    r_s1.location = (0.0, 1.0, 0.0)  # mates flush with turn North edge (Y=+0.5)!
    r_s2 = _load_baked("mi_rail_straight")
    r_s2.rotation_mode = "XYZ"
    r_s2.rotation_euler = (0.0, 0.0, math.pi * 0.5)
    r_s2.location = (1.0, 0.0, 0.0)  # mates flush with turn East edge (X=+0.5)!
    # Also place owner's upgraded st_mine_cart sitting right on r_s1!
    bpy.ops.import_scene.gltf(filepath=os.path.join(OUT_DIR, "st_mine_cart.glb"))
    cart = [x for x in bpy.context.selected_objects if x.type == "MESH"][0]
    cart.rotation_mode = "XYZ"
    cart.scale = (0.78, 0.78, 0.78)
    cart.rotation_euler = (0.0, 0.0, math.pi * 0.5)  # cart long axis along Y!
    cart.location = (0.0, 1.0, RAIL_TOP_Z - 0.004)
    # Dark dirt ground
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0.4, 0.4, 0.0))
    S = bpy.context.scene
    S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 24
    S.render.resolution_x = 768; S.render.resolution_y = 768
    S.world = bpy.data.worlds.new("W"); S.world.use_nodes = True
    S.world.node_tree.nodes["Background"].inputs[0].default_value = (0.14, 0.17, 0.22, 1.0)
    S.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    l1 = bpy.data.lights.new("Key", "SUN"); l1.energy = 3.2; l1.color = (1.0, 0.88, 0.72)
    o1 = bpy.data.objects.new("Key", l1); o1.rotation_euler = (math.radians(48), math.radians(15), math.radians(40)); S.collection.objects.link(o1)
    cam_d = bpy.data.cameras.new("Cam"); cam_o = bpy.data.objects.new("Cam", cam_d); S.collection.objects.link(cam_o); S.camera = cam_o
    mid = Vector((0.35, 0.45, 0.15))
    cam_o.location = mid + Vector((1.7, -1.7, 1.6))
    cam_o.rotation_euler = (mid - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    S.render.filepath = os.path.join(out_dir, "rework_rails_seam_closeup.png")
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    quick = "--quick" in argv
    preview_dir = ""
    for a in argv:
        if a.startswith("--preview="):
            preview_dir = a.split("=", 1)[1]
    tile = 512 if quick else 1024

    # Build and bake all 3 reworked Google Colab pieces, saving each into one reproducible mine_colab.blend!
    meta = {}
    saved_objs = []
    for fn, key in (
        (build_torch_wall, "mi_torch_wall"),
        (build_rail_straight, "mi_rail_straight"),
        (build_rail_turn, "mi_rail_turn"),
    ):
        _, info = fn(tile=tile, quick=quick)
        meta[key] = info

    # Assemble clean mine_colab.blend containing the 3 final baked low-poly meshes
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for idx, key in enumerate(("mi_torch_wall", "mi_rail_straight", "mi_rail_turn")):
        bpy.ops.import_scene.gltf(filepath=os.path.join(OUT_DIR, f"{key}.glb"))
        o = [x for x in bpy.context.selected_objects if x.type == "MESH"][0]
        o.name = o.data.name = key
        o.location = (idx * 1.5, 0.0, 0.0)
    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    say("Saved", BLEND_PATH)

    # Update data/world3d/pieces/mine.json cleanly with ONLY the approved S5-11 mine catalogue
    cat = {
        "mi_torch_wall": meta["mi_torch_wall"],
        "mi_rail_straight": meta["mi_rail_straight"],
        "mi_rail_turn": meta["mi_rail_turn"],
        "st_mine_beam": {"source": "owner_world3d:st_mine_beam", "array": "models_out", "untouched": True},
        "st_mine_cart": {"source": "owner_world3d:st_mine_cart", "array": "models_fine", "untouched": True},
        "st_rock_pile_a": {"source": "owner_world3d:st_rock_pile_a", "array": "models_out", "untouched": True},
        "st_rock_pile_b": {"source": "owner_world3d:st_rock_pile_b", "array": "models_out", "untouched": True},
        "st_dirt_pile": {"source": "owner_world3d:st_dirt_pile", "array": "models_fine", "untouched": True},
    }
    os.makedirs(os.path.dirname(CAT_PATH), exist_ok=True)
    with open(CAT_PATH, "w", encoding="utf-8") as f:
        json.dump(cat, f, indent=2, sort_keys=True)
    say(f"Updated {CAT_PATH} ({len(cat)} approved S5-11 entries)")

    if preview_dir:
        _render_seam_preview(preview_dir)


if __name__ == "__main__":
    main()
