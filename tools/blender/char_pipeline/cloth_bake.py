"""Simulated cloth for the long skirts and the farmer apron (owner decision 2026-12-15: skirts use cloth simulation).

blender -b --python tools/blender/char_pipeline/cloth_bake.py -- <sex> <outfit> <clip> <out_dir> [--ncyc=3] [--ramp=12] [--hold=10]

How it works
  * A LOW-POLY DRIVER CONE (about 2000 vertices) is generated round the legs, just inside the skirt (rules: cloth_rules.json).
    It carries an Armature modifier (all vertices on Hips, like the skirt's waistband) and a Blender Cloth modifier:
    the top rows are pinned to the hips, the rest drapes and swings. The posed body is a Collision object, so the cloth
    is pushed out round a lifted thigh and stretches between the knees instead of being cut by a leg.
  * The pose is driven by hand, frame by frame (no action while simulating): the rest pose blends into the clip's first
    frame over `ramp` frames (so nothing starts inside a thigh), then loops play `cycles` times (the last cycle is recorded;
    the cloth has settled into the loop, so the first and last frames match), a one-shot clip holds its first pose `hold` frames.
  * The detailed skirt (190k vertices, ruffles, lining) is bound at rest to the driver: every vertex keeps its barycentric
    place on the nearest driver triangle and its offset in the three driver-vertex frames (normal, tangent, bitangent), so
    each frame it is the driver's deformation carried over smoothly, without a second simulation. Above `blend_z` the
    skirt keeps the armature skin (waistband, bib).
  * Output: <out_dir>/<outfit>_<clip>_cloth.npz with pos (frames, verts, 3) world-space positions of the detailed piece,
    frames (clip frame numbers), piece, and a meta json: bake seconds, seam (periodicity) in cm, max displacement.

Preview: anim_test.py --cloth=<out_dir> swaps the piece's armature skin for these frames. Sprite batch: see the note
handoff_cloth.md (call `cloth_bake.apply_frame(obj, baked, frame)` before rendering each frame, Armature modifier of the
piece switched off).
"""
import bpy, sys, os, json, time, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cpkit as C

RULES = json.load(open(os.path.join(HERE, "cloth_rules.json"), encoding="utf-8"))


def _sm(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def world_co(o, mesh=None):
    me = mesh or o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3); M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def build_driver(o, body, rig, R):
    """The low-poly cone (rest, world coordinates) just inside the skirt, outside the body."""
    co = world_co(o); bco = world_co(body)
    zt = R.get("top_z") if R.get("top_z") is not None else float(co[:, 2].max()) - R.get("top_in", 0.03)
    zh = float(np.percentile(co[:, 2], 0.5)) + R.get("hem_up", 0.05)
    m = (np.abs(bco[:, 2] - zt) < 0.012) & (np.abs(bco[:, 0]) < 0.4)
    sel = bco[m]
    cx = float((sel[:, 0].max() + sel[:, 0].min()) / 2); cy = float((sel[:, 1].max() + sel[:, 1].min()) / 2)
    nseg, nz = R.get("segs", 64), R.get("rows", 28)
    ang_o = np.arctan2(co[:, 1] - cy, co[:, 0] - cx); rad_o = np.hypot(co[:, 0] - cx, co[:, 1] - cy)
    ang_b = np.arctan2(bco[:, 1] - cy, bco[:, 0] - cx); rad_b = np.hypot(bco[:, 1] - cy, bco[:, 0] - cx)
    below = co[:, 2] < zt + 0.02
    shell, clr = R.get("shell", 0.85), R.get("clear", 0.025)
    rr_prev = None; rows = []
    for j in range(nz + 1):
        t = j / nz; z = zt + (zh - zt) * t
        so = below & (np.abs(co[:, 2] - z) < 0.04); sb = np.abs(bco[:, 2] - z) < 0.015
        rr = np.zeros(nseg)
        for i in range(nseg):
            a = 2 * math.pi * i / nseg - math.pi
            do = np.abs((ang_o[so] - a + math.pi) % (2 * math.pi) - math.pi) < math.radians(14)
            db = np.abs((ang_b[sb] - a + math.pi) % (2 * math.pi) - math.pi) < math.radians(9)
            br = float(rad_b[sb][db].max()) if db.any() else 0.05
            ro = float(np.percentile(rad_o[so][do], 5)) if do.sum() >= 3 else br + 0.12
            rr[i] = max(br + clr, shell * ro)
        for _ in range(3): rr = (np.roll(rr, 1) + 2 * rr + np.roll(rr, -1)) / 4
        if rr_prev is not None: rr = 0.5 * rr + 0.5 * rr_prev
        rr_prev = rr
        rows.append((z, rr.copy()))
    V = []
    for z, rr in rows:
        for i in range(nseg):
            a = 2 * math.pi * i / nseg - math.pi
            V.append((cx + rr[i] * math.cos(a), cy + rr[i] * math.sin(a), z))
    Fq = []
    for j in range(nz):
        for i in range(nseg):
            a, b = j * nseg + i, j * nseg + (i + 1) % nseg
            Fq.append((a, b, b + nseg, a + nseg))
    return np.array(V), Fq, nseg, nz, zt


def make_driver_object(o, rig, V, Fq, nseg, R):
    me = bpy.data.meshes.new("cloth_driver"); me.from_pydata([tuple(v) for v in V], [], Fq); me.update()
    d = bpy.data.objects.new("cloth_driver", me); bpy.context.scene.collection.objects.link(d)
    d.parent = rig; d.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    pin = d.vertex_groups.new(name="pin")
    pr = R.get("pin_rows", 2)
    hf = R.get("hem_follow")           # round 9: lower rows follow the hips/thigh skin (like the f_mage skirt rule) and are soft-pinned to it,
    nrow = len(V) // nseg              # so the skirt keeps its length and a thigh pushes it outward, not up
    zt_, zb_ = float(V[:nseg, 2].mean()), float(V[-nseg:, 2].mean())
    cx_ = float(V[:nseg, 0].mean())
    gh = d.vertex_groups.new(name=C.PREFIX + "Hips")
    if hf:
        gl = d.vertex_groups.new(name=C.PREFIX + "LeftUpLeg"); gr = d.vertex_groups.new(name=C.PREFIX + "RightUpLeg")
    for i in range(len(V)):
        r = i // nseg
        t = min(max((zt_ - V[i, 2]) / max(zt_ - zb_, 1e-6), 0.0), 1.0)
        if hf:
            a = (t ** hf.get("power", 1.0)) * hf.get("leg_max", 0.5)
            x = (V[i, 0] - cx_) / hf.get("half_width", 0.14); sx = float(_sm((np.clip(x, -1, 1) + 1) / 2))
            gh.add([i], 1.0 - a, "REPLACE"); gl.add([i], a * sx, "REPLACE"); gr.add([i], a * (1 - sx), "REPLACE")
            w = 1.0 if r < pr else (0.5 if r == pr else hf.get("pin", 0.35) * t)
        else:
            gh.add([i], 1.0, "REPLACE"); w = 1.0 if r < pr else (0.5 if r == pr else 0.0)
        if w > 0: pin.add([i], w, "REPLACE")
    am = d.modifiers.new("Armature", "ARMATURE"); am.object = rig
    cl = d.modifiers.new("Cloth", "CLOTH"); S = cl.settings; K = R.get("cloth", {})
    S.quality = K.get("quality", 8); S.mass = K.get("mass", 0.15); S.air_damping = K.get("air", 1.2)
    S.tension_stiffness = K.get("tension", 20.0); S.compression_stiffness = K.get("compression", 20.0)
    S.shear_stiffness = K.get("shear", 8.0); S.bending_stiffness = K.get("bending", 1.5)
    S.tension_damping = K.get("damping", 8.0); S.compression_damping = K.get("damping", 8.0); S.shear_damping = K.get("damping", 8.0); S.bending_damping = K.get("bend_damping", 0.5)
    S.vertex_group_mass = "pin"; S.pin_stiffness = K.get("pin_stiffness", 1.0)
    CS = cl.collision_settings
    CS.use_collision = True; CS.distance_min = K.get("collision_dist", 0.012); CS.collision_quality = K.get("collision_quality", 5)
    CS.use_self_collision = K.get("self_collision", False)
    return d, cl


GRID = None          # (rows, segs) of the driver grid, set in main()
FRAME_SMOOTH = 6     # Laplacian passes on the driver before its frames are taken (keeps cloth jitter out of the offsets)


def vertex_frames(D, tris):
    """Per-vertex frame from the smoothed driver grid: T down the skirt, B round it, N = outward normal."""
    r, c = GRID
    G = D.reshape(r, c, 3).copy()
    for _ in range(FRAME_SMOOTH):
        G = (np.roll(G, 1, 1) + 2 * G + np.roll(G, -1, 1)) / 4
        Gu = np.concatenate([G[:1], G[:-1]]); Gd = np.concatenate([G[1:], G[-1:]])
        G = (Gu + 2 * G + Gd) / 4
    T = np.gradient(G, axis=0); B = (np.roll(G, -1, 1) - np.roll(G, 1, 1)) / 2
    T = T.reshape(-1, 3); B = B.reshape(-1, 3)
    T = T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    N = np.cross(B, T); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    B = np.cross(N, T)
    return N, T, B


def bind(P0, D0, tris):
    """For each detailed vertex: nearest driver triangle, clamped barycentric, offsets in the three vertex frames."""
    bvh = BVHTree.FromPolygons([tuple(v) for v in D0], [tuple(int(i) for i in t) for t in tris])
    N, T, B = vertex_frames(D0, tris)
    nv = len(P0); tri = np.zeros(nv, np.int32); bc = np.zeros((nv, 3)); off = np.zeros((nv, 3, 3))
    for i in range(nv):
        loc, nrm, fi, d = bvh.find_nearest(Vector(P0[i].tolist()))
        tv = tris[fi]; a, b, c = D0[tv[0]], D0[tv[1]], D0[tv[2]]
        v0, v1, v2 = b - a, c - a, np.array(loc) - a
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01
        if abs(den) < 1e-18: w = np.array([1 / 3, 1 / 3, 1 / 3])
        else:
            vv = (d11 * d20 - d01 * d21) / den; ww = (d00 * d21 - d01 * d20) / den; u = 1 - vv - ww
            w = np.clip([u, vv, ww], 0, None); w = w / max(w.sum(), 1e-9)
        tri[i] = fi; bc[i] = w
        for k in range(3):
            r = P0[i] - D0[tv[k]]
            off[i, k] = (r @ T[tv[k]], r @ B[tv[k]], r @ N[tv[k]])
    return tri, bc, off


def deform(D, tris, tri, bc, off):
    N, T, B = vertex_frames(D, tris)
    out = np.zeros((len(tri), 3))
    for k in range(3):
        vi = tris[tri][:, k]
        pk = D[vi] + off[:, k, 0:1] * T[vi] + off[:, k, 1:2] * B[vi] + off[:, k, 2:3] * N[vi]
        out += bc[:, k:k + 1] * pk
    return out


def apply_frame(o, baked, frame):
    """Set the piece's mesh to the baked (world-space) positions at clip frame `frame` (linear between frames)."""
    fr = baked["frames"]; pos = baked["pos"]
    x = min(max(frame, fr[0]), fr[-1]); i = int(np.searchsorted(fr, x, side="right") - 1); i = min(max(i, 0), len(fr) - 2)
    t = (x - fr[i]) / max(fr[i + 1] - fr[i], 1e-9)
    w = pos[i] * (1 - t) + pos[i + 1] * t
    Mi = np.array(o.matrix_world.inverted())
    loc = w @ Mi[:3, :3].T + Mi[:3, 3]
    o.data.vertices.foreach_set("co", loc.astype(np.float32).reshape(-1)); o.data.update()


def load_baked(path):
    z = np.load(path, allow_pickle=True)
    return {"frames": z["frames"], "pos": z["pos"], "piece": str(z["piece"])}


# ---------------------------------------------------------------------------------------------------------------------
# Round 10 (2026-12-15): KINEMATIC driver ("--solver=kin", the default when the rule has "kin"). No cloth simulation:
# each clip frame is solved on its own from the pose, so nothing bunches, loops close by construction and a clip takes
# seconds. The driver cone is skinned like the approved f_mage robe (hips + both thighs by side), then pushed OUT of the
# posed legs along the cone's own radial direction (a ray from outside the skirt onto the legs), the push smoothed over
# the cone (upward-only diffusion: it only ever raises neighbours) and carried down each column (`hang`), so the skirt
# drapes over a lifted knee and falls to the hem instead of being cut or pulled up.

def kin_weights(V, rig, K):
    """Driver weights (Hips, LeftUpLeg, RightUpLeg) by the skin rule `skirt` maths (skin_outfit.py), from rest positions."""
    hz = rig.data.bones[C.PREFIX + "LeftUpLeg"].head_local.z
    kz = rig.data.bones[C.PREFIX + "LeftLeg"].head_local.z
    cx = rig.data.bones[C.PREFIX + "Hips"].head_local.x
    a = np.clip((hz + K.get("hip_up", 0.0) - V[:, 2]) / (hz - kz), 0, 1) ** K.get("power", 1.0) * K.get("leg_max", 0.5)
    if "centre_width" in K:
        t_ = _sm(np.abs(V[:, 0] - cx) / K["centre_width"])
        a = a * (K.get("centre_keep", 0.35) + (1 - K.get("centre_keep", 0.35)) * t_)
    if "back_keep" in K:
        # the back of the skirt stays with the hips (the seat), so a thigh folded to the chest does not pull it off the buttocks
        cy = rig.data.bones[C.PREFIX + "Hips"].head_local.y
        tb = _sm((V[:, 1] - cy + 0.02) / 0.1)
        a = a * (1 - (1 - K["back_keep"]) * tb)
    side = _sm(0.5 + (V[:, 0] - cx) / (2 * K.get("half_width", 0.14)))
    return np.stack([1 - a, a * side, a * (1 - side)], 1), a, side


def body_weights(V, body, rig, K, r, c):
    """Roll: the cone takes the BODY's own weights at its nearest skin point (Hips, thighs, shins only), smoothed over the
    cone so the cloth between the legs is a blend: the skirt moves like wide trousers joined in the middle, covering the
    seat and the folded legs (a hip-centred cone was blown off the seat by the folded thighs)."""
    from mathutils.bvhtree import BVHTree as _B
    names = K.get("allow", ["Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "Spine"])
    bco = world_co(body)
    gi = {g.index: g.name for g in body.vertex_groups}
    Wb = np.zeros((len(bco), len(names)))
    full = [C.PREFIX + n for n in names]
    par = {}            # a bone outside the list gives its weight to its nearest listed parent (foot -> shin, spine -> hips)
    for b in rig.data.bones:
        p = b
        while p is not None and p.name not in full: p = p.parent
        par[b.name] = full.index(p.name) if p is not None else 0
    for v in body.data.vertices:
        for g in v.groups:
            n = gi.get(g.group)
            if n in par: Wb[v.index, par[n]] += g.weight
    s = Wb.sum(1, keepdims=True); s[s == 0] = 1; Wb /= s
    bv = _B.FromPolygons([tuple(x) for x in bco], [tuple(p.vertices) for p in body.data.polygons])
    W = np.zeros((len(V), len(names)))
    for i, p in enumerate(V):
        loc, nrm, fi, d = bv.find_nearest(Vector(p.tolist()))
        vs = body.data.polygons[fi].vertices
        W[i] = Wb[list(vs)].mean(0)
    G = W.reshape(r, c, -1)
    for _ in range(K.get("wsmooth", 30)):
        Gu = np.concatenate([G[:1], G[:-1]]); Gd = np.concatenate([G[1:], G[-1:]])
        G = 0.5 * G + 0.125 * (np.roll(G, 1, 1) + np.roll(G, -1, 1) + Gu + Gd)
    W = G.reshape(-1, len(names)); W /= W.sum(1, keepdims=True)
    return names, W


def flex_scale(rig, Ms, K):
    """Per thigh: factor >= 1 on its skirt weight when the thigh is folded up (run, roll): at `flex` [deg0, deg1, hi]
    the leg share rises from the rule's leg_max (deg0) to `hi` (deg1), so the skirt wraps a folded leg instead of a
    hip-centred cone being blown out by the knee."""
    fl = K.get("flex")
    if not fl: return 1.0, 1.0, 0.0, 0.0
    out = []; angs = []
    Rh = Ms[0][:3, :3]
    for j, nm in ((1, "Left"), (2, "Right")):
        h = np.array(rig.data.bones[C.PREFIX + nm + "UpLeg"].head_local); k = np.array(rig.data.bones[C.PREFIX + nm + "Leg"].head_local)
        v0 = k - h; v1 = np.linalg.solve(Rh, Ms[j][:3, :3] @ v0)
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(v0 @ v1 / (np.linalg.norm(v0) * np.linalg.norm(v1)))))))
        t = float(_sm((ang - fl[0]) / max(fl[1] - fl[0], 1e-6)))
        out.append(t); angs.append(ang)
    return out[0], out[1], angs[0], angs[1]


def bone_deform(rig, name):
    """World-space rest -> posed matrix of a bone (no bone axes used: pose matrix times inverse rest matrix)."""
    pb = rig.pose.bones[C.PREFIX + name]; b = rig.data.bones[C.PREFIX + name]
    M = rig.matrix_world @ pb.matrix @ b.matrix_local.inverted() @ rig.matrix_world.inverted()
    return np.array(M)


def grid_smooth_up(a, r, c, passes, fixed=None):
    """Raise-only diffusion on the (rows, segs) grid: a = max(a, mean of neighbours); keeps peaks, spreads them smoothly."""
    G = a.reshape(r, c)
    for _ in range(passes):
        Gu = np.concatenate([G[:1], G[:-1]]); Gd = np.concatenate([G[1:], G[-1:]])
        S = (np.roll(G, 1, 1) + np.roll(G, -1, 1) + Gu + Gd) / 4.0
        G = np.maximum(G, 0.5 * G + 0.5 * S)
    return G.reshape(-1)


def grid_smooth(a, r, c, passes):
    G = a.reshape(r, c)
    for _ in range(passes):
        Gu = np.concatenate([G[:1], G[:-1]]); Gd = np.concatenate([G[1:], G[-1:]])
        G = 0.5 * G + 0.125 * (np.roll(G, 1, 1) + np.roll(G, -1, 1) + Gu + Gd)
    return G.reshape(-1)


def kin_depth(tris, tri, off, nv, r, c, K):
    """Per driver vertex: how far the bound detailed cloth reaches INSIDE the cone (lining, tight front), so the push
    clears the cloth itself, not only the cone (round 10: a cone outside a tight skirt front let the thigh through)."""
    dep = np.clip(off[:, :, 2].max(1), 0, None)       # vertex_frames' N = cross(round, down) points INTO the cone
    out = np.zeros(nv)
    for k in range(3):
        np.maximum.at(out, tris[tri][:, k], dep)
    out = np.minimum(out, K.get("depth_max", 0.08))
    return grid_smooth_up(out, r, c, 4)


def kin_solve(D, o_ax, u_ax, legs_bvh, K, r, c, roww, depth=None):
    """Push the skinned cone D (n, 3) out of the legs along its outward direction. Returns (X, push, residual)."""
    rv = D - o_ax; rv = rv - (rv @ u_ax)[:, None] * u_ax[None, :]
    rn = np.linalg.norm(rv, axis=1, keepdims=True); rad = rv / np.maximum(rn, 1e-6)
    if K.get("dir", "normal") in ("normal", "mix"):
        # the deformed cone's own outward normal (smoothed grid; N of vertex_frames points inward): follows a cone that
        # wraps a folded thigh, where the hips' radial direction would blow the cloth out past the knee
        N, _, _ = vertex_frames(D, None)
        nout = -N
        nout = np.where((nout * rad).sum(1, keepdims=True) < -0.2, rad, nout)
        if K.get("dir") == "mix":      # half way between the cone's normal and the hips' radial: compact yet smooth
            nout = nout / np.maximum(np.linalg.norm(nout, axis=1, keepdims=True), 1e-6) + rad
        rad = nout / np.maximum(np.linalg.norm(nout, axis=1, keepdims=True), 1e-6)
    L = K.get("ray", 0.6); clr = K.get("clear", 0.02) + (depth if depth is not None else 0.0)
    clr = np.broadcast_to(clr, (len(D),))
    a = np.zeros(len(D))
    # round 12: an A-line envelope; the push may grow only toward the hem (cap = max_push * t^cap_power, t = row / last
    # row), so the hips stay tight and no row balloons out past what the hem needs
    rr = np.repeat(np.arange(r), c) / max(r - 1, 1)
    cap = K.get("max_push", 0.3) * (rr ** K["cap_power"] if K.get("cap_power") else np.ones(len(D)))
    # quad centres are tested too (a leg can pass between four cleared corners); their need goes to the corners
    jj, ii = np.meshgrid(np.arange(r - 1), np.arange(c), indexing="ij")
    q4 = np.stack([jj * c + ii, jj * c + (ii + 1) % c, (jj + 1) * c + (ii + 1) % c, (jj + 1) * c + ii], -1).reshape(-1, 4)
    def ray_need(p, d, cl):
        org = Vector((p + d * L).tolist())
        hit = legs_bvh.ray_cast(org, Vector((-d).tolist()), L + cl + 0.002)
        return max(0.0, (L - hit[3]) + cl) if hit[0] is not None else 0.0
    def need(a_):
        q = D + a_[:, None] * rad; out = np.zeros(len(D))
        for i in range(len(D)):
            if roww[i] > 0: out[i] = ray_need(q[i], rad[i], clr[i])
        qc = q[q4].mean(1); dc = rad[q4].mean(1); dc /= np.maximum(np.linalg.norm(dc, axis=1, keepdims=True), 1e-6)
        cc = clr[q4].max(1)
        for k in range(len(q4)):
            nk = ray_need(qc[k], dc[k], cc[k])
            if nk > 0: np.maximum.at(out, q4[k], nk * (roww[q4[k]] > 0))
        return out
    for it in range(K.get("iters", 4)):
        n_ = need(a)
        if n_.max() < 1e-4: break
        a = np.minimum(a + n_ * roww, cap)
        # carry the push down each column (cloth hangs from the knee), then spread it raise-only round and along
        G = a.reshape(r, c)
        hang = K.get("hang", 0.94)
        for j in range(1, r):
            G[j] = np.maximum(G[j], G[j - 1] * hang)
        a = grid_smooth_up(G.reshape(-1), r, c, K.get("spread", 24))
        a = grid_smooth(a, r, c, K.get("relax", 6))
        a = a * roww            # the smoothing must not lift the pinned waistband off the hips (it opened a gap at the belly)
    res = need(a)
    a = np.minimum(a + res * roww, cap * 1.5)
    X = D + a[:, None] * rad
    # skin pass: whatever is still within the clearance of the nearest skin (a thigh crease met at a grazing angle, where
    # a radial ray misses) goes out along that skin's normal; the vector field is smoothed so neighbours move together
    for _ in range(K.get("skin_iters", 3)):
        dv = np.zeros_like(X)
        for i in range(len(X)):
            if roww[i] <= 0: continue
            loc, nrm, fi, dd = legs_bvh.find_nearest(Vector(X[i].tolist()))
            if loc is None: continue
            sd = (Vector(X[i].tolist()) - loc).dot(nrm)
            if sd < clr[i]: dv[i] = np.array(nrm) * (clr[i] - sd) * roww[i]
        if not dv.any(): break
        G = dv.reshape(r, c, 3)
        for _ in range(K.get("skin_relax", 3)):
            Gu = np.concatenate([G[:1], G[:-1]]); Gd = np.concatenate([G[1:], G[-1:]])
            Gs = 0.5 * G + 0.125 * (np.roll(G, 1, 1) + np.roll(G, -1, 1) + Gu + Gd)
            G = np.where(np.linalg.norm(Gs, axis=2, keepdims=True) > np.linalg.norm(G, axis=2, keepdims=True), Gs, 0.5 * (G + Gs))
        X = X + G.reshape(-1, 3) * roww[:, None]
    return X, a, res


def main_kin(sex, outfit, clip, out_dir, opt, R):
    P = C.paths(sex); K = {k: v for k, v in R["kin"].items() if k != "clips"}
    K.update(R["kin"].get("clips", {}).get(clip, {}))      # per-clip overrides (the roll folds the legs to the chest)
    R = dict(R); R.update({k: K[k] for k in ("top_z", "blend_z", "rows", "shell", "clear_cone") if k in K})
    if K.get("mode") == "plates":
        return main_plates(sex, outfit, clip, out_dir, opt, R, K)
    t_start = time.time()
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
    tag = sex[0]
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    o = bpy.data.objects[R["piece"]]
    sc = bpy.context.scene
    for m in body.modifiers:
        if m.type == "MASK": m.show_viewport = False
    C.rest(rig); sc.frame_set(1)
    V, Fq, nseg, nz, zt = build_driver(o, body, rig, R)
    tris = np.array([(f[0], f[1], f[2]) for f in Fq] + [(f[0], f[2], f[3]) for f in Fq], np.int32)
    global GRID
    GRID = (nz + 1, nseg)
    Wd, a_w, side_w = kin_weights(V, rig, K)
    bnames = ["Hips", "LeftUpLeg", "RightUpLeg"]
    if K.get("weights") == "body":
        bnames, Wd = body_weights(V, body, rig, K, nz + 1, nseg)
    elif K.get("top_body"):
        # the rows under the waistband hug the hips like the skin itself (the body's own weights, smoothed): the thigh crease
        # cannot poke through and the waistband is never pushed off the body; lower down the skirt rule takes over
        bnames, Wb = body_weights(V, body, rig, K, nz + 1, nseg)
        Ws = np.zeros_like(Wb); Ws[:, :3] = Wd
        r0, r1 = K["top_body"]
        rr = np.repeat(np.arange(nz + 1), nseg)
        tb = _sm((rr - r0) / max(r1 - r0, 1e-6))[:, None]
        Wd = (1 - tb) * Wb + tb * Ws
        a_w = None
    rows = np.repeat(np.arange(nz + 1), nseg)
    pr = K.get("pin_rows", 1)
    roww = np.clip((rows - pr + 1) / max(K.get("pin_ramp", 2), 1), 0, 1)
    # legs collider: body faces below the waistline (rest), arms excluded by height (T-pose)
    bco = world_co(body)
    zl = K.get("legs_top", zt + 0.04)
    zf = K.get("legs_bottom", 0.12)        # feet are not colliders: a lifted heel would tent the whole hem backwards
    polys = [tuple(p.vertices) for p in body.data.polygons if max(bco[v, 2] for v in p.vertices) < zl and min(bco[v, 2] for v in p.vertices) > zf]
    P0 = world_co(o)
    tri, bc, off = bind(P0, V, tris)
    depth = kin_depth(tris, tri, off, len(V), nz + 1, nseg, K)
    print("KIN depth cm max %.1f mean %.1f" % (100 * depth.max(), 100 * depth.mean()))
    if K.get("rest_relative"):
        # a panel that already sits close to the skin at rest (an apron) is held to its rest gap, not to the full
        # clearance: otherwise the first frame already blows it out into a bell
        hips_rest0 = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local)
        legs0 = BVHTree.FromPolygons([tuple(v) for v in bco], polys)
        K0 = dict(K); K0["iters"] = 1; K0["skin_iters"] = 0; K0["hang"] = 0.0; K0["spread"] = 0; K0["relax"] = 0
        _, a0, _ = kin_solve(V.copy(), hips_rest0, np.array([0, 0, 1.0]), legs0, K0, nz + 1, nseg, np.ones(len(V)), depth)
        a0 = grid_smooth_up(a0, nz + 1, nseg, 6)
        depth = depth - a0
        print("KIN rest need cm max %.1f mean %.1f" % (100 * a0.max(), 100 * a0.mean()))
    zsim = R.get("blend_z") or [zt + 0.02, zt - 0.06]
    wsim = _sm((zsim[0] - P0[:, 2]) / max(zsim[0] - zsim[1], 1e-6))
    act = C.set_clip(rig, clip); f0, f1 = (int(round(x)) for x in act.frame_range)
    step = float(opt.get("step", 1))
    frames = list(np.arange(f0, f1 + 1e-6, step))
    hips_rest = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local)
    pos = np.zeros((len(frames), len(P0), 3), np.float32); drv = []
    worst = []
    for k, fr in enumerate(frames):
        sc.frame_set(int(fr), subframe=fr - int(fr))
        Ms = [bone_deform(rig, n) for n in bnames]
        Vh = np.c_[V, np.ones(len(V))]
        tL, tR, angL, angR = flex_scale(rig, Ms, K)
        W = Wd
        if K.get("flex"):
            hi = K["flex"][2]; lm = max(K.get("leg_max", 0.5), 1e-6)
            aL = a_w * (1 + tL * (hi / lm - 1)); aR = a_w * (1 + tR * (hi / lm - 1))
            W = np.stack([1 - aL * side_w - aR * (1 - side_w), aL * side_w, aR * (1 - side_w)], 1)
        D = sum(W[:, j:j + 1] * (Vh @ Ms[j].T)[:, :3] for j in range(len(bnames)))
        Mh = Ms[0]; o_ax = (Mh @ np.r_[hips_rest, 1.0])[:3]; u_ax = Mh[:3, :3] @ np.array([0, 0, 1.0]); u_ax /= np.linalg.norm(u_ax)
        dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); bm_ = be.to_mesh()
        BV = world_co(be, bm_); be.to_mesh_clear()
        legs = BVHTree.FromPolygons([tuple(v) for v in BV], polys)
        X, a, res = kin_solve(D, o_ax, u_ax, legs, K, nz + 1, nseg, roww, depth)
        worst.append((float(a.max()), float(res.max())))
        bound = deform(X, tris, tri, bc, off)
        oe = o.evaluated_get(dg); me = oe.to_mesh(); Pa = world_co(oe, me); oe.to_mesh_clear()
        pos[k] = (wsim[:, None] * bound + (1 - wsim[:, None]) * Pa).astype(np.float32)
        drv.append(X.astype(np.float32))
        print("KIN frame %.1f flex %.0f/%.0f push max %.3f residual %.4f" % (fr, angL, angR, a.max(), res.max()), flush=True)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, f"{outfit}_{clip}_cloth")
    np.savez_compressed(base + ".npz", driver=np.array(drv), driver_rest=V.astype(np.float32), pos=pos,
                        frames=np.array(frames, np.float32), piece=R["piece"])
    meta = {"outfit": outfit, "clip": clip, "piece": R["piece"], "solver": "kin", "verts": int(len(P0)), "driver_verts": int(len(V)),
            "frames_recorded": len(frames), "seconds_total": round(time.time() - t_start, 1),
            "push_max_cm": round(100 * max(w[0] for w in worst), 1), "residual_max_cm": round(100 * max(w[1] for w in worst), 2),
            "seam_cm": round(float(np.abs(pos[0] - pos[-1]).max() * 100), 2)}
    json.dump(meta, open(base + ".json", "w"), indent=1)
    print("CLOTH OK", json.dumps(meta))


# ---------------------------------------------------------------------------------------------------------------------
# Round 10: STIFF LEATHER APRON ("kin": {"mode": "plates"}). The apron's front and rear panels are hinged plates: each
# hangs from a horizontal hinge on the belt line (in the hips' frame) and turns forward / backward just enough that the
# posed legs stay behind it (+ clearance). No bending, so the leather never crumples; tools and pouch on the panel turn
# with it. Above the hinge (bib, belt) the piece keeps its armature skin.

def _hinge_angles(Q, yh, zh, sign):
    """Angle from straight down about the hinge (x axis at y=yh, z=zh), positive toward the panel's side (sign -1 front)."""
    dy = (Q[:, 1] - yh) * (-sign) * -1.0          # front (sign=-1): forward is -y
    dz = zh - Q[:, 2]
    d = np.hypot(dy, dz)
    phi = np.arctan2(dy, np.maximum(dz, 1e-6))
    return d, phi


def plate_angle(Prest, Lrest, yh, zh, sign, xw, clr, nb=24):
    """Smallest turn (rad) of the panel Prest (its own vertices) so no leg point Lrest is outside it."""
    dP, fP = _hinge_angles(Prest, yh, zh, sign)
    dL, fL = _hinge_angles(Lrest, yh, zh, sign)
    dmax = float(np.percentile(dP, 99)); dmin = 0.03
    edges = np.linspace(dmin, dmax, nb + 1)
    env = np.full(nb, np.nan)
    core = np.abs(Prest[:, 0]) < 0.6 * xw                      # the flat middle of the panel, not its wrapped sides
    for b in range(nb):
        m = core & (dP >= edges[b]) & (dP < edges[b + 1])
        if m.sum() > 5: env[b] = np.median(fP[m])
    ok = ~np.isnan(env)
    if not ok.any(): return 0.0
    env = np.interp(np.arange(nb), np.nonzero(ok)[0], env[ok])
    m = (np.abs(Lrest[:, 0]) < 0.6 * xw) & (dL > 0.12) & (dL < dmax)
    if not m.any(): return 0.0
    b = np.clip(((dL[m] - dmin) / (dmax - dmin) * nb).astype(int), 0, nb - 1)
    need = fL[m] - env[b] + clr / dL[m]
    return float(max(0.0, need.max()))


def _rot_x(Q, yh, zh, ang):
    c, s = np.cos(ang), np.sin(ang)
    y = Q[:, 1] - yh; z = Q[:, 2] - zh
    out = Q.copy(); out[:, 1] = yh + c * y - s * z; out[:, 2] = zh + s * y + c * z
    return out


def main_plates(sex, outfit, clip, out_dir, opt, R, K):
    P = C.paths(sex); t_start = time.time()
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
    tag = sex[0]
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    o = bpy.data.objects[R["piece"]]; sc = bpy.context.scene
    for m in body.modifiers:
        if m.type == "MASK": m.show_viewport = False
    C.rest(rig); sc.frame_set(1)
    P0 = world_co(o); bco = world_co(body)
    zh = K.get("hinge_z", 1.04); yc = K.get("split_y", 0.05)
    hips_rest = np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + "Hips"].head_local)
    below = P0[:, 2] < zh
    fr_m = below & (P0[:, 1] < yc); re_m = below & (P0[:, 1] >= yc)
    yh_f = float(np.percentile(P0[fr_m & (P0[:, 2] > zh - 0.05), 1], 5))
    yh_r = float(np.percentile(P0[re_m & (P0[:, 2] > zh - 0.05), 1], 95))
    xw_f = float(np.percentile(np.abs(P0[fr_m, 0]), 98)); xw_r = float(np.percentile(np.abs(P0[re_m, 0]), 98))
    sf = _sm((yc - P0[:, 1]) / K.get("split_blend", 0.06) + 0.5)          # 1 front, 0 rear
    zsim = R.get("blend_z") or [zh + 0.06, zh]
    wsim = _sm((zsim[0] - P0[:, 2]) / max(zsim[0] - zsim[1], 1e-6))
    legs_idx = np.nonzero((bco[:, 2] < zh) & (bco[:, 2] > K.get("legs_bottom", 0.0)))[0]
    Lr = bco[legs_idx]          # the rest fit may already touch: only the turn beyond the rest pose's need is applied
    a0f = plate_angle(P0[fr_m], Lr[Lr[:, 1] < yc + 0.04], yh_f, zh, -1, xw_f, K.get("clear", 0.02))
    a0r = plate_angle(P0[re_m], Lr[Lr[:, 1] > yc - 0.04], yh_r, zh, +1, xw_r, K.get("clear", 0.02))
    print("PLATE rest need front %.1f rear %.1f deg, hinge y %.3f / %.3f" % (math.degrees(a0f), math.degrees(a0r), yh_f, yh_r), flush=True)
    act = C.set_clip(rig, clip); f0, f1 = (int(round(x)) for x in act.frame_range)
    frames = list(np.arange(f0, f1 + 1e-6, float(opt.get("step", 1))))
    pos = np.zeros((len(frames), len(P0), 3), np.float32); log = []
    clr = K.get("clear", 0.02); mx = math.radians(K.get("max_deg", 110))
    for k, fr in enumerate(frames):
        sc.frame_set(int(fr), subframe=fr - int(fr))
        Mh = bone_deform(rig, "Hips"); Mi = np.linalg.inv(Mh)
        dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); bm_ = be.to_mesh()
        BV = world_co(be, bm_); be.to_mesh_clear()
        L = (np.c_[BV[legs_idx], np.ones(len(legs_idx))] @ Mi.T)[:, :3]          # posed legs in the hips' rest frame
        # each half of a panel follows its own leg; the leather twists smoothly between them (angle blended across x)
        ang = {}
        for side, sm in (("L", L[:, 0] > 0), ("R", L[:, 0] <= 0)):
            Ls = L[sm]
            ang["f" + side] = min(mx, max(0.0, plate_angle(P0[fr_m], Ls[Ls[:, 1] < yc + 0.04], yh_f, zh, -1, xw_f, clr) - a0f))
            ang["r" + side] = min(mx * 0.6, max(0.0, plate_angle(P0[re_m], Ls[Ls[:, 1] > yc - 0.04], yh_r, zh, +1, xw_r, clr) - a0r))
        tx = _sm(P0[:, 0] / K.get("twist_width", 0.16) + 0.5)          # 1 on the left (+x) side
        af_v = tx * ang["fL"] + (1 - tx) * ang["fR"]; ar_v = tx * ang["rL"] + (1 - tx) * ang["rR"]
        af, ar = max(ang["fL"], ang["fR"]), max(ang["rL"], ang["rR"])
        if not K.get("twist", True):            # one rigid panel: no gap opens between the two halves
            af_v = np.full(len(P0), af); ar_v = np.full(len(P0), ar)
        Qf = _rot_x(P0, yh_f, zh, af_v); Qr = _rot_x(P0, yh_r, zh, -ar_v)
        Q = sf[:, None] * Qf + (1 - sf[:, None]) * Qr
        Q = np.where(below[:, None] | (wsim[:, None] > 0), Q, P0)
        Pw = (np.c_[Q, np.ones(len(Q))] @ Mh.T)[:, :3]
        oe = o.evaluated_get(dg); me = oe.to_mesh(); Pa = world_co(oe, me); oe.to_mesh_clear()
        pos[k] = (wsim[:, None] * Pw + (1 - wsim[:, None]) * Pa).astype(np.float32)
        log.append((math.degrees(af), math.degrees(ar)))
        print("PLATE frame %.1f front %.1f deg rear %.1f deg" % (fr, math.degrees(af), math.degrees(ar)), flush=True)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, f"{outfit}_{clip}_cloth")
    np.savez_compressed(base + ".npz", driver=np.zeros((1, 1, 3), np.float32), driver_rest=np.zeros((64, 3), np.float32), pos=pos,
                        frames=np.array(frames, np.float32), piece=R["piece"])
    meta = {"outfit": outfit, "clip": clip, "piece": R["piece"], "solver": "plates", "verts": int(len(P0)), "frames_recorded": len(frames),
            "seconds_total": round(time.time() - t_start, 1), "front_deg_max": round(max(x[0] for x in log), 1),
            "rear_deg_max": round(max(x[1] for x in log), 1), "seam_cm": round(float(np.abs(pos[0] - pos[-1]).max() * 100), 2)}
    json.dump(meta, open(base + ".json", "w"), indent=1)
    print("CLOTH OK", json.dumps(meta))


def main():
    a = C.args()
    sex, outfit, clip, out_dir = a[0], a[1], a[2], a[3]
    opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
    P = C.paths(sex); R = RULES[outfit]
    if opt.get("solver", "kin" if "kin" in R else "cloth") == "kin":
        return main_kin(sex, outfit, clip, out_dir, opt, R)
    t_start = time.time()
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
    tag = sex[0]
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    o = bpy.data.objects[R["piece"]]
    sc = bpy.context.scene
    # 1. the clip's pose per frame (read once with the animation, then the action is removed and the pose is driven by hand)
    C.rest(rig)
    act = C.set_clip(rig, clip); f0, f1 = (int(round(x)) for x in act.frame_range)
    ln = f1 - f0
    pbs = list(rig.pose.bones); poses = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f); poses[f] = [pb.matrix_basis.copy() for pb in pbs]
    rig.animation_data.action = None
    ident = Matrix.Identity(4)
    loop = clip.lower().startswith(("run", "walk", "idle", "stance", "stand")) or opt.get("loop") == "1"
    cycles = int(opt.get("ncyc", 3 if loop else 1)); ramp = int(opt.get("ramp", 12)); hold = int(opt.get("hold", 0 if loop else 10))
    seq = []
    for r in range(ramp): seq.append((f0, (r + 1) / ramp))
    for h in range(hold): seq.append((f0, 1.0))
    for c in range(cycles):
        for f in range(f0, f1 + (1 if c == cycles - 1 else 0)):
            seq.append((f, 1.0))
    total = len(seq)
    # 2. driver cone
    C.rest(rig); sc.frame_set(1)
    V, Fq, nseg, nz, zt = build_driver(o, body, rig, R)
    tris = np.array([(f[0], f[1], f[2]) for f in Fq] + [(f[0], f[2], f[3]) for f in Fq], np.int32)
    global GRID
    GRID = (nz + 1, nseg)
    d, cl = make_driver_object(o, rig, V, Fq, nseg, R)
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = total + 2
    body.modifiers.new("Collision", "COLLISION")
    cs = body.collision
    cs.thickness_outer = R.get("cloth", {}).get("body_thick", 0.01); cs.thickness_inner = 0.2; cs.damping = 0.9; cs.cloth_friction = R.get('cloth', {}).get('friction', 0.5)
    sc.frame_start = 1; sc.frame_end = total + 2
    # 3. bind the detailed piece to the driver at rest
    P0 = world_co(o); Mdrv = np.array(d.matrix_world); D0 = V @ Mdrv[:3, :3].T + Mdrv[:3, 3]
    tri, bc, off = bind(P0, D0, tris)
    zsim = R.get("blend_z") or [zt + 0.02, zt - 0.06]
    wsim = _sm((zsim[0] - P0[:, 2]) / max(zsim[0] - zsim[1], 1e-6))
    # 4. simulate
    rec = []; recf = []
    first_rec = total - (2 * ln + 1) if loop else ramp + hold
    t_sim = time.time()
    for k, (cf, w) in enumerate(seq):
        for pb, m in zip(pbs, poses[cf]):
            pb.matrix_basis = ident.lerp(m, w) if w < 1.0 else m
        sc.frame_set(k + 1)
        if opt.get("trace"):
            dg = bpy.context.evaluated_depsgraph_get(); de = d.evaluated_get(dg); me = de.to_mesh()
            Dk = world_co(de, me); de.to_mesh_clear(); print("TRACE", k + 1, "hem z %.3f" % Dk[-nseg:, 2].mean(), "mid z %.3f" % Dk[(nz // 2) * nseg:(nz // 2 + 1) * nseg, 2].mean())
        if k >= first_rec:
            dg = bpy.context.evaluated_depsgraph_get(); de = d.evaluated_get(dg); me = de.to_mesh()
            Dk = world_co(de, me); de.to_mesh_clear()
            rec.append((Dk, cf, k + 1))
    sim_s = time.time() - t_sim
    if loop:
        # seamless loop: the last two cycles A (earlier) and B are cross-faded, P[i] = (1-s) B[i] + s A[i], s = 0 -> 1 over the cycle.
        # A's last frame is the state just before B's first, so P[end] == P[0] up to one simulation step.
        A, Bc = rec[:ln + 1], rec[ln:2 * ln + 1]
        rec2 = []
        for i in range(ln + 1):
            s_ = float(_sm(i / ln)); rec2.append(((1 - s_) * Bc[i][0] + s_ * A[i][0], Bc[i][1], Bc[i][2]))
        rec = rec2
    # 5. the detailed piece per recorded frame
    pos = np.zeros((len(rec), len(P0), 3), np.float32)
    for r, (Dk, cf, fk) in enumerate(rec):
        bound = deform(Dk, tris, tri, bc, off)
        if wsim.min() < 0.999:       # armature skin of the same pose for the part above the blend (the piece's own modifiers)
            for pb, m in zip(pbs, poses[cf]): pb.matrix_basis = m
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
            Pa = world_co(oe, me); oe.to_mesh_clear()
        else:
            Pa = bound
        pos[r] = (wsim[:, None] * bound + (1 - wsim[:, None]) * Pa).astype(np.float32)
    recf = [x[1] for x in rec]
    seam = float(np.abs(pos[0] - pos[-1]).max() * 100) if loop else None
    disp = float(np.abs(pos - pos[0]).max() * 100)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, f"{outfit}_{clip}_cloth")
    np.savez_compressed(base + ".npz", driver=np.array([x[0] for x in rec], np.float32), driver_rest=D0.astype(np.float32), pos=pos, frames=np.array(recf, np.float32), piece=R["piece"])
    meta = {"outfit": outfit, "clip": clip, "piece": R["piece"], "verts": int(len(P0)), "driver_verts": int(len(V)), "frames_recorded": len(recf),
            "sim_frames": total, "seconds_total": round(time.time() - t_start, 1), "seconds_sim": round(sim_s, 1),
            "seam_cm": None if seam is None else round(seam, 2), "max_displacement_cm": round(disp, 1), "cycles": cycles, "loop": loop}
    json.dump(meta, open(base + ".json", "w"), indent=1)
    print("CLOTH OK", json.dumps(meta))


if __name__ == "__main__":
    main()
