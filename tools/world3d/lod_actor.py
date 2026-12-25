"""A townsperson for a crowd: the body, clothes and hair of one look (data/looks.json "sheets") as one mesh with one set of pictures.

  godot --headless --path . --script res://tools/world3d/look_parts.gd -- --look=m_blacksmith --out=/tmp/m_blacksmith.json
  tools/world3d/cloud/blender --python tools/world3d/lod_actor.py -- /tmp/m_blacksmith.json     (on the PC: blender -b --python ...)

Writes assets/world3d/crowd/<look>.glb (meshes "near", 9,000 to 14,000 triangles, and "far", 2,500, on the 28 bones that everybody has) and
<look>_col.webp (colour as ActorRig would dye it; alpha says what it is: 1 skin, 0.5 hair, 0.02 clothes: skin and hair get their
colour per person in the shader), _nrm.webp, _orm.webp (these two half as large). It only reads the owner's models.
"""
import json, math, os, sys, time
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'assets', 'world3d', 'crowd')
NEAR, RICH, FAR, SIZE = 9000, 14000, 2500, 1024  # (RICH: a noble with fur, chains and slashed sleeves falls apart at 9,000)
SAMPLES = 2500000  # points on the owner's models from which the pictures are taken
# How finely a part is kept, against its size: people look at faces and hands
FINE = {'body_head': 5.0, 'body_hands': 2.0, 'hair': 2.5}
LOOKED_AT = {'body_head': 1.9, 'hair': 1.3, 'body_hands': 1.3}  # and how large on the picture
CRUMB = 0.0006  # square units
ZONE = {'skin': 1.0, 'hair': 0.5, 'cloth': 0.02}
T0 = time.time()


def say(*a):
    print('LOD %5.1f s' % (time.time() - T0), *a, flush=True)


def fine_of(table, p):
    return table.get(p['node'], table.get(p['zone'], 1.0))


def only(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


def load(look):
    """The parts as Blender objects in world space, all bound to one armature."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    files, arm, out = {}, None, []
    for p in look['parts']:
        if p['glb'] not in files:
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, p['glb']))
            files[p['glb']] = [o for o in bpy.data.objects if o not in before]
        o = next(o for o in files[p['glb']] if o.type == 'MESH' and (o.name.replace('.', '_') == p['node'] or o.name.replace('.', '_').startswith(p['node'])
                 or (p['zone'] == 'hair')))
        a = next(x for x in files[p['glb']] if x.type == 'ARMATURE')
        if arm is None:
            arm = a
        used = {g.group for v in o.data.vertices for g in v.groups if g.weight > 0.01}  # (hair has the arms of another pose: nothing hangs on them)
        used = {g.name for g in o.vertex_groups if g.index in used}
        for b in arm.data.bones:
            if b.name not in used:
                continue
            q = a.data.bones[b.name]
            far = (arm.matrix_world @ b.head_local - a.matrix_world @ q.head_local).length
            assert far < 0.002, 'the bone %s of %s is %.3f away' % (b.name, p['glb'], far)
        o.data = o.data.copy()
        out.append((o, p))
    keep = {arm} | {o for o, _ in out}
    for o, _ in out:
        m = o.matrix_world.copy()
        for mod in list(o.modifiers):
            o.modifiers.remove(mod)
        o.parent = None
        o.matrix_world = m
    for o in list(bpy.data.objects):
        if o not in keep:
            bpy.data.objects.remove(o)
    for o, _ in out:
        only(o)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return arm, out


def picture(path):
    im = bpy.data.images.load(os.path.join(ROOT, path))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def cut_hidden(parts, masks):
    """Skin under close clothes goes as in the game, and whatever no eye can reach from outside."""
    hide = None
    for m in masks:
        a = picture(m)[:, :, 0]
        hide = a if hide is None else np.maximum(hide, a)
    trees, bms = [], []
    for o, p in parts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        if p['zone'] == 'skin' and hide is not None:
            uv = bm.loops.layers.uv.active
            h, w = hide.shape
            gone = [f for f in bm.faces if all(hide[int(l[uv].uv.y % 1 * h) % h, int(l[uv].uv.x % 1 * w) % w] > 0.45 for l in f.loops)]
            bmesh.ops.delete(bm, geom=gone, context='FACES')
        bms.append(bm)
        trees.append(BVHTree.FromBMesh(bm))
    ways = []
    for i in range(64):
        z = 1 - 1.3 * (i + 0.5) / 64  # (the game looks down on people)
        r, t = math.sqrt(1 - z * z), i * 2.399963
        ways.append(Vector((r * math.cos(t), r * math.sin(t), z)))
    left = []
    for (o, p), bm in zip(parts, bms):
        gone = []
        for f in bm.faces:
            c = f.calc_center_median()
            for w in ways:
                if abs(w.dot(f.normal)) > 0.05 and not any(t.ray_cast(c + w * 0.002, w, 3.0)[0] for t in trees):
                    break
            else:
                gone.append(f)
        gone = set(gone)
        for _ in range(2):  # two more rows at the edge, or the light copy shows gaps between cloak, coat and shirt
            edge = {f for f in gone if any(g not in gone for e in f.edges for g in e.link_faces)}
            gone -= edge
        gone = list(gone)
        all_ = len(bm.faces)
        bmesh.ops.delete(bm, geom=gone, context='FACES')
        bm.to_mesh(o.data)
        if bm.faces:
            left.append((o, p))
        say('%-26s %6d faces, %6d seen' % (p['node'], all_, len(bm.faces)))
    return left


def no_crumbs(o, least):
    """Studs, stitches and buckles that lie loose and are smaller than `least` square units go: from the game's view they only glitter."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    seen, gone = set(), []
    for f in bm.faces:
        if f in seen:
            continue
        seen.add(f)
        todo, piece = [f], []
        while todo:
            g = todo.pop()
            piece.append(g)
            for v in g.verts:
                for h in v.link_faces:
                    if h not in seen:
                        seen.add(h)
                        todo.append(h)
        if sum(g.calc_area() for g in piece) < least:
            gone += piece
    if gone:
        bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(o.data)
    bm.free()


def lower(parts, total, name):
    """Copies of the parts with `total` triangles together."""
    size = [sum(f.area for f in o.data.polygons) ** 0.8 * fine_of(FINE, p) for o, p in parts]
    out = []
    for (o, p), s in zip(parts, size):
        c = o.copy()
        c.data = o.data.copy()
        c.name = name + '_' + p['node']
        bpy.context.scene.collection.objects.link(c)
        only(c)
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)  # (split along the old pictures' seams: they would tear open)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(c.data)
        if p['zone'] == 'cloth':
            no_crumbs(c, CRUMB)
        c.data.normals_split_custom_set_from_vertices([v.normal for v in c.data.vertices])
        want = max(40.0, total * s / sum(size))
        m = c.modifiers.new('less', 'DECIMATE')
        m.ratio = min(1.0, want / max(1, len(c.data.polygons)))
        bpy.ops.object.modifier_apply(modifier='less')
        out.append((c, p))
    say(name, sum(len(c.data.polygons) for c, _ in out), 'triangles')
    return out


def fields(sizes, x, y, w, h):
    """Shares a box out among [(size, key)]: {key: (x, y, w, h)}, none of them long and thin."""
    if len(sizes) == 1:
        return {sizes[0][1]: (x, y, w, h)}
    whole, half, i = sum(a for a, _ in sizes), 0.0, 0
    while i < len(sizes) - 1 and (i == 0 or half + sizes[i][0] / 2 < whole / 2):
        half += sizes[i][0]
        i += 1
    q = half / whole
    if w >= h:
        return {**fields(sizes[:i], x, y, w * q, h), **fields(sizes[i:], x + w * q, y, w * (1 - q), h)}
    return {**fields(sizes[:i], x, y, w, h * q), **fields(sizes[i:], x, y + h * q, w, h * (1 - q))}


def lay_out(low):
    """One new layout for all: every part in a field of its own with a wide edge, so that hair never bleeds into leather in the small
    copies of the picture; faces larger."""
    for c, p in low:
        while c.data.uv_layers:
            c.data.uv_layers.remove(c.data.uv_layers[0])
        c.data.uv_layers.new(name='UVMap')
        c.data.materials.clear()
    sizes = sorted(((sum(f.area for f in c.data.polygons) * fine_of(LOOKED_AT, p) ** 2, i) for i, (c, p) in enumerate(low)), reverse=True)
    least = sum(a for a, _ in sizes) * 0.004
    field = fields([(max(a, least), i) for a, i in sizes], 0.0, 0.0, 1.0, 1.0)
    edge = 6.0 / SIZE
    for i, (c, p) in enumerate(low):
        x, y, w, h = field[i]
        w, h, x, y = w - 2 * edge, h - 2 * edge, x + edge, y + edge
        only(c)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(84), island_margin=0.0, area_weight=0.3)
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode='OBJECT')
        d = c.data.uv_layers[0].data
        a = np.empty(len(d) * 2, np.float32)
        d.foreach_get('uv', a)
        a = a.reshape(-1, 2) * (h / max(w, h), w / max(w, h))  # (packed as a square, then drawn out to the field)
        d.foreach_set('uv', a.ravel())
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method='FRACTION', margin=min(2.5 / SIZE / min(w, h), 0.03), shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
        d = c.data.uv_layers[0].data
        d.foreach_get('uv', a := np.empty(len(d) * 2, np.float32))
        d.foreach_set('uv', (np.clip(a.reshape(-1, 2), 0, 1) * (w, h) + (x, y)).astype(np.float32).ravel())
    say('laid out')


def pic_of(mat, socket):
    """The picture behind a socket of an imported material as an array (h, w, 4), or None."""
    bs = next(x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    n = bs.inputs[socket].links[0].from_node if bs.inputs[socket].links else None
    while n is not None and n.type != 'TEX_IMAGE':
        n = next((s.links[0].from_node for s in ([n.inputs['Color']] if n.type == 'NORMAL_MAP' else n.inputs) if s.links), None)
    if n is None:
        return None
    w, h = n.image.size
    if n.image.name not in PICS:
        a = np.empty(w * h * 4, np.float32)
        n.image.pixels.foreach_get(a)
        PICS[n.image.name] = a.reshape(h, w, 4)
    return PICS[n.image.name]


PICS = {}


def corners(me):
    """Per triangle corner: place, normal, layout, tangent, its sign; and per triangle its material."""
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')  # (hair in one colour has none)
    me.calc_loop_triangles()
    me.calc_tangents(uvmap=me.uv_layers.active.name)
    n, m = len(me.loop_triangles), len(me.loops)
    lo, ve, mat = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32), np.empty(n, np.int32)
    me.loop_triangles.foreach_get('loops', lo)
    me.loop_triangles.foreach_get('vertices', ve)
    me.loop_triangles.foreach_get('material_index', mat)
    co, no, ta, si, uv = np.empty(len(me.vertices) * 3, np.float32), np.empty(m * 3, np.float32), np.empty(m * 3, np.float32), np.empty(m, np.float32), np.empty(m * 2, np.float32)
    me.vertices.foreach_get('co', co)
    me.loops.foreach_get('normal', no)
    me.loops.foreach_get('tangent', ta)
    me.loops.foreach_get('bitangent_sign', si)
    me.uv_layers.active.data.foreach_get('uv', uv)
    return (co.reshape(-1, 3)[ve].reshape(n, 3, 3), no.reshape(-1, 3)[lo].reshape(n, 3, 3), uv.reshape(-1, 2)[lo].reshape(n, 3, 2),
            ta.reshape(-1, 3)[lo].reshape(n, 3, 3), si[lo].reshape(n, 3)[:, 0], mat)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def look_up(pic, uv):
    h, w = pic.shape[:2]
    return pic[(uv[:, 1] % 1 * h).astype(int) % h, (uv[:, 0] % 1 * w).astype(int) % w, :3]


def bake(high, low):
    """Colour (linear), occlusion-roughness-metal, normal, and which part every pixel belongs to. Every pixel takes after the nearest place
    of the same part that faces the same way (rays, as Blender bakes, hit the next fold or the lining and left blotches)."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(5)
    n = SIZE
    res = {'col': np.zeros((n, n, 3), np.float32), 'orm': np.zeros((n, n, 3), np.float32), 'nrm': np.zeros((n, n, 3), np.float32)}
    parts = np.zeros((n, n), np.int16)
    areas = [sum(f.area for f in h.data.polygons) for h, _ in high]
    for i, ((h, p), (c, _)) in enumerate(zip(high, low)):
        # points all over the owner's model
        co, no, uv, ta, si, mat = corners(h.data)
        area = np.linalg.norm(np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0]), axis=1) + 1e-12
        many = int(SAMPLES * fine_of(LOOKED_AT, p) * areas[i] / sum(areas)) + 20000
        t = rng.choice(len(co), many, p=area / area.sum())
        b = rng.random((many, 2))
        b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b)
        b = np.concatenate([1 - b.sum(1, keepdims=True), b], 1).astype(np.float32)[:, :, None]
        at, nn, uu, tt = (co[t] * b).sum(1), unit((no[t] * b).sum(1)), (uv[t] * b).sum(1), unit((ta[t] * b).sum(1))
        col, orm, nrm = np.full((many, 3), 0.55, np.float32), np.tile(np.float32([1.0, 0.55, 0.25]), (many, 1)), nn.copy()
        for k, slot in enumerate(h.material_slots):
            q = mat[t] == k
            a = pic_of(slot.material, 'Base Color')
            if a is not None:
                x = look_up(a, uu[q])
                col[q] = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
            a = pic_of(slot.material, 'Roughness')
            if a is not None:
                orm[q] = look_up(a, uu[q])
            a = pic_of(slot.material, 'Normal')
            if a is not None:
                x = look_up(a, uu[q]) * 2 - 1
                bi = np.cross(nn[q], tt[q]) * si[t][q][:, None]
                nrm[q] = unit(tt[q] * x[:, :1] + bi * x[:, 1:2] + nn[q] * x[:, 2:])
        TURN = 0.012  # facing the other way counts as 2.4 cm further away
        tree = cKDTree(np.concatenate([at, nn * TURN], 1))
        # the pixels of the light copy
        co, no, uv, ta, si, _ = corners(c.data)
        px = uv * n - 0.5
        where, tri, bar = [], [], []
        for f in range(len(px)):
            (x0, y0), (x1, y1), (x2, y2) = px[f].astype(float)
            d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(d) < 1e-9:
                continue
            X, Y = np.meshgrid(np.arange(max(0, int(min(x0, x1, x2))), min(n - 1, int(max(x0, x1, x2)) + 1) + 1), np.arange(max(0, int(min(y0, y1, y2))), min(n - 1, int(max(y0, y1, y2)) + 1) + 1))
            u = ((X - x0) * (y2 - y0) - (x2 - x0) * (Y - y0)) / d
            v = ((x1 - x0) * (Y - y0) - (X - x0) * (y1 - y0)) / d
            ok = (u >= -0.02) & (v >= -0.02) & (u + v <= 1.02)
            where.append(np.stack([Y[ok], X[ok]], 1))
            tri.append(np.full(ok.sum(), f))
            bar.append(np.stack([1 - u[ok] - v[ok], u[ok], v[ok]], 1))
        where, tri, bar = np.concatenate(where), np.concatenate(tri), np.concatenate(bar).astype(np.float32)[:, :, None]
        at, nn, tt = (co[tri] * bar).sum(1), unit((no[tri] * bar).sum(1)), unit((ta[tri] * bar).sum(1))
        _, near = tree.query(np.concatenate([at, nn * TURN], 1), k=4, workers=2)
        y, x = where.T
        res['col'][y, x], res['orm'][y, x] = col[near].mean(1), orm[near].mean(1)
        w = unit(nrm[near].mean(1))
        bi = np.cross(nn, tt) * si[tri][:, None]
        w = np.stack([(w * tt).sum(1), (w * bi).sum(1), np.maximum((w * nn).sum(1), 0.2)], 1)
        res['nrm'][y, x] = unit(w) * 0.5 + 0.5
        parts[y, x] = i + 1
        say('taken', p['node'], len(where), 'pixels')
    return res, parts


def dye(col, orm, parts, look):
    """The colours of clothes as actor_lit.gdshader makes them, once and for all. Skin and hair stay as painted: dyed per person."""
    luma = np.array([0.299, 0.587, 0.114], np.float32)
    step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    for i, (_, p) in enumerate(look):
        if p['zone'] != 'cloth':
            continue
        q, at = p['params'], parts == i + 1
        c, metal = col[at], orm[at][:, 2]
        lift = q.get('metal_lift', 1.0)
        if lift < 0.999:
            l0 = np.maximum(c @ luma, 0.0005)
            c = np.minimum(c * (1 + (l0 ** (lift - 1) - 1) * step(0.15, 0.55, metal))[:, None], 1)
        metal = metal * q.get('metal_amount', 1.0)
        mix = q.get('tint_mix', 0.0)
        if mix > 0.001:
            t = np.array(q['tint_color'], np.float32)
            t = np.where(t <= 0.04045, t / 12.92, ((t + 0.055) / 1.055) ** 2.4)
            sat = (c.max(1) - c.min(1)) / np.maximum(c.max(1), 0.001)
            l = c @ luma
            mask = np.clip(np.maximum(1 - step(0.16, 0.38, sat), step(0.15, 0.65, metal) * 0.9), 0, 1) if q.get('selective_metal') else np.ones(len(c))
            dyed = t[None] * (l ** q.get('tint_contrast', 1.0) * q.get('tint_gain', 1.65))[:, None]
            if q.get('selective_metal'):
                dyed = dyed + (t * 0.65 + 0.35)[None] * (l ** 2.4 * 0.35 * step(0.15, 0.7, metal))[:, None]
            c = c + (np.clip(dyed, 0, 1) - c) * (mix * mask)[:, None]
        col[at] = c
        o = orm[at]
        o[:, 2] = metal
        orm[at] = o


def spread(a, there, times=200):
    """Colours grow over the edge of their islands, or the smaller copies of the picture show the gaps."""
    a, there = a.copy(), there.copy()
    for _ in range(times):
        if there.all():
            break
        s, n = np.zeros_like(a), np.zeros(there.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            t = np.roll(there, (dy, dx), (0, 1))
            s += np.roll(a, (dy, dx), (0, 1)) * t[..., None]
            n += t
        new = ~there & (n > 0)
        a[new] = s[new] / n[new][:, None]
        there |= new
    return a


def smaller(a, there, by=1):
    """Spread over the edges of the islands; `by` = 2: half as large."""
    a = spread(a, there, 24)
    return a if by == 1 else a.reshape(SIZE // by, by, SIZE // by, by, -1).mean((1, 3))


def save(name, a, quality):
    from PIL import Image
    Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + '.webp'), quality=quality, method=6, exact=True)


def main():
    look = json.load(open(sys.argv[sys.argv.index('--') + 1]))
    id_ = look['look']
    os.makedirs(OUT, exist_ok=True)
    arm, high = load(look)
    say('loaded', len(high), 'parts')
    high = cut_hidden(high, look['masks'])
    seen = sum(len(o.data.polygons) for o, _ in high)
    low = lower(high, min(RICH, max(NEAR, seen * 0.18)), 'near')
    lay_out(low)
    res, parts = bake(high, low)
    if look['body_sheets']:
        say('NOTE: body sheets', look['body_sheets'], 'are not used')
    there = parts > 0
    dye(res['col'], res['orm'], parts, high)
    zone = np.zeros(parts.shape + (1,), np.float32)
    for i, (_, p) in enumerate(high):
        zone[parts == i + 1] = ZONE[p['zone']]
    col = smaller(res['col'], there)
    col = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - 0.055)
    save(id_ + '_col', np.concatenate([col, smaller(zone, there)], -1), 92)
    nrm = smaller(res['nrm'], there, 2) * 2 - 1
    nrm[(nrm ** 2).sum(-1) < 0.1] = (0, 0, 1)
    save(id_ + '_nrm', nrm / np.linalg.norm(nrm, axis=-1, keepdims=True) * 0.5 + 0.5, 92)
    save(id_ + '_orm', smaller(res['orm'], there, 2), 90)
    # the meshes: one object each, bound to the bones
    done = []
    for name, total in (('near', None), ('far', FAR)):
        obs = [c for c, _ in low] if total is None else []
        if total is not None:
            c = done[0].copy()
            c.data = done[0].data.copy()
            bpy.context.scene.collection.objects.link(c)
            only(c)
            no_crumbs(c, CRUMB * 3)
            m = c.modifiers.new('less', 'DECIMATE')
            m.ratio = total / len(c.data.polygons)
            bpy.ops.object.modifier_move_to_index(modifier='less', index=0)
            bpy.ops.object.modifier_apply(modifier='less')
            obs = [c]
        only(*obs)
        if len(obs) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = o.data.name = name
        o.data.materials.clear()
        o.data.shade_smooth()
        if total is None:
            bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
            bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
            o.modifiers.new('bones', 'ARMATURE').object = arm
            o.parent = arm
            o.matrix_parent_inverse = arm.matrix_world.inverted()
        done.append(o)
        say(name, len(o.data.polygons), 'triangles')
    for h, _ in high:
        bpy.data.objects.remove(h)
    only(arm, *done)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, id_ + '.glb'), use_selection=True, export_animations=False, export_materials='NONE', export_tangents=True,
                              export_yup=True, export_influence_nb=4)
    say('DONE', id_, '%d KB' % (os.path.getsize(os.path.join(OUT, id_ + '.glb')) // 1024))


main()
