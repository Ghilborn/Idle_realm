"""What stands in a street (stages/stage_2.md, S2-11): the owner's models as single pieces, and what they do not cover made from slabs in the
shapes and colours of the old drawn kit (tools/blender/kit3_props.py), with the sculpted stone and timber of the houses
(the owner, 2026-12-25: "3 fine relief").

  w3 blender tools/world3d/pieces/street.py            writes build/world3d/pieces/street.blend and data/world3d/pieces/street.json
  then bake_piece.py on it, out to assets/world3d/pieces; pictures: tools/world3d/pieces/street_look.gd

Every piece stands on 0, 0, 0 with its front to the street (+z). Below, plans are x to the east, y to the NORTH, z up, as the old scripts have them.
"""
import bpy, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'kit'), os.path.join(HERE, '..')]
import numpy as np
import old_kit as old
from street_tools import CALM, LOW, STONE, WOOD, c, chip, dice, disc, lay, sector, surface, turned
import mill
import street_things
from kit4_solid import Solid, box, rod
from setkit.core import BUILD, PARTS, R, add, build, part
from setkit.models import place

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
# the owner's models, each as the piece st_<name>, with its turn (0 = as he made it)
MODELS = {'street_light': 0, 'message_board': 0, 'flag_market': 0, 'stall_c_full': 0, 'wagon_full': 0, 'hay_bale': 0, 'wagon_empty': 0, 'wood_pile': 0, 'trough_water': 0,
          'trough_feed': 90, 'hay_stack': 0, 'fence_wood': 0, 'mine_cart': 0, 'rope_bundle': 0, 'net_pile': 0, 'dirt_pile': 0, 'rock_pile_a': 0, 'rock_pile_b': 0,
          'cage': 0, 'campfire_lit': 0, 'campfire_out': 0, 'tent': 0, 'fence_iron': 0, 'fence_iron_gate': 0, 'tomb_round': 0, 'tomb_cross': 0, 'mausoleum': 0,
          'bench': 0, 'crates': 0, 'sacks': 0, 'cart': 0, 'fountain': 0, 'log_stack': 0, 'chest_shut': 0, 'chest_open': 0,  # (these four rows: tools/world3d/fine)
          'hitching_post': 0, 'signpost': 0, 'laundry': 0, 'barrow': 0, 'gallows': 0, 'fishing_boat': 0, 'row_boat': 0,
          'brazier': 0, 'standing_stone': 0, 'net_rack': 0, 'ore_heap': 0, 'tub': 0, 'outhouse': 0,
          'one_sack': 0, 'bucket': 0, 'broom': 0, 'wall_low': 0, 'ladder': 0, 'coop': 0, 'statue_knight': 0, 'statue_scholar': 0, 'cave_rock': 0, 'mine_beam': 0, 'rail_straight': 0,
          'mill_tower': 90, 'mill_blades': 0, 'scarecrow': 0,  # (tools/world3d/fine/mill.py, scarecrow.py)
          'fence_wood_gate': 0, 'fence_iron_open': 0}  # (cut from his fences: gates())


LIGHT = {'mine_cart': .42, 'dirt_pile': .34, 'rock_pile_a': .45, 'rock_pile_b': .40, 'mine_beam': .45, 'mill_tower': .5, 'mill_blades': .5, 'scarecrow': .35}  # what the second level keeps of a mesh


SINK = {'dirt_pile': -.05, 'net_pile': -.02}  # (their ragged rims go under the ground)


REMADE = ('hay_bale', 'trough_feed', 'trough_water', 'wood_pile', 'net_pile', 'rope_bundle', 'mill_tower', 'mill_blades', 'scarecrow')  # (his, made anew in tools/world3d/fine/farm.py)


NAME = {'chest_shut': 'chest', 'row_boat': 'boat', 'one_sack': 'sack', 'cave_rock': 'cave'}  # (the piece is called otherwise)


def cut_out(i, lo, hi, turn=0.0, hinge=(0, 0), at=(0, 0), scale=(1, 1, 1)):
    """The part of an owner's model between x = lo and hi, turned (degrees from above) about its hinge (x, z), which comes to stand at `at`."""
    from setkit.models import TWIN, _load
    from setkit.core import material
    _, v, f, uv, layer, array = _load(i)
    m = material('%s_%d_7f7f7f' % (array, layer), layer, (1.0,) * 3, array, 8, .75)
    a = math.radians(turn)
    V, F, UV, n = [], [], [], 0
    for q in f:
        poly = [(*v[p], *uv[n + k]) for k, p in enumerate(q)]
        n += len(q)
        for edge, s in ((lo, 1), (hi, -1)):
            new = []
            for p0, p1 in zip(poly, poly[1:] + poly[:1]):
                d0, d1 = (p0[0] - edge) * s, (p1[0] - edge) * s
                if d0 >= 0:
                    new.append(p0)
                if (d0 >= 0) != (d1 >= 0):
                    t = d0 / (d0 - d1)
                    new.append(tuple(x + (y - x) * t for x, y in zip(p0, p1)))
            poly = new
        if len(poly) < 3:
            continue
        F.append(list(range(len(V), len(V) + len(poly))))
        for p in poly:
            x, y, z = (p[0] - hinge[0]) * scale[0], p[1] * scale[1], (p[2] - hinge[1]) * scale[2]
            V.append((at[0] + x * math.cos(a) + z * math.sin(a), y, at[1] - x * math.sin(a) + z * math.cos(a)))
            UV.append(p[3:])
    add(np.array(V), F, UV, m, True, TWIN[array])


def one_sack():
    """The tall sack of the three (fine/things.py: sacks), the side that no other one leans on to the street."""
    from setkit.models import TWIN, _load
    from setkit.core import material
    _, v, f, uv, layer, array = _load('sacks')
    at = {}
    of = [at.setdefault(tuple(np.round(p, 4)), len(at)) for p in v]
    root = list(range(len(at)))

    def top(a):
        while root[a] != a:
            a = root[a]
        return a
    for q in f:
        for a in q[1:]:
            root[top(of[a])] = top(of[q[0]])
    places = ((-.215, -.20), (.185, -.23), (.265, .195), (.03, .075))
    parts = {}
    for p, a in zip(v, of):
        parts.setdefault(top(a), []).append(p)
    mine = {k for k, p in parts.items() if min(range(4), key=lambda j: math.dist(places[j], np.mean(p, 0)[[0, 2]])) == 0 and max(math.dist(places[0], q[[0, 2]]) for q in np.array(p)) < .30}
    F, UV, n = [], [], 0
    for q in f:
        if top(of[q[0]]) in mine:
            F.append(q)
            UV += list(uv[n:n + len(q)])
        n += len(q)
    m = material('%s_%d_7f7f7f' % (array, layer), layer, (1.0,) * 3, array, 8, .75)
    a = math.radians(200)
    w = np.array(v) - (places[0][0], 0, places[0][1])
    w = np.stack([w[:, 0] * math.cos(a) + w[:, 2] * math.sin(a), w[:, 1], -w[:, 0] * math.sin(a) + w[:, 2] * math.cos(a)], 1)
    use = sorted({i for q in F for i in q})
    back = {i: k for k, i in enumerate(use)}
    add(w[use], [[back[i] for i in q] for q in F], UV, m, True, TWIN[array])


def gates(i):
    if i == 'fence_wood_gate':  # his panel without its posts, hung on the post of the next one, open to the inside; for a gap of 2.0
        a, k = math.radians(74), 1.42
        cut_out('fence_wood', -.60, .60, turn=74, hinge=(-.60, 0), at=(-.92, 0), scale=(k, 1, 1))
        for s in (.03, 1.2 * k - .02):  # a stile at each end: one of its own slats
            cut_out('fence_wood', -.315, -.200, turn=74, hinge=(-.2575, 0), at=(-.92 + s * math.cos(a), -s * math.sin(a)), scale=(1, 1, 1.06))
    else:  # his gate, for a gap of 4.0: the pillars wide apart, the two leaves standing open
        k = (1.2, 1.2, 1.2)
        cut_out('fence_iron_gate', -9, -.90, hinge=(-1.105, 0), at=(-2, 0), scale=k)
        cut_out('fence_iron_gate', .90, 9, hinge=(1.105, 0), at=(2, 0), scale=k)
        cut_out('fence_iron_gate', -.90, -.0, turn=72, hinge=(-.90, 0), at=(-1.76, 0), scale=k)
        cut_out('fence_iron_gate', .0, .90, turn=-66, hinge=(.90, 0), at=(1.76, 0), scale=k)


# ---- made in the old kit's look ------------------------------------------------------------------------------------------------
def barrel(x=0, y=0, z=0, r=.24, h=.62):
    """Bulged staves, each its own tone, four iron hoops, a lid sunk in."""
    seg = 8 if LOW[0] else 14
    tones = [dice(.16) for _ in range(seg)]
    rad = lambda u: r * (.90 + .16 * math.sin(math.pi * u))
    us = (0, .5, 1) if LOW[0] else (0, .10, .26, .5, .74, .90, 1)
    turned([(rad(u), z + u * h) for u in us], x, y, lambda i, k: surface('barrel', tones[k]), seg)
    for u in (.14, .86) if LOW[0] else (.10, .27, .73, .90):  # hoops
        a, b = u - .030, u + .030
        turned([(rad(a), z + a * h), (rad(a) + .010, z + a * h), (rad(b) + .010, z + b * h), (rad(b), z + b * h)], x, y, lambda i, k: surface('iron', .35 if i == 2 else .1), seg)
    turned([(rad(1), z + h), (rad(1) - .026, z + h), (rad(1) - .030, z + h - .035)], x, y, lambda i, k: surface('barrel', tones[k] + .12), seg)
    ri, n = rad(1) - .028, 4  # the lid's boards
    for i in range(n):
        a, b = -ri + 2 * ri * i / n, -ri + 2 * ri * (i + 1) / n - .004
        w = lambda q: math.sqrt(max(ri * ri - q * q, 0))
        rim = [(a, -w(a)), ((a + b) / 2, -w((a + b) / 2)), (b, -w(b)), (b, w(b)), ((a + b) / 2, w((a + b) / 2)), (a, w(a))]
        rim = [p for k, p in enumerate(rim) if math.dist(p, rim[k - 1]) > 1e-4]
        mat = surface('barrel', dice(.14))
        add([(x + p, z + h - .034, -(y + q)) for p, q in rim], [list(range(len(rim)))], lay(mat, [(q, p) for p, q in rim], R.random()), mat)


def crate(x=0, y=0, z=0, w=.50, h=.44, turn=0.0):
    """Boards behind a proud frame, a brace across the sides."""
    a = math.radians(turn)
    rot = np.array([(math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1)])
    if LOW[0]:
        old.solids([box((x, y, z + h * (i + .5) / 4), (w, w, h / 4 - .004), c('plank', dice(.16) + (.1 if i in (0, 3) else -.05)), WOOD, bev=0, R=rot) for i in range(4)], near=.004)
        return
    items, q, t = [], .052, .018
    at = lambda u, v, k: (x + u * rot[0][0] + v * rot[1][0], y + u * rot[0][1] + v * rot[1][1], z + k)
    put = lambda p, s, col, tone, bev, frame=rot: items.append(box(at(*p), s, c(col, tone), WOOD, bev=bev, R=frame))
    n = 4
    for i in range(n):  # the boards of all four sides: one slab through the crate for each row
        put((0, 0, h * (i + .5) / n), (w - 2 * t, w - 2 * t, h / n - .005), 'plank', dice(.16), 0)
    for i in range(4):  # the lid
        put((-w / 2 + t + (w - 2 * t) * (i + .5) / 4, 0, h - .004), ((w - 2 * t) / 4 - .005, w - 2 * t, .024), 'plank', dice(.16), .010)
    for u in (-1, 1):
        for v in (-1, 1):
            put((u * (w / 2 - q / 2), v * (w / 2 - q / 2), h / 2), (q, q, h), 'woodd', .22 + dice(.08), .008)
        for k in (q / 2, h - q / 2 + .006):
            put((0, u * (w / 2 - t), k), (w - 2 * q, 2 * t, q), 'woodd', .22 + dice(.08), 0)
            put((u * (w / 2 - t), 0, k), (2 * t, w - 2 * q, q), 'woodd', .22 + dice(.08), 0)
        long, lean = math.hypot(w - 2 * q, h - 2 * q), math.atan2(h - 2 * q, w - 2 * q)
        U = lambda s, d: np.array([s * d[0] * math.cos(lean), s * d[1] * math.cos(lean), math.sin(lean)])
        for way, (d, nor) in enumerate(((rot[0], rot[1]), (rot[1], rot[0]))):
            e = U(-1 if way else 1, d)
            f = np.stack([e, np.cross(nor * u, e), nor * u])
            put((u * (w / 2 - t), 0, h / 2) if way else (0, u * (w / 2 - t), h / 2), (long * .97, q * .8, 2 * t * .8), 'woodd', .18 + dice(.06), 0, f)
    old.solids(items, bevel=.008, near=.004)


def crates():
    crate(-.16, .10, 0, .50, .44, 4)
    crate(.36, -.12, 0, .40, .36, -14)
    crate(-.12, .08, .445, .38, .34, 17)


def well():
    """A ring of dressed stones with a pale rim, two posts, a windlass with rope and bucket, a roof of slates."""
    items, rows, n, high = [], 4, 8 if LOW[0] else 11, .74
    for j in range(rows):
        z0, z1 = high * j / rows, high * (j + 1) / rows - .008
        for k in range(n):
            a0 = (k + (j % 2) * .5 + dice(.06)) * math.tau / n
            a1 = (k + 1 + (j % 2) * .5 + dice(.06)) * math.tau / n
            items.append(sector(.36, .555 + dice(.010), a0 + .012, a1 - .012, z0, z1, c('stoned' if R.random() < .42 else 'stone', dice(.13)), chip(.012), 1))
    for k in range(8):
        items.append(sector(.345, .605, k * math.tau / 8 + .010, (k + 1) * math.tau / 8 - .010, high, high + .085, c('stonel', dice(.08)), chip(.014), 1 if LOW[0] else 2))
    old.solids(items, bevel=.008, near=.010)
    dark = surface('stoned', -.55)
    turned([(.535, 0), (.535, high)], 0, 0, lambda i, k: dark, 13)  # the mortar behind the joints
    turned([(.362, high - .02), (.362, .42)], 0, 0, lambda i, k: surface('stoned', -.25), 13)
    disc(.37, .47, 0, 0, surface('water', -.10), 13)
    items = []
    for x in (-.49, .49):
        items.append(box((x, 0, 1.27), (.095, .095, 1.02), c('woodd', dice(.1)), WOOD, bev=chip(.012)))
        for s in (-1, 1):  # braces up to the plate
            d = np.array([0, s * .24, .24])
            e = d / np.linalg.norm(d)
            items.append(box((x, s * .12, 1.58), (float(np.linalg.norm(d)), .055, .055), c('woodd', .08), WOOD, R=np.stack([e, np.cross((1., 0, 0), e), (1., 0, 0)]), bev=0))
        items.append(box((x, 0, 1.74), (.085, .84, .075), c('woodd', dice(.1)), WOOD, bev=0))
    items.append(rod((-.62, 0, 1.24), (.56, 0, 1.24), .034, c('wood', .05), WOOD, n=8))
    items.append(rod((-.10, 0, 1.24), (.12, 0, 1.24), .058, c('rope', .05), 0, n=8))
    items += [rod((-.62, 0, 1.24), (-.62, -.17, 1.20), .014, c('iron', .3), 0, n=5), rod((-.72, -.17, 1.20), (-.60, -.17, 1.20), .019, c('wood', .1), WOOD, n=6)]
    items.append(rod((.03, -.055, .98), (.03, -.055, 1.25), .010, c('rope'), 0, n=5))
    old.solids(items, near=.006)
    bx, by, bz = .03, -.055, .78  # the bucket
    turned([(.070, bz), (.092, bz + .17)], bx, by, lambda i, k: surface('barrel', .10 * (k % 3) - .05), 9)
    turned([(.084, bz + .165), (.066, bz + .04)], bx, by, lambda i, k: surface('barrel', -.35), 9, True)
    for u in (.03, .125):
        turned([(.076 + u * .12, bz + u), (.082 + u * .12, bz + u), (.085 + u * .12, bz + u + .022), (.078 + u * .12, bz + u + .022)], bx, by, lambda i, k: surface('iron', .3), 9)
    old.solids([rod((bx - .092, by, bz + .165), (bx, by, bz + .235), .006, c('iron', .3), 0, n=4), rod((bx, by, bz + .235), (bx + .092, by, bz + .165), .006, c('iron', .3), 0, n=4)])
    # the roof: six rows of slates to a side, laid over each other, on a board
    items, half, long, lean = [], .50, .72, math.radians(41)
    ridge = 1.76 + half * math.tan(lean) * .93
    for s in (-1, 1):
        down = np.array([0, s * math.cos(lean), -math.sin(lean)])
        nor = np.array([0, s * math.sin(lean), math.cos(lean)])
        along = np.array([float(s), 0, 0])
        L = half / math.cos(lean)
        fr = lambda tilt: np.stack([along, np.cross(nor * math.cos(tilt) + down * math.sin(tilt), along), nor * math.cos(tilt) + down * math.sin(tilt)])
        items.append(box(np.array((0, 0, ridge)) + down * L / 2 - nor * .012, (2 * long - .05, L - .03, .024), c('woodd', .05), WOOD, R=fr(0), bev=.0))
        m = 3 if LOW[0] else 6
        for j in range(m):
            w = [R.uniform(.75, 1.25) for _ in range(4 if LOW[0] else 8 - j % 2)]
            cut = np.cumsum([0] + w) / sum(w) * 2 * long - long
            for a, b in zip(cut, cut[1:]):
                l = L / m + .055
                mid = np.array((0, 0, ridge)) + down * (L * (j + 1) / m - l / 2 + .012 + dice(.008)) + nor * (.024 + dice(.003))
                items.append(box(mid + along * s * (a + b) / 2, (b - a - .006, l, .018), c('slate', dice(.20)), 0, R=fr(.075), bev=.0))
    for k in range(5):
        a, b = -long + 2 * long * k / 5, -long + 2 * long * (k + 1) / 5
        items.append(box(((a + b) / 2, 0, ridge + .030), (b - a - .006, .105, .052), c('slate', .16 + dice(.08)), 0, bev=chip(.012)))
    old.TONE[1] = old.MATTE  # (the calm spot of the library that shines less)
    old.solids(items, near=.004, bevel=.008)
    old.TONE[1] = old.CALM


def both_sides(p):
    """Some of the owner's models have faces that look inwards, and the game draws only fronts: such a model gets a second skin, just under the
    first, that looks the other way. -> the share of faces whose back sees more of the open than their front"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v = np.concatenate(p.v)
    tree = BVHTree.FromPolygons([tuple(q) for q in v], p.f)
    turn = math.pi * (3 - 5 ** .5)
    rays = [Vector((math.cos(turn * i) * math.sqrt(1 - z * z), z, math.sin(turn * i) * math.sqrt(1 - z * z))) for i in range(40) for z in (1 - (2 * i + 1) / 40,)]
    nor = np.zeros_like(v)
    wrong = 0
    for f in p.f:
        a, b, d = (Vector(v[i]) for i in f[:3])
        n = (b - a).cross(d - a)
        for i in f:
            nor[i] += n[:]
        if n.length < 1e-9:
            continue
        n.normalize()
        mid = (a + b + d) / 3
        free = [np.mean([tree.ray_cast(mid + n * s * .002, r, 6.0)[0] is None for r in rays if r.dot(n * s) > .1]) for s in (1, -1)]
        wrong += free[1] > free[0] + .08
    if wrong > .04 * len(p.f):
        nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-9)
        k, at, uv = len(v), 0, []
        for f in p.f:
            uv += p.uv[at:at + len(f)][::-1]
            at += len(f)
        p.v = [v, v - nor * .004]
        p.f, p.uv, p.m, p.s, p.n = p.f + [[i + k for i in f[::-1]] for f in p.f], p.uv + uv, p.m * 2, p.s * 2, 2 * k
    return wrong / len(p.f)


MADE = {'st_well': well, 'st_barrel': barrel, 'st_crate': crate, **{'st_' + k: f for k, f in {**street_things.MADE, **mill.MADE}.items() if k not in MODELS and k not in NAME.values()}}


def main():
    """--only=well,bench: these alone (the others' lines in street.json stay)."""
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    about, tris = {}, {}
    for i, turn in MODELS.items():
        if only and i not in only:
            continue
        R.seed(i)
        with part('in_st_' + i):
            gates(i) if i in ('fence_wood_gate', 'fence_iron_open') else one_sack() if i == 'one_sack' else place(i, 0, SINK.get(i, 0), 0, turn)
    old.SCULPTED[0] = True
    for i, make in MADE.items():
        if only and i[3:] not in only:
            continue
        for low in (False, True):
            LOW[0] = low
            R.seed(i)
            with part('in_' + i + ('_lo' if low else '')):
                make()
    LOW[0] = False
    for name, p in list(PARTS.items()):
        if not p.f:
            continue
        array = {'_m': 'models_in', '_o': 'models_out', '_b': 'models_big', '_f': 'models_fine'}.get(name[-2:]) if name[6:-2] in MODELS else None
        i = name[3:-2] if array else name[3:]
        i = 'st_' + NAME.get(i[3:], i[3:])
        if array and array != 'models_fine' and i[3:] not in REMADE and both_sides(p) > .04:  # (ours are the right way round)
            print('TWO SKINS', i, flush=True)
        o = build(p)
        o.users_collection[0].name = 'piece_' + i
        o.users_collection[0]['high'] = bool(array)  # (their pictures are dark already: no ground under them in the bake)
        if not array:
            w = o.modifiers.new('flat', 'WEIGHTED_NORMAL')
            w.mode, w.weight, w.keep_sharp = 'FACE_AREA', 100, True
        size = [max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box) for k in (0, 2, 1)]
        tris[i] = sum(len(f) - 2 for f in p.f)
        if not i.endswith('_lo'):
            about[i] = {'size': [round(s, 2) for s in size], 'array': array or 'library'}
        if array:  # the second level of a model: its own mesh thinned out
            q = o.copy()
            q.data = o.data.copy()
            k = bpy.data.collections.new('piece_' + i + '_lo')
            bpy.context.scene.collection.children.link(k)
            k.objects.link(q)
            k['high'] = True
            m = q.modifiers.new('d', 'DECIMATE')
            m.ratio = max(LIGHT.get(i[3:], .23), min(1, 90 / tris[i]))
            bpy.context.view_layer.objects.active = q
            bpy.ops.object.select_all(action='DESELECT')
            q.select_set(True)
            bpy.ops.object.modifier_apply(modifier='d')
            tris[i + '_lo'] = sum(len(f.vertices) - 2 for f in q.data.polygons)
    for i in about:
        print('PIECE_', i, about[i]['size'], about[i]['array'], tris[i], tris.get(i + '_lo'), flush=True)
    keep_about(about)
    out = os.path.join(BUILD, 'pieces', 'street.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


def keep_about(about):
    """street.json with these pieces new; those of the other script (stalls.py) stay."""
    path = os.path.join(REPO, 'data', 'world3d', 'pieces', 'street.json')
    about = {**json.load(open(path)), **about}
    with open(path, 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in about.items()) + '\n}\n')


if __name__ == '__main__':
    main()
