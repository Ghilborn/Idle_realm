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
from kit4_solid import Solid, box, rod
from setkit.core import BUILD, PARTS, R, add, build, part
from setkit.models import place

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WOOD, STONE = old.K_WOOD, old.K_STONE
# the old kit's own colours (kit3_props.py: PAL)
PAL = {'wood': '#5f3f29', 'woodd': '#3b2618', 'plank': '#684630', 'barrel': '#6a4630', 'iron': '#26231f', 'rope': '#9a8558', 'stone': '#8e877b',
       'stoned': '#6f695f', 'stonel': '#a8a092', 'slate': '#363f4d', 'water': '#3f6f86'}
# the owner's models, each as the piece st_<name>
MODELS = ('street_light', 'message_board', 'flag_market', 'stall_c_full', 'wagon_full', 'hay_bale')
# (wood_pile and trough_water wait: their light copies were made with some faces turned inwards, so their pictures hold the dark inside)


def c(name, tone=0.0):
    return old.wall3d.srgb_lin(PAL[name], tone)


def dice(spread=.12):
    return R.uniform(-spread, spread)


def surface(name, tone=0.0):
    return old.surface(c(name, tone), WOOD if name in ('wood', 'woodd', 'plank', 'barrel') else STONE if name[:5] == 'stone' else 0)


CALM = [old.CALM[1], old.CALM[2]]
SPAN = {old.LAYERS[n]['layer']: old.LAYERS[n]['span'] for n, _ in old.FACES.values()}


def lay(mat, points, o):
    """(along the grain, across it) in units -> the place in the material's picture, or its calm spot."""
    sp = SPAN.get(mat['layer'])
    return [(u / sp + o, v / sp + o * 1.7) if sp else CALM for u, v in points]


def turned(profile, x, y, mats, seg=15, inside=False):
    """A turned thing with a flat side to each stave. profile: (radius, height); mats(row, side) -> material."""
    a = [(k + .5) * math.tau / seg for k in range(seg)]
    v = [(x + r * math.cos(t), z, -(y + r * math.sin(t))) for r, z in profile for t in a]
    f, m, uv = [], [], []
    far = [0]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        far.append(far[-1] + math.hypot(r1 - r0, z1 - z0))
    o = [R.random() for _ in range(seg)]
    for i in range(len(profile) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            q = [i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k]
            f.append(q[::-1] if inside else q)
            m.append(mats(i, k))
            w0, w1 = (profile[i + n][0] * math.pi / seg for n in (0, 1))
            p = [(far[i], -w0), (far[i], w0), (far[i + 1], w1), (far[i + 1], -w1)]
            uv += lay(m[-1], p[::-1] if inside else p, o[k])
    add(v, f, uv, m)


def disc(r, z, x, y, mat, seg=15):
    a = [(k + .5) * math.tau / seg for k in range(seg)]
    add([(x + r * math.cos(t), z, -(y + r * math.sin(t))) for t in a], [list(range(seg))], [CALM] * seg, mat)


def sector(r0, r1, a0, a1, z0, z1, rgb, bev=.012, n=2):
    """One stone of a ring."""
    out = [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(a0, a1, n + 1)]
    back = [(r0 * math.cos(a), r0 * math.sin(a)) for a in np.linspace(a1, a0, n + 1)]
    return Solid((0, 0, (z0 + z1) / 2), np.eye(3), out + back, (z1 - z0) / 2, rgb, STONE, R.random() * 9, bev=bev)


# ---- made in the old kit's look ------------------------------------------------------------------------------------------------
def barrel(x=0, y=0, z=0, r=.24, h=.62):
    """Bulged staves, each its own tone, four iron hoops, a lid sunk in."""
    seg = 14
    tones = [dice(.16) for _ in range(seg)]
    rad = lambda u: r * (.90 + .16 * math.sin(math.pi * u))
    us = (0, .10, .26, .5, .74, .90, 1)
    turned([(rad(u), z + u * h) for u in us], x, y, lambda i, k: surface('barrel', tones[k]), seg)
    for u in (.10, .27, .73, .90):  # hoops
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
    items, q, t = [], .052, .018
    at = lambda u, v, k: (x + u * rot[0][0] + v * rot[1][0], y + u * rot[0][1] + v * rot[1][1], z + k)
    put = lambda p, s, col, tone, bev, frame=rot: items.append(box(at(*p), s, c(col, tone), WOOD, bev=bev, R=frame))
    n = 4
    for i in range(n):  # the boards of all four sides: one slab through the crate for each row
        put((0, 0, h * (i + .5) / n), (w - 2 * t, w - 2 * t, h / n - .005), 'plank', dice(.16), .010)
    for i in range(4):  # the lid
        put((-w / 2 + t + (w - 2 * t) * (i + .5) / 4, 0, h - .004), ((w - 2 * t) / 4 - .005, w - 2 * t, .024), 'plank', dice(.16), .010)
    for u in (-1, 1):
        for v in (-1, 1):
            put((u * (w / 2 - q / 2), v * (w / 2 - q / 2), h / 2), (q, q, h), 'woodd', .22 + dice(.08), .010)
        for k in (q / 2, h - q / 2 + .006):
            put((0, u * (w / 2 - t), k), (w - 2 * q, 2 * t, q), 'woodd', .22 + dice(.08), .010)
            put((u * (w / 2 - t), 0, k), (2 * t, w - 2 * q, q), 'woodd', .22 + dice(.08), .010)
        long, lean = math.hypot(w - 2 * q, h - 2 * q), math.atan2(h - 2 * q, w - 2 * q)
        U = lambda s, d: np.array([s * d[0] * math.cos(lean), s * d[1] * math.cos(lean), math.sin(lean)])
        for way, (d, nor) in enumerate(((rot[0], rot[1]), (rot[1], rot[0]))):
            e = U(-1 if way else 1, d)
            f = np.stack([e, np.cross(nor * u, e), nor * u])
            put((u * (w / 2 - t), 0, h / 2) if way else (0, u * (w / 2 - t), h / 2), (long * .97, q * .8, 2 * t * .8), 'woodd', .18 + dice(.06), .008, f)
    old.solids(items, bevel=.008, near=.004)


def crates():
    crate(-.16, .10, 0, .50, .44, 4)
    crate(.36, -.12, 0, .40, .36, -14)
    crate(-.12, .08, .445, .38, .34, 17)


def well():
    """A ring of dressed stones with a pale rim, two posts, a windlass with rope and bucket, a roof of slates."""
    items, rows, n, high = [], 4, 13, .74
    for j in range(rows):
        z0, z1 = high * j / rows, high * (j + 1) / rows - .008
        for k in range(n):
            a0 = (k + (j % 2) * .5 + dice(.06)) * math.tau / n
            a1 = (k + 1 + (j % 2) * .5 + dice(.06)) * math.tau / n
            items.append(sector(.36, .555 + dice(.010), a0 + .012, a1 - .012, z0, z1, c('stoned' if R.random() < .42 else 'stone', dice(.13)), .014, 1))
    for k in range(10):
        items.append(sector(.345, .605, k * math.tau / 10 + .010, (k + 1) * math.tau / 10 - .010, high, high + .085, c('stonel', dice(.08)), .016))
    old.solids(items, bevel=.008, near=.010)
    dark = surface('stoned', -.55)
    turned([(.535, 0), (.535, high)], 0, 0, lambda i, k: dark, 13)  # the mortar behind the joints
    turned([(.362, high - .02), (.362, .42)], 0, 0, lambda i, k: surface('stoned', -.25), 13)
    disc(.37, .47, 0, 0, surface('water', -.10), 13)
    items = []
    for x in (-.49, .49):
        items.append(box((x, 0, 1.27), (.095, .095, 1.02), c('woodd', dice(.1)), WOOD, bev=.012))
        for s in (-1, 1):  # braces up to the plate
            d = np.array([0, s * .24, .24])
            e = d / np.linalg.norm(d)
            items.append(box((x, s * .12, 1.58), (float(np.linalg.norm(d)), .055, .055), c('woodd', .08), WOOD, R=np.stack([e, np.cross((1., 0, 0), e), (1., 0, 0)]), bev=.008))
        items.append(box((x, 0, 1.74), (.085, .84, .075), c('woodd', dice(.1)), WOOD, bev=.012))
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
        m = 6
        for j in range(m):
            w = [R.uniform(.75, 1.25) for _ in range(8 - j % 2)]
            cut = np.cumsum([0] + w) / sum(w) * 2 * long - long
            for a, b in zip(cut, cut[1:]):
                l = L / m + .055
                mid = np.array((0, 0, ridge)) + down * (L * (j + 1) / m - l / 2 + .012 + dice(.008)) + nor * (.024 + dice(.003))
                items.append(box(mid + along * s * (a + b) / 2, (b - a - .006, l, .018), c('slate', dice(.20)), 0, R=fr(.075), bev=.0))
    for k in range(5):
        a, b = -long + 2 * long * k / 5, -long + 2 * long * (k + 1) / 5
        items.append(box(((a + b) / 2, 0, ridge + .030), (b - a - .006, .105, .052), c('slate', .16 + dice(.08)), 0, bev=.014))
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


MADE = {'st_well': well, 'st_barrel': barrel, 'st_crate': crate, 'st_crates': crates}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    about = {}
    for i in MODELS:
        R.seed(i)
        with part('in_st_' + i):
            place(i, 0, 0, 0)
    old.SCULPTED[0] = True
    for i, make in MADE.items():
        R.seed(i)
        with part('in_' + i):
            make()
    for name, p in list(PARTS.items()):
        if not p.f:
            continue
        if name[3:].startswith('st_') and name[-2:] in ('_o', '_b'):
            print('WRONG WAY', name, round(both_sides(p), 2), flush=True)
        o = build(p)
        twin = next((a for a, t in (('models_out', '_o'), ('models_big', '_b')) if name.endswith(t) and name[6:-2] in MODELS), 'library')
        i = name[3:-2] if twin != 'library' else name[3:]
        o.users_collection[0].name = 'piece_' + i
        o.users_collection[0]['high'] = twin != 'library'  # (their pictures are dark already: no ground under them in the bake)
        if twin == 'library':
            w = o.modifiers.new('flat', 'WEIGHTED_NORMAL')
            w.mode, w.weight, w.keep_sharp = 'FACE_AREA', 100, True
        size = [max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box) for k in (0, 2, 1)]
        about[i] = {'size': [round(s, 2) for s in size], 'array': twin}
        print('PIECE_', i, about[i]['size'], sum(len(f) - 2 for f in p.f), flush=True)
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
