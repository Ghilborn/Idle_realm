"""The long barn: the approved barn (barn_porch.py) as one straight house along the street, its great doors in the long side under the thatch. The horses stand at the west end,
the hay loft lies over the back wall in the middle, the granary behind a wall of boards at the east end.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   E E E E h h g L w w o # g g s #      E horse stalls  h hay under the loft  g grain  L ladder  w workbench  o grindstone     s sacks
  1   E E E E . . . . . . . # . . . #
  2   E E E E . . . . . . . # . . s #
  3   E E E E . . . . . . . # . . . #
  4   P P P P g g . . . . . # . . c #      P pen  g heap of threshed grain                     c crates
  5   P P P P . . . p p . . D . . . #      p plough                                           D the granary's door
  6   P P P P . . . . . . b # . . f #      b bales                                            f flour
  7   # # # # # # . . . # . . # # # #      (row 7 is floor, too: carts stand along the front)
  8   # # # # # # # # D # # # # # # #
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
W, D = 16, 9
OAK = M.oak.tinted(.85, .66, .50)


def work(S):
    with part('in_furniture'):
        # the pen for the small beasts, south of the stalls
        for z in (5.05, 5.95):
            fa.hurdle((3.76, z), (3.76, z + .86))
        fa.hurdle((2.05, 6.95), (2.95, 6.95)), fa.hurdle((2.98, 6.95), (3.76, 6.95)), fa.hurdle((.42, 6.95), (1.28, 6.95)), fa.hurdle((1.24, 6.95), (2.08, 6.95))
        fa.litter(2.0, 5.85, 2.9, 1.7, n=26)
        bring('out_hay_stack', 1.0, 0, 5.75, 60, (.80, .60, .80), wear=st.HAY), place('fine_tub', 3.0, 0, 6.35, 20)
        S.piece('pen', (0, 5), (4, 2), 'E')
        # under the loft
        for x, t in ((4.98, 4), (5.92, -5)):
            bring('out_hay_bale', x, 0, .94, t + 90, .92, wear=st.HAY)
        S.piece('hay', (4, 0), (2, 1), 'S'), own(S, 'home_barrel_grain', 6.92, .74, scale=1.08)
        # the bench and what hangs over it
        place('home_workbench', 9.05, 0, .74, 'S'), S.piece('table', (8, 0), (2, 1), 'S'), place('home_tool_wall', 9.05, .42, F + .56, 'S', scale=1.12)
        place('home_grindstone', 10.62, 0, 1.02, 'W', scale=1.05), S.piece('grindstone', (10, 0), (1, 1), 'W')
        fa.plough(8.25, 5.45, 12), S.piece('plough', (7, 5), (2, 1), 'S')
        bring('st_cart_lo', 5.0, 0, 7.55, 2, .92, wear=M.oak.tinted(.90, .70, .52)), S.piece('cart', (4, 7), (2, 1), 'N')
        place('home_plank_stack', 11.55, 0, 7.62, 'S', scale=.98), S.piece('planks', (11, 7), (2, 1), 'N')
        for x, h, z, t in ((10.55, 0, 6.35, 3), (10.58, 0, 7.30, -4)):
            bring('out_hay_bale', x - .35, h, z, t, .90, wear=st.HAY)
        S.piece('hay', (10, 6), (1, 2), 'W')
    with part('in_props'):
        for x, z, s in ((4.88, 7.42, 1.0), (5.28, 7.70, .9)):
            f.sack(S, at=(x, z), h=.46, s=s * .85, plan=False)
        fa.scythe(10.10, F + .16, 1.32), fa.hay_fork((4.20, 0, 2.05), (4.42, 1.66, 1.70)), fa.hay_fork((7.05, .30, 4.40), (5.92, .22, 4.10))
        gold = M.straw.tinted(1.25, .98, .52)                              # threshed corn, the shovel in it, the flail beside it
        lathe([(.62, 0), (.50, .10), (.30, .24), (.10, .34), (0, .36)], (5.35, 0, 4.30), gold, 13, squash=.9), S.piece('grain', (4, 4), (2, 1), 'E')
        tube([(5.75, .03, 5.25), (6.75, .03, 5.52)], .022, M.oak, 5), tube([(6.76, .03, 5.52), (6.86, .035, 5.46)], .010, M.rope, 3), tube([(6.87, .035, 5.46), (7.20, .035, 5.16)], .032, M.oak.tinted(.8, .7, .6), 5)
        place('fine_bucket', 4.12, 0, 2.62, 30), place('fine_broom', 11.40, 0, 3.40, 90), place('home_basket_roots', 9.95, 0, 1.42, 10)
        fa.litter(6.2, 2.3, 1.3, .7, n=30), fa.litter(9.2, 3.2, 1.4, .9, n=26), fa.litter(8.2, 7.4, 1.2, .6, n=16)
        c.lantern(S, 7.55, 1.72, 2.02, 300, 1.35, group='A', hang=.50), beam((7.55, 2.30, 1.66), (7.55, 2.30, 2.10), .06, .07, M.iron, sag=0)
        c.candle(S, 9.65, .96, .62, 18), o.wall_lamp(S, 'z', F, 7.75, 2.25, 34), o.wall_lamp(S, 'x', F + .1, 4.74, 2.25, 34), o.wall_lamp(S, 'z', F, 11.1, 2.10, 26)


def granary(S):
    with part('in_furniture'):
        own(S, 'home_barrel_grain', 12.35, .74, scale=1.12), own(S, 'home_barrel_grain', 13.15, .72, scale=1.05), own(S, 'sn_shelf_jars', 14.25, F + .48, 'S', scale=(.92, 1, 1), wear=OAK, tag='shelf')
        own(S, 'fine_sacks', 14.55, 2.35, 'W', scale=1.05), own(S, 'fine_crates', 14.55, 4.25, 'W', scale=.85), own(S, 'home_barrel_flour', 14.62, 6.05, scale=1.10)
        f.barrel(S, (12, 2), at=(12.22, 2.35), s=1.0), f.barrel(S, at=(12.22, 3.10), s=.92, plan=False)
    with part('in_props'):
        for x, z in ((12.25, 6.80), (12.85, 7.05), (13.45, 6.85)):
            f.sack(S, at=(x, z), s=1.0, plan=False)
        S.piece('sack', (12, 6), (2, 1), 'N')
        place('home_basket_grain', 14.45, 0, 5.15, 40, scale=1.1), fa.litter(13.4, 4.2, 1.2, 1.4, n=22), o.wall_lamp(S, 'z', F, 13.70, 2.20, 36), o.wall_lamp(S, 'x', 11.74, 4.25, 2.0, 30)


def yard(S):
    with part('base'):
        c.logs_pile(W + .08, -.08, 2.55, 1.9, .85, .42, 'z', .085)
        bring('out_trough_water', 12.9, -.06, D + .50, 90, .92, wear=M.oak.tinted(.8, .64, .5))
        fa.litter(3.2, D + .55, 1.6, .6, -.05, 14)
    with part('front_wall'):
        f.barrel(S, at=(4.95, D + .45), plan=False, h=-.09), bring('out_hay_bale', 3.55, -.08, D + .48, 92, .92, wear=st.HAY), bring('out_hay_bale', 2.45, -.08, D + .50, 86, .92, wear=st.HAY), bring('out_hay_bale', 3.0, .50, D + .48, 95, .90, wear=st.HAY)
        # a cart's wheel against the boards
        ring = [(14.35 + .52 * math.cos(t), .50 + .52 * math.sin(t), D + .22) for t in (i * math.pi / 8 for i in range(17))]
        tube(ring, .045, OAK.tinted(.8, .7, .6), 5)
        for i in range(4):
            t = i * math.pi / 4
            beam((14.35 + .5 * math.cos(t), .50 + .5 * math.sin(t), D + .22), (14.35 - .5 * math.cos(t), .50 - .5 * math.sin(t), D + .22), .05, .05, OAK, sag=0)
    greens((W + .28, 1.0), (W + .30, 6.4), (.2, D + .35), (15.7, D + .3))


def make(plan, preview):
    S = Set('barn_long', W, D, 1, seed=227, storey=H, height=9.0, types=['barn'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [7.55, 1.72, 2.02], [8.0, .8, 4.5]
    g = House(S, W, D, H=H, roof='thatch', wall='board', wood=st.OLD, stone=st.STONE, gable='boards', pitch=.98, door=(8.0, 'main'), door_h=3.02, shutter=None)
    g.wall('x', 11, 0, 7, 5, look='barn')
    S.room('granary', (12, 1, 14, 7)), S.room('animal_pens', (1, 1, 3, 6)), S.room('threshing_floor', 'auto', public=True)
    st.earth((F, F, 11.76, D))
    with part('in_floor'):
        planks(11.74, F, W - .28, D - .28, .02, M.planks_old.tinted(1.02, .82, .62), .27)
    g.inside(look='barn')
    st.row(S, 'E', (F, 2.52, 4.74), deep=3.78, down=1, blanket=1, cloth=st.RED, ends=(False, False))
    with part('in_furniture'):
        fa.stall_side(F + .02, 3.78, 4.74)
    st.loft(S, 4.25, 7.35, 7.72), work(S), granary(S)
    st.back_light((2.0, 3.2, 150), (6.4, 5.2, 170), (9.4, 3.4, 150), (13.4, 3.4, 170), (9.0, 7.4, 90))
    low = dict(low=1.30, high=.92, shutters=False, bars=(2, 2))
    spots = (('z', D, 2.9, .95), ('z', D, 12.9, .95), ('x', W, 2.1, .95), ('x', W, 6.7, .95))
    g.front(windows=tuple((*q, .8, 0, low) for q in spots), hood=False, door_w=3.2)
    st.gate_dress(S, g), st.flaps(g, tuple((*q, 2.22) for q in spots), st.OLD)
    yard(S)
    g.roofs(side=None)
    st.hay_door('x', W, g.RZ, H + .72, st.OLD), st.louvre(12.4, g.TOP, g.RZ, g.sheet, st.OLD)
    if preview:
        g.preview()
    sun()
    return S


run(make)
