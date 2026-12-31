"""Where a musician plays in the square (S3-10): a worn rug with a fringe, and the case of the lute, open with the coins people threw in.

  w3 blender tools/world3d/pieces/musician.py       writes build/world3d/pieces/musician.blend and its lines in data/world3d/pieces/street.json
  then bake_piece.py on it, out to assets/world3d/pieces

The seat is the street's crate (st_crate), the lute the taverns' (lute): nothing is made twice. Everything here is in the game's axes: x to the east,
h up, z to the south; each piece stands with its middle at 0, 0.
"""
import bpy, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import numpy as np
import street
from setkit.core import BUILD, PARTS, R, M, add, build, part, dress

TAU = math.tau


# ---- the rug ----------------------------------------------------------------------------------------------------------------------
W, D = 1.72, 1.22


def lift(x, z):
    """How high the rug lies there: on uneven stones, one corner turned up, a fold where somebody dragged it."""
    h = .016 + .006 * math.sin(x * 7.1 + 1.2) * math.sin(z * 8.3 + .4) + .004 * math.sin(x * 15 + z * 11)
    fold = math.exp(-((x * .82 + z * .57 - .30) / .045) ** 2) * max(0, 1 - abs(z + .15) / .55)
    u, v = x / (W / 2), z / (D / 2)
    corner = max(0, u * .55 + v * .55 - .82) if u > 0 and v > 0 else 0
    return h + .024 * fold + .55 * corner ** 1.7


def rug():
    n, m = 27, 19
    xs, zs = np.linspace(-W / 2, W / 2, n), np.linspace(-D / 2, D / 2, m)
    wave = lambda x, z: (x + .010 * math.sin(z * 9), z + .008 * math.sin(x * 7 + 1))
    v = [(*wave(x, z)[:1], lift(x, z), wave(x, z)[1]) for z in zs for x in xs]
    f, uv, mats, tone = [], [], [], []
    red, dark, gold = M.carpet.tinted(.72, .60, .56).pick(), M.cloth.tinted(.27, .15, .20).pick(), M.cloth.tinted(.98, .72, .36).pick()
    for k in range(m - 1):
        for i in range(n - 1):
            a = k * n + i
            f.append([a, a + n, a + n + 1, a + 1])
            edge = min(i, n - 2 - i, k, m - 2 - k)
            mats.append(dark if edge == 0 or edge == 2 else gold if edge == 1 else red)
            for q in f[-1]:
                x, z = xs[q % n], zs[q // n]
                uv.append((x / 1.30, -z / 1.30) if edge > 2 else (x / .8, -z / .8))
                worn = math.exp(-((x + .10) ** 2 + (z + .05) ** 2) / .16)  # where he puts his feet
                t = .86 + .10 * math.sin(x * 5 + z * 3) + .22 * worn
                tone.append((t, t * (1 + .06 * worn), t * (1 + .10 * worn)))
    add(v, f, uv, mats, True)
    dress(tone)
    # its edge, a finger thick
    ring = [k for k in range(n)] + [n * k + n - 1 for k in range(1, m)] + [n * (m - 1) + i for i in range(n - 2, -1, -1)] + [n * k for k in range(m - 2, 0, -1)]
    top, low = [v[i] for i in ring], [(v[i][0], max(v[i][1] - .014, 0), v[i][2]) for i in ring]
    c = len(ring)
    add(top + low, [[i, (i + 1) % c, c + (i + 1) % c, c + i] for i in range(c)], [(0, 0), (.05, 0), (.05, .02), (0, .02)] * c, dark, False)
    # the fringe at both ends
    for s in (-1, 1):
        for k in range(38):
            z = -D / 2 + (k + .5) / 38 * D
            x0, h0, z0 = s * W / 2 + .010 * math.sin(z * 9), lift(s * W / 2, z), z
            long, skew = R.uniform(.055, .085), R.uniform(-.018, .018)
            q = [(x0, h0, z0 - .011), (x0, h0, z0 + .011), (x0 + s * long, max(.006, h0 * .4), z0 + .007 + skew), (x0 + s * long, max(.006, h0 * .4), z0 - .007 + skew)]
            add(q, [[0, 1, 2, 3][::s]], [(0, 0), (.02, 0), (.02, .08), (0, .08)], gold, False)


# ---- the case ----------------------------------------------------------------------------------------------------------------------
LONG = 1.06


def outline(grow=0.0, n=30):
    """The case from above: round where the lute's body lies, narrow for its neck. -> points round it, from the neck's end, seen from above anticlockwise"""
    pts = []
    for i in range(n):
        t = i / (n - 1)
        x = LONG * (t - .5)
        body = .245 * math.sin(math.pi * min(max((t - .02) / .66, 0), 1) ** .80) ** .62 if t < .68 else 0
        half = max(body, .085 if .10 < t < .97 else .060)
        pts.append((x, half))
    up = [(x, -(h + grow)) for x, h in pts]
    down = [(x, h + grow) for x, h in reversed(pts)]
    k = 1 + grow / (LONG / 2)
    return [(x * k, z) for x, z in down + up]


def wall(pts, h0, h1, mat, turn=1, grow1=0.0, tone=1.0, per=.5):
    n = len(pts)
    mid = np.mean(pts, axis=0)
    top = [(p[0] + (p[0] - mid[0]) * grow1, h1, p[1] + (p[1] - mid[1]) * grow1) for p in pts]
    v = [(p[0], h0, p[1]) for p in pts] + top
    f, uv, at = [], [], 0.0
    for i in range(n):
        j = (i + 1) % n
        step = math.dist(pts[i], pts[j])
        q = [i, j, n + j, n + i]
        w = [(at / per, h0 / per), ((at + step) / per, h0 / per), ((at + step) / per, h1 / per), (at / per, h1 / per)]
        f.append(q[::turn])
        uv += w[::turn]
        at += step
    return add_toned(v, f, uv, mat, tone)


def flat(pts, h, mat, turn=1, per=.5, tone=1.0, bulge=0.0):
    """A lid or a floor: strips across, so that its narrow neck is filled right. bulge: how much higher its middle is."""
    n = len(pts) // 2
    a, b = pts[:n], pts[n:][::-1]
    rows = 5
    v = [(a[i][0], h + bulge * (1 - (2 * k / (rows - 1) - 1) ** 2) * min(1, abs(a[i][1] - b[i][1]) / .3), a[i][1] + (b[i][1] - a[i][1]) * k / (rows - 1)) for i in range(n) for k in range(rows)]
    f = [[i * rows + k, i * rows + k + 1, (i + 1) * rows + k + 1, (i + 1) * rows + k][::turn] for i in range(n - 1) for k in range(rows - 1)]
    return add_toned(v, f, [(v[q][0] / per, v[q][2] / per) for g in f for q in g], mat, tone, True)


def add_toned(v, f, uv, mat, tone, smooth=False):
    if FRAME[0] is not None:
        rot, at = FRAME[0]
        v = [tuple(rot @ np.array(p) + at) for p in v]
    add(v, f, uv, mat, smooth)
    if tone != 1.0:
        dress([(tone,) * 3 for g in f for _ in g])


FRAME = [None]
HIDE, LINING, BRASS = (.42, .30, .23), (.52, .10, .11), (1.0, .78, .40)
DEEP = .15


def facing(pts):
    """1 when wall() looks outwards with these points as they are."""
    s = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return -1 if s > 0 else 1


def shell(h0, h1):
    """One half of the case: outside, rim and lining, open to the top."""
    hide, lining = M.leather.tinted(*HIDE).pick(), M.cloth.tinted(*LINING).pick()
    out, inn = outline(.018), outline(0)
    s = facing(out)
    wall(out, h0, h1, hide, s)
    wall(inn, h0 + .015, h1, lining, -s, tone=.85)
    n = len(out)
    v = [(p[0], h1, p[1]) for p in out] + [(p[0], h1, p[1]) for p in inn]
    add_toned(v, [[i, (i + 1) % n, n + (i + 1) % n, n + i][::s] for i in range(n)], [(0, 0), (.1, 0), (.1, .04), (0, .04)] * n, M.brass.tinted(.62, .47, .26).pick(), 1.0)
    return out, inn, s, hide, lining


def coin(x, h, z, mat, r=.020, lean=(0, 0)):
    seg = 9
    ring_ = [(math.cos(i / seg * TAU) * r, -math.sin(i / seg * TAU) * r) for i in range(seg)]
    tilt = lambda a, b: h + a * lean[0] + b * lean[1]
    v = [(x + a, tilt(a, b) + .006, z + b) for a, b in ring_] + [(x + a, tilt(a, b), z + b) for a, b in ring_]
    add(v, [list(range(seg))] + [[i, i + seg, (i + 1) % seg + seg, (i + 1) % seg] for i in range(seg)], [(.5 + a * 9, .5 + b * 9) for a, b in ring_] + [(0, 0), (0, .05), (.1, .05), (.1, 0)] * seg, mat, False)


def strap(x, over):
    """A band of leather across the case with a brass buckle at its front."""
    out = outline(.024)
    n = len(out) // 2
    half = float(np.interp(x, [p[0] for p in out[n:]], [-p[1] for p in out[n:]]))
    band = M.leather.tinted(.26, .17, .12).pick()
    line = [(-half, 0), (-half, over), (-half * .5, over + .028), (0, over + .036), (half * .5, over + .028), (half, over), (half, 0)]
    v = [(x + s * .022, h, z) for z, h in line for s in (-1, 1)]
    f = [[i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1] for i in range(len(line) - 1)]
    add(v, f, [(0, i / 6) if k in (0, 1) else (.09, i / 6) for i in range(6) for k in range(4)], band, False)
    b = M.brass.tinted(*BRASS).pick()
    for dx, dh, w, t in ((0, .022, .062, .010), (0, -.022, .062, .010), (-.028, 0, .010, .052), (.028, 0, .010, .052)):
        y, z = over * .55 + dh, half + .004
        add([(x + dx - w / 2, y - t / 2, z), (x + dx + w / 2, y - t / 2, z), (x + dx + w / 2, y + t / 2, z), (x + dx - w / 2, y + t / 2, z)], [[0, 1, 2, 3]], [(0, 0), (.1, 0), (.1, .1), (0, .1)], b, False)


def corners(h0, h1, at=(-.5, .5)):
    """Brass at both ends of the case."""
    out = outline(.022)
    n = len(out)
    b = M.brass.tinted(*BRASS).pick()
    s = facing(out)
    for near in at:
        ring_ = [i for i in range(n) if abs(out[i][0] - near * LONG) < .09]
        for i in ring_:
            j = (i + 1) % n
            if j not in ring_:
                continue
            q = [(out[i][0], h0, out[i][1]), (out[j][0], h0, out[j][1]), (out[j][0], h1, out[j][1]), (out[i][0], h1, out[i][1])]
            add_toned(q, [[0, 1, 2, 3][::s]], [(0, 0), (.1, 0), (.1, .2), (0, .2)], b, 1.0)


def case_open():
    FRAME[0] = None
    out, inn, s, hide, lining = shell(.004, DEEP)
    flat(inn, .020, lining, 1 if FLAT_UP else -1, tone=.80)
    corners(.004, DEEP * .8)
    # the lid, thrown back: hinged at the back edge of the body
    a = -math.radians(108)
    rot = np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))  # round x
    hinge = np.array((0, DEEP, -.262))
    flip = lambda p: p
    # the lid is a second, shallower half that would lie upside down on the first
    base = np.array((0, 0, .262))
    FRAME[0] = (rot @ np.diag((1, 1, 1)), hinge)
    lid(base, hide, lining)
    FRAME[0] = None
    # what people threw in: more of it at the round end
    gold, silver, copper = M.brass.tinted(1.0, .80, .38).pick(), M.iron.tinted(1.9, 1.9, 2.0).pick(), M.copper.tinted(.95, .75, .62).pick()
    for i in range(34):
        r, b = .19 * R.random() ** .6, R.random() * TAU
        x, z = -.17 + math.cos(b) * r * 1.15, math.sin(b) * r * .92 + .02
        coin(x, .024 + max(0, .040 - r * .28) * R.random(), z, R.choice((gold, copper, copper, silver)), R.uniform(.017, .023), (R.uniform(-.25, .25), R.uniform(-.25, .25)))


def lid(base, hide, lining):
    """The lid in its own frame: the hinge is at the origin, the case would lie along +z, its outside looks up."""
    out, inn = [(x, z + base[2]) for x, z in outline(.018)], [(x, z + base[2]) for x, z in outline(0)]
    s = facing(out)
    high = .055
    wall(out, 0, high, hide, s)
    wall(inn, 0, high - .012, lining, -s, tone=.9)
    flat(out, high, hide, 1 if FLAT_UP else -1, bulge=.022)
    flat(inn, high - .012, lining, -1 if FLAT_UP else 1, bulge=.022, tone=.95)
    n = len(out)
    v = [(p[0], 0, p[1]) for p in out] + [(p[0], 0, p[1]) for p in inn]
    add_toned(v, [[i, (i + 1) % n, n + (i + 1) % n, n + i][::-s] for i in range(n)], [(0, 0), (.1, 0), (.1, .04), (0, .04)] * n, M.brass.tinted(.62, .47, .26).pick(), 1.0)


FLAT_UP = True


PIECES = {'st_music_rug': rug, 'st_lute_case_open': case_open}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    about = {}
    for name, make in PIECES.items():
        R.seed(name)
        with part('in_' + name):
            make()
    for name, p in list(PARTS.items()):
        if not p.f:
            continue
        i = name[3:]
        o = build(p)
        o.users_collection[0].name = 'piece_' + i
        size = [max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box) for k in (0, 2, 1)]
        about[i] = {'size': [round(s, 2) for s in size], 'array': 'library'}
        print('PIECE_', i, about[i]['size'], sum(len(f) - 2 for f in p.f), flush=True)
    street.keep_about(about)
    out = os.path.join(BUILD, 'pieces', 'musician.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == '__main__':
    main()
