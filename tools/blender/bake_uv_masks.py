"""Bake per-piece 128x128 UV body-occlusion masks from Blender hide.* vertex groups
(+ optional BVH under-garment coverage) onto body_f / body_m UV space.

Usage:
  A:/Tools/blender/blender.exe -b --factory-startup --python A:/IdleRealm/tools/blender/bake_uv_masks.py -- --sex=female --outfit=fancy,gypsy
"""
import argparse
import glob
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_ROOT = r"A:\IdleRealm\art_src\characters"
OUT_DIR = r"A:\IdleRealm\assets\hero3d\masks"
MASK_SIZE = 128

SEX_CFG = {
    "female": {
        "short": "f",
        "rig": "rig_f",
        "body": "body_f",
        "work_dir": os.path.join(SRC_ROOT, "female", "working_longarm"),
    },
    "male": {
        "short": "m",
        "rig": "rig_m",
        "body": "body_m",
        "work_dir": os.path.join(SRC_ROOT, "male", "working"),
    },
}

SLOTS = ("chest", "legs", "waist", "feet", "hands", "head", "neck", "ring", "back")


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--sex", default="both", choices=["female", "male", "both"])
    p.add_argument("--outfit", default="")
    p.add_argument("--size", type=int, default=MASK_SIZE)
    p.add_argument("--dilate-rings", type=int, default=1, help="Topological vertex ring dilation on high-res body")
    p.add_argument("--uv-pad", type=int, default=2, help="UV island pixel padding for bilinear safety")
    return p.parse_args(argv)


def slot_of_mesh(name: str, sex_ch: str) -> str:
    # e.g. f_chest_fancy, f_feet_fancy2.L, f_hands_gypsy.R
    base = name.split(".")[0]
    parts = base.split("_")
    if len(parts) >= 3 and parts[0] == sex_ch and parts[1] in SLOTS:
        return parts[1]
    return ""


def build_vertex_neighbors(me) -> list:
    adj = [set() for _ in range(len(me.vertices))]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].add(b)
        adj[b].add(a)
    return adj


def dilate_mask(mask: np.ndarray, adj: list, rings: int) -> np.ndarray:
    cur = mask.copy()
    for _ in range(rings):
        nxt = cur.copy()
        idxs = np.flatnonzero(cur)
        for vi in idxs:
            for nb in adj[vi]:
                nxt[nb] = True
        cur = nxt
    return cur


def bvh_covered_verts(body_obj, garment_objs: list, max_dist: float = 0.045) -> np.ndarray:
    """Detect body vertices directly beneath garment meshes via outward normal raycast."""
    me = body_obj.data
    n_verts = len(me.vertices)
    covered = np.zeros(n_verts, dtype=bool)
    if not garment_objs:
        return covered

    depsgraph = bpy.context.evaluated_depsgraph_get()
    bvhs = []
    for g in garment_objs:
        g.hide_set(False)
        g.hide_viewport = False
        bvh = BVHTree.FromObject(g, depsgraph)
        bvhs.append((bvh, g.matrix_world, g.matrix_world.inverted()))

    mw = body_obj.matrix_world
    nmat = mw.to_3x3().inverted().transposed()
    for i, v in enumerate(me.vertices):
        wp = mw @ v.co
        wn = (nmat @ v.normal).normalized()
        for bvh, g_mw, g_inv in bvhs:
            # Transform ray origin and direction into garment local space
            p0 = g_inv @ (wp - wn * 0.004)
            p1 = g_inv @ (wp + wn * max_dist)
            dvec = p1 - p0
            dlen = dvec.length
            if dlen < 1e-6:
                continue
            hit, _norm, _idx, dist = bvh.ray_cast(p0, dvec / dlen, dlen)
            if hit is not None:
                covered[i] = True
                break
    return covered


def rasterize_uv_mask(me, vert_mask: np.ndarray, size: int, uv_pad: int) -> np.ndarray:
    """Rasterize masked body triangles into a (size, size) uint8 array (row 0 = v=0 bottom)."""
    uv_layer = me.uv_layers.active
    if uv_layer is None:
        return np.zeros((size, size), dtype=np.uint8)

    me.calc_loop_triangles()
    grid = np.zeros((size, size), dtype=np.uint8)
    uvs = uv_layer.data

    for tri in me.loop_triangles:
        v0, v1, v2 = tri.vertices[0], tri.vertices[1], tri.vertices[2]
        # Hide triangle if at least 2 of its 3 vertices are occluded (clean seam boundary)
        cnt = int(vert_mask[v0]) + int(vert_mask[v1]) + int(vert_mask[v2])
        if cnt < 2:
            continue
        l0, l1, l2 = tri.loops[0], tri.loops[1], tri.loops[2]
        a = uvs[l0].uv
        b = uvs[l1].uv
        c = uvs[l2].uv

        ax, ay = a.x * (size - 1), a.y * (size - 1)
        bx, by = b.x * (size - 1), b.y * (size - 1)
        cx, cy = c.x * (size - 1), c.y * (size - 1)

        min_x = max(0, int(np.floor(min(ax, bx, cx))))
        max_x = min(size - 1, int(np.ceil(max(ax, bx, cx))))
        min_y = max(0, int(np.floor(min(ay, by, cy))))
        max_y = min(size - 1, int(np.ceil(max(ay, by, cy))))
        if min_x > max_x or min_y > max_y:
            continue

        xs = np.arange(min_x, max_x + 1, dtype=np.float32)
        ys = np.arange(min_y, max_y + 1, dtype=np.float32)
        px, py = np.meshgrid(xs, ys)

        # Edge functions
        e0 = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
        e1 = (cx - bx) * (py - by) - (cy - by) * (px - bx)
        e2 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx)
        inside = ((e0 >= -1e-4) & (e1 >= -1e-4) & (e2 >= -1e-4)) | (
            (e0 <= 1e-4) & (e1 <= 1e-4) & (e2 <= 1e-4)
        )
        sub = grid[min_y : max_y + 1, min_x : max_x + 1]
        sub[inside] = 255

    # UV island seam dilation so bilinear filtering & mipmaps never leak skin at UV seams
    for _ in range(uv_pad):
        padded = np.pad(grid, 1, mode="edge")
        grid = np.maximum.reduce(
            [
                padded[1:-1, 1:-1],
                padded[:-2, 1:-1],
                padded[2:, 1:-1],
                padded[1:-1, :-2],
                padded[1:-1, 2:],
            ]
        )
    return grid


def save_mask_png(grid: np.ndarray, out_path: str) -> None:
    h, w = grid.shape
    img = bpy.data.images.new(name="_tmp_mask", width=w, height=h, alpha=False)
    # bpy.data.images expects flat RGBA float32 in [0, 1], row 0 = bottom (v=0)
    f = (grid.astype(np.float32) / 255.0).ravel()
    rgba = np.empty((h * w, 4), dtype=np.float32)
    rgba[:, 0] = f
    rgba[:, 1] = f
    rgba[:, 2] = f
    rgba[:, 3] = 1.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def bake_for_sex(sex: str, outfit_filter: set, size: int, dilate_rings: int, uv_pad: int) -> None:
    cfg = SEX_CFG[sex]
    sex_ch = cfg["short"]
    os.makedirs(OUT_DIR, exist_ok=True)
    blends = sorted(glob.glob(os.path.join(cfg["work_dir"], "outfit_*_rigged.blend")))

    for src_blend in blends:
        base = os.path.basename(src_blend)
        outfit = base[len("outfit_") : -len("_rigged.blend")]
        if outfit_filter and outfit not in outfit_filter:
            continue

        print(f"[uv_mask:{sex}:{outfit}] Opening {src_blend}")
        bpy.ops.wm.open_mainfile(filepath=src_blend)
        rig = bpy.data.objects.get(cfg["rig"])
        body = bpy.data.objects.get(cfg["body"])
        if rig is None or body is None:
            print(f"  SKIP: missing rig/body in {src_blend}")
            continue

        rig.data.pose_position = "REST"
        bpy.context.view_layer.update()

        me = body.data
        n_verts = len(me.vertices)
        adj = build_vertex_neighbors(me)

        # Group garment meshes by slot
        slot_meshes = {}
        for obj in bpy.data.objects:
            if obj.type != "MESH" or obj == body:
                continue
            sl = slot_of_mesh(obj.name, sex_ch)
            if sl:
                slot_meshes.setdefault(sl, []).append(obj)

        # Map hide.* vertex groups to slots
        vg_by_slot = {}
        for vg in body.vertex_groups:
            if not vg.name.startswith("hide."):
                continue
            piece = vg.name[len("hide.") :]
            sl = slot_of_mesh(piece, sex_ch)
            if sl:
                vg_by_slot.setdefault(sl, []).append(vg.index)

        all_slots = sorted(set(slot_meshes.keys()) | set(vg_by_slot.keys()))
        for sl in all_slots:
            if sl == "head":
                # Hats/helms hide hair, not face skin (avoid accidentally masking face/eyes)
                continue
            vmask = np.zeros(n_verts, dtype=bool)
            vg_idxs = set(vg_by_slot.get(sl, []))
            if vg_idxs:
                for v in me.vertices:
                    for g in v.groups:
                        if g.group in vg_idxs and g.weight > 0.5:
                            vmask[v.index] = True
                            break

            # Also union geometric under-garment BVH coverage for tight garments & missing hide.* groups
            # (skip for loose skirts where hide.* is already calibrated, or use tight 0.035m clearance)
            g_objs = slot_meshes.get(sl, [])
            bvh_dist = 0.030 if sl in ("legs", "waist") else 0.045
            bvh_mask = bvh_covered_verts(body, g_objs, max_dist=bvh_dist)
            # Only apply BVH mask for feet/hands/chest/legs/waist
            vmask |= bvh_mask

            if not np.any(vmask):
                print(f"  slot {sl}: 0 occluded verts (skipping)")
                continue

            if dilate_rings > 0:
                vmask = dilate_mask(vmask, adj, dilate_rings)

            grid = rasterize_uv_mask(me, vmask, size, uv_pad)
            out_path = os.path.join(OUT_DIR, f"{sex_ch}_{outfit}_{sl}.png")
            save_mask_png(grid, out_path)
            pct = 100.0 * float(np.count_nonzero(grid)) / float(size * size)
            print(f"  Baked {os.path.basename(out_path)}: {int(np.count_nonzero(vmask))} verts, {pct:.1f}% UV coverage")


def main() -> None:
    args = parse_args()
    sexes = ["female", "male"] if args.sex == "both" else [args.sex]
    outfit_filter = {x.strip() for x in args.outfit.split(",") if x.strip()}
    for sex in sexes:
        bake_for_sex(sex, outfit_filter, args.size, args.dilate_rings, args.uv_pad)


if __name__ == "__main__":
    main()
