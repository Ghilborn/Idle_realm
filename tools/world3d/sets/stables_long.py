"""The long stables: the approved stables (stables_yard.py) as one deep house with its broad gable to the street. The great doors open on an aisle that runs to the back;
three stalls stand along the west wall, tack room and feed room lie across the end. A narrow paddock runs along the east side.

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   w s s k h # g r l #         w wardrobe  s saddles  k key board  h chest     g grain  r shelf with ropes  l ladder to the loft
  1   b . . . . # . . . #         b bench to mend at
  2   . . . . . # . . a #         a sacks
  3   . . . . . # . . . #
  4   # # # # D # # D # #
  5   E E E E . . . . T #         E horse stalls   T trough
  6   E E E E . . . . . #
  7   E E E E . . . . b #         b barrels
  8   E E E E . . . . k #         k the stablemaster's desk
  9   E E E E . . . . c #  paddock
  0   E E E E . . . . . #
  1   h h . . . . . . w #         h hay  w barrow
  2   # # # # # D # # # #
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
W, D, XB = 13, 13, 10
OAK = M.oak.tinted(.85, .66, .50)
LINES = (4.98, 7.16, 9.34, 11.40)


def tack(S):
    leather = M.leather.tinted(.95, .66, .46)
    with part('in_furniture'):
        for x, t, w in ((1.45, -12, leather), (2.45, 8, M.leather.tinted(.60, .42, .32)), (3.45, 14, M.leather.tinted(1.05, .82, .60))):
            bring('home_saddle', x, 0, .92, t, .96, wear=w)
        S.piece('saddle_rack', (1, 0), (3, 1), 'S')
        f.chest(S, (4, 0), 'S', 0, 0, (.10, .22)) if S.north is None else f.chest(S, (3, 3), 'N', 0, 0, (.1, .0))
        own(S, 'home_wardrobe', F + .40, 1.75, 'E', scale=.88, tag='wardrobe')
        own(S, 'st_workbench', F + .55, 3.42, 'E', scale=.80, tag='table'), f.stool(S, (1, 3), off=(.20, .0))
        place('home_key_board', 1.95, .42, F + .52, 'S', scale=.95), place('home_coat_hooks', F + .52, .35, 2.55, 'E', scale=.9)
    with part('in_props'):
        for i, t in enumerate((.7, 1.0, .85)):                                                # halters on pegs
            x = 2.95 + i * .36
            tube([(x, 2.12, F + .10), (x - .05, 1.62, F + .16), (x + .09, 1.40, F + .15), (x + .17, 1.68, F + .16), (x + .07, 2.12, F + .10)], .020, M.leather.tinted(t, t * .7, t * .5), 5)
        c.rug(2.75, 2.35, 1.7, 1.4, tint=(.46, .40, .34), edge=(.30, .22, .15))
        c.candle(S, F + .60, .92, 3.15, 30), o.wall_lamp(S, 'z', F + .06, 4.55, 1.95, 38), o.wall_lamp(S, 'x', F + .06, 2.62, 1.95, 32)


def feed(S):
    with part('in_furniture'):
        own(S, 'home_barrel_grain', 6.28, .72, scale=1.08), own(S, 'sn_shelf_ropes', 7.45, F + .52, 'S', scale=(.80, .92, 1.0), wear=OAK, tag='shelf')
        own(S, 'fine_sacks', 8.55, 2.35, 'W', scale=1.0), own(S, 'fine_crates', 8.62, .95, 'W', scale=.78)
        f.barrel(S, (6, 1), at=(6.25, 1.52), s=.95)
    with part('in_props'):
        place('home_basket_grain', 6.32, 0, 2.55, 20), o.wall_lamp(S, 'z', F + .06, 6.75, 2.15, 34), f.sack(S, at=(6.30, 3.25), s=.95, plan=False)


def aisle(S):
    with part('in_furniture'):
        bring('out_trough_water', 8.55, 0, 5.62, 0, .92, wear=M.oak.tinted(.82, .66, .52)), S.piece('trough', (8, 5), (1, 1), 'W')
        f.barrel(S, (8, 7), at=(8.80, 7.25), s=1.0), f.barrel(S, at=(8.25, 7.02), s=.88, plan=False)
        own(S, 'home_desk', 8.72, 8.62, 'W', scale=.95, tag='table'), f.chair(S, (7, 8), 'E', off=(.45, .10))
        f.crate(S, (8, 9), at=(8.80, 9.80), s=.72, turn=6)
        place('fine_barrow', 7.95, 0, 11.35, 4), S.piece('barrow', (7, 11), (2, 1), 'N')
    st.bales(S, ((.90, 0, 12.18, 3),), (((0, 11), (2, 1)),))
    with part('in_furniture'):
        bring('out_hay_bale', 1.95, 0, 12.15, -5, .90, wear=st.HAY), bring('out_hay_bale', 1.35, .58, 12.16, 6, .88, wear=st.HAY)
    with part('in_props'):
        fa.hay_fork((5.55, 0, 5.30), (5.70, 1.66, 4.80)), place('fine_broom', 9.32, 0, 4.96, 0)
        place('fine_bucket', 4.35, 0, 6.62, 30), place('fine_bucket', 4.38, 0, 11.10, 80), f.sack(S, at=(8.95, 10.55), s=.95, plan=False), bring('out_rope_bundle', 6.45, 0, 5.15, 20, .72)
        fa.litter(6.2, 9.2, 1.5, 1.2, n=22), fa.litter(5.6, 6.4, 1.1, .8, n=16)
        place('books', 8.72, .80, 8.38, 100), c.candle(S, 8.70, .80, 8.92, 26)
        # the lantern over the aisle, on an iron arm from the wall of the feed room
        beam((6.10, 2.42, 4.74), (6.10, 2.42, 5.72), .07, .08, M.iron, sag=0), beam((6.10, 1.98, 4.76), (6.10, 2.38, 5.30), .05, .05, M.iron, sag=0)
        c.lantern(S, 6.10, 1.84, 5.66, 300, 1.35, group='A', hang=.35)
        bring('sn_horseshoes', 5.45, 1.45, 4.80, 0, .9)
        for z in (7.16, 9.34):
            o.wall_lamp(S, 'x', F + .10, z, 2.10, 32)
        o.wall_lamp(S, 'x', F + .10, 12.0, 1.95, 30)


def yard(S):
    st.paddock(XB + .08, 5.0, 12.80, 12.75, ([(XB + .3, 12.78), (11.5, 12.82), (12.80, 12.76)], [(12.80, 12.76), (12.84, 10.2), (12.80, 7.6), (12.82, 5.0)], [(12.82, 5.0), (11.4, 5.04), (XB + .15, 5.0)]), (11.95, 9.2), (11.75, 6.1), 0)
    with part('base'):
        c.logs_pile(XB + .08, -.08, 1.35, 1.9, .85, .42, 'z', .085)
        stone_block(7.75, -.1, D + .30, 8.45, .22, D + .90, M.mortar.tinted(.9, .82, .72), (.7, .3), .02), stone_block(8.02, .2, D + .30, 8.45, .46, D + .90, M.mortar.tinted(.9, .82, .72), (.7, .3), .02)
    with part('front_wall'):
        f.barrel(S, at=(1.05, D + .45), plan=False, h=-.08), f.barrel(S, at=(1.72, D + .42), s=.85, plan=False, h=-.08)
    greens((XB + .28, .6), (12.6, 4.2), (.2, D + .3), (9.7, D + .3))


def make(plan, preview):
    S = Set('stables_long', W, D, 1, seed=211, storey=H, height=9.0, types=['stables'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['logs'], S.info['front_only'], S.skins = 9, False, True, True, {'plaster': {}}
    S.focal, S.view = [6.10, 1.84, 5.66], [5.6, .8, 6.6]
    g = House(S, W, D, north=4.5, ZB=0, wing=(0, XB), H=H, roof='shingle', tint=st.SHINGLE, wall='log', wood=st.LOGS, stone=st.STONE, gable='boards', pitch=.90, door=(5.5, 'wing'), door_h=3.02, shutter=None)
    g.wall('z', 4, 0, 4, 4, look='stable'), g.wall('z', 4, 5, 8, 7, look='stable'), g.wall('x', 5, 0, 3, look='stable')
    S.room('tack_room', (1, 1, 4, 3)), S.room('storeroom', (6, 1, 8, 3)), S.room('office', (7, 8, 8, 9)), S.room('stalls', 'auto', public=True)
    st.earth((F, 4.46, XB - .28, D), (5.76, F, XB - .28, 4.96))
    with part('in_floor'):
        planks(F, F, 5.46, 4.46, .02, M.planks_old.tinted(1.02, .80, .60), .26)
        flags(4.12, 5.0, 4.52, 11.4, .012, M.mortar.tinted(.62, .54, .47), (.46, .40))
    g.inside(look='stable')
    st.row(S, 'E', LINES, blanket=1, down=1, ends=(False, True)), tack(S), feed(S), aisle(S)
    st.back_light((2.5, 2.2, 170), (7.5, 2.2, 140), (2.2, 8.2, 150), (6.6, 7.6, 120), (5.6, 11.2, 130))
    low = dict(low=1.30, high=.92, shutters=False, bars=(2, 2))
    g.front(windows=(('z', D, 1.7, .95, .8, 0, low), ('z', D, 9.0, .85, .8, 0, low), ('x', XB, 2.4, .95, .7, 0, low), ('x', XB, 6.1, .95, .8, 0, low), ('x', XB, 9.6, .95, .8, 0, low)), hood=False, door_w=3.2)
    st.gate_dress(S, g), st.flaps(g, (('z', D, 1.7, .95, 2.22), ('z', D, 9.0, .85, 2.22), ('x', XB, 2.4, .95, 2.22), ('x', XB, 6.1, .95, 2.22), ('x', XB, 9.6, .95, 2.22)), st.LOGS)
    yard(S)
    g.roofs(win=None)
    st.hay_door('z', g.GZ, g.RX, H + 1.05, st.OLD), st.louvre(g.RX, g.WTOP, 4.4, g.sheet, st.OLD, 'roof_0')
    if preview:
        g.preview()
    sun()
    return S


run(make)
