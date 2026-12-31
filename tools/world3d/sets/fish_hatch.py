"""The fishmonger: grey-blue boards on a stone foot, a hatch open to the street with fish on ice under a sail cloth; a boat and nets in the corner beside it.

      0 1 2 3 4 5 6 7 8 9 0
  0   s s r . # t t . F F #     s salt barrels  r ropes  t tubs of live fish  F fish on ice
  1   . . . . # . . . . . #
  2   n . . . # f . . . . #     n nets   f fish hung to smoke
  3   . . . . . . . . . . #
  4   k k . b # w C C C . #     C counter
  5   # # # # # . . . . . #
  6    boat   # b . . . . #
  7           # b . I I I .     I the ice table behind the hatch
  8           # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 9
OAK = M.oak.tinted(.86, .72, .58)
BLUE = M.planks_old.tinted(.66, .86, 1.04)


def fish(x, h, z, long=.42, turn=0.0, hang=False, tint=(.92, .98, 1.05)):
    """A fish: round body, a tail. hang: head down from (x, h, z)."""
    m, n = M.iron.tinted(*[v * 2.1 for v in tint]), 6
    a = math.radians(turn)
    at = (lambda u: (x, h - u, z)) if hang else (lambda u: (x + (u - long / 2) * math.cos(a), h, z - (u - long / 2) * math.sin(a)))
    for u0, u1, r in ((0, .22, .5), (.22, .55, 1.0), (.55, .82, .62)):
        tube([at(u0 * long), at((u0 + u1) / 2 * long), at(u1 * long)], long * .13 * r, m, n)
    p, q = at(.80 * long), at(long)
    d = (0, 0, long * .13) if hang else (long * .13 * math.sin(a), 0, long * .13 * math.cos(a))
    flat([p, tuple(v + w for v, w in zip(q, d)), tuple(v - w for v, w in zip(q, d))], m), flat([p, tuple(v - w for v, w in zip(q, d)), tuple(v + w for v, w in zip(q, d))], m)


def smoke_rail(x, z0, z1, h=2.02):
    beam((x, h, z0), (x, h, z1), .05, .06, M.iron, sag=0)
    n = round((z1 - z0) / .19)
    for i in range(n + 1):
        fish(x + .02, h - .02, z0 + (z1 - z0) * i / n, R.uniform(.38, .50), hang=True, tint=R.choice(((1.0, .72, .42), (.92, .62, .36), (1.05, .82, .52))))


def tub(S, cell, x, z, n=5):
    own(S, 'fine_tub', x, z, tag='fish_tub', scale=1.25)
    with part('in_props'):
        lathe([(0, 0), (.33, 0), (.33, .01), (0, .01)], (x, .30, z), M.glass.tinted(.45, .75, .85), 10)
        for i in range(n):
            fish(x + R.uniform(-.16, .16), .325, z + R.uniform(-.14, .14), .30, R.uniform(0, 360))


GUTS, BLOOD, WET = M.cloth.tinted(1.15, .42, .40), M.glass.tinted(.42, .08, .06), M.glass.tinted(.24, .165, .205)


def splash(x, z, r, mat=WET, h=.022, seed=0):
    """A puddle of standing water: dark and smooth as glass, three blots run into one, no rim round it (that looked like a rug, the owner, 30 December).
    What makes it wet is what it mirrors: the lamp, as bars of warm light broken by ripples below one another, and the pale wall along its far side.
    The game draws glass that lies flat as wet ground (set_lit.gdshader, puddle)."""
    n = 40
    lob = [(0, 0, 1.0)] + [(.72 * math.cos(seed * 2.1 + j * 2.5), .72 * math.sin(seed * 2.1 + j * 2.5), .60 - .12 * j) for j in range(2)]
    def rim(a):                                                              # the outline in the direction a: as far as the farthest of the three blots
        best = 0
        for u, v, q in lob:
            b = u * math.cos(a) + v * math.sin(a)
            t = b * b - (u * u + v * v - q * q)
            best = max(best, b + math.sqrt(t)) if t > 0 else best
        return r * .82 * best * (1 + .04 * math.sin(5 * a + seed))
    at = lambda a, k, y: (x + k * rim(a) * math.cos(a), y, z - k * rim(a) * math.sin(a))
    flat([at(math.tau * i / n, 1.0, h) for i in range(n)], mat)
    if r < .16 or mat is not WET or h > .3:
        return
    c, pale = math.sqrt(.5), M.glass.tinted(1.05, .72, .86)
    def bar(u, v, half, thick, m):                                           # u to the right, v towards the viewer, as the picture shows them; pointed at both ends
        p = [(u - half, v), (u - half * .4, v + thick), (u + half * .5, v + thick * .8), (u + half, v), (u + half * .4, v - thick), (u - half * .5, v - thick * .8)]
        flat([(x + r * (a + b) * c, h + .004, z + r * (b - a) * c) for a, b in p], m)
    for u, v, half in ((-.12, -.62, .34), (.10, -.50, .22), (.34, .42, .16), (-.36, .30, .13)):
        bar(u, v, half, .028, pale)
    if r > .3:
        for i, half in enumerate((.09, .20, .25, .19, .11, .05)):
            bar(.02 + .03 * (-1) ** i, -.34 + i * .125, half, .020, glow('B', level=.22, tint=(1.0, .82, .55)))


def guts(x, h, z, s=1.0, turn=0):
    """What comes out of a fish: a few coils in a wet blot."""
    a0 = math.radians(turn)
    splash(x, z, .13 * s, BLOOD, h + .004, turn)
    for j, (r, m) in enumerate(((.075, GUTS), (.045, GUTS.tinted(.85, .75, 1.1)), (.06, GUTS.tinted(1.05, 1.35, 1.1)))):
        tube([(x + s * (r * math.cos(a0 + i * 1.1 + j) + .02 * j - .03), h + s * (.018 + .012 * j), z + s * (r * .8 * math.sin(a0 + i * 1.1 + j))) for i in range(7)], .015 * s, m, 5)


def cleaning(S):
    """Where the fish is gutted, under the smoked ones: a wet board with a splash back, knives, guts, a bucket of waste, water all over the floor."""
    x0, x1, z0, z1, top = 7.98, 9.62, .42, 1.26, .86
    wood, wet = M.oak.tinted(.80, .66, .52), M.oak.tinted(.58, .50, .44)
    for x in (x0 + .08, x1 - .08):
        for z in (z0 + .07, z1 - .07):
            beam((x, 0, z), (x, top - .06, z), .11, .11, wood, sag=0)
        beam((x, .24, z0 + .07), (x, .24, z1 - .07), .07, .08, wood, sag=0)
    for i in range(4):                                                                    # boards along the table, dark with water
        v = z0 + (z1 - z0) * (i + .5) / 4
        beam((x0, top - .03, v), (x1, top - .03, v), (z1 - z0) / 4 - .012, .07, wet.tinted(*((1, 1, 1), (1.12, 1.08, 1.0), (.92, .95, 1.0), (1.05, 1.0, .95))[i]), sag=0, up=(0, 1, 0))
    for i in range(2):                                                                    # the splash back
        beam((x0, top + .10 + i * .19, z0 + .03), (x1, top + .10 + i * .19, z0 + .03), .05, .18, wood.tinted(1.0 - .1 * i, 1.0 - .1 * i, 1.0 - .1 * i), sag=0)
    beam((x0, top + .025, z1 - .02), (x1, top + .025, z1 - .02), .04, .05, wood, sag=0)       # a lip in front
    S.piece('table', (8, 0), (2, 1), 'S')
    b = top + .012
    obox((8.78, b + .02, .84), (.70, .04, .48), M.oak.tinted(1.35, 1.12, .84), 3)          # the cutting board
    splash(8.80, .86, .20, BLOOD, b + .046, 1.3), splash(9.30, .95, .14, BLOOD, b, 2.4)
    fish(8.70, b + .10, .80, .60, 8), guts(8.98, b + .045, .98, 1.1, 40)                    # one is open, its inside beside it
    fish(8.22, b + .06, .74, .46, 82), fish(8.34, b + .06, .76, .44, 100, tint=(.92, .98, 1.05)), fish(8.27, b + .13, .74, .42, 92)
    guts(9.28, b, 1.04, .9, 160), guts(8.42, b, 1.10, .7, 220)
    for x, a in ((9.38, 10), (9.50, 60), (9.44, 150)):                                      # heads, cut off
        q = math.radians(a)
        lathe([(0, 0), (.045, .01), (.052, .045), (.03, .085), (0, .10)], (x, b + .01, .70 + .07 * math.sin(q)), M.iron.tinted(1.9, 2.0, 2.1), 7, squash=.7)
    for x, z, l, a in ((9.18, .70, .30, 78), (8.52, 1.08, .24, 10)):                         # two knives
        t = math.radians(a)
        obox((x, b + .018 + (.034 if x < 9.1 else 0), z), (l * .62, .010, .045), M.iron.tinted(2.2, 2.2, 2.3), a), obox((x + l * .48 * math.cos(t), b + .022 + (.034 if x < 9.1 else 0), z - l * .48 * math.sin(t)), (l * .42, .028, .034), M.oak.tinted(.5, .36, .28), a)
    own(S, 'fine_bucket', 8.35, 1.60, plan=False), own(S, 'fine_bucket', 9.38, 1.66, plan=False)
    lathe([(0, 0), (.125, 0)], (8.35, .40, 1.60), BLOOD, 10), guts(8.35, .40, 1.60, .85, 20), guts(8.38, .43, 1.56, .6, 200)       # the waste
    lathe([(0, 0), (.125, 0)], (9.38, .40, 1.66), WET, 10)                                # water to rinse with
    for x, z, r, m, s in ((8.90, 2.10, .52, WET, .3), (7.35, 1.98, .40, WET, 2.9), (9.92, 2.62, .19, WET, 4.1), (8.72, 1.74, .15, BLOOD, 5.0), (8.02, 2.92, .17, WET, .9), (7.95, 6.30, .42, WET, 2.2), (6.05, 1.75, .18, WET, 4.4)):
        splash(x, z, r, m, .020 + (.004 if m is BLOOD else 0), s)
    guts(8.92, .026, 1.80, .8, 75), guts(8.02, .026, 1.95, .6, 10)


def shop(S, g):
    with part('in_furniture'):
        tub(S, (6, 0), 6.30, .92), tub(S, (7, 0), 7.28, .90)
        own(S, 'home_fish_table', 5.20, 1.55, 'E', scale=1.0)
        own(S, 'sn_counter_2', 7.55, 4.35, tint=(.9, 1.0, 1.05)), S.floors[0]['furniture'][-1].update(staff=[7, 3])
        own(S, 'sn_counter', 6.02, 4.35, plan=False), S.piece('counter', (5, 4), (1, 1), 'S')
        own(S, 'home_fish_table', 8.55, 7.35, 'S', scale=(1.35, 1.0, 1.10))
        f.barrel(S, (4, 6), at=(4.72, 6.30)), f.barrel(S, at=(4.70, 6.98), s=.95, plan=False), f.barrel(S, at=(4.72, 6.62), h=.84, s=.82, plan=False)
        tub(S, (9, 6), 10.25, 6.45), f.barrel(S, at=(10.32, 7.35), s=.98, plan=False)
        f.crate(S, (9, 2), at=(10.32, 2.98), s=.62, turn=5)
        cleaning(S)
    with part('in_props'):
        beam((6.92, 2.12, F + .14), (10.35, 2.12, F + .14), .05, .06, M.iron, sag=0)
        for i in range(15):
            fish(7.02 + i * .235, 2.09, F + .16, R.uniform(.38, .52), hang=True, tint=R.choice(((1.0, .72, .42), (.92, .98, 1.05), (1.05, .82, .52))))
        o.wall_lamp(S, 'z', F, 5.95, 2.0, 30), o.wall_lamp(S, 'x', 4.30, 7.6, 1.95, 28), o.wall_lamp(S, 'x', 4.72, 1.2, 1.95, 26)
        c.lantern(S, 7.6, 2.05, 4.4, 300, 1.2, group='A', hang=.55)
        place('coins', 6.9, 1.02, 4.4, 0)


def store(S, g):
    with part('in_furniture'):
        f.barrel(S, (0, 0), at=(.75, .80)), S.north is not None or (f.barrel(S, at=(1.40, .78), s=.94, plan=False), f.barrel(S, at=(1.1, .80), h=.84, s=.85, plan=False))
        own(S, 'sn_shelf_ropes', 2.60, .80, wear=OAK), own(S, 'home_barrel_grain', 3.42, .72, scale=1.1)
        bring('out_net_pile', 1.02, 0, 2.55, 70, .92), S.piece('nets', (0, 2), (1, 1), 'E')
        own(S, 'fine_crates', 1.32, 4.95, 'N', scale=.95), f.chest(S, (3, 4), 'W', 0, 0, (.25, .0))
    with part('in_props'):
        smoke_rail(F + .16, 2.0, 4.3)
        o.wall_lamp(S, 'x', F, 1.35, 1.95, 28)
        bring('out_rope_bundle', 2.55, 0, 4.95, 30, .8)


def outside_(S, g):
    TR = building('trader_yard')
    TR.awning(6.85, 10.35, D + .02, D + 1.35, 2.62, 2.12, (.36, .52, .66))
    with part('base'):
        flat([(-.05, -.08, 9.2), (3.95, -.08, 9.2), (3.95, -.08, 6.05), (-.05, -.08, 6.05)], M.pebbles.tinted(.86, .80, .70))
    with part('front_wall'):
        place('row_boat', 1.95, -.08, 7.55, 14, scale=1.0)
        f.barrel(S, at=(3.55, 6.52), plan=False, h=-.06), f.crate(S, at=(3.5, 8.55), s=.62, turn=10, plan=False, h=-.06)
        beam((6.8, .98, D + .06), (10.4, .98, D + .06), .34, .08, OAK, sag=0)                     # the hatch's sill, fish laid out on it
        for i in range(9):
            fish(7.05 + i * .39, 1.07, D + .08, .40, 78 + R.uniform(-10, 10))
        f.barrel(S, at=(10.75, D + .45), s=.9, plan=False, h=-.06), f.crate(S, at=(6.35, D + .45), s=.56, turn=8, plan=False, h=-.06)
    greens((W + .28, 1.6), (W + .28, 6.6), (.1, 6.2))
    sign(S, 'fishmonger', 6.35, D, .60)


def make(plan, preview):
    S = Set('fish_hatch', W, D, 1, seed=57, storey=2.6, height=7.0, types=['fishmonger'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [7.6, 1.9, 4.4], [6.2, .8, 4.6]
    g = House(S, W, D, north=1.5, ZB=6, wing=(4, 11), roof='shingle', tint=(.78, .80, .82), wall='board', wood=BLUE, gable='boards', pitch=.98, door=(5.5, 'wing'), shutter=(.90, .88, .80))
    g.wall('x', 4, 0, 5, 3, look='panel', tint=(.94, 1.0, 1.0))
    S.room('storeroom', (1, 1, 3, 4)), S.room('fish_stall', (5, 1, 9, 7), public=True)
    g.floor('flags', F, F, W - F, 5.72, (.72, .74, .74)), g.floor('flags', 4.3, 5.72, W - F, D - F, (.72, .74, .74))
    g.inside(tint=(.94, 1.0, 1.0))
    shop(S, g), store(S, g)
    g.light((7.6, 6.6, 150), (7.4, 1.6, 110), (2.4, 2.8, 130))
    g.front(windows=(('x', W, 3.0, 1.1, .8, .1), ('x', W, 7.3, 1.0, .9, .1), ('z', 6, 2.0, 1.1, .7, .2)), door_wood=(.50, .66, .74), open_=(('z', D, 6.8, 10.4, .96, 2.24),))
    outside_(S, g)
    g.roofs(win=(1.1, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
