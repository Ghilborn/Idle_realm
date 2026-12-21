"""Kit v4 roof sheets (docs/art/building_kit_v4.md): the roofs_* cell pieces of kit3_roofset with the covering
modelled in 3D (roof3d.py) instead of the painted voxel height field. Same piece ids, calibration roofs, anchors,
steps, ownership rectangles, shadow and glow sprites; the gable walls under the verges stay kit v3 voxels.

    python tools/blender/kit4_roofset.py -- <out_dir> [--cover=slate|clay|thatch|log] [--samples=48] [--only=id,id] [--nofx]
        [--work=<dir>] [--style=<wall style>: only the g* gable columns, in that 3D wall style]
                                (Blender 5.3 as a Python module: pip install bpy==5.3.1; or blender -b --python ...)

Environment as kit3_roofset (ROOF_SL=1.0 steep / 0.5 shallow, ROOF_SHEET, ROOF_N). The sheet is written as
ROOF_SHEET (default roofs_steep) plus the cover suffix (slate: none).

Ownership: the 3D covering is cut by the piece's plan rectangles (minus its excluded cap zones) and only that part is
seen by the camera; the rest of the calibration roof is in the scene for shadows and bounce, like the voxel context.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
# owner 2026-12-20 ("Move to 1/168"): the kit is voxelised on a 1/168 unit lattice (kit3_pieces.GV = DV2 / div);
# set KIT3_GV_DIV=3 for the old 1/66
os.environ.setdefault("KIT3_GV_DIV", str(168.0 / 22.0))
import bpy  # noqa: E402
import kit3_roofset as RS  # noqa: E402
import kit3_pieces as P  # noqa: E402
import kit3_render as KR  # noqa: E402
import roof3d as R3  # noqa: E402

COVER = "slate"
SUFFIX = {"slate": ""}
STYLE = None        # --style=<wall3d style>: render the gable wall columns (g* ids) in that 3D wall style instead


GABLE_CUT = 0.11     # a gable wall stops this far under the roof's top (just under the barge board, 0.13 deep)
VOXEL = bool(os.environ.get("K4_VOXEL"))      # render voxelised (kit4_voxel) instead of the smooth 3D covering
BACK_RUN = 0.45      # how far a gable runs on past the back wall (the back eave's overhang)


def gable3d(cal, style, attic=None):
    """The gable end walls of a calibration roof (from its fills) in a wall3d style, cut to the roof's underside."""
    import wall3d as W
    import bmesh
    import math
    part = W.Part()
    zt = max(sp["zeave"] + sp["hw"] * sp["slope"] for sp in cal.specs) + 0.2
    for k, (fx0, fx1, fy0, fy1, fz0) in enumerate(cal.fills):
        if fx1 - fx0 < fy1 - fy0:          # wall along y at x = mid
            xm = (fx0 + fx1) / 2
            face = 1.0 if xm > 0 else -1.0
            A, U, N, L = (xm, fy0 if face > 0 else fy1, 0), (0, face, 0), (face, 0, 0), fy1 - fy0
            ops = []
            if attic and k == 0 and attic[0] == "+x":
                _f, _pl, uc, z0, ww, wh = attic
                ops = [dict(kind="window", s0=uc - fy0 - ww / 2, s1=uc - fy0 + ww / 2, z0=z0, z1=z0 + wh)]
        else:                              # wall along x at y = mid
            ym = (fy0 + fy1) / 2
            face = -1.0 if ym < 0 else 1.0
            A, U, N, L = (fx0 if face < 0 else fx1, ym, 0), (-face, 0, 0), (0, face, 0), fx1 - fx0
            ops = []
            if attic and k == 0 and attic[0] == "-y":
                _f, _pl, uc, z0, ww, wh = attic
                ops = [dict(kind="window", s0=uc - fx0 - ww / 2, s1=uc - fx0 + ww / 2, z0=z0, z1=z0 + wh)]
        # both ends run on over the corner (T/2 past the end wall's centre line), as the corner posts below do: a
        # gable stopping on the line left a notch at the back corner, the post's top showing beside it
        Tg = W.STYLES[style]["T"]
        # the back end (+y of a +x gable, -x of a -y gable: the eave the game never draws) runs on out under the back
        # eave to its edge, as a boxed eave return: stopping at the back wall left a gap between the corner post's
        # top and the barge board, the ground showing through (the roof cut trims it to the slope)
        if fx1 - fx0 < fy1 - fy0 and face > 0:
            L += BACK_RUN
        elif not (fx1 - fx0 < fy1 - fy0) and face < 0:
            A = tuple(np.asarray(A, float) - np.asarray(U, float) * BACK_RUN)
            L += BACK_RUN
            ops = [dict(o, s0=o["s0"] + BACK_RUN, s1=o["s1"] + BACK_RUN) for o in ops]
        part.add(W.wall(style, A, U, N, L, fz0, zt, ops, (Tg / 2, Tg / 2), seed=5.0, lit=True, gable=True))   # (the upper storeys' pattern)
    return part


def gable_own(pid, own):
    """A gable wall column's own rectangle, reaching out past the wall face (the 3D wall and the roof's verge stand
    out beyond the kit v3 column) and, at the back eave, over the back eave's corner."""
    og = list(own)
    base = pid[:-4] if pid.endswith("_rim") else pid
    if base.startswith("gx"):
        og[1] += 0.42
    else:
        og[2] -= 0.42
    if base == "gx_dn0" or base.startswith("gx_dn0_"):
        og[3] += 0.55
        og[0] -= 0.25     # (and the eave over the back corner post's top)
    if base == "gy_dn0" or base.startswith("gy_dn0_"):
        og[0] -= 0.55
        og[3] += 0.25
    return tuple(og)


def cut_under_roof(bm, specs, T):
    import bmesh
    import roof3d as R3x
    for sp in specs:
        for p in R3x.spec_planes(sp):
            n = np.array([-p[0], -p[1], 1.0])
            n = n / np.linalg.norm(n)
            co = (0.0, 0.0, p[2] - T)
            geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=co, plane_no=tuple(n), clear_outer=True)
    return bm


def _holdout():
    m = bpy.data.materials.get("k4_holdout")
    if m is None:
        m = bpy.data.materials.new("k4_holdout")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        h = nt.nodes.new("ShaderNodeHoldout")
        nt.links.new(h.outputs["Holdout"], out.inputs["Surface"])
    return m


def mesh_object(bm, name, label, visible):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    if len(me.polygons) == 0:
        bpy.data.meshes.remove(me)
        return None
    at = me.attributes.get("Col")
    if at is None or at.domain != "FACE":
        return None
    em = me.attributes.new("Em", "FLOAT_COLOR", "FACE")
    em.data.foreach_set("color", np.zeros(len(me.polygons) * 4, np.float32))
    me.materials.append(KR.SH["solid"])
    # cut faces (Col alpha 0, from roof3d.clip) are held out, transparent in the piece's picture: they rendered black
    # (a ridge cap's and a peak's sections showed as black slabs on an odd-depth roof, where the game draws them)
    cols = np.zeros(len(me.polygons) * 4, np.float32)
    at.data.foreach_get("color", cols)
    cut = cols[3::4] < 0.5
    if cut.any():
        me.materials.append(_holdout())
        me.polygons.foreach_set("material_index", cut.astype(np.int32))
        cols[3::4] = 1.0
        at.data.foreach_set("color", cols)
    ob = bpy.data.objects.new(name, me)
    ob.pass_index = label
    ob["glow"] = False
    ob.visible_camera = visible
    bpy.context.scene.collection.objects.link(ob)
    return ob


def bm_bounds(bm):
    if len(bm.verts) == 0:
        return None
    co = np.array([v.co[:] for v in bm.verts])
    return co.min(0), co.max(0)


def render_piece(scene, pid, cal, own, centre, shift, src="roof", excl=(), samples=48, tmp="", diff_of=None, want_fx=False):
    pad = 0.5
    bbox = (own[0] - pad, own[1] + pad, own[2] - pad, own[3] + pad)
    t_a = time.time()
    cal.build(bbox)                     # voxel gable walls (Rw) under the roof's underside, as kit v3
    R, Rw = cal.R, cal.Rw
    cx, cy = centre
    m_own = RS.xy_masks(R, own)
    for ex in excl:
        m_own &= ~RS.xy_masks(R, ex)
    parts = []
    gable_objs = None
    gp_voxel = None
    rim = src == "rim"           # the roof over a gable column (the game never draws a slope facing away)
    if rim:
        own = gable_own(pid, own)
    if STYLE is not None and src == "wall" and diff_of is None:
        import kit4_solid as KS
        if os.environ.get("K4_DBG"):
            print("DBG", pid, "own", own, "centre", centre, "fills", cal.fills, flush=True)
        gp = gable3d(cal, STYLE, cal.attic)
        if VOXEL:
            gp_voxel = gp
        else:
            gp_all = gp.solids + gp.glow
            bm = KS.to_bmesh(gp_all, gp.sheets)
            cut_under_roof(bm, cal.specs, GABLE_CUT)
            gable_objs = bm
        Rw = None
    if Rw is not None:
        o_w = RS.copy.copy(Rw)
        if diff_of is not None:
            diff_of.build(bbox)
            base = diff_of.R
            o_w.occ = Rw.occ & ~base.occ & m_own[:, :, None]
        else:
            o_w.occ = Rw.occ & m_own[:, :, None] if src in ("wall", "both") else np.zeros_like(Rw.occ)
        c_w = RS.copy.copy(Rw)
        c_w.occ = Rw.occ & ~o_w.occ
        parts += [(2, c_w, -cx, -cy, shift), (1, o_w, -cx, -cy, shift)]
    bx = cal.box
    bx = (max(bx[0], bbox[0]), min(bx[1], bbox[1]), max(bx[2], bbox[2]), min(bx[3], bbox[3]))
    boxes = []
    if bx[1] > bx[0] and bx[3] > bx[2]:
        boxes = [(KR.LAB_BOX, bx[0] - cx, bx[1] - cx, bx[2] - cy, bx[3] - cy, RS.ZE - 1.2 + shift, RS.ZE - 0.06 + shift,
                  RS.PLASTER)]
    objs = []
    lo_hi = []
    if gable_objs is not None:
        import kit4_solid as KS
        import bmesh as _bm
        # the 3D wall is thicker than the kit v3 column rect: own everything outward of the end wall too
        og = gable_own(pid, own)
        own_g = [og]
        own = og
        ctx_g = R3.rects_sub([(bbox[0] - 3, bbox[1] + 3, bbox[2] - 3, bbox[3] + 3)], own)
        for rects, lab, vis in ((own_g, 1, True), (ctx_g, 2, False)):
            c = KS.clip(gable_objs, rects)
            _bm.ops.translate(c, verts=list(c.verts), vec=(-cx, -cy, shift))
            if lab == 1 and len(c.verts):
                co = np.array([v.co[:] for v in c.verts])
                lo_hi.append((co.min(0), co.max(0)))
            ob = KS.to_object(c, f"g3_{lab}", lab, vis)
            c.free()
            if ob is not None:
                objs.append(ob)
        gable_objs.free()
    if parts or boxes:
        F = P.Field(parts, boxes)
        o_, _nf = KR.make_objects(F)
        for ob in o_:
            if ob.pass_index != 1:
                ob.visible_camera = False
        objs += o_
        b = F.bounds([1])
        if b is not None:
            lo_hi.append(b)
    t_b = time.time()
    # ---- the 3D covering -----------------------------------------------------------------------------------------
    dormer = diff_of is not None
    tags = {k: 1 for k in range(len(diff_of.specs), len(cal.specs))} if dormer else {}
    seed = 4
    tone_seed = 9 if pid.endswith("_mid2") else 4
    prisms = R3.build(cal.specs, bbox, COVER, seed=seed, tone_seed=tone_seed, tags=tags)
    off = (-cx, -cy, shift)
    big = (bbox[0] - 3, bbox[1] + 3, bbox[2] - 3, bbox[3] + 3)
    # an end cell owns what stands out past its verge too (barge boards, log purlin ends): nothing else is there
    own_c = list(own)
    if "_end" in pid and pid[:2] in ("rx", "ry"):
        if pid.startswith("rx"):
            own_c[1] += 0.35
        else:
            own_c[2] -= 0.35
    # a side of the cell on a roof's outer edge (eave or verge) owns the boards hung outside it too: without this the
    # fascia along an eave fell outside every piece and showed as a black cut
    for sp_ in cal.specs:
        for (i, key, sg) in ((0, "x0", -1), (1, "x1", 1), (2, "y0", -1), (3, "y1", 1)):
            if abs(own[i] - sp_[key]) < 1e-3 and abs(own_c[i] - own[i]) < 1e-3:
                own_c[i] = own[i] + sg * 0.16
    own_r = [tuple(own_c)]
    if os.environ.get("K4_DBG"):
        print("DBG own", pid, own_c, "excl", excl, "centre", centre, flush=True)
    for ex in excl:
        own_r = R3.rects_sub(own_r, ex)
    ctx_r = [big]
    for r in own_r:
        ctx_r = R3.rects_sub(ctx_r, r)
    if VOXEL:
        # voxelised (kit4_voxel): the covering and (gable sheets) the 3D gable wall, on the kit v3 lattice
        import kit4_voxel as KV
        if dormer:
            mine, rest = [p for p in prisms if p.tag == 1], [p for p in prisms if p.tag != 1]
        else:
            mine, rest = prisms, []
        own_parts, ctx_parts, rects = [], [], own_r
        if gp_voxel is not None:
            planes = []
            for sp_ in cal.specs:
                for pl in R3.spec_planes(sp_):
                    planes.append((pl[0], pl[1], pl[0] * cx + pl[1] * cy + pl[2] - GABLE_CUT + shift))
            own_parts.append(KV.Bag(gp_voxel.solids, gp_voxel.sheets, gp_voxel.glow, clip_z=planes))
            ctx_parts.append(KV.Bag(mine + rest))
            rects = [gable_own(pid, own)]
        elif src in ("roof", "both", "rim"):
            own_parts.append(KV.Bag(mine))
            ctx_parts.append(KV.Bag(rest))
        else:
            ctx_parts.append(KV.Bag(mine + rest))
        rects = [(r[0] - cx, r[1] - cx, r[2] - cy, r[3] - cy) for r in rects]
        crop = (bbox[0] - 1.0 - cx, bbox[1] + 1.0 - cx, bbox[2] - 1.0 - cy, bbox[3] + 1.0 - cy)
        F2 = KV.to_field(own_parts, ctx_parts, rects, offset=off, seed=abs(hash(pid)) % 97, crop=crop)
        if F2 is not None:
            o2, _nf = KR.make_objects(F2)
            for ob in o2:
                if ob.pass_index != 1:
                    ob.visible_camera = False
            objs += o2
            cut = KV.cut_object(F2)
            if cut is not None:
                objs.append(cut)
            b = F2.bounds([1])
            if b is not None:
                lo_hi.append(b)
        bm_own = bm_ctx = bm_ctx2 = None
    elif dormer:
        mine = [p for p in prisms if p.tag == 1]
        rest = [p for p in prisms if p.tag != 1]
        bm_mine = R3.to_bmesh(mine)
        bm_own = R3.clip(bm_mine, own_r)
        bm_ctx = R3.to_bmesh(rest)
        bm_ctx2 = R3.clip(bm_mine, ctx_r)
        bm_mine.free()
    else:
        bm_all = R3.to_bmesh(prisms)
        if src in ("roof", "both", "rim"):
            bm_own = R3.clip(bm_all, own_r)
            bm_ctx = R3.clip(bm_all, ctx_r)
            bm_all.free()
        else:
            bm_own = None
            bm_ctx = bm_all
        bm_ctx2 = None
    for bm, nm, lab, vis in ((bm_own, "r3_own", 1, True), (bm_ctx, "r3_ctx", 2, False), (bm_ctx2, "r3_ctx2", 2, False)):
        if bm is None:
            continue
        bmesh_translate(bm, off)
        if lab == 1:
            bb = bm_bounds(bm)
            if bb is not None:
                lo_hi.append(bb)
        ob = mesh_object(bm, nm, lab, vis)
        bm.free()
        if ob is not None:
            objs.append(ob)
    t_c = time.time()
    if not lo_hi:
        KR.clear(objs, [])
        return None
    lo = np.min([b[0] for b in lo_hi], 0)
    hi = np.max([b[1] for b in lo_hi], 0)
    KR.RIG["bounce"].location.z = shift
    KR.RIG["ground"].location.z = shift
    win = KR.win_of(KR.corners(lo, hi))
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = True, False
    KR.window(scene, win)
    scene.cycles.samples = samples
    img, dt = KR.rnd(scene, tmp, seed=abs(hash(pid)) % 1000, tag=pid)
    fx = {}
    if want_fx:
        try:
            fx = RS._fx(scene, objs, (lo, hi), shift, win, tmp, pid, glow=pid.startswith("dormer"))
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"FX ERROR {pid}: {e}", flush=True)
    KR.clear(objs, [])
    print(f"  times walls {t_b - t_a:.1f} covering {t_c - t_b:.1f} render {dt:.1f} prisms {len(prisms)}", flush=True)
    r = KR.trim(img, win)
    if r is not None:
        return r[0], r[1], fx
    return None


def bmesh_translate(bm, off):
    import bmesh
    bmesh.ops.translate(bm, verts=list(bm.verts), vec=off)


def main():
    global COVER
    argv = sys.argv[sys.argv.index("--") + 1:]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    global STYLE
    COVER = opts.get("cover", "slate")
    RS.SHEET = RS.SHEET + SUFFIX.get(COVER, "_" + COVER)
    if "style" in opts:
        STYLE = opts["style"]
        RS.SHEET = RS.SHEET + "_gables_" + STYLE
    RS.render_piece = render_piece
    if STYLE is None:
        # the roof sheets also carry, for every gable wall column, the roof over it (<id>_rim): the verge and, at the
        # back eave, its corner, in the sheet's own covering; the game draws it right after the column
        plane_jobs = RS.plane_jobs

        def with_rims(ax, *a, **k):
            js = plane_jobs(ax, *a, **k)
            if a or k:
                return js
            return js + [(j[0] + "_rim",) + tuple(j[1:6]) + ("rim",) for j in js if j[0][:1] == "g"]
        RS.plane_jobs = with_rims
    R3.CUT_MARK = True
    if "--work" not in " ".join(argv):
        sys.argv.append("--work=" + os.path.join(os.path.normpath(os.path.join(HERE, "..", "..")), "build", "kit4_work",
                                                 str(os.getpid())))   # (one folder per run: runs side by side share no temp file)
    RS.main()


if __name__ == "__main__":
    main()
