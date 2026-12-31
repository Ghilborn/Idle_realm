"""The villa on its terrace: pale limestone below, white plaster between dark timbers above, blue slates; a balustraded terrace towards the street
(S3-17; the recipe is GUIDE.md 7).

One bright place: the brass chandelier over a long table laid for ten. Emerald walls over ivory panels, a polished walnut floor, wine-red cloth.
Outside: lanterns on the piers of the steps, tall arched windows, red roses.
Front plan, 13 x 11, the street is below. Furniture along a wall stands in the wall's own row.

      0 1 2 3 4 5 6 7 8 9 0 1 2          UPSTAIRS   0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S S . d d d . l b F F h                     s s s . . w B n . B n w .    s the stair's opening   B bed   n night table with its lamp
  1   S . . . . . . . . . F F .                     s . . . . . B . . B . . .    w wardrobe   c chair, armchair   k books
  2   S . . . . . . . . h . . .                     s . . t . . . . . . . . .    t the reader's table and chair   K chest
  3   . . . c c . c c . h . t .                     . . . c . K . . c K . . c
  4   e . c T T T T T c . o t .                     k . . . . . . . . . . . .
  5   e . . c c . c c . . . . .                     k . . . . - / - - - / - -    the bedrooms' wall (it stands on the line), / their doors
  6   k . . . . . . . . . . . .                     k . . . . . . . . . . . .
  7   # # # # # # D # # # # # #                     # # # # #[u u u]# # # # #    u the seat in the bay over the door
  8   . . p . . . . . . . . . .      S stair   d sideboard   l floor light   b casks   F kitchen fire   h shelves   t kitchen table
  9   . . . . . . . . . o O o .      T the long table, c its chairs   e settle   k books   D house door   p bench   O garden table, o its chairs
 10   # # # # # # D # # # # # #      the balustrade, D the steps down to the street

THE HEIGHT. A set has one floor height in the game (SetNode.raised), so terrace, steps' top and rooms share h = 0 here, and the street lies at -RISE.
The json says "raised": RISE, and "steps" how high feet stand on the way up.
UNFINISHED: this script is version 6 (better furniture), looked at only as a quick picture. The baked files and the json in the repo are version 5,
whose script is this file as it was two commits earlier (git log on this file, "walks up its steps"). See docs/plans/world_rebuild/handover/2026-12-27/villa_and_house_shapes.md.

Much is the garden tavern's (stones, arches, shutters, leaves, roses, the --clean after a bake): it is read from that script, see tavern_() below.
Made with build_set.py villa_terrace --plan=front --bake --data, then this script with --clean, then Godot's import.
A sample: the back plan waits for the owner's yes.
"""
import math, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
import numpy as np
from setkit import core as core_  # noqa: E402
f, c, o = furniture, clutter, outside


def tavern_():
    """The garden tavern's own words, without its last lines (they would build the tavern)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tavern_garden.py')
    text = open(path, encoding='utf-8').read().split("\nif '--clean' in sys.argv")[0]
    text = text.replace("'tavern_garden'", "'villa_terrace'").replace("'tavern_garden_'", "'villa_terrace_'")  # (for clean(): whose light it mends)
    text = text.replace('BLUE.tinted(.24, .44, .80)', 'BLUE.tinted(.40, .07, .10)')  # (the straps of its shutters)
    m = types.ModuleType('garden')
    m.__file__ = path
    exec(compile(text, path, 'exec'), m.__dict__)
    return m


G = tavern_()
CLEAN = {0: ((.359, .406), (.594, .609), (.625, .719), (.688, .156), (.266, .25)), 23: ((0, 0), (0, .109), (0, .594), (.031, .219), (.109, .109), (.312, .078), (.562, .266)),
         25: ((.094, 0), (.422, .141), (.875, 0))}  # corners of clear squares in the pictures of plaster, mortar and marble


def clear(verts, faces, uvs, mat, smooth=False, twin='', plain=core_.add):
    """add() of the kit; but plaster, stone and paint come from the parts of their pictures that have no stains and no cracks: this house is well kept."""
    one = mat[0] if isinstance(mat, (list, np.ndarray)) else mat
    if one.get('layer') in CLEAN and len(uvs):
        q, w = np.array(uvs, float), .20 if one['layer'] != 25 else .11
        x, y = R.choice(CLEAN[one['layer']])
        for i, at in ((0, x), (1, y)):
            t = q[:, i] - q[:, i].min()
            t = t if t.max() <= w else w - np.abs(t % (2 * w) - w)  # (to and fro in the square)
            q[:, i] = at + .008 + t
        uvs = [tuple(v) for v in q]
    plain(verts, faces, uvs, mat, smooth, twin)


import setkit.build as build_  # noqa: E402
core_plain = core_.add
core_.add = build_.add = G.add = add = clear
W, D, H = 13, 11, 3.0        # H: a storey
HD = 8.0                     # the house's front wall; the terrace lies before it
RISE = .56                   # the terrace over the street: four steps
F = .30
MX = 6.5                     # the middle of the steps, the door and the bay
JET = .26                    # the upper storey stands out so far
EAVE, RIDGE = (5.52, HD + JET + .46), (9.75, 3.85)      # (h, z) of the big slope
BAY = (4.62, 8.38, 9.28)     # the bay over the door: from x to x, its face
BE, BR = 5.62, 8.12          # its eaves and its ridge
TX, TZ = 5.5, 4.5            # the long table's middle

LIME = M.plaster.tinted(.66, .68, .69)       # the villa's limestone, cooler than the tavern's
JOINT = M.plaster.tinted(.46, .44, .42)
WHITE = M.plaster.tinted(.92, .93, .94)
WINE = M.mortar.tinted(.62, .12, .16)
DARK = M.beam.tinted(.44, .36, .32)          # walnut timbers
WALNUT = M.table.tinted(.56, .42, .34)
IVORY = M.marble.tinted(1.0, .93, .78)       # (paint: the clear parts of the marble's picture)
GREEN = M.mortar.tinted(.12, .72, .50)      # the walls of the hall
GOLD = M.brass.tinted(1, .84, .48)
LINEN = M.marble.tinted(1, .98, .93)
PORCELAIN = M.marble.tinted(1, 1, 1)
VELVET = M.cloth.tinted(.62, .10, .14)
SLATES = [M.mortar.tinted(*t) for t in ((.17, .27, .52), (.21, .32, .58), (.15, .24, .45), (.24, .36, .62), (.21, .26, .50), (.13, .21, .40), (.27, .38, .60))]
LEAD = M.mortar.tinted(.50, .54, .62)
CHAND = (1.0, .60, .25)                      # the chandelier's light: more gold than the taverns' fires
G.LIME, G.JOINT, G.CREAM, G.BLUE, G.GREY = LIME, JOINT, WHITE, WINE, M.oak.tinted(.50, .44, .42)
shade, unit_, at5 = G.shade, G.unit_, G.at5
lime = lambda k=1.0: shade(LIME, k * .88, k * 1.10)
TO_CAM = np.array((.6124, .5, .6124))


def face(q, mat, out, uv=None):
    """A flat face that looks the way `out` points, however its corners were given."""
    q = [np.array(p, float) for p in q]
    n = sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1))
    if n @ np.array(out, float) < 0:
        q = q[::-1]
    flat(q, mat)


def put_(ax, at):
    """(along the wall, height, out of it) -> the place. 'z': a wall that looks south; 'x': one that looks east."""
    return (lambda u, y, d=0.0: (u, y, at + d)) if ax == 'z' else (lambda u, y, d=0.0: (at + d, y, u))


def bar(ax, at, u0, y0, u1, y1, d, mat, base=-.02):
    """A straight board on a wall, d thick. Where it is wide enough its seen edges are planed off: one piece of stored light in place of three."""
    put = put_(ax, at)
    foot = max(base, 0)
    k = (d - foot) * .48
    if min(u1 - u0, y1 - y0) < .03 and d < .07:  # (a glazing bar: nobody sees more of it than its face)
        return sheet([put(u0, y0, d), put(u1, y0, d), put(u1, y1, d), put(u0, y1, d)], [[0, 1, 2, 3]], mat, u1 - u0 > y1 - y0)
    if k > .42 * min(u1 - u0, y1 - y0):
        p, q = put(u0, y0, base), put(u1, y1, d)
        box(*[min(m, n) for m, n in zip(p, q)], *[max(m, n) for m, n in zip(p, q)], mat)
        return
    sheet([put(u0, y0, d), put(u1 - k, y0, d), put(u1 - k, y1 - k, d), put(u0, y1 - k, d), put(u1, y0, foot), put(u1, y1, foot), put(u0, y1, foot)], [[0, 1, 2, 3], [1, 4, 5, 2], [3, 2, 5, 6]], mat, u1 - u0 > y1 - y0)


def sheet(v, fs, mat, along=True):
    """Faces that belong together, the first of them looks at us; the grain runs along the first edge or up it."""
    v = np.array(v, float)
    a, b, c_ = v[fs[0][0]], v[fs[0][1]], v[fs[0][-1]]
    n = np.cross(b - a, c_ - a)
    r = unit_(b - a)
    t = unit_(np.cross(n, r))
    if n @ TO_CAM < 0:
        fs = [g[::-1] for g in fs]
    sp = getattr(mat, 'span', 2.0)
    ou, ov = R.random(), R.random()
    uv = [((q - a) @ r / sp + ou, (q - a) @ t / sp + ov) for q in v]
    uv = uv if along else [(y, x) for x, y in uv]
    add(v, fs, [uv[i] for g in fs for i in g], G.solid_(mat))


def hewn(p, q, w=.2, h=.2, mat=None, sag=.012, segs=None, up=None, chamfer=None):
    """beam() of the kit; but a timber that lies in a wall is only what one sees of it, its face and its two sloping edges."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    ax = 'x' if abs(d[0]) < .02 and p[0] > 8 and not abs(d[2]) < .02 > abs(d[1]) else 'z' if abs(d[2]) < .02 else ''
    if ax == 'x' and up is not None and tuple(up) == (0, 0, 1):
        ax = 'z'
    if not ax:
        return beam(p, q, w, h, mat, sag=sag, segs=segs, **({'up': up} if up else {}))
    out = np.array((1, 0, 0) if ax == 'x' else (0, 0, 1), float)
    wide, deep = (w, h) if up else (h, w)
    x = unit_(d)
    side = np.cross(out, x)
    n = segs or max(1, min(3, round(np.linalg.norm(d) / 1.6)))
    front, k = deep / 2, min(.034, wide * .28)
    v = []
    for i in range(n + 1):
        t = i / n
        m = p + d * t - np.array((0, 1, 0)) * sag * np.linalg.norm(d) / 2 * math.sin(math.pi * t) + side * (R.uniform(-.006, .006) if 0 < i < n else 0)
        f_ = 1 + (R.uniform(-.05, .05) if n > 1 else 0)
        v += [m - side * wide / 2 * f_ - out * .03, m - side * (wide / 2 * f_ - k) + out * front, m + side * (wide / 2 * f_ - k) + out * front, m + side * wide / 2 * f_ - out * .03]
    fs, uv, L, sp = [], [], np.linalg.norm(d), mat.span
    ou, ov = R.random(), R.random()
    for i in range(n):
        for j, (y0, y1) in enumerate(((-.07, 0), (0, wide), (wide, wide + .07))):
            fs.append([i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1])
            uv += [(i / n * L / sp + ou, y0 / sp + ov), ((i + 1) / n * L / sp + ou, y0 / sp + ov), ((i + 1) / n * L / sp + ou, y1 / sp + ov), (i / n * L / sp + ou, y1 / sp + ov)]
    add(v, fs, uv, G.solid_(mat))


def framed(ax, at, a, b, h0, h1, posts, wall, wood, post=.17, holes=(), thick=.16, proud=.05):
    """timber_wall() of the kit with hewn() for its timbers."""
    plaster(ax, at, a, b, h0, h1, wall, holes=holes)
    d = at + proud - thick / 2 + .02
    put = (lambda u, y: (u, y, d)) if ax == 'z' else (lambda u, y: (d, y, u))
    up = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    for u in posts:
        hewn(put(u, h0), put(u, h1), post, thick, wood, sag=0, up=up)
    hewn(put(a, h0 + .09), put(b, h0 + .09), thick, .18, wood, sag=0)
    hewn(put(a, h1 - .1), put(b, h1 - .1), thick + .06, .22, wood, sag=0)


# ---- what others made: the owner's models and the finished pieces --------------------------------------------------------------
from setkit import models as models_  # noqa: E402
models_.LESS.update(goblet=.5, flowers=.6, wine=.6, lantern_wall=.6)
from setkit.core import material  # noqa: E402


SPENT = {}


def seen(w, fs, what):
    """Which faces of a piece the camera can see at all. It never turns (setkit/core.py, trim_unseen), so what a piece hides of itself is hidden for good:
    left out, two finely made things cost what one did. Asked at seven places of every face, so that nothing opens."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree, cam, out = BVHTree.FromPolygons([tuple(q) for q in w.tolist()], [list(map(int, g)) for g in fs]), Vector(TO_CAM.tolist()), []
    for g in fs:
        q = w[g]
        n = unit_(np.cross(q[1] - q[0], q[2] - q[0]))
        if n @ TO_CAM < -.03:
            out.append(False)
            continue
        mid = q.mean(0)
        spots = [mid] + [mid + (a - mid) * .9 for a in q] + [mid + ((a + b) / 2 - mid) * .85 for a, b in zip(q, np.roll(q, -1, 0))]
        out.append(any(tree.ray_cast(Vector((s + n * .0015 + TO_CAM * .001).tolist()), cam)[0] is None for s in spots))
    SPENT[what] = SPENT.get(what, 0) + sum(len(g) - 2 for g, o_ in zip(fs, out) if o_)
    return out


def thinned(i, share):
    """The same model with fewer faces, for what stands small in the picture (a night table is the bar at half its size)."""
    if (i, share) not in models_._have or models_._have[(i, share)][0] != id(core_.bpy.data):
        bpy = core_.bpy
        _, v, fs, uv, layer, array = models_._load(i)
        me = bpy.data.meshes.new('thin')
        me.from_pydata(v.tolist(), [], [list(g) for g in fs])
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(uv, np.float32).ravel())
        ob = bpy.data.objects.new('thin', me)
        bpy.context.scene.collection.objects.link(ob)
        mod = ob.modifiers.new('d', 'DECIMATE')
        mod.ratio = share
        out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        q, w = np.empty(len(out.vertices) * 3, np.float32), np.empty(len(out.loops) * 2, np.float32)
        out.vertices.foreach_get('co', q), out.uv_layers[0].data.foreach_get('uv', w)
        models_._have[(i, share)] = (id(bpy.data), q.reshape(-1, 3).astype(float), [list(g.vertices) for g in out.polygons], [tuple(a) for a in w.reshape(-1, 2).tolist()], layer, array)
        bpy.data.objects.remove(ob)
    return models_._have[(i, share)]


def own(i, x, h, z, turn=0, tint=None, scale=1.0, only=None, paint=(), rx=0, rz=0, mid=(0, 0, 0), share=1.0):
    """place() of the kit with more freedom: scale may be (wide, high, deep); only(p) keeps the faces whose middle p passes (the model's
    own measures, its front to the south); paint: (test, tint or surface) for the faces of cloth and the like, the first that fits.
    mid: the place of the model that comes to (x, h, z); None: the middle of what is kept."""
    _, v, fs, uv, layer, array = models_._load(i) if share == 1 else thinned(i, share)
    k = np.array(scale if hasattr(scale, '__len__') else (scale,) * 3, float)
    T = turned(models_.FACING.get(turn, turn), rx, rz)
    if None in mid:
        q = np.concatenate([v[g] for g in fs if only is None or only(v[g].mean(0))])
        mid = [(q[:, a].min() + q[:, a].max()) / 2 if m is None else m for a, m in enumerate(mid)]
    w = (v - np.array(mid, float)) * k @ T.T + np.array((x, h, z), float)
    base = tuple(tint or (1.0, 1.0, 1.0))
    sort, n, keep = {}, 0, [only is None or only(v[g].mean(0)) for g in fs]
    show = iter(seen(w, [g for g, k_ in zip(fs, keep) if k_], i))
    for g, k_ in zip(fs, keep):
        m = v[g].mean(0)
        t = uv[n:n + len(g)]
        n += len(g)
        if not k_ or not next(show):
            continue
        key = next((j for j, (test, _) in enumerate(paint) if test(m)), -1)
        a = sort.setdefault(key, ([], []))
        a[0].append(g), a[1].extend(t)
    for key, (faces, t) in sort.items():
        look = base if key < 0 else paint[key][1]
        if hasattr(look, 'pick'):  # a surface of the library: laid on from above and from the sides
            sp, t = look.span, []
            for g in faces:
                q = w[g]
                nn = np.abs(np.cross(q[1] - q[0], q[2] - q[0]))
                a, b = ((0, 2) if nn[1] >= max(nn[0], nn[2]) else (0, 1) if nn[2] > nn[0] else (2, 1))
                t += [(p[a] / sp, p[b] / sp) for p in q]
            core_plain(w, faces, t, look.tinted(*look.tint).pick(), True)
        else:
            m = material('%s_%d_%s' % (array, layer, '%02x%02x%02x' % tuple(int(min(q, 1) * 255) for q in look)), layer, look, array, 4 if array in ('models_big', 'models_fine') else 8, .75)
            core_plain(w, faces, t, m, True, models_.TWIN[array])


_glb = {}
SKINS = {26: 3, 27: 0, 28: 12, 29: 12, 30: 16, 31: 14, 32: 13}  # (the outside's own surfaces, which the rooms of a set do not have: SetLibrary.outside)


def made(i, x, h, z, turn=0, scale=1.0, tints=None, layers=None, rx=0, rz=0, where='pieces', drop=(), flame=None):
    """A finished piece of the game (assets/world3d/pieces or kit) that wears the library: goblet, books, flowers, candles_brass ...
    tints: {layer: (r, g, b)} times its own colour, or {layer: surface} in place of it; layers: {its layer: the one drawn here}."""
    if i not in _glb:
        import json, struct
        b = open(os.path.join(core_.ROOT, 'assets', 'world3d', where, i + '.glb'), 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        j, body = json.loads(b[20:20 + n]), b[28 + n:]

        def read(k):
            a = j['accessors'][k]
            u = j['bufferViews'][a['bufferView']]
            kind = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']]
            wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
            q = np.frombuffer(body, kind, a['count'] * wide, u.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
            return q / np.iinfo(kind).max if a.get('normalized') else q
        p = j['meshes'][0]['primitives'][0]
        q = p['attributes']
        _glb[i] = (read(q['POSITION']).astype(float), read(p['indices']).reshape(-1, 3), read(q['TEXCOORD_0']).astype(float), read(q['COLOR_0']).astype(float))
    v, fs, uv, col = _glb[i]
    k = np.array(scale if hasattr(scale, '__len__') else (scale,) * 3, float)
    w = v * k @ turned(models_.FACING.get(turn, turn), rx, rz).T + np.array((x, h, z), float)
    # corners at one place are one corner again, so that round things stay round
    names = {}
    one = np.array([names.setdefault(tuple(q), len(names)) for q in np.round(v, 4).tolist()])
    first = np.array([int(q) for q in np.unique(one, return_index=True)[1]])
    lay = np.floor(col[:, 3] * 64).astype(int)
    faces, ms, t = [], [], []
    for g in fs:
        n = int(lay[g[0]])
        if n in drop:
            continue
        look = (tints or {}).get(n)
        if hasattr(look, 'pick'):
            c_, n = look.tint, look.layer
        else:
            c_, n = col[g[0]][:3] * (look or (1, 1, 1)), (layers or SKINS).get(n, n)
        if n in (61, 62, 63):
            m = flame or FLAME_B()
        else:
            c_ = tuple(round(min(1, float(q)) * 24) / 24 for q in c_)
            m = material('made_%d_%02d%02d%02d' % (n, *(round(q * 24) for q in c_)), n, c_, rough=.6)
        q = [int(one[a]) for a in g]
        if len(set(q)) < 3:
            continue
        faces.append(q), ms.append(m), t.extend(tuple(uv[a]) for a in g)
    w, show = w[first], None
    show = seen(w, faces, i)
    k = [j for j, s in enumerate(show) if s]
    core_plain(w, [faces[j] for j in k], [t[j * 3 + a] for j in k for a in range(3)], [ms[j] for j in k], True)


def dice(k):
    """Each room throws its own dice, so that work on one leaves the stones of the others as they are."""
    R.seed(4100 + k)


SILVER = M.marble.tinted(.80, .84, .90)
RED_WALNUT = (1.0, .74, .58)                 # tints for the owner's wood: walnut of this house, and what stands outside
OUT_WOOD = (1.0, .84, .70)
DOOR_WOOD = M.table.tinted(.62, .43, .33)
FLAME_C = lambda: glow('C', CHAND, shown=(.50, .40, .30))   # a candle's flame: gold to its middle, never white
FLAME_B = lambda: glow('B', shown=(.42, .33, .26))


def cushion(x, h, z, w, d, t, mat, turn=0, square=.72):
    """A stuffed cushion: round corners, a fat middle, a gilt cord round its edge."""
    n, T = 12, turned(turn)
    ring = []
    for i in range(n):
        a = (i + .5) * math.tau / n
        u, v = math.cos(a), math.sin(a)
        k = 1 / max(abs(u), abs(v)) * square + (1 - square)
        ring.append((u * min(k, 1.32), v * min(k, 1.32)))
    v = []
    for r, y in ((.94, 0), (1.0, t * .42), (.80, t * .88)):
        v += [T @ np.array((a * w / 2 * r, y, b * d / 2 * r)) + (x, h, z) for a, b in ring]
    v.append(T @ np.array((0, t * .94, 0)) + (x, h, z))
    fs = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i][::-1] for j in range(2) for i in range(n)]
    fs += [[2 * n + i, 2 * n + (i + 1) % n, 3 * n][::-1] for i in range(n)]
    ou, ov = R.random(), R.random()
    sp = mat.span
    add(v, fs, [((v[i][0] + v[i][1] * .4) / sp + ou, (v[i][2] + v[i][1] * .4) / sp + ov) for g in fs for i in g], G.solid_(mat), True)


PILLOW = lambda s: lambda p: p[2] < -.30 and .56 < p[1] < .80 and p[2] > -.63 and .03 < p[0] * s < .56 and p[1] < .80 - (p[2] < -.55) * .06


def pillow(x, h, z, turn, tint, s=1.0, lean=0):
    """One of the two pillows of the owner's bed, dyed."""
    own('bed', x, h, z, turn, tint, s, only=PILLOW(1 if R.random() < .5 else -1), mid=(None, .56, -.46), rx=lean)


def oak_bench(S, x, h, z, turn, dye, long=1.0, tint=RED_WALNUT):
    """The carved bench of the owner's booth: it stands alone here, its cushion dyed. (x, z) is its middle, its front looks `turn`."""
    own('booth', x, h, z, turn, tint, (long, .95, 1), only=lambda p: p[2] < -.52, mid=(0, 0, -.84),
        paint=[(lambda p: p[1] > .435 and p[1] < .60 and abs(p[0]) < .70 and p[2] > -.99, dye)])


def panels(x, h, z, wide, high, deep, turn=0, tint=RED_WALNUT, share=1.0):
    """The owner's bar front, two arched panels between posts, as a cupboard's body: (x, z) is the middle of its back."""
    own('bar_straight', x, h, z, turn, tint, (wide / .92, high / 1.10, deep / .70), only=lambda p: p[2] > -.315, mid=(0, 0, -.31), share=share)


def marble_top(x0, z0, x1, z1, h, thick=.045, mat=None):
    """A polished slab with a moulded edge."""
    mat = mat or M.marble.tinted(.94, .90, .84)
    slab(x0, z0, x1, z1, h + thick, thick * .55, mat, .012)
    slab(x0 + .02, z0, x1 - .02, z1 - .02, h + thick * .5, thick * .5, mat.tinted(*[v * .86 for v in mat.tint]), .010)


def mirror(x, h, z, turn, s=1.0):
    """A looking glass in the gilt frame of the owner's portraits."""
    own('portrait_woman', x, h, z, turn, None, s)
    T = turned(models_.FACING.get(turn, turn))
    q = [T @ np.array((a * .295 * s, b * s, .022)) + (x, h, z) for a, b in ((-1, .105), (1, .105), (1, .695), (-1, .695))]
    face(q, M.marble.tinted(.50, .60, .70), T @ np.array((0, 0, 1.)))
    q = [T @ np.array((a * s, b * s, .024)) + (x, h, z) for a, b in ((-.24, .30), (-.10, .16), (.20, .56), (.06, .66))]
    face(q, M.marble.tinted(.68, .78, .88), T @ np.array((0, 0, 1.)))


def brass_candles(S, x, h, z, turn=0, s=1.0, group='C', fx=True):
    made('candles_brass', x, h, z, turn, s, {51: GOLD}, flame=FLAME_C() if group == 'C' else FLAME_B())
    if S is not None and fx:
        S.fx('candle', (x, h + .30 * s, z))


def wall_lantern(S, ax, at, u, h, power=30, s=1.0, note=True):
    """The owner's wall lantern with a lit core and its lamp."""
    x, z = (u, at + .10 * s) if ax == 'z' else (at + .10 * s, u)
    own('lantern_wall', x, h, z, 'S' if ax == 'z' else 'E', scale=s)
    obox((x, h + .20 * s, z), (.10 * s, .17 * s, .10 * s), glow('B', shown=(.34, .29, .24)))
    if power:
        lamp('B', (x + (0 if ax == 'z' else .18), h + .12, z + (.18 if ax == 'z' else 0)), power, CANDLE, .07, note=note)


def china(i, x, h, z, turn=0, s=1.0, tint=None):
    """A bowl or a jug in white porcelain."""
    made(i, x, h, z, turn, s, {12: tint or PORCELAIN, 54: tint or PORCELAIN})


def dining_chair(S, x, h, z, turn, cell, facing, dye=VELVET, s=1.0, tint=RED_WALNUT, floor=0, share=1.0):
    """The owner's chair with a stuffed seat; s: a little higher and broader for the two ends of a table."""
    own('chair', x, h, z, turn, tint, (s, 1 + (s - 1) * 1.6, s), share=share if not floor else .7)
    cushion(x + math.sin(math.radians(turn)) * .02, h + .455 * (1 + (s - 1) * 1.6), z + math.cos(math.radians(turn)) * .02, .40 * s, .38 * s, .075, dye, turn)
    S.piece('chair', cell, (1, 1), facing, 'seat', floor=floor, at=(x, z))


# ---- stone ---------------------------------------------------------------------------------------------------------------------
def block(put, a0, a1, v0, v1, d, mat, cut=.022):
    """One dressed stone in a wall: its face and its bevels."""
    j = .007
    foot = [(a0 + j, v0 + j), (a1 - j, v0 + j), (a1 - j, v1 - j), (a0 + j, v1 - j)]
    r = lambda: R.uniform(.7, 1.5)
    k = min(cut, (a1 - a0) * .2, (v1 - v0) * .2)
    top = [(a0 + j, v0 + j + k * r()), (a1 - j - k * r(), v0 + j + k * r()), (a1 - j - k * r(), v1 - j - k * r()), (a0 + j, v1 - j - k * r())]
    v = [put(x, y, .001) for x, y in foot] + [put(x, y, d * R.uniform(.9, 1.08)) for x, y in top]
    ou, ov = R.random(), R.random()
    t = [(x / 3 + ou, y / 3 + ov) for x, y in foot + top]
    fs = [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(3)]  # (nobody ever sees the west side of one)
    a, b, c_ = (np.array(put(*q)) for q in ((0, 0, 0), (1, 0, 0), (0, 1, 0)))
    if np.cross(b - a, c_ - a) @ (np.array(put(0, 0, 1)) - a) < 0:
        fs = [g[::-1] for g in fs]
    add(v, fs, [t[i] for g in fs for i in g], G.solid_(mat), True)


def ashlar(ax, at, a, b, h0, h1, holes=(), long=.62, high=.30, d=.035, back=True, tone=(.88, 1.09)):
    """Dressed stones in level courses, cut to the openings. holes: (from, to, low, high)."""
    put = put_(ax, at)
    if back:
        plaster(ax, at - .004, a, b, h0, h1, JOINT, .0, holes=holes, step=3.0)
    n = max(1, round((h1 - h0) / high))
    for i in range(n):
        v0, v1 = h0 + (h1 - h0) * i / n, h0 + (h1 - h0) * (i + 1) / n
        gaps = sorted((p, q) for p, q, r, s in holes if r < v1 - .03 and s > v0 + .03)
        x, runs = a, []
        for p, q in gaps:
            runs.append((x, p))
            x = q
        runs.append((x, b))
        for p, q in runs:
            if q - p < .04:
                continue
            k = max(1, round((q - p) / long))
            cuts = [p] + [p + (q - p) * (j + (.5 if i % 2 and k > 1 else 0) + R.uniform(-.14, .14)) / k for j in range(1 - (i % 2 and k > 1), k)] + [q]
            for u0, u1 in zip(cuts, cuts[1:]):
                if u1 - u0 > .05:
                    block(put, u0, u1, v0, v1, d * R.uniform(.7, 1.25), shade(LIME, *tone))


def slab(x0, z0, x1, z1, h, thick, mat, bevel=.02):
    """A flat stone seen from above: its worn top, its south and east edges."""
    k = lambda: bevel * R.uniform(.7, 1.5)
    t = [(x0 + k(), z0 + k()), (x1 - k(), z0 + k()), (x1 - k(), z1 - k()), (x0 + k(), z1 - k())]
    b = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    y = h - bevel * .6
    v = [(x, h, z) for x, z in t] + [(x, y, z) for x, z in b] + [(x, h - thick, z) for x, z in b]
    fs = [[3, 2, 1, 0], [7, 6, 2, 3], [6, 5, 1, 2], [5, 4, 0, 1], [4, 7, 3, 0], [11, 10, 6, 7], [10, 9, 5, 6]]
    ou, ov = R.random(), R.random()
    add(v, fs, [((v[i][0] + v[i][1]) / 3 + ou, (v[i][2] + v[i][1]) / 3 + ov) for g in fs for i in g], G.solid_(mat), True)


def cap(x, z, h, r, mat=None):
    """The moulded top of a pier."""
    box(x - r - .05, h, z - r - .05, x + r + .05, h + .05, z + r + .05, mat or lime(1.04))
    box(x - r - .09, h + .05, z - r - .09, x + r + .09, h + .12, z + r + .09, mat or lime(1.08))


def pier(x, z, h0, h1, r=.17):
    n = max(1, round((h1 - h0) / .30))
    for i in range(n):
        a, b = h0 + (h1 - h0) * i / n, h0 + (h1 - h0) * (i + 1) / n
        box(x - r + R.uniform(-.004, .004), a + .005, z - r, x + r + R.uniform(-.004, .006), b - .005, z + r + R.uniform(-.004, .006), lime())
    cap(x, z, h1, r)


BAL = [(.060, 0), (.034, .055), (.066, .19), (.030, .36), (.056, .43)]


def balustrade(ax, at, a, b, h=0.0, high=.76, gap=.285):
    """Turned balusters between a plinth and a moulded rail."""
    put = put_(ax, at)
    n = max(1, round((b - a) / 1.15))
    for i in range(n):
        u0, u1 = a + (b - a) * i / n + .004, a + (b - a) * (i + 1) / n - .004
        for y0, y1, w in ((h, h + .13, .125), (h + high - .15, h + high - .07, .115), (h + high - .07, h + high, .155)):
            p, q = put(u0, y0, -w), put(u1, y1, w)
            box(p[0], p[1], p[2], q[0], q[1], q[2], lime(1.06 if y0 > .3 else 1.0))
    n = max(1, round((b - a) / gap))
    k = (high - .28) / BAL[-1][1]
    for i in range(n):
        x, y, z = put(a + (b - a) * (i + .5) / n, h + .13)
        lathe([(r * 1.06, q * k) for r, q in BAL], (x, y, z), lime(1.04), 5, 15, cap=False)


def urn(x, h, z, s=1.0, kind='rose'):
    """A fluted urn of the house's stone, full of roses."""
    n = 10
    pr = [(.135, 0, 0), (.125, .045, 0), (.055, .085, 0), (.060, .13, 0), (.150, .19, .10), (.198, .28, .10), (.190, .36, .06), (.176, .385, 0), (.236, .43, 0), (.228, .455, 0), (.17, .43, 0)]
    v = []
    for r, y, cut in pr:
        v += [(x + math.cos(i * math.tau / n) * r * s * (1 - (cut if i % 2 else 0)), h + y * s, z - math.sin(i * math.tau / n) * r * s * (1 - (cut if i % 2 else 0))) for i in range(n)]
    fs = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(len(pr) - 1) for i in range(n)]
    add(v, fs, [((i % 5) * .02 + (q // n) * .01, (q // n) * .03) for i, g in enumerate(fs) for q in g], G.solid_(lime(1.06)), True)
    face([(x + math.cos(i * math.tau / 8) * .19 * s, h + .425 * s, z + math.sin(i * math.tau / 8) * .19 * s) for i in range(8)], M.dirt.tinted(.5, .42, .36), (0, 1, 0))
    top = h + .44 * s
    G.bush(x, top + .06 * s, z, .28 * s, 17, .9, (.15, .22), G.GREENS[:3])
    roses(x, top + .13 * s, z, .28 * s, 10)


REDS = [(1, .10, .13), (1, .17, .17), (.90, .07, .14), (1, .55, .55)]


def rose(x, h, z, s, tint):
    """A full rose that looks up at the camera: a round of petals and its heart."""
    n = unit_(TO_CAM + np.array((R.uniform(-.35, .35), R.uniform(0, .4), R.uniform(-.35, .35))))
    a = unit_(np.cross(n, (R.uniform(-1, 1), .3, R.uniform(-1, 1))))
    b, p, t0 = np.cross(n, a), np.array((x, h, z), float), R.uniform(0, 1)
    for k, r, d, m, i in ((6, s, 0, 1.0, 0), (5, s * .56, s * .16, .62, .4)):
        q = [p + n * d + (a * math.cos(t0 + i + j * math.tau / k) + b * math.sin(t0 + i + j * math.tau / k)) * r * (1.0 if j % 2 else .86) for j in range(k)]
        face(q, M.canvas.tinted(*[v * m for v in tint]), n)


def roses(x, h, z, r, n, s=.050):
    for _ in range(n):
        a, q = R.uniform(0, 6.283), r * R.uniform(.35, 1.05)
        rose(x + math.cos(a) * q, h + R.uniform(-.02, .17) * r / .27, z + math.sin(a) * q, s * R.uniform(.85, 1.2), R.choice(REDS))


def climbing_rose(path, normal, n, wide=.24, bloom=.30, r=.045):
    G.climber(path, normal, n, wide, r, (.13, .21), start=.08)
    n0 = unit_(normal)
    side = unit_(np.cross((0, 1, 0), n0))
    for _ in range(round(n * bloom)):
        p, _d = G.along(path, .12 + .88 * R.random())
        p = p + side * R.gauss(0, wide * .7) + np.array((0, R.gauss(0, wide * .5), 0)) + n0 * R.uniform(.18, .27)
        rose(*p, .060 * R.uniform(.8, 1.2), R.choice(REDS))


# ---- slates --------------------------------------------------------------------------------------------------------------------
def slates(a0, a1, top, foot, name, axis='x', parts=2, wide=.44, step=.385, sag=.05, keep=None, bands=(), thick=.036):
    """A slope of slates, every one a piece of its own with an edge; the rows named in `bands` are cut round like scales.
    axis 'x': the ridge runs along x, the slope falls south; 'z': it falls east. keep(a, t) -> False leaves a slate out."""
    top, foot = np.array(top, float), np.array(foot, float)
    L = np.linalg.norm(foot - top)
    rows, n = round(L / step), round((a1 - a0) / wide)
    nrm = np.array((abs(foot[1] - top[1]), top[0] - foot[0])) / L
    w, mid, half = (a1 - a0) / n, (a0 + a1) / 2, (a1 - a0) / 2
    for r in range(rows):
        k = min(parts - 1, int((rows - 1 - r) * parts / rows))
        scale = (rows - 1 - r) in bands
        with part(name % k if '%' in name else name):
            for i in range(-1, n + 1):
                p0, p1 = a0 + (i + .5 * (r % 2)) * w, a0 + (i + 1 + .5 * (r % 2)) * w
                p0, p1 = max(p0, a0) + .006, min(p1, a1) - .006
                if p1 - p0 < .05 or keep and not keep((p0 + p1) / 2, (r + .5) / rows):
                    continue
                t0, t1 = max(0, (r - .42) / rows), (r + 1) / rows + (R.uniform(-.004, .026) / L if not scale else .012 / L)
                lift, tw = R.uniform(0, .012), R.uniform(-.008, .008)
                dip = lambda a: sag * (1 - ((a - mid) / half) ** 2)

                def at(a, t, up):
                    q = top + (foot - top) * t + nrm * up
                    return (a, q[0] - dip(a), q[1]) if axis == 'x' else (q[1], q[0] - dip(a), a)
                e, b = thick + lift, (p1 - p0)
                if scale and b > .3:
                    s = (t1 - t0) * .24
                    low = [(p0, t1 - s), (p0 + b * .27, t1), (p1 - b * .27, t1), (p1, t1 - s)]
                else:
                    low = [(p0, t1), (p1, t1)]
                ring = [at(p0, t0, .004), *[at(a, t, e + tw * (1 if a < (p0 + p1) / 2 else -1)) for a, t in low], at(p1, t0, .004)]
                under = [at(a, t + .030 / L, .002) for a, t in low]  # (a worn edge, not a sharp one: it shares its light with the face)
                m, ou, ov = G.solid_(R.choice(SLATES)), R.random(), R.random()
                v = ring + under
                k_ = len(low)
                fs = [list(range(k_ + 2))]
                fs += [[k_ + 2 + j, k_ + 3 + j, 2 + j, 1 + j] for j in range(k_ - 1)]
                uv = [((p0 if q in (0, 1) else p1) / 3 + ou, (0 if q in (0, k_ + 1) else .12) + ov) for q in range(k_ + 2)] + [(p0 / 3 + ou + .02 * (q % 4), ov + .2) for q in range(4 * (k_ - 1))]
                if axis == 'z':
                    fs = [g[::-1] for g in fs]
                    uv = uv[:k_ + 2][::-1] + uv[k_ + 2:]
                add(v, fs, uv, m)


def ridge_lead(p, q, r=.10, sag=.05, step=1.1):
    """Lead rolled over the ridge in lengths, a seam at each joint."""
    p, q = np.array(p, float), np.array(q, float)
    L = np.linalg.norm(q - p)
    n = max(1, round(L / step))
    dip = lambda t: np.array((0, sag * (1 - (2 * t - 1) ** 2), 0))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        beam(p + (q - p) * t0 - dip(t0), p + (q - p) * t1 - dip(t1), r * 2.1, r * 1.3, shade(LEAD, .9, 1.1), sag=0, chamfer=.05, segs=1)
        e = p + (q - p) * t0 - dip(t0)
        d = (q - p) / L * .035
        beam(e - d, e + d, r * 2.5, r * 1.6, LEAD.tinted(.62, .66, .74), sag=0, chamfer=.05, segs=1)


def finial(x, h, z, s=1.0):
    lathe([(.07 * s, 0), (.05 * s, .10 * s), (.02 * s, .16 * s), (.075 * s, .27 * s), (.03 * s, .38 * s), (.045 * s, .44 * s), (.0, .78 * s)], (x, h, z), GOLD, 8, cap=False)


def chimney(x0, z0, x1, z1, h0, h1):
    ashlar('z', z1, x0, x1, h0, h1, long=.46, high=.30, d=.035)
    ashlar('x', x1, z0, z1, h0, h1, long=.46, high=.30, d=.035)
    for i, r in enumerate((.06, .13, .05)):
        box(x0 - r, h1 + i * .10, z0 - r, x1 + r, h1 + .095 + i * .10, z1 + r, lime(1.05))
    n = 3
    for i in range(n):
        lathe([(.12, 0), (.095, .24), (.13, .30), (.09, .30), (.08, .20)], (x0 + (x1 - x0) * (i + .5) / n, h1 + .29, (z0 + z1) / 2), M.adobe.tinted(.74, .52, .44), 8, cap=False)


# ---- windows -------------------------------------------------------------------------------------------------------------------
def tall_window(ax, at, mid, low, w, h, rise=.22, level=.9, curtain=0.0, blinds=True):
    """An arched window in dressed stone: glass, white bars, wine-red shutters."""
    put, up = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    a, b, sp = mid - w / 2, mid + w / 2, low + h - rise
    out = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    arc = G.arch(ax, at - .015, mid, sp, w + .02, rise, 7, .22, .15, None)
    pane = [(a, low), (b, low)] + [(min(max(u, a), b), y) for u, y in arc[::-1]]
    face([put(u, y, .006) for u, y in pane], glow('B', level=level, shown=G.PANE_), out)
    if curtain:
        for s, u in ((1, a), (-1, b)):
            t = u + s * w * curtain * R.uniform(.85, 1.15)
            face([put(u, low, .012), put(t, low, .012), put(t - s * w * .05, sp + rise * .4, .012), put(u, sp, .012)], glow('B', level=round(level * .38, 2), shown=G.PANE_), out)
    for u0, u1 in ((a - .005, a + .05), (b - .05, b + .005), (mid - .026, mid + .026)):
        bar(ax, at, u0, low, u1, sp + (rise - .02 if u0 > a + .1 and u1 < b - .1 else 0), .055, IVORY, .014)
    for y, k in ((low + .025, .025), (low + (sp - low) * .36, .017), (low + (sp - low) * .70, .017), (sp, .024)):
        bar(ax, at, a, y - k, b, y + k, .05, IVORY, .014)
    y = low
    while y < sp - .06:  # the jambs' stones, long and short in turn
        q = min(R.uniform(.24, .32), sp - y)
        for s in (-1, 1):
            k = R.choice([.15, .23])
            u = mid + s * w / 2
            bar(ax, at, min(u, u + s * k), y + .005, max(u, u + s * k), y + q - .005, R.uniform(.062, .078), lime(1.06))
        y += q
    bar(ax, at, a - .22, low - .15, b + .22, low, .13, lime(1.08))
    if blinds:
        for s in (-1, 1):
            G.shutter(ax, at + .035, mid + s * (w / 2 + .19), s, low, sp - low, w * .40, R.uniform(.004, .02))


def upper_window(ax, at, mid, low, w, h, level=.8, curtain=.2, lights=2, boxed=False, frame=None):
    """A window between the timbers: white bars, a small moulded head; boxed: roses under it."""
    put = put_(ax, at)
    out = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    DARK = frame or globals()['DARK']
    a, b = mid - w / 2, mid + w / 2
    face([put(a, low, .012), put(b, low, .012), put(b, low + h, .012), put(a, low + h, .012)], glow('B', level=level, shown=G.PANE_), out)
    if curtain:
        for s, u in ((1, a), (-1, b)):
            t = u + s * w * curtain * R.uniform(.8, 1.2)
            face([put(u, low, .018), put(t, low, .018), put(t, low + h, .018), put(u, low + h, .018)], glow('B', level=round(level * .38, 2), shown=G.PANE_), out)
    for u0, u1 in ((a - .085, a), (b, b + .085)):
        bar(ax, at, u0, low - .06, u1, low + h + .06, .10, DARK)
    bar(ax, at, a - .13, low - .12, b + .13, low - .02, .16, DARK), bar(ax, at, a - .13, low + h + .02, b + .13, low + h + .12, .15, DARK)
    for i in range(1, lights):
        u = a + w * i / lights
        bar(ax, at, u - .035, low, u + .035, low + h, .085, DARK)
    for i in range(lights):
        u = a + w * (i + .5) / lights
        bar(ax, at, u - .012, low, u + .012, low + h, .045, IVORY)
    for y in (.34, .67):
        bar(ax, at, a, low + h * y - .012, b, low + h * y + .012, .042, IVORY)
    if boxed:
        bar(ax, at, a - .06, low - .34, b + .06, low - .12, .30, WINE)
        for i in range(max(3, round(w / .20))):
            u = a + (i + .5) * w / max(3, round(w / .20))
            x, y, z = put(u, low - .08, .20)
            G.bush(x, y, z, .14, 7, 1.0, (.10, .15), G.GREENS[:4])
            roses(x, y + .10, z + (0 if ax == 'x' else .02), .13, 2, .062)


# ---- the ground floor's rooms --------------------------------------------------------------------------------------------------
def clip(poly, x0, z0, x1, z1):
    for ax, lim, s in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = (p[ax] - lim) * s, (q[ax] - lim) * s
            if a >= 0:
                out.append(p)
            if a * b < 0:
                t = a / (a - b)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def herringbone(x0, z0, x1, z1, h=0.0, mat=None, w=.215, k=4, border=.26):
    """Polished blocks laid as a herring's bones, a darker border round them."""
    mat = mat or WALNUT
    face([(x0, h - .012, z0), (x1, h - .012, z0), (x1, h - .012, z1), (x0, h - .012, z1)], mat.tinted(*[v * .52 for v in mat.tint]), (0, 1, 0))
    kinds = [mat.tinted(*[v * q for v in mat.tint]) for q in (.80, .90, 1.0, 1.10, 1.22)]
    a, b, e, g = x0 + border, z0 + border, x1 - border, z1 - border
    L, r2 = w * k, math.sqrt(.5)
    turn_ = lambda u, v: ((u - v) * r2 + (a + e) / 2, (u + v) * r2 + (b + g) / 2)
    n = int(max(e - a, g - b) / w * .95) + k
    j = .0035
    for i in range(-n, n):
        for m_ in range(-n, n):
            for kind in (0, 1):  # (i counts up the stairs of the pattern, m_ the rows of it)
                u, v = i * w + m_ * L, i * w - m_ * L
                q = [(u, v), (u + L, v), (u + L, v + w), (u, v + w)] if kind == 0 else [(u - w + w, v + w), (u + w, v + w), (u + w, v + w + L), (u, v + w + L)]
                s = [(q[0][0] + j, q[0][1] + j), (q[1][0] - j, q[1][1] + j), (q[2][0] - j, q[2][1] - j), (q[3][0] + j, q[3][1] - j)]
                p = clip([turn_(*t) for t in s], a, b, e, g)
                if not p:
                    continue
                ax = kind == 0
                m, sp, o1, o2 = R.choice(kinds), 1.6, R.random(), R.random()
                y = h + R.uniform(-.002, .003)
                inv = [((px - (a + e) / 2) * r2 + (pz - (b + g) / 2) * r2, -(px - (a + e) / 2) * r2 + (pz - (b + g) / 2) * r2) for px, pz in p]
                t = [((U if ax else V) / sp + o1, (V if ax else U) / sp + o2) for U, V in inv]
                vs = [(px, y, pz) for px, pz in p]
                nn = np.cross(np.array(vs[1]) - vs[0], np.array(vs[2]) - vs[0])
                if nn[1] < 0:
                    vs, t = vs[::-1], t[::-1]
                add(vs, [list(range(len(vs)))], t, G.solid_(m))
    rim = mat.tinted(*[v * .74 for v in mat.tint])
    for i in range(2):
        q, t = i * border / 2, border / 2 - .006
        planks(x0 + q, z0 + q, x1 - q, z0 + q + t, h, rim, .3, 'x', False, differ=.08), planks(x0 + q, z1 - q - t, x1 - q, z1 - q, h, rim, .3, 'x', False, differ=.08)
        planks(x0 + q, z0 + q + t, x0 + q + t, z1 - q - t, h, rim, .3, 'z', False, differ=.08), planks(x1 - q - t, z0 + q + t, x1 - q, z1 - q - t, h, rim, .3, 'z', False, differ=.08)


def panelling(ax, a, b, h=0.0, at=F, high=.98, wood=None, line=GOLD, wide=.78):
    """Ivory panels to the height of a chair's back, a gilt line under the rail."""
    wood = wood or IVORY
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    face([put(a, h, .02), put(b, h, .02), put(b, h + high, .02), put(a, h + high, .02)], wood, out)
    bar(ax, at, a, h, b, h + .16, .055, shade(wood, .92, .98)), bar(ax, at, a, h + high, b, h + high + .07, .075, wood)
    bar(ax, at, a, h + high - .045, b, h + high - .02, .034, line)
    n = max(1, round((b - a) / wide))
    for i in range(n):
        u0, u1, y0, y1 = a + (b - a) * i / n + .07, a + (b - a) * (i + 1) / n - .07, h + .24, h + high - .13
        for q in ((u0, y0, u1, y0 + .035), (u0, y1 - .035, u1, y1), (u0, y0, u0 + .035, y1), (u1 - .035, y0, u1, y1)):
            bar(ax, at, *q, .042, shade(wood, .98, 1.02), .019)


def motifs(ax, a, b, h0, h1, holes=(), at=F, step=.60, mat=None, s=.062):
    """A small gilt lozenge again and again on the cloth of a wall, every second row between the others."""
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    y, j = h0 + .16, 0
    while y < h1 - .08:
        u = a + step * (.5 if j % 2 else 1.0)
        while u < b - .1:
            if not any(p - .08 < u < q + .08 and r - .08 < y < t + .08 for p, q, r, t in holes):
                face([put(u - s * .62, y, .024), put(u, y - s, .024), put(u + s * .62, y, .024), put(u, y + s, .024)], mat or GOLD.tinted(.62, .52, .26), out)
            u += step
        y, j = y + step * .62, j + 1


def cornice(ax, a, b, h, at=F, mat=None):
    for y0, y1, d, m in ((-.24, -.19, .05, GOLD), (-.19, -.09, .09, mat or IVORY), (-.09, 0, .16, mat or IVORY)):
        bar(ax, at, a, h + y0, b, h + y1, d, m)


def drape(ax, at, u0, u1, h0, h1, mat, tie=1, folds=5):
    """A curtain gathered by a cord: tie 1 keeps to its left side, -1 to its right."""
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    n = folds * 2
    w = u1 - u0
    rows = [(h1, 1.0), (h1 - (h1 - h0) * .30, .92), (h1 - (h1 - h0) * .58, .36), (h1 - (h1 - h0) * .64, .34), (h0, .62)]
    v = []
    for y, k in rows:
        for i in range(n + 1):
            u = u0 + w * k * i / n if tie > 0 else u1 - w * k * (1 - i / n)
            v.append(put(u, y + (0 if y == h1 else R.uniform(-.008, .008)), .055 + (.045 if i % 2 else 0) + (.02 if k < .4 else 0)))
    fs, uv = [], []
    for r in range(len(rows) - 1):
        for i in range(n):
            q = [(r + 1) * (n + 1) + i, (r + 1) * (n + 1) + i + 1, r * (n + 1) + i + 1, r * (n + 1) + i]
            fs.append(q if ax == 'z' else q[::-1])
            t = [(i * .17, (r + 1) * .8), (i * .17 + .17, (r + 1) * .8), (i * .17 + .17, r * .8), (i * .17, r * .8)]  # (a finer weave than sackcloth)
            uv += t if ax == 'z' else t[::-1]
    add(v, fs, uv, G.solid_(mat), True)
    u = u0 + w * .17 if tie > 0 else u1 - w * .17
    bar(ax, at, u - w * .19, h1 - (h1 - h0) * .635, u + w * .19, h1 - (h1 - h0) * .585, .135, GOLD)


def room_window(ax, mid, low, w, h, cloth=VELVET, at=F):
    """A tall window seen from the room: dark glass, white bars, curtains on a brass rod."""
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    a, b = mid - w / 2, mid + w / 2
    face([put(a, low, .02), put(b, low, .02), put(b, low + h, .02), put(a, low + h, .02)], M.window_dark, out)
    for u0, y0, u1, y1, d in ((a - .09, low - .05, a, low + h + .08, .07), (b, low - .05, b + .09, low + h + .08, .07), (a - .09, low + h, b + .09, low + h + .09, .07), (a - .14, low - .09, b + .14, low, .13)):
        bar(ax, at, u0, y0, u1, y1, d, IVORY)
    for i in range(1, 4):
        k = .022 if i == 2 else .012
        bar(ax, at, a + w * i / 4 - k, low, a + w * i / 4 + k, low + h, .05, IVORY)
    for y in (.27, .54, .80):
        bar(ax, at, a, low + h * y - .012, b, low + h * y + .012, .046, IVORY)
    y = low + h + .20
    p, q = put(a - .42, y, .13), put(b + .42, y, .13)
    tube([p, q], .018, GOLD, 5)
    for e in (p, q):
        lathe([(0, -.045), (.045, 0), (0, .045)], e, GOLD, 6, cap=False)
    drape(ax, at, a - .38, a + w * .24, low - .55 if low > .7 else .03, y - .01, cloth, 1)
    drape(ax, at, b - w * .24, b + .38, low - .55 if low > .7 else .03, y - .01, cloth, -1)


HOLES_N = [(4.55, 6.45, 1.05, 2.60)]
HOLES_W = [(4.55, 6.05, .95, 2.60)]


def rooms_below(S):
    with part('in_floor'):
        herringbone(F, F, 9.0, HD - F)
        stones((9.0, -.022, HD - F), (1, 0, 0), (0, 0, -1), W - F - 9.0, HD - 2 * F, M.plaster.tinted(.80, .50, .38), (.42, .42), .020, .024, skew=.03, mortar=JOINT.tinted(.46, .38, .33), tone=lambda u, v: at5(u, v, .84, 1.08))
        for i in range(2):  # the threshold, two worn stones that meet the terrace
            slab(6.0 + i * .50, HD - F - .03, 6.495 + i * .505, HD + .12, .018, .05, lime(1.06))
    with part('in_walls'):
        plaster('x', F, F, HD, .9, H, GREEN, .006, holes=[(q[0], q[1], q[2], q[3]) for q in HOLES_W])
        plaster('z', F, F, 9.0, .9, H, GREEN, .006, holes=[(q[0], q[1], q[2], q[3]) for q in HOLES_N])
        plaster('z', F, 9.0, W, 0, H, WHITE, .016)
        panelling('x', .3, HD), panelling('z', .3, 9.0)
        motifs('x', .3, HD, 1.05, 2.76, [(a - .4, b + .4, 0, 3) for a, b, _, _ in HOLES_W] + [(3.55, 4.15, 1.4, 2.7)])
        motifs('z', .3, 9.0, 1.05, 2.76, [(a - .4, b + .4, 0, 3) for a, b, _, _ in HOLES_N] + [(3.55, 4.20, 1.3, 2.6), (6.85, 7.5, 1.3, 2.6)])
        cornice('x', .3, HD, H), cornice('z', .3, 9.0, H)
        room_window('x', 5.3, 1.0, 1.36, 1.52), room_window('z', TX, 1.10, 1.76, 1.42)
        cornice('z', 9.0, W, H, mat=DARK)
        # the kitchen's low wall on the line x = 9, its frame, and the beam that carries the chandelier
        ashlar('x', 9.08, F, 4.62, 0, .92, long=.44, high=.23, d=.03)
        ashlar('z', 4.66, 8.92, 9.08, 0, .92, long=.44, high=.23, d=.02)
        face([(8.92, 0, F), (8.92, 0, 4.66), (8.92, .92, 4.66), (8.92, .92, F)], IVORY, (-1, 0, 0))
        beam((9.0, .96, F), (9.0, .96, 4.74), .30, .09, WALNUT, sag=0)
        for z in (F + .10, 2.45, 4.56):
            beam((9.0, 1.0, z), (9.0, H - .22, z), .16, .16, DARK, sag=0)
        beam((9.0, H - .12, F), (9.0, H - .12, 4.80), .19, .21, DARK, sag=.004)
        for z, s in ((2.45, 1), (2.45, -1), (4.56, -1)):
            beam((9.0, 2.26, z + s * .05), (9.0, 2.74, z + s * .50), .10, .11, DARK, sag=0)
        beam((F, H - .12, TZ), (9.05, H - .12, TZ), .19, .21, DARK, sag=.006, segs=5)
        beam((F + .02, 2.30, TZ), (.78, 2.76, TZ), .13, .13, DARK, sag=0)  # its bracket at the west wall
        obox((F + .05, 2.24, TZ), (.14, .16, .20), GOLD)
        lathe([(.0, 0), (.13, .02), (.16, .05), (.12, .08)], (TX, H - .30, TZ), GOLD, 10)


# ---- the stair -----------------------------------------------------------------------------------------------------------------
SX, SZ, GO, UP = 1.15, 1.15, .375, 3.0 / 16


def stair(S, high=H):
    """Sixteen steps round the back corner, flush on both walls: six up the west wall, three that turn, six along the north wall."""
    tread, white = WALNUT.tinted(.66, .50, .40), IVORY
    rug = VELVET
    with part('in_stair'):
        for i in range(6):  # the first flight goes north
            h, z = UP * (i + 1), SZ + GO * (6 - i)
            wide = .10 if i == 0 else 0
            box(F, h - .045, z - GO - .01, SX + .03 + wide, h, z + .03, tread, 'x')
            box(F, h - UP, z - GO, SX + wide, h - .045, z, white)
            face([(.44, h + .004, z - GO), (1.00, h + .004, z - GO), (1.00, h + .004, z + .034), (.44, h + .004, z + .034)], rug, (0, 1, 0))
            face([(.44, h - UP + .004, z + .036), (1.00, h - UP + .004, z + .036), (1.00, h + .004, z + .036), (.44, h + .004, z + .036)], rug, (0, 0, 1))
        t = .85 * math.tan(math.radians(30))
        P_, a, b = (SX, SZ), (F, SZ - t), (SX - t, F)
        for k, ring in enumerate((((F, SZ), a), (a, (F, F), b), (b, (SX, F)))):  # three that turn
            h = UP * (7 + k)
            q = [P_] + list(ring)
            face([(x, h, z) for x, z in q], tread, (0, 1, 0))
            u, v = P_, q[1]
            way = ((0, 0, 1), (.5, 0, .87), (.87, 0, .5))[k]
            face([(u[0], h - UP, u[1]), (v[0], h - UP, v[1]), (v[0], h, v[1]), (u[0], h, u[1])], white, way)
            m = lambda p, s: (P_[0] + (p[0] - P_[0]) * s, P_[1] + (p[1] - P_[1]) * s)
            strip = [m(q[1], .18), *[m(p, .82) for p in q[1:]], m(q[-1], .18)]
            face([(x, h + .004, z) for x, z in strip], rug, (0, 1, 0))
            e, g_ = m(q[1], .18), m(q[1], .82)
            off = np.array(way) * .004
            face([tuple(np.array(p) + off) for p in ((e[0], h - UP, e[1]), (g_[0], h - UP, g_[1]), (g_[0], h + .004, g_[1]), (e[0], h + .004, e[1]))], rug, way)
        for i in range(6):  # the second goes east
            h, x = UP * (10 + i) - .012, SX + GO * i
            box(x - .03, h - .045, F, x + GO + .01, h, SZ + .03, tread, 'z')
            face([(x, h - UP, F), (x, h - UP, SZ), (x, h - .045, SZ), (x, h - .045, F)], white, (-1, 0, 0))
            face([(x - .03, h + .004, .44), (x + GO, h + .004, .44), (x + GO, h + .004, 1.00), (x - .03, h + .004, 1.00)], rug, (0, 1, 0))
        # what carries them: panelled sides that look into the room
        for i in range(6):
            h, z = UP * (i + 1) - .045, SZ + GO * (6 - i)
            face([(SX, 0, z), (SX, 0, z - GO), (SX, h, z - GO), (SX, h, z)], white, (1, 0, 0))
            h2, x = UP * (10 + i) - .045, SX + GO * i
            face([(x, 0, SZ), (x + GO, 0, SZ), (x + GO, h2, SZ), (x, h2, SZ)], white, (0, 0, 1))
        face([(SX, 0, SZ), (SX, 0, F), (SX, UP * 9, F), (SX, UP * 9, SZ)], white, (1, 0, 0))
        x1 = SX + GO * 6
        face([(x1, 0, SZ), (x1, 0, F), (x1, H - .02, F), (x1, H - .02, SZ)], white, (1, 0, 0))
        # mouldings on them: a foot, a rail that climbs with the steps, uprights, a door to what is kept under the stair
        dim, rise_ = shade(IVORY, .82, .84), UP / GO
        for ax, at, u0, u1, y0 in (('x', SX, SZ + .04, SZ + GO * 6, None), ('z', SZ, SX, SX + GO * 6, UP * 9)):
            put = put_(ax, at)
            bar(ax, at, u0, .0, u1, .15, .035, dim)
            line = (lambda u: UP * .5 + (SZ + GO * 6 - u) * rise_ - .14) if ax == 'x' else (lambda u: y0 + (u - SX) * rise_ - .06)
            for drop, k, m in ((0, .075, dim), (-.075, .022, GOLD)):
                beam(put(u0, line(u0) + drop, .015), put(u1, line(u1) + drop, .015), .05, k, m, sag=0)
            n = 4
            for i in range(n + 1):
                u = u0 + .04 + (u1 - u0 - .08) * i / n
                if line(u) > .30 and not (ax == 'z' and 0 < i < n and i != 1):
                    bar(ax, at, u - .035, .15, u + .035, line(u) - .06, .03, dim)
        put = put_('z', SZ)
        for q, m, d in (((2.02, .02, 2.86, 1.92), dim, .045), ((2.08, .03, 2.80, 1.86), WALNUT, .06)):
            bar('z', SZ, *q, d, m)
        for y0, y1 in ((.16, .82), (.94, 1.72)):
            for u0, u1 in ((2.16, 2.40), (2.48, 2.72)):
                bar('z', SZ, u0, y0, u1, y1, .078, WALNUT.tinted(.74, .56, .45))
        lathe([(.014, 0), (.032, .02), (0, .05)], put(2.74, .98, .06), GOLD, 7, 0, 90, cap=False)
        rails(S, 0.0)
        # the head beam where the upper floor begins, on its post
        beam((x1 + .02, H - .35, F), (x1 + .02, H - .35, SZ + .08), .14, .19, DARK, sag=0)
        beam((x1 + .02, 0, SZ + .02), (x1 + .02, H - .26, SZ + .02), .13, .13, WALNUT, sag=0)


def newel(x, h, z, high, r=.055, ball_=True):
    box(x - r, h, z - r, x + r, h + high, z + r, WALNUT)
    box(x - r - .02, h + high, z - r - .02, x + r + .02, h + high + .035, z + r + .02, WALNUT)
    if ball_:
        lathe([(.02, 0), (.05, .045), (.05, .075), (.0, .125)], (x, h + high + .03, z), GOLD, 8, cap=False)


def spindles(p, q, n, high=.80):
    """Turned spindles from p to q, whose heights are those of the steps' edge."""
    for i in range(n):
        x, h, z = np.array(p) + (np.array(q) - p) * (i + .5) / n
        lathe([(.022, 0), (.016, .12), (.028, .30), (.014, .55), (.018, high)], (x, h, z), IVORY, 5, cap=False)


def rails(S, h):
    x, z = SX + .0, SZ + .0
    hr = .86
    newel(x, UP * 0 + h, SZ + GO * 6 + .02, 1.12)
    newel(x, UP * 7 + h - .3, z, 1.35)
    for i in range(6):
        y = UP * (i + 1) + h
        spindles((x, y, SZ + GO * (6 - i)), (x, y, SZ + GO * (5 - i)), 2, hr - .10 + UP * .25)
        y2 = UP * (10 + i) + h
        spindles((SX + GO * i, y2, z), (SX + GO * (i + 1), y2, z), 2, hr - .10 + UP * .25)
    beam((x, h + UP * .6 + hr, SZ + GO * 6), (x, h + UP * 6.6 + hr, z), .07, .065, WALNUT, sag=0, chamfer=.02)
    beam((x, h + UP * 9.6 + hr, z), (SX + GO * 6, h + UP * 15.6 + hr, z), .07, .065, WALNUT, sag=0, chamfer=.02)


# ---- the hall ------------------------------------------------------------------------------------------------------------------
def chandelier(S, x, h, z, top):
    """Brass, two rings of candles on curved arms, strings of cut glass; it hangs on a chain from the beam."""
    k = 0
    lathe([(.0, -.20), (.035, -.17), (.02, -.13), (.085, -.06), (.10, .0), (.045, .07), (.03, .18), (.06, .24), (.025, .32), (.022, .46), (.05, .52), (.012, .60)], (x, h, z), GOLD, 9, cap=False)
    lathe([(0, -.28), (.032, -.235), (0, -.19)], (x, h, z), glow('C', CHAND, level=.6, shown=(.55, .45, .34)), 6, cap=False)
    y = h + .58
    while y < top:  # the chain
        a = math.radians(45 if k % 2 else -45)
        obox((x, y + .035, z), (.045, .085, .012), GOLD, 45 if k % 2 else -45)
        y, k = y + .062, k + 1
    for n, r, y0, first in ((8, .74, .06, .2), (5, .40, .30, .5)):
        for i in range(n):
            a = first + i * math.tau / n
            u = np.array((math.cos(a), 0, math.sin(a)))
            q = np.array((x, h, z))
            p = [q + u * .05 + (0, y0, 0), q + u * r * .38 + (0, y0 - .15, 0), q + u * r * .74 + (0, y0 - .14, 0), q + u * r + (0, y0 + .0, 0)]
            tube(p, [.017, .015, .014, .012], GOLD, 4)
            e = q + u * r + (0, y0, 0)
            lathe([(.015, -.02), (.055, .012), (.052, .020), (.022, .016)], e, GOLD, 7, cap=False)
            lathe([(.019, .01), (.018, .13)], e, M.wax, 5)
            lathe([(.006, 0), (.026, .035), (.017, .085), (.001, .15)], e + (0, .125, 0), FLAME_C(), 5, R.uniform(0, 90), cap=False)
            lathe([(0, -.115), (.020, -.075), (0, -.03)], e, glow('C', CHAND, level=.45, shown=(.55, .45, .34)), 4, cap=False)
            S.fx('candle', tuple(round(float(v), 3) for v in e + (0, .13, 0))) if n == 8 and i % 2 == 0 else None
        for i in range(n):  # glass between the arms
            a, b = first + i * math.tau / n, first + (i + 1) * math.tau / n
            for t in (.33, .67):
                w = a + (b - a) * t
                sagg = .15 * 4 * t * (1 - t)
                lathe([(0, -.024), (.017, 0), (0, .024)], (x + math.cos(w) * r * .93, h + y0 - .03 - sagg * .6, z + math.sin(w) * r * .93), glow('C', CHAND, level=.35, shown=(.6, .5, .4)), 4, cap=False)


def skirt(x0, z0, x1, z1, h, drop, mat):
    """The cloth's hanging sides, in soft folds, south and east (the others are never seen)."""
    for ax in ('z', 'x'):
        a, b = (x0, x1) if ax == 'z' else (z0, z1)
        n = round((b - a) / .13)
        at = z1 if ax == 'z' else x1
        v, fs, uv = [], [], []
        for y, k in ((h, 0.0), (h - drop * .4, .6), (h - drop, 1.0)):
            for i in range(n + 1):
                d = (.012 + .040 * k * (.5 + .5 * math.cos(i * math.pi + math.sin(i * .7)))) if 0 < i < n else .03 * k + .004
                u = a + (b - a) * i / n
                yy = y + (R.uniform(-.012, .012) if k == 1.0 else 0)
                v.append((u, yy, at + d) if ax == 'z' else (at + d, yy, u))
        for r in range(2):
            for i in range(n):
                q = [(r + 1) * (n + 1) + i, (r + 1) * (n + 1) + i + 1, r * (n + 1) + i + 1, r * (n + 1) + i]
                fs.append(q if ax == 'z' else q[::-1])
                t = [(i * .09, r * .2 + .2), (i * .09 + .09, r * .2 + .2), (i * .09 + .09, r * .2), (i * .09, r * .2)]
                uv += t if ax == 'z' else t[::-1]
        add(v, fs, uv, G.solid_(mat), True)


def hall(S):
    x0, x1, z0, z1, h = TX - 2.42, TX + 2.42, TZ - .56, TZ + .56, .785
    with part('in_furniture'):
        # the table: walnut legs under white linen
        for x in (x0 + .22, TX, x1 - .22):
            for z in (z0 + .16, z1 - .16):
                lathe([(.05, 0), (.075, .05), (.04, .12), (.065, .38), (.075, .62), (.06, .74)], (x, 0, z), WALNUT, 7, cap=False)
        face([(x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1)], LINEN, (0, 1, 0))
        skirt(x0, z0, x1, z1, h, .30, LINEN)
        damask = M.carpet.tinted(.62, .10, .13)
        for a, b, m, y in ((.17, .17, damask, .003), (.17, .145, GOLD.tinted(.9, .74, .40), .005), (-.145, -.17, GOLD.tinted(.9, .74, .40), .005)):
            q = (TZ - .17, TZ + .17) if m is damask else (TZ + min(a, b), TZ + max(a, b))
            face([(x0 - .01, h + y, q[0]), (x1 + .01, h + y, q[0]), (x1 + .01, h + y, q[1]), (x0 - .01, h + y, q[1])], m, (0, 1, 0))
        face([(x1 + .045, h, TZ - .17), (x1 + .045, h, TZ + .17), (x1 + .055, h - .36, TZ + .17), (x1 + .055, h - .36, TZ - .17)], damask, (1, 0, 0))
        S.piece('table', (3, 4), (5, 1))
        for i in range(4):
            for s, cell in ((-1, ((3, 4, 6, 7)[i], 3)), (1, ((3, 4, 6, 7)[i], 5))):
                x = TX + (i - 1.5) * 1.16 + R.uniform(-.02, .02)
                z = TZ + s * (.84 + (.18 if (i, s) == (2, 1) else 0) + R.uniform(0, .04))
                a = R.uniform(-3, 3) + (14 if (i, s) == (2, 1) else 0)
                dining_chair(S, x, 0, z, (0 if s < 0 else 180) + a, cell, 'S' if s < 0 else 'N')
        for s, cell in ((-1, (2, 4)), (1, (8, 4))):  # the host's and the hostess's: the same chair, a hand higher
            dining_chair(S, TX + s * 2.80, 0, TZ, 90 if s < 0 else -90, cell, 'E' if s < 0 else 'W', s=1.10)
    with part('in_laid'):
        spots = [(TX + (i - 1.5) * 1.16, TZ + s * .38, (0, s)) for i in range(4) for s in (-1, 1)] + [(TX + s * 2.18, TZ, (s, 0)) for s in (-1, 1)]
        for k, (x, z, (a, b)) in enumerate(spots):
            lathe([(.075, 0), (.135, .016), (.137, .022), (.08, .010), (0, .010)], (x, h + .001, z), PORCELAIN, 14, cap=False)
            lathe([(.137, .0225), (.124, .0195)], (x, h + .0015, z), GOLD, 14, cap=False)
            r = (b, -a)  # to the right of who sits there
            if k in (0, 3, 5, 8):
                china('bowl', x, h + .012, z, 0, .72, PORCELAIN.tinted(.96, .97, 1))
                lathe([(.066, .045), (0, .047)], (x, h + .012, z), M.canvas.tinted(.86, .44, .16), 10, cap=False)  # soup
            else:
                cushion(x, h + .016, z, .12, .12, .022, VELVET if k % 2 else M.cloth.tinted(.16, .40, .30), 45, .9)  # a folded napkin
            for q, L in ((.18, .20), (.205, .19), (-.18, .19)):
                u, v, e, g = x + r[0] * q, z + r[1] * q, (.007 if a == 0 else L / 2), (L / 2 if a == 0 else .007)
                face([(u - e, h + .006, v - g), (u + e, h + .006, v - g), (u + e, h + .006, v + g), (u - e, h + .006, v + g)], M.iron.tinted(1.6, 1.6, 1.7), (0, 1, 0))
            made('goblet', x + r[0] * .19 - a * .19, h, z + r[1] * .19 - b * .15, scale=1.15, tints={51: GOLD})
        for x, t in ((TX - 1.42, 20), (TX + 1.42, -15)):
            brass_candles(S, x, h, TZ, t, 1.12, fx=False)
        own('platter_pig', TX, h, TZ, 90)
        own('plate_chicken', TX - .72, h, TZ + .02, 40)
        made('basket', TX + .74, h, TZ, scale=1.05)
        made('flowers', TX - 1.98, h, TZ, scale=.95, tints={54: (.9, 1.1, 1.5)}), made('flowers', TX + 1.96, h, TZ, 120, .95, {54: (.9, 1.1, 1.5)})
        made('apples', TX + 1.10, h, TZ + .02, 30, .95), made('cheese', TX - 1.08, h, TZ - .02, 40, .95)
        made('wine', TX + .34, h, TZ - .16), made('wine', TX - .36, h, TZ + .17, 80)
        made('bread', TX + .38, h, TZ + .16, 25, .8)
    with part('in_chandelier'):
        chandelier(S, TX, 1.86, TZ, H - .24)
    lamp('C', (TX, 1.74, TZ), 290, CHAND, .30, always=True)
    lamp('C', (TX, 1.62, TZ), 80, CHAND, 1.3, 'AREA', to=(0, -1, 0), note=False)
    lamp('C', (TX, 2.32, TZ), 220, CHAND, .5, note=False)
    for x, z in ((2.6, 3.0), (2.9, 6.6), (7.7, 2.4), (8.0, 6.4)):  # what comes back from the walls and the cloth
        lamp('C', (x, 2.1, z), 44, CHAND, .9, note=False)
    with part('in_props'):
        rug_(TX, TZ + .02, 7.0, 3.0, .004, M.carpet.tinted(.74, .13, .15))
        S.piece('carpet', (2, 3), (7, 3))
        rug_(MX, 6.92, 1.9, .95, .004, M.carpet.tinted(.12, .42, .32))
        S.piece('carpet', (6, 6), (1, 1))
        sideboard(S)
        # coats on their pegs beside the cupboard under the stair
        beam((1.26, 1.62, SZ + .03), (1.96, 1.62, SZ + .03), .035, .10, WALNUT, sag=0)
        for x, dye in ((1.44, (.62, .16, .18)), (1.78, (.34, .52, .42))):
            made('cloak', x, .70, SZ + .10, 0, (.72, 1.0, .8), {45: M.cloth.tinted(*dye), 47: M.cloth.tinted(*dye)})
    with part('in_furniture'):
        # the west wall: a carved bench under the window, books, the clock
        oak_bench(S, .66, 0, 5.0, 90, (.80, .14, .16), .97)
        pillow(.66, .50, 4.42, 100, (.95, .72, .26), .92, 10), pillow(.66, .50, 5.56, 80, (.26, .52, .40), .92, 10)
        S.piece('bench', (0, 4), (1, 2), 'E', 'seat', at=(.66, 5.0))
        own('bookshelf', F + .38, 0, 6.70, 'E')
        S.piece('bookshelf', (0, 6), (1, 1), 'E')
        brass_candles(S, F + .42, 1.90, 6.42, 90, 1.1, 'B')
        made('books', F + .42, 1.89, 6.98, 70, 1.15)
        own('clock', F + .10, 1.58, 3.86, 'E', scale=1.18)
        own('floor_light', 8.45, 0, .82, 20)
        S.piece('candle_stand', (8, 0))
        own('portrait_man', 3.88, 1.40, F + .06, 'S', scale=1.18), own('portrait_woman', 7.20, 1.40, F + .06, 'S', scale=1.18)
        wall_lantern(S, 'x', F, 2.45, 1.86, 46)  # lights the stair
    for at, k in (((8.45, 1.72, .92), 46), ((.90, 2.32, 6.42), 44)):
        lamp('B', at, k, CANDLE, .12)
        S.fx('candle', (at[0], 1.80, at[2] - .08)) if at[0] > 1 else None


def rug_(x, z, w, d, h, field, edge=None, mark=None):
    """A knotted rug: its field, a border of the same weave between gilt lines, a row of medallions, corner pieces, a fringe at its short ends."""
    edge = edge or GOLD.tinted(.74, .58, .32)
    tone = lambda k, lift=0: field.tinted(*[min(1, v * k + lift) for v in field.tint])
    lie = lambda k, y, m: face([(x - w / 2 + k, y, z - d / 2 + k), (x + w / 2 - k, y, z - d / 2 + k), (x + w / 2 - k, y, z + d / 2 - k), (x - w / 2 + k, y, z + d / 2 - k)], m, (0, 1, 0))
    small = min(w, d) < 1.2
    b = .15 if small else .24
    for k, y, m in ((0, .004, tone(.35)), (.03, .006, edge), (.05, .008, tone(.42)), (b, .010, edge), (b + .025, .012, field)):
        lie(k, h + y, m)
    long = w > d
    L, B = (max(w, d) - 2 * b - .1), (min(w, d) - 2 * b - .1)
    put = (lambda u, v: (x + u, z + v)) if long else (lambda u, v: (x + v, z + u))
    def diamond(u, v, a, c_, y, m):
        q = [put(u - a, v), put(u, v - c_), put(u + a, v), put(u, v + c_)]
        face([(p[0], h + y, p[1]) for p in q], m, (0, 1, 0))
    n = max(1, round(L / (B * 1.25)))
    for i in range(n):
        u, a, c_ = (i - (n - 1) / 2) * L / n, L / n * .46, B * .47
        for k, m, y in ((1.0, edge, .014), (.94, tone(.40), .015), (.70, edge, .016), (.66, tone(1.25, .06), .017), (.30, edge, .018), (.24, tone(.40), .019)):
            diamond(u, 0, a * k, c_ * k, y, m)
    for i in range(n + 1):  # half stars between them
        u = (i - n / 2) * L / n
        for s in (-1, 1):
            if 0 < i < n:
                diamond(u, s * B * .40, .09 * B, .07 * B, .014, edge), diamond(u, s * B * .40, .05 * B, .04 * B, .016, tone(.35))
    m_ = round(2 * (w + d) / .56)
    for i in range(m_):  # small flowers in the border
        t = (i + .5) / m_ * 2 * (w + d)
        q = b / 2 + .012
        for (a0, c0), (da, dc), ln in (((x - w / 2, z - d / 2 + q), (1, 0), w), ((x + w / 2 - q, z - d / 2), (0, 1), d), ((x + w / 2, z + d / 2 - q), (-1, 0), w), ((x - w / 2 + q, z + d / 2), (0, -1), d)):
            if t < ln:
                if b < t < ln - b:
                    p, e = (a0 + da * t, c0 + dc * t), b * .20
                    face([(p[0] - e, h + .012, p[1]), (p[0], h + .012, p[1] - e), (p[0] + e, h + .012, p[1]), (p[0], h + .012, p[1] + e)], edge if i % 2 else tone(1.25, .06), (0, 1, 0))
                break
            t -= ln
    ends = M.canvas.tinted(.90, .78, .56)
    n = round(min(w, d) / .12)
    for s in (-1, 1):
        for i in range(n):
            v, u = (i + .5 - n / 2) * (min(w, d) - .04) / n, s * max(w, d) / 2
            q = [put(u, v - .032), put(u, v + .032), put(u + s * .075, v + .024 + R.uniform(-.01, .01)), put(u + s * .075, v - .018)]
            face([(p[0], h + .003, p[1]) for p in q], ends, (0, 1, 0))


def sideboard(S):
    """Three of the owner's carved fronts under one slab of marble, below the window: silver, flowers, fruit, wine and candles on it."""
    a, b, z = 4.10, 6.90, F + .54
    n = 3
    for i in range(n):
        panels(a + (b - a) * (i + .5) / n, 0, F + .02, (b - a) / n + .012, .90, .50)
    marble_top(a - .05, F + .02, b + .05, z + .06, .885)
    S.piece('shelf', (4, 0), (3, 1))
    top = .932
    for x, t in ((a + .30, 12), (b - .30, -12)):
        brass_candles(S, x, top, F + .27, t, 1.2)
    lamp('C', (a + .30, top + .62, F + .46), 19, CHAND, .05, note=False), lamp('C', (b - .30, top + .62, F + .46), 19, CHAND, .05, note=False)
    made('flowers', TX - .05, top, F + .27, 30, 1.35, {54: SILVER})
    made('apples', TX + .52, top, F + .30, 0, 1.0, {12: SILVER})
    for i, x in enumerate((TX - .78, TX - .64)):
        made('wine', x, top, F + .22 + .07 * i, 40 * i)
    for x, d in ((TX - .48, .16), (TX - .40, .30), (TX + .86, .20)):
        made('goblet', x, top, F + .06 + d, scale=1.05, tints={51: SILVER})
    S.prop_slot('shelf', (TX + .22, top, F + .34), .08)


def kitchen(S):
    with part('in_furniture'):
        S.piece('cooking_pot', (10, 0), (2, 2), 'S', 'workstation', use=(10, 2), craft='cooking')
        own('shelf_bottles', 9.80, 1.32, F + .22, 'S', scale=.98), own('shelf_herbs', 12.30, 1.28, F + .20, 'S', scale=(.84, .98, .98))
        S.piece('shelf', (12, 0))
        made('st_barrel', 9.52, 0, .72, 30, 1.32, {8: (1.5, 1.3, 1.2), 9: (1.2, 1.1, 1.0)})
        S.piece('barrel', (9, 0))
        worktable(S, 11.32, 3.95)
        own('stool', 11.30, 0, 5.22, 30, (1.0, .84, .70), (1, .70, 1))
        S.piece('stool', (11, 5), (1, 1), 'N', 'seat', at=(11.30, 5.22))
        cupboard(S)
        # (the owner, 30 December: an oven in the terrace villa)
        craft.station_oven(S, 9.72, 3.42, 'E', scale=.84, cell=(9, 3), size=(1, 1), use=(10, 3), power=.5), craft.station_quern(S, 12.28, 2.62, 'W')
        # the iron kettle of the owner's cooking place, off the fire
        own('st_cooking_pot', 11.55, .05, 1.36, 20, None, .78, only=lambda p: .29 < p[1] < .95 and math.hypot(p[0], p[2]) < .37 and not (p[1] > .72 and abs(p[2]) > .10), mid=(0, .30, 0))
    with part('in_walls'):
        stone_flue()
    with part('in_props'):
        c.hearth_fire(None, 11.05, .10, .88, .20, 0, (0, 0, 1))
        LAMPS.pop()
        lamp('A', (11.05, .50, 1.10), 44, WARM, .14, always=True)
        lamp('A', (11.05, 1.0, 2.2), 46, WARM, .5, note=False)
        S.fx('flame', (11.05, .18, .92), .40), S.fx('embers', (11.05, .25, .92))
        own('wood_pile', 12.28, 0, .74, 0, None, (.58, .86, .62))
        made('sack', 12.42, 0, 1.42, 0, 1.15, {47: (1.0, .86, .68)})
        h, X, Z = KTOP, 11.32, 3.95
        made('bread', X - .12, h, Z + .60, 20, 1.15), made('bread', X + .16, h, Z + .46, 80, .95)
        obox((X + .02, h + .015, Z + .04), (.30, .03, .46), M.oak.tinted(1, .86, .70), 8)
        made('cheese', X + .02, h + .03, Z + .02, 30, 1.0)
        made('bowl_stew', X - .16, h, Z - .42, 0, 1.05), made('jug', X + .22, h, Z - .56, 200, 1.1), made('rag', X + .24, h + .002, Z - .20, 30)
        S.prop_slot('table_top', (X - .22, h, Z - .72), .08)
        c.candle(None, X + .02, h, Z - .70, 0)
        S.fx('candle', (X + .02, h + .12, Z - .70)), lamp('B', (X + .02, h + .30, Z - .66), 20, CANDLE, .05)
        wall_lantern(S, 'x', 9.08, 2.45, 1.52, 34, .95)


KTOP = .80


def worktable(S, x, z):
    """The cook's table: the one of the owner's booth, its length towards the fire."""
    own('booth', x, 0, z, 90, (1.0, .82, .66), (1.02, KTOP / .885, .80), only=lambda p: abs(p[2]) < .515)
    S.piece('table', (11, 3), (1, 2))


def cupboard(S):
    """Along the low wall: two of the owner's carved fronts with an oak top, china and copper on it."""
    x, a, b = 9.12, 1.34, 2.60
    for i in range(1):
        panels(x, 0, a + (b - a) * (i + .5) / 1, (b - a) / 1 + .01, .93, .48, 90, (1.0, .80, .64))
    top = .93
    china('jug', x + .20, top, a + .24, 200, 1.25), china('bowl', x + .26, top, a + .56, 0, 1.25)
    made('bowl', x + .26, top + .035, a + .56, 40, 1.05, {12: M.marble.tinted(.44, .62, 1)})
    for i in range(4):
        lathe([(.06, .004 + i * .018), (.135, .016 + i * .018), (.137, .022 + i * .018), (.08, .014 + i * .018)] + ([(0, .014 + i * .018)] if i == 3 else []), (x + .24, top, a + .96), PORCELAIN if i % 2 else M.marble.tinted(.50, .68, 1), 12, cap=False)
    made('jug', x + .20, top, a + 1.16, 160, 1.1, {54: M.copper.tinted(1, .84, .70)})
    S.piece('shelf', (9, 1), (1, 2), 'E')


def stone_flue():
    """The hearth and its hood up to the ceiling: the same limestone as the walls and the chimney over the roof."""
    x0, x1, z, m = 10.32, 11.78, 1.12, 11.05
    ashlar('z', z, x0, x1, 0, 1.30, [(m - .46, m + .46, .08, .98)], .44, .26, .035), ashlar('x', x1, F, z, 0, 1.30, long=.44, high=.26, d=.035)
    soot = M.mortar.tinted(.10, .08, .07)
    for q, n in (([(m - .47, 0, .52), (m + .47, 0, .52), (m + .47, 1.0, .52), (m - .47, 1.0, .52)], (0, 0, 1)), ([(m - .47, 0, z), (m - .47, 0, .52), (m - .47, 1.0, .52), (m - .47, 1.0, z)], (1, 0, 0)),
                 ([(m - .47, .08, z), (m + .47, .08, z), (m + .47, .08, .52), (m - .47, .08, .52)], (0, 1, 0))):
        face(q, soot, n)
    G.arch('z', z - .03, m, .80, .94, .16, 7, .22, .14, None)
    n = 3
    for i in range(n):  # the hearthstone
        slab(x0 - .04 + (x1 - x0 + .08) * i / n + .004, z - .04, x0 - .04 + (x1 - x0 + .08) * (i + 1) / n - .004, z + .40, .05, .07, lime(.98))
    beam((x0 - .10, 1.37, z - .30), (x1 + .10, 1.37, z - .30), .78, .13, WALNUT, sag=0)
    a, b, y, zz = x0 + .16, x1 - .16, H - .02, .92  # the hood draws in to the ceiling
    ashlar('z', zz, a, b, 1.44, y, long=.42, high=.27, d=.035), ashlar('x', b, F, zz, 1.44, y, long=.42, high=.27, d=.035)
    face([(a, y, F), (b, y, F), (b, y, zz), (a, y, zz)], lime(.8), (0, 1, 0))
    for i, x, k in (('jug', x0 + .10, 1.0), ('bowl', x0 + .36, .9), ('candle_stub', x1 - .12, 1.0), ('jug', x1 - .34, .8)):
        made(i, x, 1.435, 1.24, R.uniform(0, 360), k)


# ---- the terrace ---------------------------------------------------------------------------------------------------------------
EDGE = 10.80                 # the balustrade's line; the wall under it ends at 11
STEP0, STEP1 = MX - .84, MX + .84
PIERS = [(.20, EDGE), (2.90, EDGE), (STEP0 - .20, EDGE), (STEP1 + .20, EDGE), (10.10, EDGE), (12.80, EDGE)]


def terrace(S):
    with part('base'):
        # what it stands on: one stone, one wall, from the back corner of the house to the street
        gate = [(STEP0 - .02, STEP1 + .02, -.7, .1)]
        ashlar('z', D - .04, 0, W, -RISE - .06, -.10, gate, .60, .28, .05)
        ashlar('x', W - .04, 0, D - .04, -RISE - .06, -.10, (), .60, .28, .05)
        # its moulded edge
        for a, b in ((-.02, STEP0), (STEP1, W + .03)):
            n = round((b - a) / .95)
            for i in range(n):
                slab(a + (b - a) * i / n + .004, D - .34, a + (b - a) * (i + 1) / n - .004, D + .06, .0, .10, lime(1.08))
        n = 11
        for i in range(n):
            z0, z1 = (D - .34) * i / n, (D - .34) * (i + 1) / n
            if z0 < HD - .4:
                slab(W - .30, z0 + .004, W + .06, z1 - .004, -.0, .10, lime(1.08))
            else:
                slab(W - .34, z0 + .004, W + .06, z1 - .004, .0, .10, lime(1.08))
        paving()
        steps_(S)
        for i, (x, z) in enumerate(PIERS):
            pier(x, z, 0, .78, .17)
        for a, b in zip(PIERS[:3], PIERS[1:3]):
            balustrade('z', EDGE, a[0] + .17, b[0] - .17)
        for a, b in zip(PIERS[3:], PIERS[4:]):
            balustrade('z', EDGE, a[0] + .17, b[0] - .17)
        balustrade('x', 12.80, HD + .28, EDGE - .17)
        pier(12.80, HD + .16, 0, .78, .15)
        balustrade('x', .20, HD + .1, EDGE - .17)
        for i in (0, 1, 4, 5):
            urn(*((PIERS[i][0], .90, PIERS[i][1])), .95)
        for i in (2, 3):  # lanterns light the steps
            c.lantern(S, PIERS[i][0], .90, PIERS[i][1], 0, 1.35)
        lamp('B', (PIERS[2][0], 1.42, EDGE + .02), 34, CANDLE, .08), lamp('B', (PIERS[3][0], 1.42, EDGE + .02), 34, CANDLE, .08)
        lamp('B', (MX, .55, D + 1.1), 14, CANDLE, .3, note=False)
        green(S)
        dice(301)
        garden_table(S)
        bench_(S)


def paving():
    """Pale and blue-grey flags, corner to corner, their two seen edges worn round."""
    x0, x1, z0, z1, n, m = .0, W - .34, HD, D - .34, 22, 5
    face([(x0, -.03, z0), (x1, -.03, z0), (x1, -.03, z1), (x0, -.03, z1)], JOINT.tinted(.38, .37, .35), (0, 1, 0))
    blue = M.mortar.tinted(.44, .54, .70)
    for i in range(n):
        for j in range(m):
            a, b, e, g = x0 + (x1 - x0) * i / n + .005, z0 + (z1 - z0) * j / m + .005, x0 + (x1 - x0) * (i + 1) / n - .005, z0 + (z1 - z0) * (j + 1) / m - .005
            y, k = R.uniform(-.006, .004), .016
            v = [(a, y, b), (e - k, y, b), (e - k, y, g - k), (a, y, g - k), (e, y - .02, b), (e, y - .02, g), (a, y - .02, g)]
            ou, ov = R.random(), R.random()
            add(v, [[3, 2, 1, 0], [2, 5, 4, 1], [6, 5, 2, 3]], [(v[q][0] / 3 + ou, v[q][2] / 3 + ov) for t in ([3, 2, 1, 0], [2, 5, 4, 1], [6, 5, 2, 3]) for q in t], G.solid_(shade(blue if (i + j) % 2 else LIME, .88, 1.08)))
    slab(STEP0 + .01, D - .34, MX - .004, D - .02, .0, .16, lime(1.06)), slab(MX + .004, D - .34, STEP1 - .01, D - .02, .0, .16, lime(1.06))


def steps_(S):
    """Three steps below the terrace's own edge, down to the street, between two low walls. Each a shade darker than the flags above, so that they count from afar."""
    rise, go = RISE / 4, .27
    for i in range(3):
        h, z = -rise * (i + 1), D - .04 + go * i
        n = 3 if i % 2 else 2
        for k in range(n):
            a, b = STEP0 + (STEP1 - STEP0) * k / n, STEP0 + (STEP1 - STEP0) * (k + 1) / n
            slab(a + .004, z - .06, b - .004, z + go, h + R.uniform(-.004, .003), rise + .05, lime((.80, .70, .60)[i]), .034)
    for s, x in ((-1, STEP0 - .16), (1, STEP1 + .16)):
        e = D - .04 + go * 3 + .02
        ashlar('x', x + .15, D, e, -RISE - .06, -.24, (), .40, .2, .02), ashlar('z', e, x - .15, x + .15, -RISE - .06, -.24, (), .5, .2, .02)
        slab(x - .19, D + .0, x + .19, e + .05, -.16, .09, lime(1.08), .02)
        G.pot(x, -.16, e - .20, .74)


def green(S):
    """Roses and lavender at the wall's foot, box cones in white tubs beside the windows."""
    ground = -RISE - .02
    def bed(ax, a, b, off):
        u, last = a, None
        while u < b:
            kind = R.choice([k for k in ('lavender', 'rose', 'low', 'lavender') if k != last])
            last, w = kind, R.uniform(.40, .70)
            x, z = (u + w / 2, D + off) if ax == 'z' else (W + off, u + w / 2)
            if kind == 'lavender':
                for i in range(3):
                    d = (i - 1) * w * .3
                    G.lavender(x + (d if ax == 'z' else 0), ground, z + (0 if ax == 'z' else d), 4, R.uniform(.36, .48))
            else:
                G.bush(x, ground + .10, z, w * .46, 11 if kind == 'rose' else 8, .85, (.17, .25), G.GREENS[:4], .17 if ax == 'z' else None)
                if kind == 'rose':
                    roses(x, ground + .20, z + .06, w * .40, 7)
            u += w + R.uniform(.02, .22)
    bed('z', .3, STEP0 - .55, .20), bed('z', STEP1 + .55, W - .1, .20), bed('x', HD + .3, D - .4, .20)
    for x, z in ((4.20, 8.62), (8.80, 8.62)):
        planter(x, z)


def planter(x, z, s=.36):
    """A little orange tree in a clay pot, as the garden tavern's."""
    G.small_tree(x, .0, z, .70, 54, 5)


def garden_table(S):
    """The owner's round table with three of his chairs, wine for two."""
    x, z, h = 10.50, 9.42, .72
    own('table_round', x, 0, z, 20, OUT_WOOD, (.70, h / .785, .70), share=.55)
    S.piece('round_table', (10, 9))
    S.prop_slot('table_top', (x, h, z), .30)
    for dx, dz, turn, cell in ((-.86, .04, 90, (9, 9)), (.86, -.04, -90, (11, 9)), (.02, -.86, 0, (10, 8))):
        dining_chair(S, x + dx, 0, z + dz, turn + R.uniform(-8, 8), cell, {90: 'E', -90: 'W', 0: 'S'}[turn], s=.98, tint=OUT_WOOD, share=.42)
    made('flowers', x, h, z, 20, .85, {54: PORCELAIN})
    for a in (.8, 3.4):
        made('goblet', x + math.cos(a) * .30, h, z + math.sin(a) * .30, scale=1.1, tints={51: GOLD})
    made('wine', x - .16, h, z - .20), made('candle_stub', x + .10, h, z - .24, scale=.9)
    S.fx('candle', (x + .10, h + .14, z - .24)), lamp('B', (x + .10, h + .34, z - .20), 9, CANDLE, .04)


def bench_(S):
    """The owner's carved bench against the house, two pillows left on it."""
    x, z = 2.45, HD + .38
    oak_bench(S, x, 0, z, 0, (.78, .14, .16), .92, OUT_WOOD)
    pillow(x - .52, .50, z + .02, -8, (.92, .74, .34), .9, 8)
    S.piece('bench', (2, 8), (1, 1), 'S', 'seat', at=(x, z))


# ---- what is taken off when the house opens ------------------------------------------------------------------------------------
DOOR = (6.0, 7.0)
SOUTH = [(1.45, .55, .80, 1.95, .20), (3.45, .55, .80, 1.95, 0), (9.62, .55, .80, 1.95, .16), (11.62, .55, .80, 1.95, 0)]
EAST = [(1.9, .85, .72, 1.55, .25), (5.9, .55, .80, 1.95, 0)]


def front(S):
    holes = lambda ws: [(m - w / 2, m + w / 2, low, low + h) for m, low, w, h, _ in ws]
    with part('stub'):
        ashlar('z', HD, 0, DOOR[0], 0, .40, (), .60, .20, .035), ashlar('z', HD, DOOR[1], W, 0, .40, (), .60, .20, .035)
        ashlar('x', W, 0, HD, 0, .40, (), .60, .20, .035)
        for a, b in ((0, DOOR[0]), (DOOR[1], W)):
            n = round((b - a) / .95)
            for i in range(n):
                slab(a + (b - a) * i / n + .004, HD - F - .02, a + (b - a) * (i + 1) / n - .004, HD + .05, .47, .08, lime(1.08))
        for i in range(8):
            slab(W - F - .02, (HD - F) * i / 8 + .004, W + .05, (HD - F) * (i + 1) / 8 - .004, .47, .08, lime(1.08))
        for a, s in ((DOOR[0], 1), (DOOR[1], -1)):
            box(a - .02 if s > 0 else a - .005, -.02, HD - F, a + .005 if s > 0 else a + .02, .40, HD + .03, lime())
        for a, b in ((F, DOOR[0]), (DOOR[1], W - F)):  # (their inner faces look away; the light must not pass)
            face([(a, 0, HD - F), (b, 0, HD - F), (b, .40, HD - F), (a, .40, HD - F)], IVORY, (0, 0, -1))
    with part('front_wall'):
        top = H - .12
        ashlar('z', HD - .004, 0, W, .39, top, [(DOOR[0], DOOR[1], 0, 2.42)] + holes(SOUTH), .72, .32, .035)
        ashlar('x', W - .004, 0, HD, .39, top, holes(EAST), .72, .32, .035)
        # a plinth in front of the low wall that stays: that one is lit as a room is, and would show as a grey band
        ashlar('z', HD + .014, 0, W + .05, 0, .50, [(DOOR[0] - .29, DOOR[1] + .29, -.1, .6)], .72, .25, .048, tone=(.92, 1.10))
        ashlar('x', W + .014, 0, HD + .05, 0, .50, (), .72, .25, .048, tone=(.92, 1.10))
        for ax, at, a, b in (('z', HD, 0, W + .10), ('x', W, 0, HD + .10)):  # the string course under the jetty
            bar(ax, at, a, top, b, top + .05, .07, lime(1.08)), bar(ax, at, a, top + .05, b, top + .13, .13, lime(1.10))
        for i, (m, low, w, h, cu) in enumerate(SOUTH):
            tall_window('z', HD - .01, m, low, w, h, .22, (.85, 1.0, 1.0, .8)[i], cu)
        for i, (m, low, w, h, cu) in enumerate(EAST):
            tall_window('x', W - .01, m, low, w, h, .22, (.6, .75)[i], cu)
        for x, z, k in ((1.45, HD + .6, 8), (3.45, HD + .6, 9), (9.62, HD + .6, 9), (11.62, HD + .6, 8)):
            lamp('B', (x, 1.4, z), k, CANDLE, .35, note=False)
        for z in (1.9, 5.9):
            lamp('B', (W + .55, 1.4, z), 6, CANDLE, .35, note=False)
        porch(S)
        climbing_rose([(.42, 0, HD), (.40, 1.2, HD), (.55, 2.2, HD), (.95, 2.72, HD), (2.4, 2.80, HD)], (0, 0, 1), 58, .17, .5)
        climbing_rose([(W, -.0, 7.35), (W, 1.3, 7.42), (W, 2.3, 7.30), (W, 2.76, 6.6), (W, 2.72, 4.6)], (1, 0, 0), 64, .18, .5)
    with part('front_door'):
        door_leaves()


def door_leaves():
    """Two leaves of wine-red panels, a lit pane in each, brass knobs."""
    z = HD - .03
    for s in (-1, 1):
        a, b = (MX - .47, MX - .008) if s < 0 else (MX + .008, MX + .47)
        box(a, .02, z - .03, b, 2.06, z + .02, WINE)
        for y0, y1 in ((.14, .52), (.62, .98)):
            for q in ((a + .07, y0, b - .07, y0 + .03), (a + .07, y1 - .03, b - .07, y1), (a + .07, y0, a + .10, y1), (b - .10, y0, b - .07, y1)):
                bar('z', z, *q, .042, WINE.tinted(.78, .18, .20))
        face([(a + .09, 1.12, z + .024), (b - .09, 1.12, z + .024), (b - .09, 1.94, z + .024), (a + .09, 1.94, z + .024)], glow('B', level=.8, shown=G.PANE_), (0, 0, 1))
        for q in ((a + .06, 1.09, b - .06, 1.12), (a + .06, 1.94, b - .06, 1.97), (a + .06, 1.12, a + .09, 1.94), (b - .09, 1.12, b - .06, 1.94), ((a + b) / 2 - .01, 1.12, (a + b) / 2 + .01, 1.94), (a + .09, 1.52, b - .09, 1.54)):
            bar('z', z, *q, .045, WINE.tinted(.78, .18, .20))
        lathe([(.012, 0), (.03, .02), (.0, .05)], (MX + s * .075, 1.03, z + .02), GOLD, 7, 0, 90, cap=False)


COL = [(4.90, 9.02), (8.10, 9.02)]


def porch(S):
    """The door in its arch, two round columns that carry the bay, a lantern between them."""
    z = HD
    for s in (-1, 1):  # jambs
        y = .0
        while y < 2.05:
            q = min(R.uniform(.26, .34), 2.08 - y)
            k = R.choice([.18, .28])
            u = MX + s * .5
            bar('z', z, min(u, u + s * k), y + .005, max(u, u + s * k), y + q - .005, .085, lime(1.06))
            y += q
    arc = G.arch('z', z - .02, MX, 2.08, 1.02, .32, 9, .26, .20)
    face([(6.0, 2.06, z - .012), (7.0, 2.06, z - .012)] + [(min(max(u, 6.0), 7.0), y, z - .012) for u, y in arc[::-1]], glow('B', level=.85, shown=G.PANE_), (0, 0, 1))
    for a in (-.5, 0, .5):
        beam((MX + math.sin(a) * .06, 2.08, z + .01), (MX + math.sin(a) * .40, 2.08 + math.cos(a) * .30, z + .01), .025, .025, WINE, sag=0)
    bar('z', z, 5.99, 2.04, 7.01, 2.10, .05, WINE)
    for x, q in COL:
        box(x - .23, 0, q - .23, x + .23, .16, q + .23, lime(1.05))
        lathe([(.205, .16), (.21, .20), (.165, .25), (.175, .29), (.165, .34), (.172, 1.2), (.145, 2.34), (.165, 2.37), (.15, 2.40), (.20, 2.50)], (x, 0, q), lime(1.04), 12, cap=False)
        box(x - .23, 2.50, q - .23, x + .23, 2.62, q + .23, lime(1.08))
    a, b, e = BAY
    for y0, y1, d in ((2.62, 2.80, .0), (2.80, 2.90, .06), (2.90, 3.02, .12)):  # the architrave
        box(a + .06 - d, y0, 8.80, b - .06 + d, y1, 9.24 + d * .6, lime(1.07))
    for x0, x1 in ((a + .06, a + .46), (b - .46, b - .06)):
        for y0, y1, d in ((2.62, 2.80, .0), (2.80, 2.90, .06), (2.90, 3.02, .12)):
            box(x0 - d, y0, HD, x1 + d, y1, 8.80, lime(1.07))
    planks(a + .1, HD, b - .1, 9.2, 3.0, WHITE, .3, under=False)
    c.lantern(S, MX, 2.02, 8.62, 0, 1.3, hang=.42)
    lamp('B', (MX, 1.92, 8.66), 46, CANDLE, .10)
    for x in (5.42, 7.58):  # and one at each side of it
        tube([(x, 1.98, HD), (x, 2.10, HD + .10), (x, 2.05, HD + .20), (x, 1.96, HD + .20)], .014, M.iron.tinted(.42, .38, .34), 4)
        box(x - .06, 1.86, HD + .02, x + .06, 2.06, HD + .06, M.iron.tinted(.42, .38, .34))
        c.lantern(S, x, 1.52, HD + .20, 0, 1.15)
        lamp('B', (x, 1.50, HD + .34), 18, CANDLE, .08)


def upper(S):
    """White plaster between walnut timbers, standing out over the stone; the bay over the door."""
    zf, xf = HD + JET, W + JET
    top = EAVE[0] + (EAVE[1] - zf) * (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1]) - .10
    main = main_
    a, b, e = BAY
    with part('up_front'):
        low = H + .02
        wood = DARK
        # south, left and right of the bay
        for x0, x1, wins in ((0, a, (1.45, 3.45)), (b, xf, (9.62, 11.62))):
            posts = [x0 + .10, x1 - .10] + [m + s * .66 for m in wins for s in (-1, 1)]
            framed('z', zf, x0, x1, low, top, posts, WHITE, wood, post=.17, holes=[(m - .42, m + .42, 3.92, 5.02) for m in wins])
            for m in wins:
                for s in (-1, 1):  # curved braces under the sill
                    hewn((m + s * .60, low + .22, zf + .03), (m + s * .12, 3.74, zf + .03), .11, .12, wood, sag=.10, segs=3, up=(0, 0, 1))
                hewn((m - .62, 3.80, zf + .03), (m + .62, 3.80, zf + .03), .12, .12, wood, sag=0)
                upper_window('z', zf, m, 3.96, .80, 1.05, R.choice((.6, .75, .9)), R.choice((0, .22, .3)), boxed=m in (3.45, 9.62))
        # east, under the gable
        za, zb, r = 0, zf, RIDGE[1]
        framed('x', xf, 0, zf, low, 5.62, [.10, 1.35, 2.85, 4.10, 5.10, 6.50, zf - .10], WHITE, wood, post=.17, holes=[(1.70, 2.50, 3.96, 5.01), (5.40, 6.20, 3.96, 5.01)])
        for z0, z1 in ((2.95, 4.0), (4.20, 5.0), (.2, 1.25), (6.6, 8.0)):
            s = 1 if z0 < 4.1 and z0 > 1 or z0 > 6 else -1
            hewn((xf + .03, low + .22, z0 if s > 0 else z1), (xf + .03, 5.30, z1 if s > 0 else z0), .11, .12, wood, sag=.05, segs=3, up=(1, 0, 0))
        for m in (2.10, 5.80):
            upper_window('x', xf, m, 3.96, .80, 1.05, .7, .25, boxed=m > 3)
            hewn((xf + .03, 3.80, m - .62), (xf + .03, 3.80, m + .62), .12, .12, wood, sag=0)
        # the jetty's beam ends under both
        for i in range(7):
            x = .35 + i * .62
            if x < a - .2:
                beam((x, H - .02, HD - .05), (x, H - .02, zf + .10), .13, .15, wood, sag=0)
        for i in range(8):
            x = b + .30 + i * .62
            if x < W:
                beam((x, H - .02, HD - .05), (x, H - .02, zf + .10), .13, .15, wood, sag=0)
        for i in range(13):
            z = .35 + i * .62
            if z < HD:
                beam((W - .05, H - .02, z), (xf + .10, H - .02, z), .13, .15, wood, sag=0)
        # the gable: a collar, a king post, two struts, a round window
        g0 = 5.62
        slope_ = lambda z: main(z) - .12
        face([(xf, g0, zf), (xf, g0, 0), (xf, max(g0, RIDGE[0] - (RIDGE[1] - 0) * .871 - .12), 0), (xf, RIDGE[0] - .12, r), (xf, slope_(zf), zf)], WHITE, (1, 0, 0))
        hewn((xf + .04, g0 + .04, .02), (xf + .04, g0 + .04, zf + .10), .20, .24, wood, sag=0)
        hewn((xf + .04, 7.72, 1.72), (xf + .04, 7.72, 5.98), .15, .17, wood, sag=0)
        hewn((xf + .04, 7.72, r), (xf + .04, RIDGE[0] - .2, r), .15, .17, wood, sag=0, up=(1, 0, 0))
        for s in (-1, 1):
            hewn((xf + .04, g0 + .14, r + s * .72), (xf + .04, 7.64, r + s * .72), .15, .16, wood, sag=0, up=(1, 0, 0))
            hewn((xf + .04, g0 + .16, r + s * 3.3), (xf + .04, 7.64, r + s * .95), .13, .15, wood, sag=.05, segs=3, up=(1, 0, 0))
        upper_window('x', xf, r, 6.18, .90, 1.10, .45, .3)
        bay(S)
        # behind: what keeps the light in
        face([(0, H - .1, .02), (W, H - .1, .02), (W, 6.2, .02), (0, 6.2, .02)], WHITE, (0, 0, -1))
        face([(.02, H - .1, 0), (.02, H - .1, zf), (.02, main(zf) - .1, zf), (.02, RIDGE[0] - .1, r), (.02, 6.2, 0)], WHITE, (-1, 0, 0))


def main_(z):
    k = (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1])
    return RIDGE[0] - abs(z - RIDGE[1]) * k


def bay_(x):
    return BR - abs(x - MX) * (BR - BE) / (BAY[1] + .42 - MX)


def bay(S):
    """The room over the door looks out through three lights under a gable of its own."""
    a, b, e = BAY
    wood, low = DARK, H + .02
    top = bay_(b) - .24
    framed('z', e, a, b, low, top, (a + .09, b - .09, MX - 1.12, MX + 1.12), WHITE, wood, post=.17, holes=[(MX - .96, MX + .96, 3.82, 5.10)])
    for s in (-1, 1):
        hewn((MX + s * 1.72, low + .2, e + .03), (MX + s * 1.22, 5.3, e + .03), .11, .12, wood, sag=.05, segs=3, up=(0, 0, 1))
        for k in (.36, .80):
            hewn((MX + s * k, low + .2, e + .03), (MX + s * k, 3.68, e + .03), .11, .12, wood, sag=0, up=(0, 0, 1))
    hewn((a, 3.72, e + .03), (b, 3.72, e + .03), .13, .13, wood, sag=0)
    upper_window('z', e, MX, 3.86, 1.80, 1.20, 1.0, .16, 3, True)
    framed('x', b, HD + JET, e, low, top, (HD + JET + .10, e - .09), WHITE, wood)
    hewn((b + .03, 3.72, HD + JET), (b + .03, 3.72, e), .13, .13, wood, sag=0)
    hewn((b + .03, low + .2, HD + JET + .16), (b + .03, 3.66, e - .16), .11, .12, wood, sag=.04, up=(1, 0, 0))
    # its gable
    face([(a, top - .02, e), (b, top - .02, e), (MX, BR - .10, e)], WHITE, (0, 0, 1))
    hewn((a - .06, top, e + .04), (b + .06, top, e + .04), .20, .22, wood, sag=0)
    hewn((MX, 7.28, e + .03), (MX, BR - .22, e + .03), .13, .14, wood, sag=0, up=(0, 0, 1))
    for s in (-1, 1):
        hewn((MX + s * 1.45, top + .1, e + .03), (MX + s * .34, 7.0, e + .03), .12, .14, wood, sag=.05, segs=3, up=(0, 0, 1))
    n = 12  # a round window in a stone ring
    q = [(MX + math.cos(i * math.tau / n) * .26, 6.72 + math.sin(i * math.tau / n) * .26, e + .02) for i in range(n)]
    face(q, glow('B', level=.6, shown=G.PANE_), (0, 0, 1))
    for i in range(n):
        a0 = (i + .5) * math.tau / n
        p = lambda r: (MX + math.cos(a0) * r, 6.72 + math.sin(a0) * r, e + .05)
        beam(p(.26), p(.40), .12, .16, lime(1.06), sag=0, up=(-math.sin(a0), math.cos(a0), 0))
    bar('z', e, MX - .012, 6.46, MX + .012, 6.98, .045, IVORY), bar('z', e, MX - .26, 6.708, MX + .26, 6.732, .045, IVORY)
    lamp('B', (MX, 4.4, e + .6), 10, CANDLE, .4, note=False)


def carved(p, q, name=None, drop=.26, side=1):
    """A barge board with a scalloped lower edge along the end of a slope."""
    p, q = np.array(p, float), np.array(q, float)
    beam(p - (0, .08, 0), q - (0, .08, 0), .07, drop, WINE.tinted(.50, .10, .13), sag=0)
    beam(p - (0, .08 + drop * .56, 0), q - (0, .08 + drop * .56, 0), .10, .05, IVORY, sag=0)


def roof(S):
    zf, xf = HD + JET, W + JET
    main, a, b, e = main_, *BAY
    half = BAY[1] + .42 - MX
    k = (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1])
    meet = RIDGE[1] + (RIDGE[0] - BR) / k
    L = math.dist(RIDGE, EAVE)
    def keep(x, t):
        z, y = RIDGE[1] + t * (EAVE[1] - RIDGE[1]), RIDGE[0] + t * (EAVE[0] - RIDGE[0])
        if abs(x - MX) < half and y < bay_(x) - .10:
            return False
        return not any(abs(x - d) < .50 and 5.72 < z < 6.55 for d in DORMERS)
    slates(-.42, xf + .42, RIDGE, EAVE, 'roof_%d', keep=keep, bands=(3, 4, 5, 10, 11, 12))
    slates(meet - .5, e + .42, (BR, MX), (BE, MX + half), 'roof_%d', 'z', keep=lambda z, t: main(z) < bay_(MX + t * half) + .22, bands=(3, 4), sag=.03)
    with part('roof_0'):
        under = SLATES[5].tinted(.10, .14, .24)
        # boards under the slates, and what closes the eaves
        face([(-.38, main(z_) - .06, z_) for z_ in (RIDGE[1], EAVE[1] - .03)] + [(xf + .38, main(z_) - .06, z_) for z_ in (EAVE[1] - .03, RIDGE[1])], under, (0, 1, 1))
        for x0, x1 in ((-.38, a), (b, xf + .38)):
            beam((x0, EAVE[0] - .13, EAVE[1] - .08), (x1, EAVE[0] - .13, EAVE[1] - .08), .07, .15, IVORY, sag=0)
            n = round((x1 - x0) / .62)
            for i in range(n):  # carved brackets under the eaves
                x = x0 + (x1 - x0) * (i + .5) / n
                if x < xf and not b < x < MX + half + .12:
                    beam((x, EAVE[0] - .10 + .34, zf + .02), (x, EAVE[0] - .06, EAVE[1] - .10), .09, .13, DARK, sag=0)
        face([(MX, BR - .07, meet - .3), (MX, BR - .07, e + .38), (MX + half - .02, BE - .07, e + .38), (MX + half - .02, BE - .07, HD - .6)], under, (1, 1, 0))
        face([(MX, BR - .07, meet - .3), (MX, BR - .07, e + .38), (MX - half, BE - .07, e + .38), (MX - half, BE - .07, HD - .6)], under, (-1, 1, 0))
        beam((MX + half - .03, BE - .04, HD + JET + .1), (MX + half - .03, BE - .04, e + .40), .07, .15, IVORY, sag=0)
        for s in (-1, 1):
            carved((MX + s * (half + .02), BE - .06, e + .40), (MX, BR - .03, e + .40))
        for x, h in ((MX, BR - .26), (MX + 1.5, bay_(MX + 1.5) - .22), (MX - 1.5, bay_(MX - 1.5) - .22)):
            beam((x, h, e - .1), (x, h, e + .40), .12, .14, DARK, sag=0)
        ridge_lead((MX, BR + .05, meet - .15), (MX, BR + .05, e + .44), sag=.03)
        finial(MX, BR + .10, e + .40)
        for s in (1,):  # lead in the valley
            q0, q1 = np.array((MX, BR + .02, meet)), np.array((MX + half, BE + .02, RIDGE[1] + (RIDGE[0] - BE) / k))
            w = np.array((.13, 0, 0)), np.array((0, 0, .13))
            face([q0 + w[0], q1 + w[0], q1 + w[1] + (0, .0, 0), q0 + w[1]], LEAD.tinted(.34, .38, .46), (.5, 1, .5))
    with part('roof_1'):
        face([(-.38, main(-.04) - .06, -.04), (xf + .38, main(-.04) - .06, -.04), (xf + .38, RIDGE[0] - .02, RIDGE[1]), (-.38, RIDGE[0] - .02, RIDGE[1])], M.beam, (0, 1, -1))
        ridge_lead((-.44, RIDGE[0] + .05, RIDGE[1]), (xf + .44, RIDGE[0] + .05, RIDGE[1]), .11)
        for z1 in (EAVE[1], -.04):
            carved((xf + .40, main(z1) - .05, z1), (xf + .40, RIDGE[0] - .03, RIDGE[1]))
        for z in (RIDGE[1], 5.6, 7.3, 2.1):
            beam((xf - .1, main(z) - .24, z), (xf + .40, main(z) - .24, z), .12, .14, DARK, sag=0)
        finial(xf + .38, RIDGE[0] + .10, RIDGE[1], 1.15)
        finial(-.36, RIDGE[0] + .10, RIDGE[1], 1.15)
        for d in DORMERS:
            dormer(S, d)
        chimney(10.45, .62, 11.75, 1.42, 6.6, 10.45), chimney(1.10, .62, 2.40, 1.42, 6.6, 10.45)  # (the back slope lies at 6.94 behind them: their feet go into it)
    S.fx('chimney_smoke', (11.1, 11.0, 1.0))


DORMERS = (2.55, 10.62)


def dormer(S, x):
    """A lit window under a small pediment with slates of its own."""
    z, w = 6.52, .46
    b = main_(z)
    face([(x - w, b - .1, z), (x + w, b - .1, z), (x + w, b + .86, z), (x, b + 1.24, z), (x - w, b + .86, z)], IVORY, (0, 0, 1))
    face([(x + w, b - .1, z), (x + w, b + .86, z - .98), (x + w, b + .86, z)], IVORY, (1, 0, 0))
    upper_window('z', z, x, b + .14, .54, .62, .55, 0, 1, frame=IVORY)
    bar('z', z, x - .012, b + .14, x + .012, b + .76, .05, IVORY)
    bar('z', z, x - w - .05, b + .84, x + w + .05, b + .92, .10, IVORY)
    bar('z', z, x - w - .02, b - .06, x + w + .02, b + .02, .10, IVORY)
    lathe([(0, 0), (.055, .0), (.055, .03), (0, .03)], (x, b + 1.04, z + .01), GOLD, 8, 0, 90)
    r, hw = b + 1.36, w + .16
    slates(z - 1.35, z + .20, (r, x), (b + .86, x + hw), 'roof_1', 'z', parts=1, sag=0, wide=.36, step=.24, keep=lambda q, t: main_(q) < r - t * .5 + .16)
    with part('roof_1'):
        face([(x, r - .03, z + .18), (x, r - .03, z - 1.3), (x - hw, b + .83, z - .99), (x - hw, b + .83, z + .18)], SLATES[5], (-1, 1, 0))
        face([(x, r - .03, z + .18), (x, r - .03, z - 1.3), (x + hw, b + .83, z - .99), (x + hw, b + .83, z + .18)], SLATES[5], (1, 1, 0))
        ridge_lead((x, r + .02, z - 1.35), (x, r + .02, z + .22), .06, 0, .8)
        for s in (-1, 1):
            beam((x + s * (hw + .01), b + .84, z + .20), (x, r + .0, z + .20), .06, .11, IVORY, sag=0)


# ---- upstairs ------------------------------------------------------------------------------------------------------------------
def boards(z0, z1, x1, h, mat, start, wide=.29):
    """A floor of boards; every course is one strip with its dark joints in it, so that it takes one piece of the stored light and not twelve."""
    kinds = [mat.tinted(*[v * k for v in mat.tint]) for k in (.76, .87, .95, 1, 1.09)]
    dark, n = mat.tinted(*[v * .22 for v in mat.tint]), max(1, round((z1 - z0) / wide))
    face([(start((z0 + z1) / 2), h - .012, z0), (x1, h - .012, z0), (x1, h - .012, z1), (start((z0 + z1) / 2), h - .012, z1)], dark, (0, 1, 0))
    for i in range(n):
        a, b, x, y = z0 + (z1 - z0) * i / n + .005, z0 + (z1 - z0) * (i + 1) / n - .005, start((z0 + z1) / 2), h + R.uniform(-.003, .003)
        xs, L = [x], x + R.uniform(.5, 2.2)
        while L < x1 - .4:
            xs += [L - .005, L + .005]
            L += R.choice([1.5, 1.9, 2.4, 2.9])
        xs.append(x1)
        v = [(u, y, z) for u in xs for z in (a, b)]
        fs, uv, m = [], [], []
        for j in range(len(xs) - 1):
            fs.append([j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2])
            m.append(G.solid_(R.choice(kinds) if j % 2 == 0 else dark))
            o1, o2 = R.random(), R.random()
            uv += [(xs[j] / 1.6 + o1, o2), (xs[j] / 1.6 + o1, o2 + (b - a) / 1.6), (xs[j + 1] / 1.6 + o1, o2 + (b - a) / 1.6), (xs[j + 1] / 1.6 + o1, o2)]
        add(v, fs, uv, m)


def upstairs(S):
    U = H
    fl = U + .02
    zf = HD + JET
    a, b, e = BAY
    walls = 1.06
    with part('up_in_room'):
        oak = M.oak.tinted(.80, .60, .46)
        boards(F, SZ + .02, W + JET - F, fl, oak, lambda z: 3.42), boards(SZ + .02, 3.42, W + JET - F, fl, oak, lambda z: SX + .02)
        boards(3.42, zf - .05, W + JET - F, fl, oak, lambda z: F), boards(zf - .05, e - .10, b - .10, fl, oak, lambda z: a + .10)
        # the dark below the stair's opening, and the last steps
        w, y0, pit = F - .04, -.04, IVORY.tinted(.16, .13, .11)
        for q, n in (([(w, y0, 3.42), (SX, y0, 3.42), (SX, y0, w), (w, y0, w)], (0, 1, 0)), ([(SX, y0, SZ), (3.42, y0, SZ), (3.42, y0, w), (SX, y0, w)], (0, 1, 0)),
                     ([(w, y0, w), (3.42, y0, w), (3.42, U - .005, w), (w, U - .005, w)], (0, 0, 1)), ([(w, y0, w), (w, y0, 3.42), (w, U - .005, 3.42), (w, U - .005, w)], (1, 0, 0))):
            face(q, pit, n)
        for i in range(2, 6):
            h, x = UP * (10 + i), SX + GO * i
            box(x - .03, h - .045, F, x + GO + .01, h, SZ, WALNUT.tinted(.66, .50, .40), 'z')
            face([(x - .03, h + .004, .44), (x + GO, h + .004, .44), (x + GO, h + .004, 1.00), (x - .03, h + .004, 1.00)], VELVET, (0, 1, 0))
        # the back walls: books and green, a rose room, a blue room
        top = U + 2.62
        rose, sky_ = M.mortar.tinted(1, .42, .42), M.mortar.tinted(.36, .66, 1)
        plaster('x', F, F, zf, U, top, GREEN, .006, holes=[(4.6, 5.8, U + 9, U + 10)]), plaster('z', F, F, 5.0, U, top, GREEN, .006)
        plaster('z', F, 5.0, 9.0, U, top, rose, .006), plaster('z', F, 9.0, W + JET, U, top, sky_, .006)
        panelling('x', .3, zf, U, high=.80), panelling('z', .3, 5.0, U, high=.80), panelling('z', 5.0, 9.0, U, high=.80), panelling('z', 9.0, W + JET, U, high=.80)
        motifs('z', 5.0, 9.0, U + .9, top - .2, [(5.9, 7.9, U, U + 2.0)], mat=M.mortar.tinted(1, .70, .66), step=.56), motifs('z', 9.0, W + .1, U + .9, top - .2, [(10.0, 12.0, U, U + 2.0)], mat=M.mortar.tinted(.70, .90, 1), step=.56)
        cornice('x', .3, zf, top), cornice('z', .3, W + JET, top)
        room_window('x', 6.95, U + .98, 1.0, 1.30)
        # the walls between the rooms: as high as the house where they leave the back wall, then cut down towards who looks in, so that no bed and no step of the stair is hidden
        cap_ = lambda p, q: beam(p, q, .20, .08, WALNUT, sag=0)
        doors = (6.55, 10.55)
        full = 2.62
        for x, m, m2, a0, a1 in ((5.0, rose, GREEN, 1.30, 3.20), (9.0, sky_, rose, .62, 2.05)):
            rim = [(F, full), (a0, full), (a1, walls), (5.08, walls)]  # (z, height) along its top
            for s, look in ((1, m), (-1, m2)):
                face([(x + s * .08, U, F), (x + s * .08, U, 5.08)] + [(x + s * .08, U + y, z) for z, y in rim[::-1]], look, (s, 0, 0))
            panelling('x', F, 5.08, U, x + .075, .80)
            for (z0, y0), (z1, y1) in zip(rim, rim[1:]):
                cap_((x, U + y0 + .03, z0 - (.0 if z0 == F else .02)), (x, U + y1 + .03, z1 + .02))
            beam((x + .02, U, F + .06), (x + .02, U + full, F + .06), .15, .13, IVORY, sag=0)
        u = 4.92
        for d in doors + (None,):
            v = d if d else W + JET - .06
            face([(u, U, 5.06), (v, U, 5.06), (v, U + walls, 5.06), (u, U + walls, 5.06)], GREEN, (0, 0, 1))
            panelling('z', u, v, U, 5.06, .80)
            cap_((u - .04, U + walls + .03, 5.0), (v, U + walls + .03, 5.0))
            u = d + .92 if d else 0
        for d in doors:
            for x in (d, d + .92):
                beam((x, U, 5.0), (x, U + 2.08, 5.0), .11, .16, IVORY, sag=0)
            beam((d - .10, U + 2.12, 5.0), (d + 1.02, U + 2.12, 5.0), .20, .12, IVORY, sag=0)
        beam((W + JET - .10, U + .10, F), (W + JET - .10, U + .10, zf), .20, .22, WALNUT, sag=0)
        beam((0, U + .10, zf - .08), (a, U + .10, zf - .08), .18, .22, WALNUT, sag=0), beam((b, U + .10, zf - .08), (W + JET, U + .10, zf - .08), .18, .22, WALNUT, sag=0)
        beam((a, U + .10, e - .08), (b, U + .10, e - .08), .18, .22, WALNUT, sag=0), beam((b - .06, U + .10, zf - .1), (b - .06, U + .10, e), .16, .22, WALNUT, sag=0), beam((a + .06, U + .10, zf - .1), (a + .06, U + .10, e), .16, .22, WALNUT, sag=0)
        # the rail round the stair
        for p, q in (((SX, 3.44), (SX, SZ)), ((SX, SZ), (3.42, SZ)), ((F, 3.44), (SX, 3.44))):
            n = round(math.dist(p, q) / .19)
            spindles((p[0], fl, p[1]), (q[0], fl, q[1]), n, .86)
            beam((p[0], fl + .90, p[1]), (q[0], fl + .90, q[1]), .075, .07, WALNUT, sag=0)
        for x, z in ((SX, 3.44), (SX, SZ), (3.42, SZ)):
            newel(x, fl, z, 1.02)
    dice(302)
    with part('up_in_furniture'):
        for x in doors:  # the bedrooms' doors stand open
            made('dr_panelled', x + .07, fl - .04, 4.98, 62, (.80, .985, .9), {12: DOOR_WOOD, 51: GOLD})
        cover = lambda p: p[1] > .22 and p[2] > .02 and abs(p[0]) < .61 and p[2] < .655
        wine_, blue_ = M.carpet.tinted(.56, .10, .14), M.cloth.tinted(.22, .36, .66)
        for x, dye, cell in ((6.78, wine_, (6, 0)), (10.78, blue_, (10, 0))):
            own('bed', x, fl, 1.08, 'S', (1.0, .84, .72), .98, paint=[(cover, dye)])
            S.piece('bed', cell, (1, 2), 'S', 'bed', floor=1, at=(x, 1.08))
            own('chest', x, fl, 2.24, 'S', (1.0, .86, .74), .94)
            S.piece('chest', (cell[0], 2), (1, 1), 'S', floor=1, at=(x, 2.24))
        night_table(S, 7.74, fl, .62, (7, 0)), night_table(S, 11.74, fl, .62, (11, 0))
        wardrobe(S, 5.60, fl, (5, 0)), wardrobe(S, 9.60, fl, (9, 0))
        washstand(S, 5.13, fl, 3.00, 90, (5, 2), lift=.76), washstand(S, 12.62, fl, F + .02, 0, (12, 0), lift=.86)
        for x, z, turn, cell, face_, dye in ((8.30, 3.70, -90, (8, 3), 'W', VELVET), (9.50, 3.30, 90, (9, 3), 'E', M.cloth.tinted(.24, .36, .60))):
            dining_chair(S, x, fl, z, turn, cell, face_, dye, floor=1)
        own('portrait_man', 10.78, U + 1.42, F + .06, 'S', scale=1.05), own('portrait_woman', 6.78, U + 1.42, F + .06, 'S', scale=1.05)
        # the library: a case of books, the writing desk under the window, a round table with two chairs to read at
        own('bookshelf', F + .38, fl, 4.62, 'E')
        S.piece('bookshelf', (0, 4), (1, 1), 'E', floor=1, at=(F + .38, 4.62))
        own('st_scribe', F + .56, fl, 6.72, 90, (1.0, .84, .72), (.98, .92, .98))
        S.piece('table', (0, 5), (1, 2), 'E', floor=1, at=(F + .56, 6.72))
        dining_chair(S, 1.86, fl, 6.62, -90, (1, 6), 'W', M.cloth.tinted(.18, .42, .32), floor=1)
        h = .70
        own('table_round', 2.86, fl, 4.62, 15, RED_WALNUT, (.60, h / .785, .60))
        S.piece('round_table', (2, 4), (1, 1), floor=1)
        dining_chair(S, 2.80, fl, 5.42, 176, (2, 5), 'N', M.cloth.tinted(.18, .42, .32), floor=1), dining_chair(S, 3.68, fl, 4.66, -94, (3, 4), 'W', M.cloth.tinted(.18, .42, .32), floor=1)
        brass_candles(S, 2.84, fl + h, 4.52, 30, 1.05, 'B')
        made('books', 2.70, fl + h, 4.86, 30, 1.0), made('map', 3.08, fl + h + .004, 4.72, 60, .7)
        own('tapestry', 2.35, U + .98, F + .05, 'S', scale=1.05), own('shield_swords', F + .09, U + 1.12, 2.05, 'E', scale=1.1)
        lamp('B', (MX, U + 1.5, 8.2), 34, CANDLE, .3, note=False)
        # a carved bench on the gallery between the two doors, a candle stand at its end
        oak_bench(S, 9.02, fl, 5.44, 0, (.26, .50, .38), .98)
        pillow(8.44, fl + .50, 5.46, 6, (.92, .70, .28), .9, 8), pillow(9.62, fl + .50, 5.46, -8, (.80, .16, .18), .9, 8)
        S.piece('bench', (8, 5), (2, 1), 'S', 'seat', floor=1, at=(9.02, 5.44))
        own('floor_light', 12.60, fl, 5.52, 40)
        S.piece('candle_stand', (12, 5), floor=1)
        lamp('B', (12.60, fl + 1.74, 5.66), 34, CANDLE, .12), S.fx('candle', (12.60, fl + 1.78, 5.50))
        # the bay's seat
        box(a + .16, U, 8.82, b - .16, U + .42, e - .10, IVORY)
        for i in range(3):
            cushion(MX + (i - 1) * 1.10, U + .42, 9.0, 1.08, .40, .12, VELVET, 0, .95)
        for u, t, r in ((-1.42, (.92, .70, .28), 14), (-.10, (.26, .52, .40), -10), (1.40, (.92, .70, .28), -16)):
            pillow(MX + u, U + .53, 9.0, r, t, .92)
        S.piece('bench', (5, 7), (3, 1), 'N', 'seat', floor=1, at=(MX, 8.9))
        for x, z, w, d, t in ((6.95, 3.15, 2.5, 1.6, (.62, .13, .15)), (10.95, 3.15, 2.5, 1.6, (.16, .30, .62)), (2.95, 5.05, 2.5, 2.1, (.12, .42, .32)), (8.6, 6.75, 6.4, 1.25, (.66, .11, .14))):
            rug_(x, z, w, d, fl + .008, M.carpet.tinted(*t))
        for cell, size in (((6, 2), (2, 2)), ((10, 2), (2, 2)), ((2, 4), (2, 2)), ((6, 6), (6, 1))):
            S.piece('carpet', cell, size, floor=1)
        lamp('B', (2.9, fl + 1.30, 4.72), 76, CANDLE, .14)
        lamp('B', (F + .85, fl + 1.40, 6.60), 40, CANDLE, .08)
        wall_lantern(S, 'x', F, 3.70, U + 1.30, 24)
        lamp('B', (1.6, U + 1.9, 5.2), 40, CANDLE, .4, note=False)
        for i, x in enumerate((5.75, 11.55)):  # candles along the gallery, on the top of its wall
            lantern_(S, x, U + walls + .07, 5.0, 40, 30 * i)
    for r, cells in (('bedroom', (5, 0, 8, 4)), ('bedroom', (9, 0, 12, 4))):
        S.room(r, cells, floor=1)
    S.room('library', 'auto', floor=1)
    S.room_door((6, 5), (6, 4), floor=1), S.room_door((10, 5), (10, 4), floor=1)
    S.floors[1]['solid'] = ['#' * 13] + ['#...........#'] * 6 + ['#' * 13] + ['             '] * 3


def lantern_(S, x, h, z, power, turn=0):
    """A candle in a brass dish on the top of a wall."""
    made('candle_stub', x, h, z, turn, 1.15, {51: GOLD})
    S.fx('candle', (x, h + .17, z))
    lamp('B', (x, h + .52, z + .14), power, CANDLE, .12)


def night_table(S, x, h, z, cell):
    """One of the owner's carved fronts, small, with a candlestick and a book."""
    panels(x, h, F + .02, .46, .60, .42, share=.42)
    brass_candles(S, x - .04, h + .60, F + .22, 10, .86, 'B')
    made('books', x + .10, h + .60, F + .34, 20, .62)
    lamp('B', (x - .04, h + 1.10, F + .50), 62, CANDLE, .12)
    S.piece('table', cell, (1, 1), floor=1)


def wardrobe(S, x, h, cell):
    """The owner's carved front drawn up to a man's height: two tall doors with pointed arches, a moulded top, brass knobs."""
    w, d, y = .94, .52, 1.90
    panels(x, h, F + .02, w, y, d)
    for k, a, b in ((.03, y - .01, .05), (.07, y + .04, .06)):
        box(x - w / 2 - k, h + a, F + .02, x + w / 2 + k, h + a + b, F + .02 + d + k, WALNUT.tinted(.62, .42, .32))
    for s in (-1, 1):
        lathe([(.012, 0), (.026, .02), (0, .045)], (x + s * .07, h + .92, F + .02 + d - .02), GOLD, 8, 0, 90, cap=False)
    S.piece('wardrobe', cell, floor=1)


def washstand(S, x, h, z, turn, cell, size=(1, 1), lift=.80):
    """A small carved cupboard with a marble top, the basin and its jug on it, a looking glass over it. (x, z): the middle of its back."""
    panels(x, h, z, .80, .76, .44, turn, share=.6)
    T = turned(models_.FACING.get(turn, turn))
    q = [T @ np.array(p) + (x, 0, z) for p in ((-.44, 0, 0), (.44, 0, .50))]
    x0, x1, z0, z1 = min(q[0][0], q[1][0]), max(q[0][0], q[1][0]), min(q[0][2], q[1][2]), max(q[0][2], q[1][2])
    slab(x0, z0, x1, z1, h + .795, .045, M.marble.tinted(.94, .90, .84), .012)
    at = lambda u, v: T @ np.array((u, 0, v)) + (x, 0, z)
    p, k = at(-.08, .25), at(.27, .20)
    china('bowl', p[0], h + .795, p[2], 0, 1.55)
    lathe([(.155, .085), (0, .087)], (p[0], h + .795, p[2]), M.marble.tinted(.62, .80, .92), 12, cap=False)  # water
    china('jug', k[0], h + .795, k[2], turn + 60, 1.05, M.marble.tinted(.62, .76, 1))
    g = at(0, .03)
    mirror(g[0], h + lift + .12, g[2], turn, .72)
    S.piece('table', cell, size, floor=1)


# ---- the preview ---------------------------------------------------------------------------------------------------------------
def preview_props(S):
    """The game's moving fire and smoke, so the quick pictures are not of an empty house."""
    with part('in_preview'):
        c.painted_fire(11.05, .18, .98, .55)
    with part('roof_preview'):
        c.painted_smoke(11.1, 10.95, 1.0, 5.0)


def lift(S, by):
    """Only for the quick pictures, whose ground lies at -0.10: the whole house as high over it as the game will have it."""
    import bpy
    for p in PARTS.values():
        p.v = [v + (0, by, 0) for v in p.v]
    for ob in bpy.context.scene.objects:
        if ob.type == 'LIGHT':
            ob.location.z += by
    for s in S.spills:
        s['at'][1] += by
    S.focal, S.view = [S.focal[0], S.focal[1] + by, S.focal[2]], [S.view[0], S.view[1] + by, S.view[2]]
    S.info['storey'] += by
    bpy.context.scene['storey'] = S.info['storey']


def make(plan, preview):
    S = Set('villa_terrace', W, D, 2, seed=41, storey=H, height=10.8, types=['villa'], plan=plan, res=1536)
    S.info['since'] = 9     # stays out of the towns of today until the owner has said yes to it
    S.info['waits'] = True   # no town of any layout takes it before the owner's yes (look at it in the game with --samples=1)
    S.info['raised'] = RISE  # how high its floor lies over the street (see the top of this script)
    S.info['steps'] = [[-.10, .56], [.04, .42], [.18, .42], [.28, .28], [.45, .28], [.55, .14], [.72, .14], [.82, .0]]  # out from the edge, height: for feet (steps_)
    S.info['steps_wide'] = .84
    S.focal, S.view = [TX, 1.74, TZ], [6.3, .8, 5.0]
    S.skins = {'plaster': {}}
    S.wall(0, 7, W - 1, 7)
    S.solid[7][6] = '.'
    S.set_door(6, 10, (6, 9))
    flight = [(0, 2), (0, 1), (0, 0), (1, 0), (2, 0)]
    S.solid[3][0] = '.'  # (the stair begins and ends in the walls' own row: one steps onto it from the room cells foot_in and landing_in)
    S.stairs(flight, (0, 3), (3, 0), 'N', 'E')
    S.floors[0]['stairs'].update(foot_in=[1, 3], landing_in=[3, 1])
    S.room('kitchen', (9, 1, 11, 6))
    S.room('living_room', [[x, z] for z in range(D - 1) for x in range(W) if S.solid[z][x] == '.' and (x, z) != (0, 3) and not (x > 8 and z < 7)], public=True)
    for z in (5, 6):
        S.room_door((8, z), (9, z))
    upto = os.environ.get('W3_UPTO', 'z')
    for k, step in zip('abcdefghijk', (rooms_below, stair, hall, kitchen, terrace, front, upper, roof, upstairs)):
        dice(ord(k))
        if k <= upto:
            step(S)
    if preview:
        preview_props(S)
    S.spill((MX, .5, D + .3), 5.5)
    for at in ((3.4, .8, 9.2), (9.6, .8, 9.2)):
        S.spill(at, 4.5 if at[0] < W else 3.6, power=1.0 if at[0] < W else .7)
    sun()
    print('NOTE spent on made pieces:', sorted(SPENT.items(), key=lambda q: -q[1]))
    if preview:
        lift(S, RISE - .10)
    return S


if '--clean' in sys.argv:
    G.clean()
else:
    run(make)
