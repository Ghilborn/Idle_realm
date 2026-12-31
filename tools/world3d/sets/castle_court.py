"""The court castle, the third shape and the smallest (the owner, 29 December 2026: "Show me more varieties").

A house round two sides of a paved court; the gate stands at its back, so the hall is entered straight from the court. A tall keep at the far corner,
a low guards' wing down to the street. 246 cells of house in 21 x 18. The rooms are castle_stepped's.

      0     6       14    20
  0   +stair+ THRONE +council      stair hall, throne hall, council room (the keep)
  5   +-----+   |    +-----+
      |kitch|   |    |             kitchen
 11   +-----+--door--+
      |guard|   court
 17   +-----+
Upstairs: library, dining hall, study in the keep; the heir's room, the ruler's bedchamber.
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
A.CARPET, A.GUARD_DOOR = 11.6, True
W, D, H, F, HI, MX, U, FL = 21, 18, A.H, A.F, A.HI, A.MX, A.U, A.FL
A1, A2, A3, B1, B2, B3 = A.A1, A.A2, A.A3, A.B1, A.B2, A.B3
OUT, fill, put_, own = A.OUT, A.fill, A.put_, A.own
SIDE, KEEP, GATE = 6.05, 8.6, 3.42
LIME = {'kitchen': (1.0, .92, .80), 'blue': (.80, .92, 1.0), 'warm': (1.0, .80, .66), 'green': (.86, .98, .92), 'rose': (1.0, .84, .82)}


def ground(S):
    pale, slate_, warm = M.mortar.tinted(.86, .80, .72), M.mortar.tinted(.50, .47, .45), M.mortar.tinted(.72, .62, .52)
    with part('in_floor'):
        for i in range(8):
            for j in range(12):
                x0, z0 = A1 - .02 + i * .985, F + j * .985
                x1, z1 = min(x0 + .985, 14.72), min(z0 + .985, 12 - F)
                if x1 - x0 > .1 and z1 - z0 > .1:
                    m = pale if (i + j) % 2 else slate_
                    stones((x0, -.03, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, m.tinted(*(v * R.uniform(.92, 1.07) for v in m.tint)), (3, 3), .03, .018, back=False, skew=.01)
        flat([(A1 - .3, -.02, 12 - .1), (15 - F, -.02, 12 - .1), (15 - F, -.02, F), (A1 - .3, -.02, F)], k.DARK)
        flags(MX - .55, 12 - F - .02, MX + .55, 12.02, .012, pale, (.6, .4))
        planks(F, F, 6.5, 5.5, 0, M.oak.tinted(.58, .46, .37), .30)
        flags(F, B1 - .2, 6.5, 11.5, 0, warm, (.66, .52))
        flags(F, B3 - .2, 7 - F, D - F, 0, slate_.tinted(.60, .55, .50), (.74, .58))
        planks(A2 - .2, F, W - F, 7 - F, 0, M.oak.tinted(.62, .47, .36), .22, along='z')
    with part('in_walls'):
        k.room_walls([
            dict(cells=(1, 1, 5, 4), look='panel'), dict(cells=(1, 6, 5, 10), look='plaster', tint=LIME['kitchen']), dict(cells=(1, 12, 5, 16), north=5.0, south=False, east=False),
            dict(cells=(7, 1, 13, 4), west=3.0), dict(cells=(15, 1, 19, 5), look='panel', west=3.0, south=False, east=False)], 0, H, HI, W)
        k.wall('x', A1, 5.46, 12, 0, HI, gaps=((8.0, 8.96, 2.08),))
        k.doorway('x', A1, 8.0, 8.96, 2.08)


def upper(S):
    fl, boards, dark = U + .02, M.planks_old.tinted(1.05, .84, .66), M.oak.tinted(.60, .46, .35)
    T = A.T
    x9, z9 = T.SX + T.GO * 6, T.SZ + T.GO * 5 + .06
    hole = lambda x, z: x < x9 and z < T.SZ or x < T.SX and z < T.SZ + T.GO * 5
    with part('up_in_room'):
        planks(F, F, 6.5, 5.5, fl, boards, .34, under=False, skip=hole)
        planks(A1 - .2, F, 14.5, 5.5, fl, dark, .26, under=False)
        planks(F, B1 - .2, 6.5, 12 - .12, fl, boards, .34, under=False)
        planks(A1 - .2, B1 - .2, 15 - .12, 12 - .12, fl, dark.tinted(.72, .50, .36), .26, under=False)
        planks(A2 - .2, F, 21 - .12, 7 - .12, fl, boards.tinted(.92, .74, .58), .28, under=False)
        dirt = M.planks_old.tinted(.24, .20, .16)
        for x0, z0, x1, z1 in ((x9, F, 21, T.SZ), (T.SX, T.SZ, 21, z9), (F, z9, 21, 7), (F, 7, 15, 12)):
            flat([(x0, U - .06, z1), (x1, U - .06, z1), (x1, U - .06, z0), (x0, U - .06, z0)], dirt)
        k.room_walls([
            dict(cells=(1, 1, 5, 4), look='panel'), dict(cells=(7, 1, 13, 4), look='panel', west=3.0), dict(cells=(15, 1, 19, 5), look='panel', west=3.0, south=False, east=False),
            dict(cells=(1, 6, 5, 10), look='plaster', tint=LIME['blue'], north=4.0, south=False), dict(cells=(7, 6, 13, 10), look='plaster', tint=LIME['warm'], north=12.0, south=False, east=False)],
            U, HI, HI, W, 2.06, M.oak.tinted(.74, .56, .42))
    A.stairhead(S)
    for room in (A.up_library, A.up_dining, A.up_study, A.up_heir, A.up_ruler):
        room(S)
    for kind, cells in (('library', (1, 1, 5, 4)), ('dining_room', (7, 1, 13, 4)), ('study', (15, 1, 19, 5)), ('bedroom', (1, 6, 5, 10)), ('royal_chambers', (7, 6, 13, 10))):
        S.room(kind, cells, floor=1)
    row = '#.....#.......#.....#'
    up = [list('#' * 21)] + [list(row) for _ in range(4)] + [list('#' * 14 + row[14:]), list(row[:14] + '#' * 7)] + [list(row[:15] + ' ' * 6) for _ in range(4)] + [list('#' * 15 + ' ' * 6)] + [list(' ' * 21) for _ in range(6)]
    for a, b in (((6, 3), (5, 3)), ((14, 3), (13, 3)), ((4, 5), (4, 4)), ((12, 5), (12, 4))):
        S.room_door(a, b, floor=1)
        up[a[1]][a[0]] = '.'
    S.floors[1]['solid'] = [''.join(r) for r in up]


def outer(S):
    t = .28
    k.shell([
        dict(ax='z', at=18, a=0, b=7, slits=(2.1, 4.9), piers=(.4, 3.5, 6.6)),
        dict(ax='x', at=7, a=12, b=18, slits=(13.6, 16.0), piers=(17.6,)),
        dict(ax='z', at=12, a=0, b=7, top=SIDE, lancets=(2.4, 4.8), low=False),
        dict(ax='z', at=12, a=7, b=15, top=SIDE, slits=(13.9,), lancets=(8.1, 12.9)),
        dict(ax='x', at=15, a=7, b=12, top=SIDE, slits=(9.6,), lancets=(9.6,), piers=(11.6,)),
        dict(ax='z', at=7 + t, a=14.9, b=21 + t, top=KEEP, slits=(16.8, 19.2), lancets=(16.8, 19.2), piers=(20.85,), thick=.62),
        dict(ax='x', at=21 + t, a=0, b=7 + t, top=KEEP, slits=(2.2, 4.8), lancets=(2.2, 4.8), piers=(.4, 6.85), thick=.62)], H, OUT, gate=(MX, 12))
    with part('front_wall'):
        k.gate_bay(MX, 12, OUT, top=3.5)
        k.corner(7.05, 18.05, 0, H)
    with part('front_wall'):
        door_leaf(MX - .60, .03, 12.12, 1.2, 1.98, M.oak.tinted(.86, .64, .48))
    with part('front_wall'):
        flags(0, 12, 7, 18, GATE, M.mortar.tinted(.62, .60, .57), (1.8, 1.3))
        for ax, at, a, b in (('z', 18, 0, 7), ('x', 7, 12.4, 18), ('x', .15, 12.4, 17.7)):
            k.battlements(ax, at, a, b, GATE - .1, OUT)
        # the gate bay ends in a sloped stone ledge: nothing stands before the rooms upstairs
        for y, z, w in ((3.52, 12.28, .20), (3.66, 12.14, .20)):
            beam((MX - 2.05, y, z), (MX + 2.05, y, z), .34, w, k.PALE, sag=0)
    with part('up_front'):
        # a second row of small lights high in the keep
        for m in (16.8, 19.2):
            k.slit('z', 7 + t, m, 6.35, .8, level=.6)
        for m in (2.2, 4.8):
            k.slit('x', 21 + t, m, 6.35, .8, level=.6)
        k.banner(18.0, 6.05, 7 + t + .06, .84, 1.9)
        k.banner(.95, 5.55, 12.06, .72, 1.6)
        k.banner(6.55, 5.55, 12.06, .72, 1.6)
        k.corner(15.05, 12.05, H + .2, SIDE)
    with part('roof_0'):
        k.flat_roof(0, 0, 15, 12, SIDE, OUT, 'nsew')
        stone_block(.55, SIDE, A.HZ - .5, 1.3, SIDE + 1.2, A.HZ + .5, OUT, (.36, .24), .04)
        o.chimney(.55, A.HZ - .5, 1.3, A.HZ + .5, SIDE + 1.1, SIDE + 1.35)
        stone_block(9.9, SIDE, .55, 11.1, SIDE + 1.0, 1.25, OUT, (.36, .24), .04)
        o.chimney(9.9, .55, 11.1, 1.25, SIDE + .9, SIDE + 1.15)
    with part('roof_0'):
        k.flat_roof(15, 0, 21 + t, 7 + t, KEEP, OUT)
    S.fx('chimney_smoke', (.9, SIDE + 1.6, A.HZ))
    with part('base'):
        flags(7, 12, 21.4, 18.3, -.055, M.mortar.tinted(.80, .74, .66), (1.0, .8))
        flags(15, 7, 21.4, 12, -.055, M.mortar.tinted(.80, .74, .66), (1.0, .8))
        flags(MX - 1.0, 12.8, MX + 1.0, 18.3, -.02, M.mortar.tinted(.98, .90, .80), (1.0, .6))        # the way to the gate
        o.steps(MX - .95, MX + .95, 12.3, .06, 1, .50, k.PALE)
        for x, z in ((8.1, 13.0), (13.6, 13.0), (15.7, 8.0), (20.4, 8.0), (8.1, 17.5), (13.2, 17.5), (20.6, 17.5)):
            o.tub(x, z, -.09)
        for x, z in ((21.7, 3.2), (14.9, 12.6), (7.4, 14.9), (3.4, 18.35)):
            o.foliage(x, .12, z, .36, 34, M.leaves)
        for x, z, way in ((15.9, 13.4, 'S'), (18.9, 13.4, 'S'), (18.0, 8.1, 'S')):
            place('fine_bench', x, -.05, z, way)
        for x, z in ((17.4, 13.2), (13.4, 15.2), (20.3, 13.2), (8.2, 15.2)):
            place('home_potted_tree', x, -.05, z, 0, None, 1.7)
        place('statue_knight', 17.2, -.05, 16.0, 'S', scale=1.05)


def make(plan, preview):
    S = Set('castle_court', W, D, 2, seed=37, storey=H, height=9.6, types=['castle'], plan=plan, res=2048)
    S.info['since'] = 9
    S.info['waits'], S.info['front_only'] = False, True  # approved 2026-12-29; one side only, there is no back to light
    S.skins = {'castle': {}, 'stone': {}, 'plaster': {}, 'sandstone': {'2': 4, '3': 4}}  # the same stone everywhere, sandstone in the desert
    S.focal, S.view = [MX, 1.2, 1.4], [10, .8, 8.0]
    row = '#.....#.......#.....#'
    S.solid = [list(r) for r in ['#' * 21] + [row] * 4 + ['#######.......' + row[14:], row[:14] + '#' * 7] + [row[:15] + ' ' * 6] * 4 + ['#' * 15 + ' ' * 6] + ['#.....#' + ' ' * 14] * 5 + ['#' * 7 + ' ' * 14]]
    S.solid[16][17] = '#'                           # the statue
    for a, b in (((6, 3), (7, 3)), ((6, 8), (7, 8)), ((14, 3), (13, 3)), ((5, 11), (5, 10))):
        S.solid[a[1]][a[0]] = '.'
        S.room_door(a, b)
    S.set_door(10, 11, (10, 10))
    for kind, cells in (('throne_room', (7, 1, 13, 10)), ('entrance', (1, 1, 5, 4)), ('kitchen', (1, 6, 5, 10)), ('barracks_room', (1, 12, 5, 16)), ('meeting_room', (15, 1, 19, 5))):
        S.room(kind, cells)
    S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
    S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
    A.T.stair(S)
    ground(S)
    for room in (A.throne_hall, A.stair_hall, A.kitchen, A.guard_room, A.council):
        room(S)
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
        with part('roof_preview'):
            c.painted_smoke(.9, SIDE + 1.5, A.HZ, 4.0)
    S.spill((MX, .5, 11.5), 6.0)
    sun()
    return S


run(make)
