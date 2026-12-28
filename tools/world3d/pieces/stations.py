"""The stations of the smithy and the store (stages/stage_2.md, S2-08; GUIDE.md 5.3).

  w3 blender tools/world3d/pieces/stations.py
  "$BLENDER" -b build/world3d/pieces/stations.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48
  w3 import; w3 godot --headless --script res://tools/world3d/kit_numbers.gd

Writes build/world3d/pieces/stations.blend (one collection piece_sn_<id> each) and data/world3d/pieces/stations.json. Forge and smelter
are the owner's models (their names end in _m: they have pictures of their own). Smithies and stores are houses from the kit, so the
pieces lie with the kit's, where KitHouse melts them in; the rows "furniture" of kit.json say which furniture each one is. Every piece stands on height 0 round the middle of its cell, its front to the south; what belongs to a wall has
that wall's face at z = -.5. "fx": what Fx3D adds, as [kind, x, h, z, size]; "lamp": [group, x, h, z, reach]; "group" is the fire its glow follows.
At most 900 triangles each, a full shelf 1,500, the owner's two 1,800.
"""
import bpy, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit.core import BUILD, M, PANE, PARTS, R, add, build, glow, part, solid, span_of
from setkit.build import beam, box, flat, lathe, obox, rock, tube
from setkit.models import place
from setkit import core, counter as whole

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))


def spun(mat, span):
    """The same surface with its picture smaller or larger: a fine weave, steel without blotches."""
    mat.span = span
    return mat


def oak(k, warm=1.0):
    """The sculpted oak of the old kit's houses (library_faces.json), lighter or darker. Drawn with SetLibrary.outside(), as a kit house is."""
    return M.face_timber.tinted(k * warm, k * .87, k * .76 / warm)


def cloth(*c):
    grey = sum(c) / 3
    return spun(M.cloth.tinted(*(v + (grey - v) * .28 for v in c)), .42)


def linen(*c):
    return spun(M.canvas.tinted(*c), .42)


def paper(*c):
    return M.wax.tinted(*c)


TOP, WOOD, DARK, DEEP = oak(.84), oak(.52), oak(.33), oak(.25)
# worked metal wears the library's marble in steel's colours, enlarged so that it is plain and shines: its iron is dark and blotched, and no tint can lift it over 1
BLACK, IRON = M.iron.tinted(.44, .46, .52), M.iron.tinted(.50, .47, .45)
WORN = spun(M.marble.tinted(.135, .165, .225), 4)  # the anvil's top: cool, so that only the fire warms it
TOOL, STEEL, EDGE = spun(M.marble.tinted(0.26, 0.29, 0.35), 4), spun(M.marble.tinted(0.57, 0.64, 0.76), 4), spun(M.marble.tinted(.77, .84, .98), 4)
WALL = -.5


def slab(outline, h0, h1, mat, top=None, low=False):
    """A flat shape with straight sides: outline anticlockwise from above, as (x, z)."""
    a, b = [(x, h1, z) for x, z in outline], [(x, h0, z) for x, z in outline]
    flat(a[::-1], top or mat)
    if low:
        flat(b, mat)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        flat([a[j], a[i], b[i], b[j]], mat)


def upright(outline, z0, z1, mat):
    """The same standing: outline as (x, h), its face to the south at z1."""
    a, b = [(x, h, z1) for x, h in outline], [(x, h, z0) for x, h in outline]
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(outline, outline[1:] + outline[:1])) < 0:
        a, b = a[::-1], b[::-1]
    flat(a, mat)
    flat(b[::-1], mat)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        flat([a[i], b[i], b[j], a[j]], mat)


def rod(p, q, r, mat, seg=5):
    tube([p, q], r, mat, seg)


def horseshoe(x, h, z, mat, s=1.0, lean=0.0):
    """Hangs open end down; its face to the south."""
    n = 7
    out, inn = [], []
    for i in range(n):
        a = math.radians(-52 + i * 284 / (n - 1)) + lean
        for r, ring in ((.082, out), (.052, inn)):
            ring.append((x + math.cos(a) * r * s, h + math.sin(a) * r * 1.16 * s))
    for i in range(n - 1):
        q = [out[i], out[i + 1], inn[i + 1], inn[i]]
        flat([(u, v, z + .016) for u, v in q], mat)
        flat([(out[i][0], out[i][1], z), (out[i + 1][0], out[i + 1][1], z), (out[i + 1][0], out[i + 1][1], z + .016), (out[i][0], out[i][1], z + .016)], mat)
        flat([(inn[i + 1][0], inn[i + 1][1], z), (inn[i][0], inn[i][1], z), (inn[i][0], inn[i][1], z + .016), (inn[i + 1][0], inn[i + 1][1], z + .016)], mat)


# --- the smithy --------------------------------------------------------------------------------------------------------------------

def forge():
    place('st_forge', 0, 0, 0)


def smelter():
    place('st_smelter', 0, 0, 0)  # (its corners are dark enough in its own picture: main() keeps the bake from darkening them again)


def hammer(p, q, head, mat=STEEL, w=.05):
    """A handle from p to q with its head at q."""
    rod(p, q, .015, WOOD, 5)
    d = [b - a for a, b in zip(p, q)]
    ry = math.degrees(math.atan2(d[0], d[2]))
    obox(q, (head, w, w), mat, ry)


def anvil():
    lathe([(.30, 0), (.285, .06), (.265, .30), (.27, .46)], (0, 0, 0), oak(.55), 12, cap=False)
    lathe([(.268, .455), (.001, .462)], (0, 0, 0), oak(.95), 12)
    for h in (.10, .36):
        lathe([(.292 - h * .06, h), (.292 - h * .06, h + .045)], (0, 0, 0), IRON, 12, cap=False)
    side = [(-.19, .46), (.19, .46), (.19, .50), (.10, .54), (.085, .60), (.15, .655), (.17, .75), (-.25, .75), (-.25, .70), (-.13, .655), (-.085, .60), (-.10, .54), (-.19, .50)]
    upright(side, -.075, .075, BLACK)
    for s in (-1, 1):  # the feet are wider than the waist
        obox((0, .48, s * .095), (.34, .045, .05), BLACK)
    box(-.25, .752, -.082, .165, .772, .082, WORN, 'x')  # the hammered face, bright from use
    box(-.25, .748, .076, .165, .776, .086, EDGE, 'x')  # one bright edge
    lathe([(.078, 0), (.070, .09), (.045, .20), (.006, .30)], (.165, .705, 0), WORN, 8, 0, 0, -90, squash=.95)
    rod((-.05, .79, .07), (.13, .80, -.07), .014, WOOD)
    obox((-.06, .805, .078), (.12, .062, .058), IRON, 52)


def turned_in(q):
    """Whether a face looks at the middle line of the bellows."""
    a, b, c = (np.array(v) for v in q[:3])
    way, mid = np.cross(b - a, c - a), np.mean(q, axis=0)
    return way[0] * (mid[0] - 0) + way[2] * mid[2] < 0


def bellows():
    """The big bellows on their frame, the pipe to the east, so they stand west of the forge."""
    plan = [(.44, .035), (.30, .07), (.08, .20), (-.16, .27), (-.34, .22), (-.42, .10), (-.42, -.10), (-.34, -.22), (-.16, -.27), (.08, -.20), (.30, -.07), (.44, -.035)][::-1]
    n, folds = len(plan), 7
    hide, crease = spun(M.leather.tinted(.70, .42, .28), 2.5), spun(M.leather.tinted(.44, .26, .18), 2.5)
    rows = []
    for f in range(folds):  # out and in again: the pleats
        t, k = f / (folds - 1), 1.0 if f % 2 == 0 else .88
        rows.append([(.44 + (x - .44) * (.94 + .06 * k), .54 + t * .44 * (.44 - x) / .86, z * k) for x, z in plan])
    for f in range(folds - 1):
        for i in range(n):
            j = (i + 1) % n
            q = [rows[f][j], rows[f][i], rows[f + 1][i], rows[f + 1][j]]
            flat(q[::-1] if turned_in(q) else q, hide if f % 2 else crease)
    slab(plan[::-1], .49, .54, WOOD, low=True)
    tilt = math.atan2(.44, .86)
    top = [(x, .54 + .44 * (.44 - x) / .86, z) for x, z in plan[::-1]]
    up = [(x + math.sin(tilt) * .04, h + math.cos(tilt) * .04, z) for x, h, z in top]
    flat(up[::-1], TOP)
    for i in range(n):
        j = (i + 1) % n
        flat([up[j], up[i], top[i], top[j]], WOOD)
    for x in (-.24, -.02):
        h = .59 + .44 * (.44 - x) / .86
        obox((x, h, 0), (.045, .02, .40), IRON, rz=-math.degrees(tilt))
    lathe([(.062, 0), (.045, .10), (.030, .24)], (.42, .55, 0), IRON, 8, 0, 0, -90)
    for x in (-.30, .24):  # the frame
        w = .30 if x < 0 else .16
        for s in (-1, 1):
            beam((x, 0, s * w), (x, .49, s * w), .07, .07, DARK, sag=0)
        beam((x, .455, -w - .05), (x, .455, w + .05), .07, .07, DARK, sag=0)
    for s in (-1, 1):
        beam((-.30, .15, s * .30), (.24, .15, s * .16), .05, .05, DARK, sag=0)
    for s in (-1, 1):  # posts and the lever over it
        beam((-.10, 0, s * .36), (-.10, 1.38, s * .36), .065, .065, WOOD, sag=0)
    beam((-.10, 1.36, -.42), (-.10, 1.36, .42), .07, .07, WOOD, sag=0)
    beam((-.52, 1.30, 0), (.34, 1.50, 0), .055, .06, TOP, sag=0)
    rod((-.42, 1.32, 0), (-.40, 1.02, 0), .011, IRON, 4)
    rod((.32, 1.48, 0), (.33, 1.12, 0), .011, M.rope, 4)
    rod((.33, 1.12, -.07), (.33, 1.12, .07), .017, DARK, 5)


def quench():
    """A plank trough of water; tongs hold a glowing bar in it."""
    for s in (-1, 1):
        for k, (h0, h1) in enumerate(((.06, .25), (.255, .44))):
            box(-.46, h0, s * .235 - .025, .46, h1, s * .235 + .025, oak(.52 - k * .05), 'x')
        box(s * .435 - .025, .06, -.21, s * .435 + .025, .44, .21, DARK, 'z')
        box(s * .30 - .025, .0, -.285, s * .30 + .025, .06, .285, DARK, 'z')
        for t in (-1, 1):
            box(s * .30 - .022, .05, t * .262 - .006, s * .30 + .022, .455, t * .262 + .006, IRON, 'h')
    box(-.42, .05, -.22, .42, .08, .22, DARK, 'x')
    water, pale, h = M.wax.tinted(.17, .25, .31), M.wax.tinted(.36, .47, .54), .375
    flat([(-.41, h, .21), (.41, h, .21), (.41, h, -.21), (-.41, h, -.21)], water)
    for r, w in ((.085, .012), (.145, .009)):  # rings where the bar goes in
        n = 10
        for i in range(n):
            a, b = i * math.tau / n, (i + 1) * math.tau / n
            c = lambda t, q: (-.13 + math.cos(t) * q, h + .002, -math.sin(t) * q * .8)
            flat([c(a, r), c(b, r), c(b, r - w), c(a, r - w)][::-1], pale)
    flat([(-.20, h + .003, .035), (-.06, h + .003, .035), (-.06, h + .003, -.035), (-.20, h + .003, -.035)], glow('A', level=.10))  # its light on the water
    dip, grip, end = np.array((-.15, .34, 0)), np.array((.055, .565, .01)), np.array((.47, .86, .05))
    beam(dip, grip, .055, .032, glow('A', level=.34), sag=0)
    for s in (-1, 1):
        side = np.array((0, 0, s * .024))
        tube([grip - (end - grip) * .16 + side * .9, grip + side * 1.5, grip + (end - grip) * .22 - side * .3, end + side * 1.9], .0145, IRON, 5)


def sword(x, h, z, long, lean, hilt):
    """Stands on its point, leaning back against its rail."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    at = lambda u, v, w: (x + u, h + v * c + w * s, z - v * s + w * c)
    ring = lambda v, w, t: [at(-w, v, 0), at(0, v, t), at(w, v, 0), at(0, v, -t)]
    a, b, p = ring(long, .030, .008), ring(.09, .023, .007), at(0, 0, 0)
    for i in range(4):
        j = (i + 1) % 4
        side = STEEL if i in (0, 2) else EDGE
        flat([b[i], b[j], a[j], a[i]], side)
        flat([p, b[j], b[i]], side)
    obox(at(0, long + .012, 0), (.17, .028, .034), hilt, rx=-lean)
    rod(at(0, long + .02, 0), at(0, long + .165, 0), .016, M.leather.tinted(.45, .28, .20), 5)
    rock(at(0, long + .18, 0), .045, hilt)


def blades():
    """Six blades in a rack against the wall."""
    z = WALL + .20
    for s in (-1, 1):
        beam((s * .45, 0, z + .13), (s * .45, 1.06, z - .10), .07, .06, WOOD, sag=0)
        beam((s * .45, .035, z - .16), (s * .45, .035, z + .20), .07, .07, DARK, sag=0)
    beam((-.46, .10, z + .10), (.46, .10, z + .10), .16, .05, DARK, sag=0)
    beam((-.46, .68, z - .03), (.46, .68, z - .03), .05, .07, WOOD, sag=0)
    beam((-.46, 1.03, z - .11), (.46, 1.03, z - .11), .05, .06, WOOD, sag=0)
    for i, (long, hilt) in enumerate(((.92, M.brass), (.80, IRON), (.98, STEEL), (.72, M.brass), (.90, IRON), (.84, M.brass))):
        sword(-.36 + i * .145, .128, z + .15, long, 13.5, hilt)


def tongs_pair(x, h, z, s=1.0, jaw=0):
    """Hangs from a nail by its handles, jaws down."""
    for k in (-1, 1):
        tube([(x + k * .042 * s, h, z), (x + k * .052 * s, h - .30 * s, z), (x - k * .006, h - .42 * s, z + .006 * k), (x - k * (.055 + jaw * .012) * s, h - .50 * s, z), (x - k * .008, h - .60 * s, z)], .0165 * s, TOOL, 4)
    lathe([(.024, -.02), (.024, .02)], (x, h - .42 * s, z), EDGE, 6, 0, 90)


def tongs():
    """Tongs and a hammer on a board that fits between two posts of the wall."""
    z = WALL + .10
    for i in range(4):
        x = -.37 + i * .186
        box(x, 1.02, WALL, x + .182, 1.92, z - .02, oak(.70 - i % 2 * .07), 'h')
    beam((-.39, 1.80, z + .01), (.39, 1.80, z + .01), .05, .07, WOOD, sag=0)
    for x, s, jaw in ((-.235, 1.18, 0), (-.01, 1.02, 2)):
        rod((x, 1.815, z + .02), (x, 1.84, z + .085), .010, IRON, 4)
        tongs_pair(x, 1.80, z + .075, s, jaw)
    rod((.24, 1.24, z + .070), (.24, 1.80, z + .070), .022, DARK, 6)
    obox((.24, 1.83, z + .070), (.19, .085, .085), TOOL)
    obox((.33, 1.83, z + .070), (.02, .10, .10), EDGE)


def coal():
    """A bin of planks with its coal, a shovel in it."""
    z0, z1 = WALL + .03, .30
    for h, d in ((.10, 0), (.26, .01), (.42, -.01)):
        box(-.45, h - .075, z0, .45, h + .075, z0 + .04, DARK, 'x')
        for s in (-1, 1):
            box(s * .43 - .02, h - .075, z0 + .04, s * .43 + .02, h + .075, z1 - d, WOOD, 'z')
    for h in (.10,):
        box(-.45, h - .075, z1 - .05, .45, h + .095, z1 - .01, WOOD, 'x')
    for s in (-1, 1):
        beam((s * .45, 0, z1 - .02), (s * .45, .54, z1 - .02), .065, .065, DARK, sag=0)
        beam((s * .45, 0, z0 + .03), (s * .45, .60, z0 + .03), .065, .065, DARK, sag=0)
    black, grey = M.slate.tinted(.20, .19, .20), M.slate.tinted(.36, .34, .36)
    hill = lambda x, z: .16 + .30 * max(0, 1 - (x / .62) ** 2) * min(1, max(0, (.34 - z) / .62))
    n = 6
    v = [(-.41 + i * .82 / (n - 1), hill(-.41 + i * .82 / (n - 1), z0 + .04 + j * (z1 - z0 - .09) / (n - 1)) - .02, z0 + .04 + j * (z1 - z0 - .09) / (n - 1)) for j in range(n) for i in range(n)]
    add(v, [[j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1] for j in range(n - 1) for i in range(n - 1)],
        [(v[q][0] * 2, v[q][2] * 2) for j in range(n - 1) for i in range(n - 1) for q in (j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1)], solid(black))
    for i in range(19):
        x, z = R.uniform(-.36, .36), R.uniform(z0 + .10, z1 - .09)
        s = R.uniform(.09, .16)
        rock((x, hill(x, z) + s * .12, z), (s, s * .8, s), grey if i % 4 == 0 else black)
    for x, z, s in ((.18, .40, .08), (-.05, .37, .06), (.30, .43, .05)):
        rock((x, s * .3, z), s, black)
    rod((.10, .42, -.02), (.26, 1.02, .16), .017, TOP)
    rod((.20, 1.02, .16), (.32, 1.02, .16), .016, WOOD, 5)
    obox((.075, .36, -.045), (.17, .20, .02), STEEL, 0, -16, -14)


def horseshoes():
    """Shoes on a beam, between two posts of the wall."""
    z = WALL + .075
    beam((-.39, 1.90, z), (.39, 1.90, z), .12, .12, WOOD, sag=0)
    for i in range(3):
        x = -.25 + i * .25
        rod((x, 1.905, z + .05), (x, 1.92, z + .12), .012, IRON, 4)
        horseshoe(x, 1.79 - (.02 if i == 1 else 0), z + .070, (STEEL, TOOL, M.wax.tinted(*(np.float64(0.49), np.float64(0.36), np.float64(0.37))))[i], (1.45, 1.30, 1.42)[i], (i - 1) * .10)


# --- the store ---------------------------------------------------------------------------------------------------------------------

def counter_body(cells=1):
    """A counter in one piece, however many cells long (setkit/counter.py), the customers to the south."""
    whole.straight(-cells / 2 + .03, cells / 2 - .03, -.20, .20, .90, WOOD, DEEP, [TOP, oak(.80), oak(.87)], over=.07)


def aside(make, x):
    """What stands on one cell of it."""
    own = PARTS[core._now[-1]]
    n = len(own.v)
    make()
    for i in range(n, len(own.v)):
        own.v[i] = own.v[i] + (x, 0, 0)


def counter(cells=1, goods=None, scales=None):
    counter_body(cells)
    if goods is not None:
        aside(counter_goods, goods)
    if scales is not None:
        aside(counter_scales, scales)


def bar(cells):
    """The bar of an inn from the kit, as those of the taverns' sets."""
    a, b = -cells / 2 + .03, cells / 2 - .03
    whole.straight(a, b, -.30, .30, 1.03, WOOD, DEEP, [TOP, oak(.80), oak(.87)])
    beam((a + .06, .16, .44), (b - .06, .16, .44), .04, .04, M.brass, sag=0)
    for i in range(cells + 1):
        u = a + .12 + (b - a - .24) * i / cells
        beam((u, .16, .30), (u, .16, .44), .03, .03, M.brass, sag=0)


def counter_scales():
    """The cell with the brass scales, weights and the day's coins."""
    h = .97
    lathe([(.095, 0), (.085, .02), (.02, .035), (.014, .10), (.022, .14), (.012, .18), (.012, .40), (.024, .42), (.004, .455)], (0, h, 0), M.brass, 8)
    tilt = .025
    tube([(-.22, h + .37 + tilt, 0), (-.11, h + .395, 0), (0, h + .385, 0), (.11, h + .38, 0), (.22, h + .37 - tilt, 0)], .010, M.brass, 5)
    for x, d in ((-.22, tilt), (.22, -tilt)):
        low = h + .13 + d
        for a in (.5, 2.6, 4.7):
            rod((x, h + .37 + d, 0), (x + math.cos(a) * .085, low, math.sin(a) * .085), .0035, M.brass, 3)
        lathe([(.02, -.028), (.075, -.012), (.092, .004), (.080, .002), (.001, -.018)], (x, low, 0), M.brass.tinted(1.15, 1.05, .9), 9)
    lathe([(.030, 0), (.055, .025), (.05, .06), (.015, .085)], (-.22, h + .115 + tilt, 0), M.clay.tinted(1.15, .86, .45), 7)  # what is being weighed
    lathe([(.022, 0), (.022, .045), (.010, .052), (.012, .066)], (.22, h + .09, 0), M.brass, 6)
    for i, r in enumerate((.034, .028, .022)):
        lathe([(r, 0), (r, r * 1.8), (r * .4, r * 2), (r * .5, r * 2.6)], (.10 + i * .075, h, .135 + i * .015), M.brass.tinted(.85, .8, .75), 7)
    for x, z, n in ((-.12, .15, 4), (-.075, .17, 2), (-.16, .18, 1)):
        lathe([(.018, 0), (.018, .007 * n)], (x, h, z), M.brass.tinted(1.2, 1.0, .5), 7)


def parcel(x, h, z, w, high, d, turn, col=(1.0, .82, .58)):
    obox((x, h + high / 2, z), (w, high, d), linen(*col), turn)
    obox((x, h + high / 2, z), (w + .006, high + .006, .012), M.rope.tinted(.75, .5, .35), turn)
    obox((x, h + high / 2, z), (.012, high + .006, d + .006), M.rope.tinted(.75, .5, .35), turn)


def counter_goods():
    """The cell with the ledger, a jar of sweets and parcels tied up for somebody."""
    h = .97
    for s in (-1, 1):
        obox((-.18 + s * .088, h + .020, .03), (.172, .034, .235), paper(.95, .88, .70), 0, 0, -s * 5)
    obox((-.18, h + .006, .03), (.37, .010, .25), M.leather.tinted(.55, .22, .16))
    for k in range(4):
        obox((-.27, h + .047, -.03 + k * .035), (.11 - (k % 2) * .03, .002, .006), M.iron.tinted(.3, .28, .3), 0, 0, 5)
    lathe([(.030, 0), (.034, .03), (.018, .045)], (.04, h, -.10), M.glass.tinted(.12, .13, .20), 7)
    tube([(.04, h + .04, -.10), (.07, h + .15, -.13), (.105, h + .23, -.15)], (.004, .012, .003), linen(1.2, 1.15, 1.05), 4)
    jar(.17, h, -.12, .062, .15, M.wax.tinted(1.0, .32, .18), M.brass)
    parcel(.20, h, .06, .21, .10, .16, 12)
    parcel(.21, h + .10, .055, .14, .075, .12, -9, (.92, .70, .46))


def jar(x, h, z, r, high, filling, lid, seg=6):
    """A glass jar, filled: the filling fills what the glass would."""
    lathe([(r * .9, 0), (r, high * .12), (r, high * .72), (r * .72, high * .86)], (x, h, z), filling, seg, R.uniform(0, 50), cap=False)
    lathe([(r * .80, high * .84), (r * .74, high * 1.02)], (x, h, z), lid, seg)


def tin(x, h, z, r, high, col, seg=6):
    lathe([(r, 0), (r, high)], (x, h, z), M.wax.tinted(*col), seg)
    lathe([(r * 1.05, high * .86), (r * 1.0, high * 1.03)], (x, h, z), M.brass, seg)
    lathe([(r * 1.012, high * .25), (r * 1.012, high * .60)], (x, h, z), paper(.92, .82, .62), seg, cap=False)


def crock(x, h, z, r, high, col, cover=None):
    lathe([(r * .72, 0), (r, high * .35), (r * .95, high * .68), (r * .66, high * .86), (r * .74, high)], (x, h, z), M.wax.tinted(*(c * .8 for c in col)), 6)
    if cover:
        lathe([(r * .92, high * .84), (r * .70, high * 1.05)], (x, h, z), cloth(*cover), 6)


HIGH, BOARDS = 2.24, (.10, .56, .98, 1.38, 1.75)
Z = WALL + .20  # the middle of a shelf's boards


def carcass():
    for s in (-1, 1):
        box(s * .48 - .02, 0, WALL + .02, s * .48 + .02, HIGH - .06, WALL + .36, WOOD, 'h')
    for i in range(4):
        box(-.46 + i * .23, .04, WALL + .005, -.46 + i * .23 + .226, HIGH - .06, WALL + .03, DARK if i % 2 else oak(.28), 'h')
    for h in BOARDS:
        box(-.46, h - .035, WALL + .03, .46, h, WALL + .355, TOP, 'x')
    box(-.46, 0, WALL + .30, .46, .065, WALL + .33, DARK, 'x')
    box(-.52, HIGH - .06, WALL, .52, HIGH, WALL + .40, DARK, 'x')
    box(-.50, HIGH - .12, WALL + .345, .50, HIGH - .06, WALL + .375, WOOD, 'x')


def shelf_jars():
    carcass()
    fills = [(1.05, .55, .18), (.62, .72, .25), (.95, .85, .55), (.70, .20, .12), (.45, .28, .16), (1.1, .78, .25), (.35, .50, .32)]
    lids = [M.brass, WOOD, cloth(.75, .2, .16), cloth(.25, .38, .60)]
    for i in range(4):  # two rows on the top board
        jar(-.35 + i * .235, BOARDS[4], Z + .01, .072, .20 + (i % 2) * .05, M.wax.tinted(*fills[(i * 3) % 7]), lids[i % 4], 6)
    for i in range(6):
        jar(-.385 + i * .155, BOARDS[3], Z + .06, .060, .17 + (i * 5 % 3) * .025, M.wax.tinted(*fills[(i * 2 + 1) % 7]), lids[(i + 1) % 4], 6)
    for i in range(4):
        crock(-.345 + i * .23, BOARDS[2], Z + .03, .092, .23 + (i % 2) * .04, ((1.0, .62, .42), (.62, .72, .85), (1.1, .95, .75))[i % 3], ((.75, .2, .16), None, None, None)[i])
    for i in range(5):
        tin(-.37 + i * .185, BOARDS[1], Z + .04, .070, .17 + (i % 3) * .035, ((.60, .16, .12), (.16, .34, .30), (.75, .50, .15), (.20, .26, .46), (.45, .22, .12))[i])
    for x, r in ((-.27, .15), (.06, .13), (.31, .12)):
        crock(x, BOARDS[0], Z + .02, r, r * 2.3, (.85, .60, .42) if r != .13 else (.55, .62, .70))


def bolt(x, h, z, r, long, col):
    """A roll of cloth lying with its end to the room."""
    lathe([(r, 0), (r, long)], (x, h + r, z - long / 2), cloth(*col), 7, 0, 90, cap=True)
    lathe([(r * .30, 0), (r * .30, .012)], (x, h + r, z + long / 2 - .004), WOOD, 5, 0, 90)


def folded(x, h, z, w, n, cols):
    for i in range(n):
        obox((x + R.uniform(-.008, .008), h + .0275 + i * .055, z), (w, .050, .25), cloth(*cols[i % len(cols)]), R.uniform(-2, 2))


CLOTHS = [(.72, .18, .14), (.22, .36, .60), (.85, .62, .22), (.30, .46, .28), (.92, .84, .68), (.48, .24, .44), (.55, .34, .20)]


def shelf_cloth():
    carcass()
    for i in range(3):
        folded(-.31 + i * .31, BOARDS[4], Z + .03, .26, 5 - i % 2, CLOTHS[i * 2:] + CLOTHS[:2])
    for k, (h, n, r) in enumerate(((BOARDS[3], 5, .078), (BOARDS[2], 5, .080))):
        for i in range(n):
            bolt(-.37 + i * .185, h, Z + .03, r, .27, CLOTHS[(i * 3 + k * 2) % 7])
        for i in range(n - 1 - k):
            bolt(-.28 + i * .185 + k * .09, h + r * 1.62, Z + .03, r, .27, CLOTHS[(i * 2 + k + 1) % 7])
    for i in range(3):
        folded(-.31 + i * .31, BOARDS[1], Z + .03, .27, 4 + i % 2, CLOTHS[i + 2:] + CLOTHS[:i + 2])
    for x, r, col in ((-.24, .115, CLOTHS[4]), (.02, .115, CLOTHS[1]), (.28, .115, CLOTHS[0])):
        bolt(x, BOARDS[0], Z + .03, r, .28, col)


def coil(x, h, z, r, turns, flat_=True):
    """Rope laid in a ring; or hanging on a nail, its face to the room."""
    col = M.rope.tinted(1.0, .80, .55)
    k = .024
    for t in range(turns):
        rr = r - (t % 2) * .012
        ring = []
        for i in range(9):
            a = i / 8 * math.tau
            ring.append((x + math.cos(a) * rr, h + k + t * k * 1.7, z + math.sin(a) * rr) if flat_ else (x + math.cos(a) * rr * .82, h + math.sin(a) * rr * 1.15, z + k + t * k * 1.3))
        tube(ring, k, col, 3)


def lantern(x, h, z, s=1.0, lit=None):
    k = .062 * s
    for y in (0, .19 * s):
        obox((x, h + y + .010, z), (k * 2.3, .020, k * 2.3), IRON)
    lathe([(k * 1.25, 0), (.02 * s, .07 * s), (.010, .10 * s)], (x, h + .208 * s, z), IRON, 4, 45, smooth=False)
    obox((x, h + .105 * s, z), (k * 1.55, .17 * s, k * 1.55), glow('B', shown=PANE) if lit else M.wax.tinted(.34, .27, .15))
    for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        beam((x + a * k, h, z + b * k), (x + a * k, h + .20 * s, z + b * k), .014, .014, IRON)


def shelf_ropes():
    """Rope, lanterns, buckets, candles: what somebody takes on the road."""
    carcass()
    for x, t in ((-.30, 2), (.03, 2)):
        coil(x, BOARDS[4], Z + .01, .115, t)
    crock(.33, BOARDS[4], Z + .03, .09, .24, (.62, .72, .85), (.9, .8, .6))
    for x in (-.32, -.09):
        lantern(x, BOARDS[3], Z + .05, 1.1)
    for i in range(6):  # candles in bundles
        a = i / 6 * math.tau
        lathe([(.020, 0), (.020, .20)], (.16 + math.cos(a) * .030, BOARDS[3], Z + .05 + math.sin(a) * .030), M.wax, 4)
    for i in range(3):
        obox((.35, BOARDS[3] + .035 + i * .068, Z + .04), (.17 - i * .02, .062, .13), (M.wax.tinted(.95, .85, .55), M.wax.tinted(.60, .78, .62), M.wax.tinted(1.0, .72, .62))[i], (4, -7, 10)[i])
    for x, col in ((-.28, WOOD), (.05, DARK)):  # buckets
        lathe([(.095, 0), (.125, .22), (.112, .22), (.09, .06), (.001, .06)], (x, BOARDS[2], Z + .02), col, 8)
        lathe([(.114, .10), (.118, .135)], (x, BOARDS[2], Z + .02), IRON, 8, cap=False)
    for i in range(1):
        tin(.31, BOARDS[2], Z + .02, .070, .15 + i * .02, ((.60, .16, .12), (.75, .50, .15), (.16, .34, .30))[i], 6)
    coil(-.29, BOARDS[1], Z + .01, .125, 2)
    for i in range(3):
        obox((.04 + i * .012, BOARDS[1] + .03 + i * .055, Z + .02), (.24, .05, .22), M.leather.tinted(*((.75, .45, .28), (.50, .30, .2), (.62, .5, .36))[i]), i * 5 - 4)
    crock(.33, BOARDS[1], Z + .02, .10, .25, (.85, .60, .42))
    for x, r in ((-.25, .15), (.12, .13)):
        lathe([(r * .85, 0), (r, .10), (r * .88, .25), (r * .42, .33), (r * .56, .38)], (x, BOARDS[0], Z + .02), linen(.95, .80, .58), 8, squash=.85)
        lathe([(r * .45, .315), (r * .45, .345)], (x, BOARDS[0], Z + .02), M.rope.tinted(.7, .5, .35), 8, squash=.85, cap=False)
    box(.28, BOARDS[0], Z - .07, .44, BOARDS[0] + .22, Z + .11, WOOD, 'x')


def front(x, h, z, w, t, d, mat):
    """The front of a drawer: a box without its back."""
    a, b, c, e = x - w / 2, x + w / 2, h - t / 2, h + t / 2
    i, z1 = .010, z + d
    f = [(a + i, c + i, z1), (b - i, c + i, z1), (b - i, e - i, z1), (a + i, e - i, z1)]
    k = [(a, c, z), (b, c, z), (b, e, z), (a, e, z)]
    flat(f, mat)
    for n in range(4):
        m = (n + 1) % 4
        flat([k[n], k[m], f[m], f[n]], mat)


def seeds():
    """The seed drawers: twenty of them, a few open. Here the hero buys seeds."""
    d0, d1, high = WALL + .02, WALL + .40, 1.24
    box(-.48, .08, d0, .48, high, d1 - .03, oak(.18), 'h')
    for i in range(4):  # planks behind: it also stands with its back to the room
        box(-.48 + i * .24, .08, d0 - .015, -.48 + i * .24 + .236, high, d0, oak(.40 - i % 2 * .05), 'h')
    box(-.50, 0, d0, .50, .09, d1, DARK, 'x')
    box(-.52, high, WALL, .52, high + .05, d1 + .03, TOP, 'x')
    for s in (-1, 1):
        box(s * .485 - .015, .08, d0, s * .485 + .015, high, d1 - .005, WOOD, 'h')
    seedcols = [(1.1, .85, .35), (.55, .32, .18), (.45, .62, .25), (1.1, 1.0, .75), (.75, .25, .15)]
    wide, tall = .234, .222
    out = {(1, 2): .13, (3, 1): .09, (0, 3): .05, (2, 0): .11}
    for r in range(5):
        for c in range(4):
            x, h, o = -.351 + c * wide, .205 + r * tall, out.get((c, r), 0)
            tone = (1.0, .92, 1.07, .97)[(r * 3 + c) % 4]
            front(x, h, d1 - .035 + o, wide - .022, tall - .022, .030, oak(.58 * tone))
            if o:
                for s in (-1, 1):
                    box(x + s * .095 - .006, h - .09, d1 - .03, x + s * .095 + .006, h + .055, d1 - .03 + o, WOOD, 'z')
                q = [(x - .09, h + .035, d1 - .03 + o), (x + .09, h + .035, d1 - .03 + o), (x + .09, h + .05, d1 - .035), (x - .09, h + .05, d1 - .035)]
                flat(q, M.gravel.tinted(*seedcols[(r + c * 2) % 5]))
            z = d1 - .004 + o
            flat([(x - .055, h + .022, z), (x + .055, h + .022, z), (x + .055, h + .068, z), (x - .055, h + .068, z)], paper(.95, .86, .66))
            lathe([(.018, 0), (.002, .024)], (x, h - .030, z), M.brass, 4, 0, 90, cap=False)
    h = high + .05
    for i, x in enumerate((-.34, -.08)):  # pots with something already growing
        lathe([(.055, 0), (.075, .10), (.084, .10), (.080, .13), (.064, .13)], (x, h, WALL + .20), M.clay.tinted(.95, .55, .38), 7, cap=False)
        lathe([(.068, .115), (.001, .122)], (x, h, WALL + .20), M.dirt.tinted(.6, .5, .42), 7)
        for k in range(5):
            a = k * 1.26 + i
            r, up = .07 + (k % 2) * .02, .17 + (k * 3 % 4) * .035 + i * .015
            p = (x + math.cos(a) * r, h + up, WALL + .20 + math.sin(a) * r)
            side = (-math.sin(a) * .026, 0, math.cos(a) * .026)
            m = (x + math.cos(a) * r * .55, h + up * .92, WALL + .20 + math.sin(a) * r * .55)
            flat([(x, h + .11, WALL + .20), (m[0] - side[0], m[1], m[2] - side[2]), p, (m[0] + side[0], m[1], m[2] + side[2])], M.leaves.tinted(.75, 1.05, .45))
    lathe([(.09, 0), (.118, .09), (.108, .17), (.092, .17)], (.28, h, WALL + .20), linen(.95, .78, .52), 8, cap=False)
    lathe([(.096, .155), (.050, .185), (.001, .195)], (.28, h, WALL + .20), M.gravel.tinted(1.1, .85, .40), 8)


def ladder():
    """Leans on a rail that runs along the shelves: one cell of the rail with the ladder on it."""
    ladder_rail()
    foot, head, w = (.16, 0, .46), (.16, 2.16, -.05), .17
    at = lambda t, x: (foot[0] + x, foot[1] + (head[1] - foot[1]) * t, foot[2] + (head[2] - foot[2]) * t)
    for s in (-1, 1):
        beam(at(0.02, s * w), at(1.0, s * w), .035, .065, TOP, sag=0)
        tube([at(.985, s * w), (foot[0] + s * w, 2.20, -.075), (foot[0] + s * w, 2.185, -.115), (foot[0] + s * w, 2.13, -.115)], .011, IRON, 4)
        lathe([(.040, -.012), (.040, .012)], (foot[0] + s * w, .040, foot[2]), IRON, 9, 0, 0, 90)
    for i in range(7):
        t = .115 + i * .128
        beam(at(t, -w), at(t, w), .075, .024, WOOD, sag=0, up=(0, 1, 0))


def ladder_rail():
    rod((-.5, 2.13, -.10), (.5, 2.13, -.10), .014, M.brass, 6)
    rod((-.36, 2.13, -.10), (-.36, 2.13, -.16), .011, M.brass, 5)


def lamp():
    """Hangs over the counter from the ceiling: an oil lamp under a dark enamel shade, white inside."""
    h, seg = 1.66, 14
    lathe([(.050, .0), (.080, .03), (.066, .070), (.030, .085)], (0, h, 0), M.brass, 9)
    lathe([(.040, .075), (.075, .125), (.068, .19), (.030, .24)], (0, h, 0), glow('B', level=1.6), 8)
    lathe([(.245, .190), (.240, .205), (.150, .285), (.060, .335), (.030, .345), (.030, .375)], (0, h, 0), M.wax.tinted(.060, .125, .100), seg)
    lathe([(.140, .282), (.236, .196)][::-1], (0, h - .003, 0), M.wax.tinted(1.0, .86, .62), seg, cap=False)
    lathe([(.252, .180), (.252, .200)], (0, h, 0), glow('B', level=.45), seg, cap=False)
    for a in (.5, 2.6, 4.7):
        rod((math.cos(a) * .074, h + .03, math.sin(a) * .074), (math.cos(a) * .20, h + .22, math.sin(a) * .20), .007, IRON, 3)
    for i in range(6):
        obox((0, h + .40 + i * .058, 0), (.024, .060, .007), IRON, 90 * (i % 2))
    lathe([(.07, 0), (.045, .03)], (0, 2.37, 0), IRON, 7)


GOODS = {'jars': shelf_jars, 'cloth': shelf_cloth, 'ropes': shelf_ropes}
MADE = {'forge': forge, 'smelter': smelter, 'anvil': anvil, 'bellows': bellows, 'quench': quench, 'blades': blades, 'tongs': tongs, 'coal': coal, 'horseshoes': horseshoes,
        'counter': counter, 'counter_2': lambda: counter(2, -.5, .5), 'goods_2': lambda: counter(2, -.5), **{'bar_%d' % n: (lambda n=n: bar(n)) for n in (1, 2, 3, 4)}, 'shelf_jars': shelf_jars, 'shelf_cloth': shelf_cloth, 'shelf_ropes': shelf_ropes,
        'seeds': seeds, 'ladder': ladder, 'ladder_rail': ladder_rail, 'lamp': lamp}
OWNERS = ('forge', 'smelter')
WALLS = ('blades', 'tongs', 'horseshoes', 'shelf_jars', 'shelf_cloth', 'shelf_ropes', 'seeds', 'coal')  # their back is on the wall behind the cell
MORE = {  # what the game adds
    'forge': {'fx': [['flame', .05, .60, .10, .34], ['sparks', .05, .80, .40, .7]], 'lamp': ['A', 0, 1.0, .75, 4.2]},
    'smelter': {'fx': [['sparks', -.05, 1.55, -.03, .6]], 'lamp': ['A', 0, 1.25, .7, 3.4]},
    'quench': {'fx': [['steam', -.2, .42, 0, .55]]},
    'lamp': {'lamp': ['B', 0, 1.70, 0, 6.5], 'hangs': True},
    'ladder_rail': {'run': True},
}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    about = {}
    for i, make in MADE.items():
        R.seed(i)
        with part('in_' + i):
            make()
    for name, p in list(PARTS.items()):
        o = build(p)
        if o is None:
            continue
        i = name[3:-2] if name.endswith('_m') and name[3:-2] in OWNERS else name[3:]
        mesh = 'sn_' + i + ('_m' if i in OWNERS else '')
        o.users_collection[0].name = 'piece_' + mesh
        if i in OWNERS:
            for m in o.data.materials:
                m['shade'] = .3
        lo, hi = ([f(v[k] for v in o.bound_box) for k in (0, 2, 1)] for f in (min, max))
        tris = sum(len(q.vertices) - 2 for q in o.data.polygons)
        about[i] = {'mesh': mesh, 'size': [round(b - a, 2) for a, b in zip(lo, hi)], 'triangles': tris, 'array': 'models_in' if i in OWNERS else 'library', 'wall': i in WALLS, **MORE.get(i, {})}
        limit = 1800 if i in OWNERS else 1500 if i.startswith('shelf') else 2600 if i.startswith(('counter_', 'goods_', 'bar_')) else 900
        print('%-15s %5d of %4d  %s%s' % (i, tris, limit, about[i]['size'], '   TOO MANY' if tris > limit else ''), flush=True)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'stations.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(about[k])) for k in MADE if k in about) + '\n}\n')
    out = os.path.join(BUILD, 'pieces', 'stations.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('STATIONS OK', len(about), flush=True)


main()
