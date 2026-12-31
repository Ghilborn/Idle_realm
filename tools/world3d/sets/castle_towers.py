"""The gatehouse castle, the second shape (the owner, 29 December 2026: "Otherwise it looks good. Show me more varieties").

A wide house with a square tower at either front corner; the gate house stands out from the middle, a paved court with trees on both sides of it.
The rooms are castle_stepped's, with a small guard room beside the armoury and the ruler's own sitting room new. 366 cells in 26 x 18.

      0     6       14    20   25
  0   +stair+ THRONE +council+gold+      stair hall, throne hall, council room, treasury
  5   +-----+   |    +------+-----+
      |kitch|   |    |armou.|guard|      kitchen, armoury, guard room
 11   +-----+--arch--+------+-----+
            | gate   |                   gate hall
 17         +--door--+
Upstairs: library, dining hall, study, chapel; the heir's room, the ruler's bedchamber, dressing room with a bath, sitting room.
"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k  # noqa: E402
from setkit.bring import bring  # noqa: E402
import numpy as np  # noqa: E402
f, c, o = furniture, clutter, outside


def rooms_of(name):
    """The rooms of a finished castle, without building it."""
    m = types.ModuleType(name)
    m.__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + '.py')
    s = open(m.__file__, encoding='utf-8').read()
    assert s.count('\nrun(make)') == 1
    exec(compile(s.replace('\nrun(make)', '\n'), m.__file__, 'exec'), m.__dict__)
    return m


A = rooms_of('castle_stepped')
W, D, H, F, HI, MX, U, FL = 26, 18, A.H, A.F, A.HI, A.MX, A.U, A.FL
A1, A2, A3, B1, B2, B3 = A.A1, A.A2, A.A3, A.B1, A.B2, A.B3
OUT, fill, put_, own = A.OUT, A.fill, A.put_, A.own
k.LARGER = 1.2
A.models_.LESS.update(lantern_wall=.13, bookshelf=.36, home_dining_table=.5, home_desk=.42, home_wardrobe=.55, bed=.47, chair=.4, home_potted_tree=.27, brazier=.5, home_armchair=.45, tapestry=.5, home_clothes_table=.7, home_four_poster=.65, home_stove=.5, fireplace=.55,
                      platter_pig=.4, plate_chicken=.32, home_wine_rack=.32, floor_light=.46, goblet=.21, home_altar=.58, home_globe=.55, flowers=.45, home_lectern=.68, home_hutch=.56, home_nightstand=.5, home_dress_form=.5, chest=.54)  # (the widest: most rooms; small things on tables and in corners upstairs)
SIDE, HALL, TOWER, GATE = 6.05, 6.75, 7.5, 3.42
LIME = {'kitchen': (1.0, .92, .80), 'blue': (.80, .92, 1.0), 'warm': (1.0, .80, .66), 'green': (.86, .98, .92), 'rose': (1.0, .84, .82)}


def ground(S):
    pale, slate_, warm = M.mortar.tinted(.86, .80, .72), M.mortar.tinted(.50, .47, .45), M.mortar.tinted(.72, .62, .52)
    with part('in_floor'):
        for i in range(8):
            for j in range(18):
                x0, z0 = A1 - .02 + i * .985, F + j * .985
                x1, z1 = min(x0 + .985, 14.5 if z0 < 11.4 else 14.72), min(z0 + .985, D - F)
                if x1 - x0 > .1 and z1 - z0 > .1:
                    m = pale if (i + j) % 2 else slate_
                    stones((x0, -.03, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, m.tinted(*(v * R.uniform(.92, 1.07) for v in m.tint)), (3, 3), .03, .018, back=False, skew=.01)
        flat([(A1 - .3, -.02, D - .1), (15 - F, -.02, D - .1), (15 - F, -.02, F), (A1 - .3, -.02, F)], k.DARK)
        flags(MX - .55, D - F - .02, MX + .55, D + .02, .012, pale, (.6, .4))
        planks(F, F, 6.5, 5.5, 0, M.oak.tinted(.58, .46, .37), .30)
        flags(F, B1 - .2, 6.5, 12 - F, 0, warm, (.66, .52))
        planks(A2 - .2, F, 20.5, 6.5, 0, M.oak.tinted(.62, .47, .36), .22, along='z')                 # council
        flags(A3 - .2, F, W - F, 6.5, 0, slate_.tinted(.56, .50, .44), (.50, .50))                   # treasury
        flags(A2 - .2, 6.1, 20.5, 12 - F, 0, slate_.tinted(.62, .58, .54), (.74, .58))               # armoury
        flags(A3 - .2, 6.1, W - F, 12 - F, 0, slate_.tinted(.60, .55, .50), (.74, .58))              # guards
    with part('in_walls'):
        k.room_walls([
            dict(cells=(1, 1, 5, 4), look='panel', east=True), dict(cells=(1, 6, 5, 10), look='plaster', tint=LIME['kitchen'], south=False),
            dict(cells=(7, 1, 13, 4), west=3.0), dict(cells=(15, 1, 19, 5), look='panel', west=3.0), dict(cells=(21, 1, 24, 5), west=3.0, east=False),
            dict(cells=(15, 7, 19, 10), west=8.0, south=False), dict(cells=(21, 7, 24, 10), west=8.0, north_at=.70, south=False, east=False)], 0, H, HI, W)
        k.wall('x', A1, 5.46, 11.46, 0, HI, gaps=((8.0, 8.96, 2.08),))                            # the hall is one room: its west wall goes on
        k.doorway('x', A1, 8.0, 8.96, 2.08)
        k.wall('x', A1, B3, D, 0, HI, thick=.70)
        k.wall('z', B3, 6.02, A2 - .26, 0, HI + .75, gaps=((MX - 1.35, MX + 1.35, 3.0),))
        k.great_arch(B3, MX)
    f.plank_door(S, A3 - .06, 3.06, 3.90, high=2.0, part_name='in_store_door')


def guards(S):
    """A small guard room beside the armoury: x 21 to 24, z 1 to 4."""
    with part('in_furniture'):
        for x, cell, t in ((22.05, (21, 1), (.80, .42, .36)), (24.65, (24, 1), (.55, .60, .75))):
            place('bed', x, 0, 1.45, 'S', t, np.array((.80, .92, 1.0)))
            S.piece('bed', cell, (1, 1), 'S', 'bed', at=(x, 1.45))
        bring('sn_blades', 23.35, 0, .68, 0, 1.0)
        S.piece('weapon_rack', (23, 0))
        f.round_table(S, (23, 3), kind='table_gambling', off=(.05, .25), out=.88, scale=.86)
        put_(S, 'home_stove', 21.35, 4.75, 'E', (21, 4), scale=.85)
        f.barrel(S, (24, 4), at=(25.2, 5.1))
    with part('in_props'):
        place('shield_swords', 23.35, 1.95, F + .07, 'S', scale=1.0)
        place('home_coat_hooks', 22.05, 1.55, F + .10, 'S', scale=.8)
        o.wall_lamp(S, 'z', F, 24.55, 1.85, 28)
        o.wall_lamp(S, 'x', A3 + .03, 3.9, 1.75, 26)
        lamp('A', (21.75, .5, 4.75), 30, WARM, .15)
        for i, a in enumerate((.6, 2.6, 4.4)):
            place(('mug_full', 'dice', 'mug_empty')[i], 23.55 + math.cos(a) * .32, .80, 3.75 + math.sin(a) * .32, a * 50)
        fill(23.3, 2.3, 3.0, 150)


def sitting(S):
    """The ruler's own room behind the dressing room, upstairs in the east tower: x 21 to 24, z 7 to 10."""
    with part('up_in_furniture'):
        place('fireplace', 23.45, FL, 7.30, 'S', scale=.98)
        S.piece('fireplace', (22, 7), (2, 1), floor=1)
        for x, turn, cell in ((22.45, 150, (22, 9)), (24.55, 215, (24, 9))):
            place('home_armchair', x, FL, 9.30, turn, (1.2, .55, .45))
            S.piece('armchair', cell, (1, 1), 'N', 'seat', floor=1, at=(x, 9.30))
        own(S, 'bookshelf', 25.15, 7.14, 'S', (24, 7), scale=.9)
        own(S, 'home_nightstand', 21.55, 7.12, 'S', (21, 7))
        own(S, 'home_sideboard', 21.12, 10.55, 'E', (21, 10), scale=.72, tint=A.WARMER)
        own(S, 'home_potted_tree', 25.3, 11.1, 'S', None, scale=.95)
    with part('up_in_props'):
        A.rug_up(S, 23.5, 9.5, 3.2, 2.2, (.85, .20, .15), (.92, .66, .28), (23, 10), (2, 1))
        place('flowers', 21.55, FL + .60, 7.12, 0)
        place('lute', 24.0, FL + .03, 10.45, 70)
        place('goblet', 21.10, FL + .92, 10.35, 0)
        place('wine', 21.12, FL + .92, 10.75, 0)
        place('tapestry', A3 + .08, U + .95, 9.95, 'E', scale=.72)
        c.hearth_fire(S, 23.45, FL + .09, 7.48, .24, 420, (0, 0, 1))
        A.lamp_up(S, 'z', B2 + .03, 22.35, 24)
        fill(23.4, U + 2.2, 9.4, 130)


def upper(S):
    fl, boards, dark = U + .02, M.planks_old.tinted(1.05, .84, .66), M.oak.tinted(.60, .46, .35)
    T = A.T
    x9, z9 = T.SX + T.GO * 6, T.SZ + T.GO * 5 + .06
    hole = lambda x, z: x < x9 and z < T.SZ or x < T.SX and z < T.SZ + T.GO * 5
    wood = M.oak.tinted(.74, .56, .42)
    with part('up_in_room'):
        planks(F, F, 6.5, 5.5, fl, boards, .34, under=False, skip=hole)
        planks(A1 - .2, F, 14.5, 5.5, fl, dark, .26, under=False)
        planks(F, B1 - .2, 6.5, 12 - .12, fl, boards, .34, under=False)
        planks(A1 - .2, B1 - .2, 14.5, 12 - .12, fl, dark.tinted(.72, .50, .36), .26, under=False)
        planks(A2 - .2, F, 20.5, 6.5, fl, boards.tinted(.92, .74, .58), .28, under=False)
        flags(A2 - .2, B2 - .2, 20.5, 12 - .12, fl + .015, M.mortar.tinted(.80, .76, .70), (.70, .66))
        flags(A3 - .2, F, 26 - .12, 6.5, fl + .015, M.mortar.tinted(.74, .68, .60), (.82, .66))
        planks(A3 - .2, B2 - .2, 26 - .12, 12 - .12, fl, dark.tinted(.72, .50, .36), .26, under=False)
        dirt = M.planks_old.tinted(.24, .20, .16)
        for x0, z0, x1, z1 in ((x9, F, 26, T.SZ), (T.SX, T.SZ, 26, z9), (F, z9, 26, 12)):
            flat([(x0, U - .06, z1), (x1, U - .06, z1), (x1, U - .06, z0), (x0, U - .06, z0)], dirt)
        k.room_walls([
            dict(cells=(1, 1, 5, 4), look='panel'), dict(cells=(7, 1, 13, 4), look='panel', west=3.0), dict(cells=(15, 1, 19, 5), look='panel', west=3.0), dict(cells=(21, 1, 24, 5), west=3.0, east=False),
            dict(cells=(1, 6, 5, 10), look='plaster', tint=LIME['blue'], north=4.0, south=False), dict(cells=(7, 6, 13, 10), look='plaster', tint=LIME['warm'], north=12.0, south=False),
            dict(cells=(15, 7, 19, 10), look='plaster', tint=LIME['green'], west=8.0, south=False), dict(cells=(21, 7, 24, 10), look='plaster', tint=LIME['rose'], west=8.0, south=False, east=False)],
            U, HI, HI, W, 2.06, wood)
    A.stairhead(S)
    for room in (A.up_library, A.up_dining, A.up_study, A.up_chapel, A.up_heir, A.up_ruler, A.up_bath, sitting):
        room(S)
    for kind, cells in (('library', (1, 1, 5, 4)), ('dining_room', (7, 1, 13, 4)), ('study', (15, 1, 19, 5)), ('chapel', (21, 1, 24, 5)), ('bedroom', (1, 6, 5, 10)), ('royal_chambers', (7, 6, 13, 10)), ('bedroom', (15, 7, 19, 10)),
                        ('parlour', (21, 7, 24, 10))):
        S.room(kind, cells, floor=1)
    doors = (((6, 3), (5, 3)), ((14, 3), (13, 3)), ((20, 3), (19, 3)), ((4, 5), (4, 4)), ((12, 5), (12, 4)), ((14, 8), (13, 8)), ((20, 8), (19, 8)))
    row = '#.....#.......#.....#....#'
    up = [list('#' * 26)] + [list(row) for _ in range(4)] + [list('#' * 14 + row[14:]), list(row[:14] + '#' * 12)] + [list(row) for _ in range(4)] + [list('#' * 26)] + [list(' ' * 26) for _ in range(6)]
    for a, b in doors:
        S.room_door(a, b, floor=1)
        up[a[1]][a[0]] = '.'
    S.floors[1]['solid'] = [''.join(r) for r in up]


def outer(S):
    t = .28                                         # the towers stand out by so much
    k.shell([
        dict(ax='z', at=12 + t, a=0, b=6, top=TOWER, slits=(2.0, 4.1), lancets=(2.0, 4.1), piers=(.4, 5.6), thick=.62),
        dict(ax='z', at=18, a=6, b=15, slits=(7.1, 13.9)),
        dict(ax='x', at=15, a=12, b=18, slits=(13.5, 16.3), piers=(15.0, 17.6)),
        dict(ax='z', at=12, a=6, b=15, top=HALL, lancets=(8.2, 10.5, 12.8), low=False),
        dict(ax='z', at=12, a=15, b=20.3, top=SIDE, slits=(16.5, 18.6), lancets=(16.5, 18.6)),
        dict(ax='z', at=12 + t, a=20, b=26 + t, top=TOWER, slits=(22.0, 24.3), lancets=(22.0, 24.3), piers=(20.4, 25.85), thick=.62),
        dict(ax='x', at=26 + t, a=6, b=12 + t, top=TOWER, slits=(8.0, 10.2), lancets=(8.0, 10.2), piers=(6.4, 11.85), thick=.62),
        dict(ax='x', at=26, a=0, b=6, top=SIDE, slits=(1.8, 4.2), lancets=(1.8, 4.2), piers=(.4,))], H, OUT, gate=(MX, 18))
    with part('front_wall'):
        k.gate_bay(MX, D, OUT)
        k.corner(15.05, 18.05, 0, H)
    with part('front_wall'):
        door_leaf(MX - .60, .03, D + .12, 1.2, 1.98, M.oak.tinted(.86, .64, .48))
    with part('front_wall'):
        flags(6, 12, 15, 18, GATE, M.mortar.tinted(.62, .60, .57), (1.8, 1.3))
        k.battlements('z', 18, 6, MX - 1.95, GATE - .1, OUT)
        k.battlements('z', 18, MX + 1.95, 15, GATE - .1, OUT)
        k.battlements('x', 15, 12.4, 18, GATE - .1, OUT)
        k.battlements('x', 6.15, 12.4, 17.7, GATE - .1, OUT)
        k.gate_top(MX, D, GATE, OUT)
    with part('up_front'):
        k.face('x', 6, 11.8, 12 + t, H, SIDE, OUT, (.80, .42), .05)
        for x in (9.35, 11.65):
            k.banner(x, 6.05, 12.06, .72, 1.75)
        k.banner(3.05, 6.75, 12 + t + .06, .80, 1.7)
        k.banner(23.15, 6.75, 12 + t + .06, .80, 1.7)
    with part('roof_0'):
        k.flat_roof(0, 0, 6, 6, SIDE, OUT, 'nw')
        k.flat_roof(15, 0, 26, 6, SIDE, OUT, 'ne')
        k.flat_roof(15, 6, 20, 12, SIDE, OUT, 's')
        k.flat_roof(6, 0, 15, 12, HALL, OUT)
        k.face('x', 15, 0, 12, SIDE - .05, HALL, OUT, (.80, .42), .05)
        stone_block(9.9, HALL, .55, 11.1, HALL + 1.0, 1.25, OUT, (.36, .24), .04)
        o.chimney(9.9, .55, 11.1, 1.25, HALL + .9, HALL + 1.15)
    with part('roof_0'):
        k.flat_roof(0, 6, 6, 12 + t, TOWER, OUT)
        k.face('x', 6, 6, 12 + t, SIDE - .05, TOWER, OUT, (.80, .42), .05)
        stone_block(.55, TOWER, A.HZ - .5, 1.3, TOWER + 1.2, A.HZ + .5, OUT, (.36, .24), .04)
        o.chimney(.55, A.HZ - .5, 1.3, A.HZ + .5, TOWER + 1.1, TOWER + 1.35)
        k.flat_roof(20, 6, 26 + t, 12 + t, TOWER, OUT)
    S.fx('chimney_smoke', (.9, TOWER + 1.6, A.HZ))
    with part('base'):
        for x0, x1 in ((-.2, 6), (15, 26.4)):       # the two courts
            flags(x0, 12, x1, 18.3, -.055, M.mortar.tinted(.80, .74, .66), (1.0, .8))
        o.steps(MX - .95, MX + .95, D + .3, .06, 1, .50, k.PALE)
        for x, z in ((15.75, 12.7), (19.4, 12.7), (.7, 17.4), (5.2, 17.4), (19.0, 17.5), (25.6, 17.5)):
            o.tub(x, z, -.09)
        for x, z in ((26.7, 3.2), (22.8, 12.75), (2.6, 12.75), (15.4, 17.0)):
            o.foliage(x, .12, z, .36, 34, M.leaves)
        for s in (-1, 1):
            o.tub(MX + s * 1.55, D + .72, -.09)
        for x, z, way in ((21.3, 15.2, 'S'), (24.2, 15.2, 'S'), (2.9, 14.6, 'S')):
            place('fine_bench', x, -.05, z, way)
        for x, z in ((17.6, 15.6), (22.75, 15.0), (1.2, 14.6)):
            place('home_potted_tree', x, -.05, z, 0, None, 1.7)


def make(plan, preview):
    S = Set('castle_towers', W, D, 2, seed=31, storey=H, height=8.6, types=['castle'], plan=plan, res=2048)
    S.info['since'] = 9
    S.info['waits'], S.info['front_only'] = False, True  # approved 2026-12-29; one side only, there is no back to light
    S.skins = {'castle': {}, 'stone': {}, 'plaster': {}, 'sandstone': {'2': 4, '3': 4}}  # the same stone everywhere, sandstone in the desert
    S.focal, S.view = [MX, 1.2, 1.4], [12.5, .8, 8.0]
    row = '#.....#.......#.....#....#'
    S.solid = [list(r) for r in ['#' * 26] + [row] * 4 + ['#######.......' + row[14:], row[:14] + '#' * 12] + [row] * 4 + ['#' * 26] + [' ' * 6 + '#.......#' + ' ' * 11] * 5 + [' ' * 6 + '#' * 9 + ' ' * 11]]
    doors = (((10, 11), (10, 10)), ((6, 3), (7, 3)), ((6, 8), (7, 8)), ((14, 3), (13, 3)), ((14, 8), (13, 8)), ((20, 3), (19, 3)), ((20, 8), (19, 8)))
    for a, b in doors:
        S.solid[a[1]][a[0]] = '.'
        S.room_door(a, b)
    S.solid[11][9] = S.solid[11][11] = '.'
    S.set_door(10, 17, (10, 16))
    for kind, cells in (('throne_room', (7, 1, 13, 10)), ('gatehouse', (7, 12, 13, 16)), ('entrance', (1, 1, 5, 4)), ('kitchen', (1, 6, 5, 10)), ('armoury', (15, 7, 19, 10)), ('barracks_room', (21, 7, 24, 10)),
                        ('meeting_room', (15, 1, 19, 5)), ('treasury', (21, 1, 24, 5))):
        S.room(kind, cells)
    S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
    S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
    A.T.stair(S)
    ground(S)
    for room in (A.throne_hall, A.gate_hall, A.stair_hall, A.kitchen, A.armoury, A.council, A.treasury):
        room(S)
    with k.moved(S, 0, 6):
        guards(S)
    outer(S)
    upper(S)
    if preview:
        with part('in_preview'):
            c.painted_fire(1.28, .10, A.HZ + .02, .95)
            for x in (8.55, 12.45):
                c.painted_fire(x, .92, 10.55, .62)
        with part('up_in_preview'):
            c.painted_fire(MX, U + .11, 1.28, .85)
            c.painted_fire(A1 + .98, U + .10, 9.57, .8)
            c.painted_fire(23.47, U + .10, 7.64, .75)
        with part('roof_preview'):
            c.painted_smoke(.9, TOWER + 1.5, A.HZ, 4.0)
    S.spill((MX, .5, 17.5), 6.0)
    sun()
    return S


run(make)
