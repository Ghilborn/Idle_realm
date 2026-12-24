"""Quality steps of install_outfit_glb.py: simplify by part, body masks that never touch bare skin, hair and headpiece fit, and the check.

Why (audit of the first nomad install, 2026-12-21): one polygon budget for a whole piece let hundreds of coins push out the cloth (the hip scarf
went from 32,116 triangles to 16, veil and slippers to 0), and masks grown outward past the garment edges hid 3,000 cm2 of bare skin.
"""
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

BUDGET = {"chest": 14000, "legs": 16000, "waist": 11000, "back": 8000, "head": 6000, "feet": 3000, "hands": 3000, "neck": 2000, "ring": 800}   # triangles per mesh
PIXEL = 0.0055        # metres one pixel of the High tier covers (2.83 m frame / 512 px): smaller parts cannot be seen
TEX_PIXELS, TEX_SIDE = 1024 * 1024, 2048      # texture limit by area, so a 4 : 1 sheet keeps its detail


# ---------------------------------------------------------------- parts
def islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        st, part = [f], []; seen.add(f.index)
        while st:
            g = st.pop(); part.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); st.append(h)
        out.append(part)
    return out


def extents(P):
    """size of a point set along its own three axes, largest first, and those axes"""
    c = P.mean(0); _u, _s, A = np.linalg.svd(P - c, full_matrices=False); Q = (P - c) @ A.T; return np.ptp(Q, axis=0), A, c


def hollow(P):
    """a ring or a buckle frame: nothing near its middle (filled in as a coin it becomes a blank plate)"""
    _e, A, c = extents(P); Q = (P - c) @ A.T; r = np.hypot(Q[:, 0], Q[:, 1]); return r.min() > 0.35 * r.max()


def is_disc(ext, n, P=None):
    return (P is None or not hollow(P)) and ext[0] < 0.045 and ext[2] < 0.35 * ext[1] and ext[1] > 0.6 * ext[0] and n >= 20


def add_octagon(bm, part, uvl, dvl):
    """replace a small flat disc (a coin, a medallion) by an 8-sided plate with the same picture"""
    vs = list({v for f in part for v in f.verts}); P = np.array([v.co for v in vs]); _e, A, c = extents(P); Q = (P - c) @ A.T; r = np.hypot(Q[:, 0], Q[:, 1]); a = np.arctan2(Q[:, 1], Q[:, 0])
    uv = {}
    for f in part:
        for l in f.loops:
            uv.setdefault(l.vert, l[uvl].uv.copy())
    sg = 1.0 if A[2] @ np.array([c[0], c[1] - 0.05, 0.0]) >= 0 else -1.0       # the side that faces away from the body
    rim = r > 0.93 * r.max(); mid = int(np.argmin(r)); mat = part[0].material_index
    pick = [int(np.flatnonzero(rim)[np.argmin(np.abs((a[rim] - k * np.pi / 4 + np.pi) % (2 * np.pi) - np.pi))]) for k in range(8)]
    if len(set(pick)) < 6:
        return False
    zc = float((Q[:, 2] * sg).max() * sg); new = []
    for i in [mid] + pick:
        q = Q[i].copy(); q[2] = zc; v = bm.verts.new(Vector(c + q @ A)); w = vs[i][dvl]
        for g, x in w.items():
            v[dvl][g] = x
        new.append((v, uv[vs[i]]))
    for k in range(8):
        tri = [new[0], new[1 + k], new[1 + (k + 1) % 8]]
        if len({id(t[0]) for t in tri}) < 3 or tri[1][0] is tri[2][0]:
            continue
        if np.cross(np.subtract(tri[1][0].co, tri[0][0].co), np.subtract(tri[2][0].co, tri[0][0].co)) @ A[2] * sg < 0:
            tri = tri[::-1]
        f = bm.faces.new([t[0] for t in tri]); f.material_index = mat; f.smooth = True
        for l, t in zip(f.loops, tri):
            l[uvl].uv = t[1]
    bmesh.ops.delete(bm, geom=part, context="FACES"); return True


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def by_material(ob):
    out = {}
    for p in ob.data.polygons:
        n = ob.data.materials[p.material_index].name.split(".")[0] if ob.data.materials else "-"; t = out.setdefault(n, [0, 0.0]); t[0] += len(p.vertices) - 2; t[1] += p.area
    return out


def corner_normals(me, degrees):
    """smooth shading of the mesh itself, with edges sharper than this kept crisp"""
    q = me.copy(); q.set_sharp_from_angle(angle=np.radians(degrees)); n = np.empty(len(q.loops) * 3, np.float32); q.corner_normals.foreach_get("vector", n); bpy.data.meshes.remove(q); return n.reshape(-1, 3)


def simplify(ob, budget, detail=1.0):
    """Bring a piece to its triangle budget without losing any part: invisible specks go, coins become octagons, and every other part keeps a
    share by its area and its detail. detail > 1 (armour of overlapping scales): each small part keeps enough triangles to cover what lies under it. Smooth shading is taken from the full-detail piece."""
    full = ob.copy(); full.data = ob.data.copy(); bpy.context.collection.objects.link(full); start = tris(ob.data)
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5); bm.faces.index_update(); bm.normal_update(); uvl = bm.loops.layers.uv.active; dvl = bm.verts.layers.deform.verify()
    before = {}          # measured after the merge: a cloth and a copy of it in the very same place are one surface, not two
    for f in bm.faces:
        n = ob.data.materials[f.material_index].name.split(".")[0] if ob.data.materials else "-"; t = before.setdefault(n, [0, 0.0]); t[0] += len(f.verts) - 2; t[1] += f.calc_area()
    tag = bm.faces.layers.int.new("grp"); groups = {}; discs, specks = [], []; parts = []; seen = {}
    for part in islands(bm):       # per material: does it have a part that can be seen, and how many coins
        P = np.array([v.co for v in {v for f in part for v in f.verts}]); e = extents(P)[0] if len(P) >= 4 else (0.0, 0.0, 0.0); parts.append(part)
        s = seen.setdefault(part[0].material_index, [False, 0]); big = e[0] >= 1.2 * PIXEL; s[0] |= bool(big); s[1] += bool(big and is_disc(e, len(P), P))
    for part in parts:
        P = np.array([v.co for v in {v for f in part for v in f.verts}])
        if len(P) < 4:
            specks.append(part); continue
        e, _a, _c = extents(P); area = sum(f.calc_area() for f in part); m = part[0].material_index
        if e[0] < 1.2 * PIXEL and seen[m][0]:       # (a material made of specks only, such as a line of stitches, is kept)
            specks.append(part)
        elif is_disc(e, len(P), P) and seen[m][1] > 2:       # (one or two flat patches are not coins)
            discs.append(part)
        else:
            k = (m, "small" if area < 0.0060 else "part"); g = groups.setdefault(k, [len(groups) + 1, 0.0, 0, 0]); g[1] += area; g[2] += sum(len(f.verts) - 2 for f in part); g[3] += 1
            for f in part:
                f[tag] = g[0]
    nd = len(discs)
    for part in discs:
        add_octagon(bm, part, uvl, dvl)
    for part in specks:
        bmesh.ops.delete(bm, geom=[f for f in part if f.is_valid], context="FACES")
    bm.to_mesh(ob.data); bm.free(); left = max(budget - 8 * nd, budget // 2); score = {k: np.sqrt(g[1] * g[2]) * (0.5 if k[1] == "small" else 1.0) for k, g in groups.items()}; tot = sum(score.values()) or 1
    att = ob.data.attributes["grp"].data; vals = np.empty(len(att), np.int32); att.foreach_get("value", vals); pieces = []
    for k, g in list(groups.items()) + [(None, [0, 0, 0, 0])]:
        if not (vals == g[0]).any():
            continue
        o = ob.copy(); o.data = ob.data.copy(); bpy.context.collection.objects.link(o); b = bmesh.new(); b.from_mesh(o.data); t = b.faces.layers.int["grp"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[t] != g[0]], context="FACES")
        bmesh.ops.triangulate(b, faces=b.faces[:]); b.to_mesh(o.data); b.free(); pieces.append(o)
        if k is not None:
            now = len(o.data.polygons); want = max(int(left * score[k] / tot), max(10 * g[3], min(max(32 * g[3], g[2] // 4), 800 if detail <= 1 else int(32 * detail * g[3]))) if k[1] == "small" else 500)   # (small parts, such as corks and laces, keep their shape)
            if now > want:
                bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; md = o.modifiers.new("d", "DECIMATE"); md.ratio = want / now; md.use_collapse_triangulate = True
                bpy.ops.object.modifier_move_to_index(modifier=md.name, index=0); bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in pieces:
        o.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    if len(pieces) > 1:
        bpy.ops.object.join()
    new = pieces[0]; new.data.attributes.remove(new.data.attributes["grp"]); old = ob.data; ob.data = new.data; bpy.data.objects.remove(new); bpy.data.meshes.remove(old); ob.data.name = ob.name
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.shade_smooth()
    own = corner_normals(ob.data, 50)
    dt = ob.modifiers.new("n", "DATA_TRANSFER"); dt.object = full; dt.use_loop_data = True; dt.data_types_loops = {"CUSTOM_NORMAL"}; dt.loop_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.modifier_move_to_index(modifier=dt.name, index=0); bpy.ops.object.modifier_apply(modifier=dt.name); bpy.data.objects.remove(full)
    # the nearest full-detail surface can be the layer below or an edge that faces another way (overlapping scales: pale speckles in the game): there the piece's own shading is used
    got = np.empty(len(own) * 3, np.float32); ob.data.corner_normals.foreach_get("vector", got); got = got.reshape(-1, 3); wrong = (got * own).sum(1) < 0.75; got[wrong] = own[wrong]; ob.data.normals_split_custom_set(got.tolist()); print(f"  Shading {ob.name}: {int(wrong.sum())} of {len(own)} corners had the normal of another surface; own used")
    after = by_material(ob)
    print(f"  Simplified {ob.name}: {start} -> {tris(ob.data)} triangles (budget {budget}); {nd} coins to octagons, {len(specks)} specks under a pixel dropped"); return before, after


def fit_textures():
    for im in bpy.data.images:
        w, h = im.size
        if not w or not h:
            continue
        s = min(1.0, (TEX_PIXELS / (w * h)) ** 0.5, TEX_SIDE / max(w, h))
        if s < 1:
            a, b = max(4, int(w * s) // 4 * 4), max(4, int(h * s) // 4 * 4); print(f"  Texture {im.name}: {w}x{h} -> {a}x{b}"); im.scale(a, b); im.pack()


# ---------------------------------------------------------------- body masks
def cloth_bvh(objs):
    """garment surface that really hides skin: big parts only, no coins, cords or fringes"""
    V, F = [], []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5); bm.faces.index_update(); mw = o.matrix_world
        for part in islands(bm):
            a = sum(f.calc_area() for f in part)
            if a < 0.0100:
                continue
            ix = {}
            for f in part:
                for v in f.verts:
                    if v not in ix:
                        ix[v] = len(V); V.append(mw @ v.co)
                F.append([ix[v] for v in f.verts])
        bm.free()
    return BVHTree.FromPolygons(V, F) if F else None


def bake_masks(body, slots, sex_ch, outfit, out_dir, save_png, fitted=0.022, inset=0.022, size=128):
    """hide only skin under cloth that lies on it (closer than `fitted`), and stop `inset` metres inside every garment edge: a mask pixel is
    1.4 cm of skin, and cloth moves. Loose sleeves and skirts hide nothing: the skin simply stays behind the cloth"""
    me = body.data; n = len(me.vertices); P = np.array([body.matrix_world @ v.co for v in me.vertices]); N = np.array([v.normal for v in me.vertices]); masks = {}; me.calc_loop_triangles(); uvs = me.uv_layers.active.data
    island = np.zeros((size, size), bool)
    for t in me.loop_triangles:
        _fill(island, [uvs[l].uv for l in t.loops], size)
    for sl, objs in sorted(slots.items()):
        path = f"{out_dir}/{sex_ch}_{outfit}_{sl}.png"; bv = cloth_bvh(objs)
        if bv is None:
            continue
        cov = np.array([bv.ray_cast(Vector(p - q * 0.003), Vector(q), fitted + 0.003)[0] is not None for p, q in zip(P, N)]); free = np.flatnonzero(~cov); kd = KDTree(len(free))
        for i in free:
            kd.insert(P[i], int(i))
        kd.balance(); m = cov.copy()
        for i in np.flatnonzero(cov):
            if kd.find(P[i])[2] < inset:
                m[i] = False
        if not m.any():
            print(f"  [mask] {sl}: nothing fits closely enough to hide skin; no mask"); continue
        g = np.zeros((size, size), bool)
        for t in me.loop_triangles:
            if m[t.vertices[0]] and m[t.vertices[1]] and m[t.vertices[2]]:
                _fill(g, [uvs[l].uv for l in t.loops], size)
        for _ in range(2):                                                 # bleed only into the empty space between UV islands
            q = np.pad(g, 1); g = g | ((q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]) & ~island)
        full = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in objs]; bare = np.zeros((size, size), bool)
        for t in me.loop_triangles:                                       # and never a pixel that also paints bare skin
            if m[t.vertices[0]] or m[t.vertices[1]] or m[t.vertices[2]]:
                continue
            c = sum((me.vertices[v].co for v in t.vertices), Vector()) / 3
            if all(b.ray_cast(c + t.normal * 0.0004, t.normal, 0.25)[0] is None for b in full):
                _fill(bare, [uvs[l].uv for l in t.loops], size)
                u = sum((uvs[l].uv for l in t.loops), Vector((0, 0))) / 3; i, j = int(np.floor(u.y * size - 0.5)), int(np.floor(u.x * size - 0.5))      # skin smaller than a pixel (fingers):
                bare[max(i, 0):i + 2, max(j, 0):j + 2] = True                                                                                           # the pixels it is drawn from
        q = np.pad(bare, 1); g &= ~(bare | q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:])
        save_png((g * 255).astype(np.uint8), path); masks[sl] = g; print(f"  [mask] {sl}: {int(m.sum())} of {int(cov.sum())} covered body points hidden")
    return masks


def _fill(grid, uv, size):
    a, b, c = [np.array((u.x * size - 0.5, u.y * size - 0.5)) for u in uv]; lo = np.maximum(np.floor(np.minimum.reduce([a, b, c])).astype(int), 0); hi = np.minimum(np.ceil(np.maximum.reduce([a, b, c])).astype(int), size - 1)
    if (lo > hi).any():
        return
    x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); e = [(q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]) for p, q in ((a, b), (b, c), (c, a))]
    t = np.minimum.reduce(e) >= -1e-6; u = np.maximum.reduce(e) <= 1e-6; grid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] |= t | u


def bare_hidden(body, objs, masks, size=128):
    """cm2 of skin that the masks hide although nothing is in front of it"""
    if not masks:
        return 0.0
    me = body.data; me.calc_loop_triangles(); uvs = me.uv_layers.active.data; g = np.maximum.reduce([m.astype(float) for m in masks.values()]); bv = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in objs]; bad = 0.0
    for t in me.loop_triangles:
        u = sum((uvs[l].uv for l in t.loops), Vector((0, 0))) / 3; x, y = u.x * size - 0.5, u.y * size - 0.5; i, j = int(np.floor(y)), int(np.floor(x)); fy, fx = y - i, x - j; s = lambda a, b: g[min(max(a, 0), size - 1), min(max(b, 0), size - 1)]
        if (s(i, j) * (1 - fx) + s(i, j + 1) * fx) * (1 - fy) + (s(i + 1, j) * (1 - fx) + s(i + 1, j + 1) * fx) * fy <= 0.45:
            continue
        c = sum((me.vertices[v].co for v in t.vertices), Vector()) / 3; n = t.normal
        if all(b.ray_cast(c + n * 0.0004, n, 0.25)[0] is None for b in bv):
            bad += t.area * 1e4
    return bad


# ---------------------------------------------------------------- hair and headpiece
def seat_on_hair(head_ob, H, HF, lift=0.004, most=0.035):
    """An open headpiece (circlet, tiara, veil) is made on a bald head: move its parts straight out from the middle of the head until they lie on
    the hair. Small parts move as one; cloth bends."""
    c = Vector((0, float((H[:, 1].min() + H[:, 1].max()) / 2), 1.79)); hv = BVHTree.FromPolygons([Vector(p) for p in H], HF); bm = bmesh.new(); bm.from_mesh(head_ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5); bm.faces.index_update(); moved = 0

    def need(p):
        d = p - c; r = d.length; d = d / max(r, 1e-6); h = hv.ray_cast(c + d * 0.40, -d, 0.40); return d, 0.0 if h[0] is None else min(max((h[0] - c).length + lift - r, 0.0), most)
    for part in islands(bm):
        vs = list({v for f in part for v in f.verts}); e, _a, _q = extents(np.array([v.co for v in vs]))
        if e[0] < 0.05:
            q = sum((v.co for v in vs), Vector()) / len(vs); d, s = need(q)
            for v in vs:
                v.co += d * s
            moved += s > 0
        else:
            S = {v: need(v.co) for v in vs}; a = {v: S[v][1] for v in vs}
            for _ in range(12):
                a = {v: max(S[v][1] * 0.6, 0.5 * a[v] + 0.5 * sum(a.get(w.other_vert(v), a[v]) for w in v.link_edges) / max(len(v.link_edges), 1)) for v in vs}
            for v in vs:
                v.co += S[v][0] * a[v]
            moved += 1
    bm.to_mesh(head_ob.data); bm.free(); print(f"  [hair] seated {moved} parts of the headpiece on the hair")


def tuck_hair(P, head_V, head_F, gap=0.013, most=0.14):
    """hair points that lie outside the headpiece go just inside it"""
    c = Vector((0, float((P[:, 1].min() + P[:, 1].max()) / 2), 1.79)); bv = BVHTree.FromPolygons([Vector(p) for p in head_V], head_F); n = 0; Q = P.copy()
    for i, p in enumerate(P):
        d = Vector(p) - c; r = d.length; d = d / max(r, 1e-6); h = bv.ray_cast(c, d, r + gap)
        if h[0] is not None:
            s = (h[0] - c).length - gap
            if r - most < s < r:
                Q[i] = np.array(c + d * s); n += 1
    return Q, n


# ---------------------------------------------------------------- check
def verdict(rows, bare, total_budget_ok=True):
    """rows: {piece: (before, after)} by material. Fails an install that lost a part or hides bare skin"""
    bad = []
    for piece, (b, a) in rows.items():
        for m, (t0, s0) in b.items():
            t1, s1 = a.get(m, (0, 0.0)); keep = s1 / max(s0, 1e-9); floor = 0.30 if t0 and m.lower().find("trim") >= 0 else 0.80
            print(f"  [check] {piece:18s} {m:18s} {t0:6d} -> {t1:5d} triangles, {100 * keep:.0f}% of its surface kept")
            if keep < floor:
                bad.append(f"{piece}: {m} kept only {100 * keep:.0f}%")
    print(f"  [check] bare skin hidden by the masks: {bare:.0f} cm2 (limit 10)")
    if bare > 10:
        bad.append(f"masks hide {bare:.0f} cm2 of bare skin")
    print("INSTALL CHECK PASS" if not bad else "INSTALL CHECK FAIL " + "; ".join(bad)); return not bad
