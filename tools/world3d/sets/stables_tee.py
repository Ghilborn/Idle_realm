"""The coaching stables: the approved stables (stables_yard.py) with their gate wing in the middle, so that the house is a T. Five stalls in one row along the back wall,
the tack room at the west end, hay and the stablemaster's desk in the gate wing; a paddock on its east side, a hitching rail on its west side.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   w s s s # N N N N N N N N N N #      N horse stalls   w wardrobe  s saddles
  1   . . . . # N N N N N N N N N N #
  2   b . . . # N N N N N N N N N N #      b bench to mend at
  3   . . . . # N N N N N N N N N N #
  4   . . . h D . . . . . . . . . . #      h chest
  5   . . . . # . . . . . s b . . T #      s sacks  b barrel  T trough
  6   # # # # # . . . . . # # # # # #
  7           h . . . . . #                h hay
  8           h . . . . t #                t the stablemaster's desk
  9   rail    . . . . . b #   paddock      b barrels
  0           # # # D # # #
One floor. The door cell is the middle of two leaves, 3.2 wide and 3 high.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, stalls as st  # noqa: E402
from setkit.again import House, greens  # noqa: E402
from setkit.bring import bring, own  # noqa: E402
f, c, o = furniture, clutter, outside
F, H = .30, 3.2
W, D, ZB, XA, XB = 16, 11, 7, 4, 11
OAK = M.oak.tinted(.85, .66, .50)
LINES = (4.56, 7.12, 9.26, 11.40, 13.54, 15.62)


def tack(S):
    leather = M.leather.tinted(.95, .66, .46)
    with part('in_furniture'):
        own(S, 'home_wardrobe', F + .40, 1.35, 'E', scale=.86, tag='wardrobe')
        for x, t, w in ((1.55, -8, M.leather.tinted(1.05, .82, .60)), (2.55, 8, leather), (3.45, 12, M.leather.tinted(.60, .42, .32))):
            bring('home_saddle', x, 0, .92, t, .96, wear=w)
        S.piece('saddle_rack', (1, 0), (3, 1), 'S')
        own(S, 'st_workbench', F + .55, 2.95, 'E', scale=.80, tag='table'), f.stool(S, (1, 3), off=(.15, -.45))
        f.chest(S, (3, 3), 'W', off=(-.15, -.35)), own(S, 'sn_shelf_ropes', F + .52, 5.0, 'E', scale=(.72, .92, 1), wear=OAK, tag='shelf')
        place('home_coat_hooks', F + .52, .35, 3.85, 'E', scale=.9), place('home_key_board', 2.4, .42, F + .52, 'S', scale=.95)
    with part('in_props'):
        for i, t in enumerate((.7, 1.0)):
            x = 3.45 + i * .36
            tube([(x, 2.12, F + .10), (x - .05, 1.62, F + .16), (x + .09, 1.40, F + .15), (x + .17, 1.68, F + .16), (x + .07, 2.12, F + .10)], .020, M.leather.tinted(t, t * .7, t * .5), 5)
        c.rug(2.55, 2.75, 1.5, 1.6, tint=(.46, .40, .34), edge=(.30, .22, .15)), place('fine_bucket', 1.55, 0, 5.05, 40)
        c.candle(S, F + .60, .92, 2.65, 30), o.wall_lamp(S, 'x', F + .06, 1.55, 1.95, 38), o.wall_lamp(S, 'x', F + .06, 4.55, 1.95, 32)


def aisle(S):
    with part('in_furniture'):
        bring('out_trough_water', 13.75, 0, 5.62, 90, .92, wear=M.oak.tinted(.82, .66, .52)), S.piece('trough', (13, 5), (2, 1), 'N')
        own(S, 'fine_sacks', 11.75, 5.55, 180, scale=.95), f.barrel(S, (12, 5), at=(12.62, 5.72), s=.92)
        own(S, 'home_desk', 9.85, 8.05, 'W', scale=.95, tag='table'), f.chair(S, (8, 8), 'E', off=(.55, .05))
        f.barrel(S, (9, 9), at=(9.95, 9.62), s=1.0), f.barrel(S, at=(9.90, 9.02), s=.86, plan=False)
    for x, h, z, t in ((XA + .92, 0, 7.55, 3), (XA + .90, 0, 8.65, -4), (XA + .90, .58, 8.05, 6)):
        with part('in_furniture'):
            bring('out_hay_bale', x, h, z, t, .92, wear=st.HAY)
    S.piece('hay', (4, 7), (1, 2), 'E')
    with part('in_props'):
        fa.hay_fork((5.05, 0, 9.55), (4.42, 1.66, 9.70))
        place('fine_bucket', 6.55, 0, 4.42, 30), place('fine_bucket', 11.10, 0, 4.45, 80), bring('out_rope_bundle', 14.62, 0, 4.80, 20, .72), f.sack(S, at=(10.05, 7.20), s=.92, plan=False)
        fa.litter(8.2, 5.2, 1.4, .7, n=24), fa.litter(12.9, 4.9, 1.3, .5, n=20), fa.litter(7.0, 8.4, .9, 1.2, n=20)
        place('books', 9.85, .80, 7.82, 100), c.candle(S, 9.83, .80, 8.36, 26)
        beam((4.34, 2.42, 4.35), (5.30, 2.42, 4.35), .07, .08, M.iron, sag=0), beam((4.36, 1.98, 4.35), (4.88, 2.38, 4.35), .05, .05, M.iron, sag=0)
        c.lantern(S, 5.24, 1.84, 4.35, 300, 1.35, group='A', hang=.35)
        for x in (7.12, 9.26, 13.54):
            o.wall_lamp(S, 'z', F + .10, x, 2.10, 32)
        o.wall_lamp(S, 'x', XA + F + .06, 9.0, 1.95, 30)


def yard(S):
    st.paddock(XB + .1, ZB, 15.8, 10.75, ([(XB + .30, 10.75), (12.6, 10.80), (14.2, 10.76), (15.8, 10.75)], [(15.8, 10.75), (15.84, 9.0), (15.82, 7.32)]), (12.6, 10.0), (14.75, 8.05))
    with part('base'):
        # the hitching rail before the west end, its ground worn by hooves
        flat([(.3, -.07, 10.6), (XA - .3, -.07, 10.6), (XA - .3, -.07, ZB + .1), (.3, -.07, ZB + .1)], M.dirt.tinted(1.0, .88, .74))
        for x in (.65, 2.0, 3.35):
            lathe([(.085, -.1), (.075, 1.02), (.095, 1.06), (0, 1.16)], (x, 0, 9.55), OAK, 8)
        beam((.45, .92, 9.55), (3.55, .92, 9.55), .10, .10, OAK, sag=.02)
        for x in (1.32, 2.68):
            tube([(x + .10 * math.cos(t), .80 + .10 * math.sin(t), 9.62) for t in (i * math.pi / 4 for i in range(9))], .014, M.iron, 4)
        fa.litter(2.0, 8.5, 1.8, .9, -.05, 20)
        c.logs_pile(W + .08, -.08, 2.55, 1.9, .85, .42, 'z', .085)
        stone_block(XA - .65, -.1, D - .35, XA - .06, .22, D + .30, M.mortar.tinted(.9, .82, .72), (.7, .3), .02)
    with part('front_wall'):
        f.barrel(S, at=(XB + .45, 7.5), plan=False, h=-.08)
    greens((W + .28, 1.0), (W + .30, 6.4), (.2, ZB + .3), (15.9, 11.0))


def make(plan, preview):
    S = Set('stables_tee', W, D, 1, seed=223, storey=H, height=9.0, types=['stables'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['logs'], S.info['front_only'], S.skins = 9, False, True, True, {'plaster': {}}
    S.focal, S.view = [5.24, 1.84, 4.35], [8.0, .8, 5.0]
    g = House(S, W, D, north=5.7, ZB=ZB, wing=(XA, XB), H=H, roof='shingle', tint=st.SHINGLE, wall='log', wood=st.LOGS, stone=st.STONE, gable='boards', pitch=1.02, wpitch=1.06, door=(7.5, 'wing'), door_h=3.02, shutter=None)
    g.wall('x', 4, 0, 6, 4, look='stable', flush=True)
    S.room('tack_room', (1, 1, 3, 5)), S.room('office', (8, 7, 9, 9)), S.room('stalls', 'auto', public=True)
    st.earth((4.32, F, W - .28, ZB - .02), (XA + F, ZB - .02, XB - .28, D))
    with part('in_floor'):
        planks(F, F, 4.04, ZB - .28, .02, M.planks_old.tinted(1.02, .80, .60), .26)
        flags(4.52, 4.12, W - .3, 4.52, .012, M.mortar.tinted(.62, .54, .47), (.46, .40))
    g.inside(look='stable')
    st.row(S, 'S', LINES if S.north is None else LINES[1:], blanket=2, down=3, ends=(False, True)), tack(S), aisle(S)
    st.back_light((2.4, 2.8, 180), (6.8, 3.2, 120), (11.2, 3.4, 140), (14.4, 3.6, 120), (8.0, 8.6, 150))
    low = dict(low=1.30, high=.92, shutters=False, bars=(2, 2))
    spots = (('z', ZB, 2.4, .95), ('z', ZB, 13.4, .95), ('x', W, 1.9, .95), ('x', W, 5.1, .95), ('x', XB, 8.9, .95))
    g.front(windows=tuple((*q, .8, 0, low) for q in spots), hood=False, door_w=3.2)
    st.gate_dress(S, g), st.flaps(g, tuple((*q, 2.22) for q in spots), st.LOGS)
    yard(S)
    g.roofs(win=(.95, .95), side=None)
    st.hay_door('x', W, g.RZ, H + .62, st.OLD), st.louvre(12.6, g.TOP, g.RZ, g.sheet, st.OLD)
    if preview:
        g.preview()
    sun()
    return S


run(make)
