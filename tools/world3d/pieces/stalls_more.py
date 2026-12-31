"""More stalls for the market square (S3-10, the owner, 30 December: "2 or 3 different shapes", "different colors"), each as ONE piece in the picture
models_big, so that a whole market is a few surfaces (Still3D):

  w3 blender tools/world3d/pieces/stalls_more.py        writes build/world3d/pieces/stalls_more.blend and its lines in data/world3d/pieces/street.json
  then bake_piece.py on it, out to assets/world3d/pieces

  st_market_gable    the owner's first stall with the striped roof and what the owner made for it   (_empty: at night; _lo: throws the shadow)
  st_market_open     the owner's stall without a roof, with goods
  st_market_wagon    the owner's trade wagon with a table of goods before it
  st_market_round    a round pavilion with a pointed striped roof
  st_market_shade    a striped shade on four posts over steps of crates

What can be dyed has .25 added to its layer (MarketDyes in scripts/world3d colours it: blue, green, ochre ...). A stall may stand at any angle, so nothing
is left out because it faces away. Front to the south (z), as all stalls.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import bpy
import numpy as np
from PIL import Image
import street
import stalls as S
from stalls import Thing, slab, turn, tray, basket, heap, ring, round_, apple, onion, potato, cabbage, carrot, pumpkin, loaf, own, ware, lie, on_stand, cheese_board, bread_basket, fish_tray, sausages, stand
from setkit.core import BUILD, PARTS, R, ROOT, add, build, material, part
from setkit import core, models
TAU = math.tau
Image.MAX_IMAGE_PIXELS = None
BIG = np.asarray(Image.open(os.path.join(ROOT, 'assets/world3d/library/models_big_albedo.png')).convert('RGB')).astype(float) / 255


def dyed(m):
    """The same material, marked as cloth that takes a colour."""
    name = m.name + '_dye'
    if name not in bpy.data.materials:
        d = m.copy()
        d.name = name
        d['layer'] = float(int(m['layer'])) + .25
    return bpy.data.materials[name]


def model(i, x=0, h=0, z=0, yaw=0, size=1.0, less=1.0, keep=None, cloth=False):
    """One of the owner's; less: this share of its triangles; keep(middle of a face): only those; cloth: its red and yellow cloth can be dyed."""
    _, v, f, uv, layer, array = models._load(i)
    if less < 1:
        v, f, uv = thin(v, f, uv, less)
    first = np.cumsum([0] + [len(q) for q in f])
    mats = [material('%s_%d' % (array, layer), layer, (1, 1, 1), array, 4)] * len(f)
    if cloth:
        d = dyed(mats[0])
        at = np.array([np.mean([uv[k] for k in range(first[n], first[n + 1])], axis=0) for n in range(len(f))]) % 1
        px = np.clip((at[:, 0] * 1024).astype(int), 0, 1023) + 1024 * (layer % 4)
        py = np.clip(((1 - at[:, 1]) * 1024).astype(int), 0, 1023) + 1024 * (layer // 4)
        c = np.mean([BIG[np.clip(py + a, 0, 4095), np.clip(px + b, 0, 4095)] for a in (-3, 0, 3) for b in (-3, 0, 3)], axis=0)
        r, g, b = c.T
        is_cloth = ((g / (r + .01) < .52) & (r > .28)) | ((r > .52) & (b < r * .75) & (g > r * .55))
        high = np.array([v[q][:, 1].mean() for q in f])
        is_cloth &= high > .8
        # a face between faces of cloth is cloth (shade and seams in the picture)
        near = {}
        for n, q in enumerate(f):
            for k in q:
                near.setdefault(tuple(np.round(v[k], 3)), []).append(n)
        for _ in range(3):
            share = np.array([np.mean([is_cloth[m] for k in q for m in near[tuple(np.round(v[k], 3))]]) for q in f])
            is_cloth = np.where(high > .8, share > .5, False)
        mats = [d if q else mats[0] for q in is_cloth]
        print('CLOTH', i, int(is_cloth.sum()), 'of', len(f), flush=True)
    if keep is not None:
        whole = list(range(len(v)))  # (thing by thing, not face by face)
        def top(k):
            while whole[k] != k:
                whole[k] = whole[whole[k]]
                k = whole[k]
            return k
        same = {}
        for k, spot in enumerate(np.round(v, 3)):
            same.setdefault(tuple(spot), k)
            whole[top(k)] = top(same[tuple(spot)])
        for q in f:
            for k in q[1:]:
                whole[top(k)] = top(q[0])
        mids = {}
        for k in range(len(v)):
            mids.setdefault(top(k), []).append(v[k])
        good = {k: keep((np.min(q, 0) + np.max(q, 0)) / 2) for k, q in mids.items()}
        stay = [n for n, q in enumerate(f) if good[top(q[0])]]
        uv = [p for n in stay for p in uv[first[n]:first[n + 1]]]
        f, mats = [f[n] for n in stay], [mats[n] for n in stay]
    add(v * size @ turn(yaw).T + np.array((x, h, z)), f, uv, mats, True)


def thin(v, f, uv, share):
    me = bpy.data.meshes.new('thin')
    me.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], f)
    me.uv_layers.new().data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    o = bpy.data.objects.new('thin', me)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.modifiers.new('less', 'DECIMATE').ratio = share
    bpy.ops.object.modifier_apply(modifier='less')
    me = o.data
    a = np.array([q.co for q in me.vertices])
    w = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', w)
    out = np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1), [list(p.vertices) for p in me.polygons], [tuple(q) for q in w.reshape(-1, 2).tolist()]
    bpy.data.objects.remove(o)
    return out


LINEN = (.95, .80, .56)  # the stripes that stay as they are: FrontOnly.coloured knows them by how little blue they have


# ---- wood and cloth ---------------------------------------------------------------------------------------------------------------------
DARK, WOOD, PALE = .62, .85, 1.1


def beam(a, b, w=.07, d=None, tone=WOOD):
    """From a to b (points of the middle), w thick."""
    a, b = np.array(a, float), np.array(b, float)
    n = b - a
    long = np.linalg.norm(n)
    up = n / long
    side = np.cross(up, (0, 0, 1) if abs(up[2]) < .9 else (1, 0, 0))
    side /= np.linalg.norm(side)
    rot = np.stack([side, up, np.cross(side, up)], 1)
    slab(Thing(), 0, 0, 0, w, long, d or w, long='y').put(*((a + b) / 2), rot, 1, tone * R.uniform(.92, 1.08), smooth=False)


def board(x, h, z, w, t, d, tone=WOOD, long='x', yaw=0):
    slab(Thing(), 0, 0, 0, w, t, d, long=long).put(x, h, z, turn(yaw), 1, tone * R.uniform(.92, 1.08), smooth=False)


def table(x, z, w, d, h, yaw=0):
    r = turn(yaw)
    n = 4
    for k in range(n):
        p = r @ np.array((0, 0, (k - (n - 1) / 2) * d / n))
        board(x + p[0], h - .02, z + p[2], w, .04, d / n - .008, PALE, yaw=yaw)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p = r @ np.array((sx * (w / 2 - .09), 0, sz * (d / 2 - .06)))
            beam((x + p[0], 0, z + p[2]), (x + p[0], h - .04, z + p[2]), .07, tone=WOOD)
        p, q = (r @ np.array((sx * (w / 2 - .09), 0, s * (d / 2 - .06))) for s in (-1, 1))
        beam((x + p[0], h * .3, z + p[2]), (x + q[0], h * .3, z + q[2]), .05, tone=DARK)


def crate(x, h, z, w, d, tall, yaw=0, tilt=0, tone=WOOD):
    """Open slats, with a dark floor."""
    r = turn(yaw, tilt)
    def bit(px, ph, pz, sx, sy, sz, long='x', t=tone):
        p = r @ np.array((px, ph, pz))
        slab(Thing(), 0, 0, 0, sx, sy, sz, long=long).put(x + p[0], h + p[1], z + p[2], r, 1, t * R.uniform(.9, 1.1), smooth=False)
    bit(0, .02, 0, w - .02, .025, d - .02, t=.45)
    for k in range(2):
        y = tall * (.28 + .5 * k)
        for s in (-1, 1):
            bit(0, y, s * d / 2, w, tall * .40, .022)
            bit(s * w / 2, y, 0, .022, tall * .40, d, 'z')
    return lambda u, v, up=0.0: tuple(np.array((x, h, z)) + r @ np.array((u * w, tall * .62 + up, v * d)))


def barrel(x, z, tall=.62, r=.23, fill='grain'):
    prof = [(r * .82, 0, 0), (r, tall * .5, .5), (r * .84, tall, 1), (r * .74, tall, .95), (r * .72, tall - .07, .8)]
    round_(Thing(), prof, 12, 'plank', u1=.98).put(x, 0, z, turn(R.uniform(0, 90)), 1, .8)
    for y in (.18, .82):
        q = r * (.90 + .02)
        round_(Thing(), [(q, tall * y - .025, 0), (q * 1.03, tall * y, .5), (q, tall * y + .025, 1)], 12, 'dark').put(x, 0, z, None, 1, .9)
    if fill:
        round_(Thing(), [(r * .74, tall - .06, 0), (0, tall - .02, .5)], 10, fill).put(x, 0, z, None, 1, 1.0)
    return x, z, tall


def sheet(rows, own_side=True, folds=0.0):
    """Cloth in stripes. rows[k][i]: points from the ridge down (k) and along (i); stripe i lies between the columns i and i + 1 and every second one takes the
    dye. Seen from both sides."""
    p = np.array(rows, float)
    a, b, w, h = S.rect('linen')
    m, n, _ = p.shape
    light, dye = dyed(S.stuff(LINEN)), dyed(S.stuff((1.0, 1.0, 1.0)))
    for back in (False, True):
        v, f, uv, mats = [], [], [], []
        for i in range(n - 1):
            for k in range(m - 1):
                q = [p[k + 1, i], p[k + 1, i + 1], p[k, i + 1], p[k, i]]
                t = [(0, 1 - (k + 1) / (m - 1)), (1, 1 - (k + 1) / (m - 1)), (1, 1 - k / (m - 1)), (0, 1 - k / (m - 1))]
                if np.linalg.norm(q[2] - q[3]) < 1e-6:
                    q, t = q[:3], t[:3]
                if back:
                    q, t = q[::-1], t[::-1]
                f.append(list(range(len(v), len(v) + len(q))))
                v += [x - (np.array((0, .012, 0)) if back else 0) for x in q]
                uv += [(a + s * w, b + u * h) for s, u in t]
                mats.append(dye if i % 2 == 0 else light)
        # one point for the corners that meet, or every stripe has its own sharp folds
        key, new, vv = {}, [], []
        for x in v:
            c = tuple(np.round(x, 4))
            if c not in key:
                key[c] = len(vv)
                vv.append(x)
            new.append(key[c])
        add(vv, [[new[j] for j in q] for q in f], uv, mats, True)


# ---- goods ------------------------------------------------------------------------------------------------------------------------------
def fruit(at, make, n=5, m=3, size=1.0, tumble=40):
    spots = [((i + .5) / n - .5 + R.uniform(-.02, .02), (j + .5) / m - .5) for i in range(n) for j in range(m)]
    for u, v in spots:
        x, h, z = at(u * .86, v * .80, R.uniform(-.015, .015))
        (make() if callable(make) else make).put(x, h, z, turn(R.uniform(0, 360), R.uniform(-tumble, tumble), 0), size)


def sack(x, z, tall=.42, fill='grain'):
    round_(Thing(), [(.10, 0, 0), (.17, .05, .2), (.18, tall * .5, .5), (.145, tall * .86, .8), (.17, tall, .95), (.15, tall * .96, .9), (.12, tall * .86, .8)], 10, 'linen').put(x, 0, z, turn(R.uniform(0, 360)), 1, (.80, .66, .46))
    round_(Thing(), [(.14, tall * .88, 0), (0, tall * .97, .5)], 9, fill).put(x, 0, z, None, 1)


def rolls(x, h, z, n=4, yaw=0):
    """Bales of cloth side by side; the dyer's own colours."""
    r = turn(yaw)
    for k in range(n):
        p = r @ np.array(((k - (n - 1) / 2) * .13, .062, R.uniform(-.02, .02)))
        c = [(.34, .50, .95), (1.0, .80, .30), (.45, .85, .40), (.95, .34, .28), (.80, .45, .90)][(k + int(R.random() * 5)) % 5]
        t = round_(Thing(), [(.0, -.20, 0), (.06, -.20, .1), (.062, .20, .9), (0, .20, 1)], 9, 'linen')
        t.put(x + p[0], h + p[1], z + p[2], r @ turn(0, 90), 1, c)


# ---- the stalls -------------------------------------------------------------------------------------------------------------------------
def gable(full, low=False):
    model('stall_a', less=.5 if low else 1.0, cloth=True)
    if not full:
        return
    model('stall_a_goods', -.15, .625, 1.20, 90, .90, less=.35 if low else .75, keep=lambda c: c[0] > .02)
    if low:
        return
    at = crate(-1.52, 0, .55, .36, .46, .24, 6)
    fruit(at, apple, 3, 4, 1.15)
    at = crate(1.50, 0, .35, .36, .50, .24, -5)
    fruit(at, lambda: apple('apple_g'), 3, 4, 1.15)
    barrel(1.50, -.45)
    sack(-1.50, -.10)


def open_(full, low=False):
    model('stall_b', less=.4 if low else .85)
    if not full:
        return
    h, k = .565, .685
    on_stand('bust', -.72, k, .16, .05, 42, .88, .12)
    ware('helm', -.28, k, .16, 36, 1.0)
    own('platter_pig', .62, k, .17, 8, 1.0)
    if low:
        return
    basket(.15, .10).put(.16, k, .17, None, 1, 1.0)
    heap(potato, ring(.16, .17, .075, 4, .06) + [(.16, .17, .105)], k, 180)
    S.cloth_on(1.04, .62).put(-.36, h, .86, None, 1, 1.0)
    lie('sword', -.16, h + .012, 1.06, 88, .92)
    lie('battle_axe', -.20, h + .012, .88, 92, .92)
    lie('mace', -.24, h + .012, .69, 86, .86)
    bread_basket(.36, h, .72, 10)
    fish_tray(.76, h, .92, 74)
    heap(cabbage, [(-.80, -.73, 0), (-.64, -.73, 0)], .88, 20, .72)
    heap(lambda: apple('apple_g'), ring(.72, -.73, .055, 4) + [(.72, -.73, .045)], .92, 25)
    heap(apple, ring(.24, -1.01, .055, 4) + [(.24, -1.01, .045)], 1.19, 25)
    at = crate(-1.42, 0, .70, .40, .52, .24, 8)
    fruit(at, cabbage, 2, 3, .82)
    at = crate(1.44, 0, .62, .42, .46, .24, -7)
    fruit(at, pumpkin, 2, 2, .74, 12)
    barrel(1.46, -.25, .60)
    stand('plate_shield', 1.30, .47, -1.02, 90, -9, 0, .92)


def wagon(full, low=False):
    """It stands along x behind its table, the shafts to the right, out of the way. As big as the wagon of the yards and roads
    (st_wagon_full in street.json): bake this again when that one changes; town_market.gd makes its room by the same number."""
    grows = json.load(open(os.path.join(ROOT, 'data/settlement/market.json'), encoding='utf-8'))['kinds']['stall_wagon']['grows']
    by = max(grows['least'], json.load(open(os.path.join(ROOT, 'data/world3d/pieces/street.json'), encoding='utf-8'))[grows['piece']]['size'][2] / grows['long'])
    model('wagon_full' if full else 'wagon_empty', -.10, 0, .10 - .72 * by, 90, by, less=.34 if low else .80)
    x = -1.75 * (by - 1)  # (the middle of its bed moves away from the shafts)
    table(x - .25, .82, 2.2, .62, .66)
    if not full or low:
        return
    rolls(x - 1.02, .66, .82, 4, 0)
    tray(.46, .40).put(x - .48, .66, .82, turn(4), 1, 1.0, smooth=False)
    ware('helm', x - .48, .69, .82, 20, .9)
    cheese_board(x + .02, .66, .80, 25)
    bread_basket(x + .42, .66, .84, 12)
    at = crate(x - 1.62, 0, .80, .46, .40, .24, 12)
    fruit(at, onion, 4, 3, 1.25)
    at = crate(x + 1.24, 0, .82, .46, .42, .24, -9)
    fruit(at, potato, 4, 3, 1.25, 180)
    sack(x + 1.62, .42)
    sack(x + 1.40, .22, .36, 'rind')


def pavilion(full, low=False):
    """Eight-sided: a counter all round but at the back, eight posts, a pointed roof that sags a little, a scalloped edge and a small pennant."""
    n = 8
    a = [(k + .5) / n * TAU for k in range(n)]
    P = lambda r, h, k: np.array((math.sin(k) * r, h, math.cos(k) * r))
    for k in range(n):  # posts
        beam(P(1.28, 0, a[k]), P(1.28, 1.92, a[k]), .075, tone=DARK)
        if low:
            continue
        beam(P(1.28, 1.60, a[k]), P(1.28, 1.60, a[(k + 1) % n]), .05, tone=DARK)
        for s in (-1, 1):  # braces
            q = a[(k + s) % n]
            m = P(1.28, 1.60, a[k]) * .72 + P(1.28, 1.60, q) * .28
            beam(P(1.28, 1.34, a[k]), m, .04, tone=WOOD)
    for k in range(n):  # the counter; the way in lies at the back
        q0, q1 = a[k], a[(k + 1) % n]
        mid = (P(1, 0, q0) + P(1, 0, q1)) / 2
        if mid[2] < -.8:
            continue
        yaw = math.degrees(math.atan2(mid[0], mid[2]))
        w = 2 * 1.28 * math.sin(TAU / n / 2)
        m = mid / np.linalg.norm(mid) * 1.28 * math.cos(TAU / n / 2)
        r = turn(yaw)
        planks = 1 if low else 5
        for i in range(planks):  # upright planks
            p = r @ np.array(((i - (planks - 1) / 2) * w / planks, 0, 0))
            board(m[0] + p[0], .40, m[2] + p[2], w / planks - .01, .72, .035, WOOD, 'y', yaw)
        if not low:  # (no light between the planks)
            p = m * .975
            board(p[0], .40, p[2], w, .70, .02, .5, 'y', yaw)
        out = m * 1.0
        board(out[0], .80, out[2], w + .12, .045, .42, PALE, yaw=yaw)
        if not low:
            for y in (.10, .70):
                board(m[0] * 1.03, y, m[2] * 1.03, w, .07, .03, DARK, yaw=yaw)
    # the roof: from the point down, with a sag between the ribs
    seg = 16
    ang = [i / seg * TAU + a[0] for i in range(seg + 1)]
    prof = [(0.0, 3.02), (.34, 2.70), (.78, 2.36), (1.22, 2.10), (1.62, 1.92)]
    rows = []
    for r, h in prof:
        rows.append([P(r * (1 if i % 2 == 0 else .972), h - (0 if i % 2 == 0 else .035 * r), ang[i]) for i in range(seg + 1)])
    sheet(rows)
    # its scalloped edge, each stripe a tongue
    if not low:
        v, f, uv, mats = [], [], [], []
        t0, t1, tw, th = S.rect('linen')
        light, dye = dyed(S.stuff(LINEN)), dyed(S.stuff((1.0, 1.0, 1.0)))
        for i in range(seg):
            top0, top1 = np.array(rows[-1][i]), np.array(rows[-1][i + 1])
            tongue = [(0, 0), (0, -.13), (.18, -.20), (.5, -.235), (.82, -.20), (1, -.13), (1, 0)]
            for back in (1, -1):
                b = len(v)
                for u, d in tongue:
                    q = top0 * (1 - u) + top1 * u
                    away = np.array((q[0], 0, q[2])) / 1.62
                    v.append(q + away * (.012 * back + .02 * math.sin(u * math.pi)) + (0, d, 0))
                    uv.append((t0 + u * tw, t1 + (1 + d * 3) * th))
                f.append([b + j for j in range(len(tongue))][::back])
                if back < 0:
                    uv[-len(tongue):] = uv[-len(tongue):][::-1]
                mats.append(dye if i % 2 == 0 else light)
        add(v, f, uv, mats, False)
    beam((0, 0, 0), (0, 3.02, 0), .08, tone=DARK)
    round_(Thing(), [(0, -.03, 0), (.06, 0, .3), (.075, .05, .5), (.05, .10, .8), (.02, .13, .9), (.012, .30, 1), (0, .30, 1)], 8, 'cheese').put(0, 3.0, 0, None, 1, (1.1, .85, .45))
    add([(0.01, 3.30, 0), (.42, 3.20, .06), (.01, 3.10, 0)] * 2, [[0, 1, 2], [5, 4, 3]], [(.965, .345), (.966, .345), (.965, .346)] * 2, dyed(S.stuff((1.0, 1.0, 1.0))))
    if not full or low:
        return
    h = .825
    at = lambda deg, r=1.20: (math.sin(math.radians(deg)) * r, math.cos(math.radians(deg)) * r)
    x, z = at(0)
    bread_basket(x - .22, h, z, 8)
    cheese_board(x + .20, h, z, 20)
    x, z = at(45)
    fish_tray(x, h, z, 45)
    x, z = at(-45)
    own('plate_pork', x, h, z, -20, 1.0)
    x, z = at(90)
    basket(.17, .11).put(x, h, z + .12, None, 1)
    heap(apple, ring(x, z + .12, .085, 5, .07) + [(x, z + .12, .12)], h, 30)
    x, z = at(-90)
    basket(.17, .11).put(x, h, z + .10, None, 1)
    heap(onion, ring(x, z + .10, .085, 5, .07) + [(x, z + .10, .12)], h, 60)
    x, z = at(128)
    rolls(x, h, z, 3, 128)
    x, z = at(-128)
    ware('helm', x, h, z, -128, 1.0)
    for r_, dz in ((.10, 0),):  # sausages hang from the front rail
        for dx in (-.24, .02, .27):
            sausages(2, r_).put(dx, 1.56, 1.19, turn(0, 90), 1)
    p = crate(-.62, 0, 1.56, .44, .34, .22, 10)
    fruit(p, carrot, 6, 1, 1.0, 5)
    p = crate(.72, 0, 1.54, .42, .34, .22, -14)
    fruit(p, lambda: apple('apple_g'), 4, 3, 1.1)


def shade(full, low=False):
    """High in front, low behind: a striped cloth on four poles, tied down, over three steps of crates."""
    w, zf, zb, hf, hb = 1.42, .86, -.98, 2.42, 1.72
    for s in (-1, 1):
        beam((s * w, 0, zf), (s * w, hf + .10, zf), .075, tone=DARK)
        beam((s * w, 0, zb), (s * w, hb + .06, zb), .075, tone=DARK)
        beam((s * w, hf - .02, zf), (s * w, hb - .02, zb), .055, tone=WOOD)
        beam((s * w, .42, zf), (s * w, .42, zb), .05, tone=WOOD)
        if not low:
            beam((s * w, 1.95, zf), (s * (w - .42), hf - .02, zf), .045, tone=WOOD)
    beam((-w - .12, hf, zf), (w + .12, hf, zf), .065, tone=WOOD)
    beam((-w - .12, hb, zb), (w + .12, hb, zb), .065, tone=WOOD)
    n = 9
    xs = [(-1 + 2 * i / n) * (w + .16) for i in range(n + 1)]
    rows = []
    for k in range(6):
        t = k / 5
        z = zf + .10 + (zb - .30 - zf) * t
        base = hf + .085 + (hb - hf) * (z - zf) / (zb - zf)
        rows.append([(x, base - .09 * math.sin(math.pi * min(1, t * 1.08)) * max(0, 1 - (x / w) ** 2) + .012 * math.sin(i * 2.1 + k), z) for i, x in enumerate(xs)])
    sheet(rows)
    if not low:  # tongues over the front and the back
        t0, t1, tw, th = S.rect('linen')
        light, dye = dyed(S.stuff(LINEN)), dyed(S.stuff((1.0, 1.0, 1.0)))
        for row, out in ((rows[0], 1), (rows[-1], -1)):
            v, f, uv, mats = [], [], [], []
            for i in range(n):
                a, b = np.array(row[i]), np.array(row[i + 1])
                tongue = [(0, 0), (0, -.14), (.5, -.25), (1, -.14), (1, 0)]
                for back in (1, -1):
                    m = len(v)
                    side = [(*(a * (1 - u) + b * u + (0, d, out * (.03 * math.sin(u * math.pi)) + .008 * back * out)),) for u, d in tongue]
                    v += side
                    t = [(t0 + u * tw, t1 + (1 + d * 3) * th) for u, d in tongue]
                    q = [m + j for j in range(5)]
                    f.append(q if back * out > 0 else q[::-1])
                    uv += t if back * out > 0 else t[::-1]
                    mats.append(dye if i % 2 == 0 else light)
            add(v, f, uv, mats, False)
    # three steps
    steps = ((.62, .34, .52), (.16, .62, .50), (-.32, .92, .50))  # z, height, depth
    for z, h, d in steps:
        for k in range(1 if low else 3):
            m = 1 if low else 3
            board(0, h - .02, z + (k - (m - 1) / 2) * d / m, 2.60, .04, d / m - .008, PALE)
        board(0, h / 2 - .02, z + d / 2 - .03, 2.60, h - .06, .025, DARK)
        for s in (-1, 1):
            board(s * 1.29, h / 2 - .02, z, .03, h - .04, d - .02, WOOD, 'z')
    if not full:
        return
    kinds = [[(cabbage, 3, 2, .84, 25), (lambda: apple(), 4, 3, 1.15, 40), (pumpkin, 2, 2, .66, 12), (onion, 4, 3, 1.3, 60)],
             [(potato, 4, 3, 1.25, 180), (lambda: apple('apple_g'), 4, 3, 1.15, 40), (carrot, 6, 1, 1.0, 4), (cabbage, 3, 2, .84, 25)],
             [(pumpkin, 2, 2, .66, 12), (onion, 4, 3, 1.3, 60), (loaf, 3, 2, .8, 6), (lambda: apple(), 4, 3, 1.15, 40)]]
    for (z, h, d), row in zip(steps, kinds):
        for i, (make, a, b, size, tum) in enumerate(row):
            at = crate(-.96 + i * .64, h, z + .02, .54, .40, .17, R.uniform(-4, 4), 0)
            if not low:
                fruit(at, make, a, b, size, tum)
    if low:
        return
    barrel(-1.62, .48, .60)
    sack(1.66, .55)
    sack(1.72, .16, .36, 'rind')


MAKE = {'st_market_gable': gable, 'st_market_open': open_, 'st_market_wagon': wagon, 'st_market_round': pavilion, 'st_market_shade': shade}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    only = [a[7:] for a in sys.argv if a.startswith('--only=')]
    about = {}
    street.old.SCULPTED[0] = True
    for i, make in MAKE.items():
        if only and i[10:] not in only[0].split(','):
            continue
        for end, args in (('', (True,)), ('_empty', (False,)), ('_lo', (True, True)), ('_empty_lo', (False, True))):
            R.seed(i)
            with part('in_' + i + end):
                make(*args)
    for name, p in list(PARTS.items()):
        if not p.f:
            continue
        i = name[3:]
        o = build(p)
        o.users_collection[0].name = 'piece_' + i
        o.users_collection[0]['high'] = False
        size = [max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box) for k in (0, 2, 1)]
        if not i.endswith('_lo'):
            about[i] = {'size': [round(s, 2) for s in size], 'array': 'models_big'}
        print('PIECE_', i, [round(s, 2) for s in size], sum(len(f) - 2 for f in p.f), flush=True)
    street.keep_about(about)
    out = os.path.join(BUILD, 'pieces', 'stalls_more.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == '__main__':
    main()
