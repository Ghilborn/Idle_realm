"""The corner barn: the approved barn (barn_porch.py) with its gate wing at the east end, so that the house is an L that shelters a yard in the west. Two horses stand at the
back wall in the west, the hay loft lies beside them, the wing is the threshing floor with the farmer's bench on its west wall.

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   N N N N g h h L s s w s #      N horse stalls  g grain  h hay under the loft  L ladder  s shelves, saddle  w wardrobe for the tools
  1   N N N N . . . . . . . . #
  2   N N N N . . . . . . . . #
  3   N N N N . . . . . . . b #      b bales
  4   . . . . g g . . . . . b #      g heap of threshed grain
  5   c c . . . . . . p p . . #      c cart  p plough
  6   # # # # # # . . . . . . #
  7                 w . . . b #      w workbench on the wing's west wall   b barrels
  8      wagon      w . . . k #      k sacks
  9                 o . . . . #      o grindstone
  0                 # # # D # #
One floor. The door cell is the middle of two leaves, 3.2 wide and 3 high.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, stalls as st  # noqa: E402
from setkit.again import House, greens  # noqa: E402
from setkit.bring import bring, own, swung  # noqa: E402
f, c, o = furniture, clutter, outside
F, H = .30, 3.2
W, D, ZB, XA = 13, 11, 7, 7
OAK = M.oak.tinted(.85, .66, .50)


def work(S):
    with part('in_furniture'):
        own(S, 'home_barrel_grain', 4.98, .74, scale=1.05)
        bring('out_hay_bale', 6.05, 0, .92, 94, .92, wear=st.HAY), S.piece('hay', (5, 0), (2, 1), 'S')
        own(S, 'sn_shelf_ropes', 9.45, F + .52, 'S', scale=(.92, .92, 1.0), wear=OAK, tag='shelf')
        bring('home_saddle', 10.72, 0, .95, -14, 1.0, wear=M.leather.tinted(.95, .66, .46)), S.piece('saddle', (10, 0), (1, 1), 'S')
        own(S, 'home_wardrobe', 11.75, F + .40, 'S', scale=.88, tag='wardrobe', tint=(1.1, 1.0, .9))
        for x, h, z, t in ((11.95, 0, 3.15, 3), (11.93, 0, 4.20, -4), (11.92, .58, 3.68, 8)):
            bring('out_hay_bale', x, h, z, t, .90, wear=st.HAY)
        S.piece('hay', (11, 3), (1, 2), 'W')
        bring('st_cart_lo', 1.45, 0, 5.62, 2, .92, wear=M.oak.tinted(.90, .70, .52)), S.piece('cart', (0, 5), (2, 1), 'E')
        fa.plough(8.95, 4.95, 12), S.piece('plough', (8, 5), (2, 1), 'S')
        # the bench, its tools over it
        place('st_workbench', XA + F + .46, 0, 8.10, 'E', scale=.95), S.piece('table', (XA, 7), (1, 2), 'E'), place('home_tool_wall', XA + F + .54, .42, 8.10, 'E', scale=1.0)
        place('home_grindstone', 7.98, 0, 9.72, 'E', scale=1.0), S.piece('grindstone', (7, 9), (1, 1), 'E')
        f.barrel(S, (11, 7), at=(11.95, 7.42), s=1.0), f.barrel(S, at=(11.92, 6.70), s=.9, plan=False)
        own(S, 'fine_sacks', 11.85, 8.75, 'W', scale=1.0)
    with part('in_props'):
        for x, z, s in ((1.30, 5.48, 1.0), (1.72, 5.72, .9)):
            f.sack(S, at=(x, z), h=.46, s=s * .85, plan=False)
        gold = M.straw.tinted(1.25, .98, .52)
        lathe([(.62, 0), (.50, .10), (.30, .24), (.10, .34), (0, .36)], (5.55, 0, 4.85), gold, 13, squash=.9), S.piece('grain', (5, 4), (1, 1), 'E')
        fa.hay_fork((4.95, 0, 1.95), (4.80, 1.66, 1.66)), fa.scythe(10.15, F + .16, 1.32)
        tube([(5.95, .03, 5.65), (6.95, .03, 5.92)], .022, M.oak, 5), tube([(6.96, .03, 5.92), (7.06, .035, 5.86)], .010, M.rope, 3), tube([(7.07, .035, 5.86), (7.40, .035, 5.56)], .032, M.oak.tinted(.8, .7, .6), 5)
        place('fine_bucket', 2.62, 0, 4.42, 30), place('home_basket_grain', 11.95, 0, 5.55, 40, scale=1.1), place('home_basket_roots', 8.65, 0, 1.35, 10), place('fine_broom', 7.72, 0, 7.05, 90)
        fa.litter(6.6, 2.4, 1.3, .7, n=32), fa.litter(9.8, 3.0, 1.4, 1.0, n=28), fa.litter(10.0, 7.4, 1.3, .9, n=22), fa.litter(3.2, 5.2, 1.3, .6, n=18)
        c.lantern(S, 7.95, 1.72, 2.02, 300, 1.35, group='A', hang=.50), beam((7.95, 2.30, 1.66), (7.95, 2.30, 2.10), .06, .07, M.iron, sag=0)
        c.candle(S, XA + F + .55, .92, 8.62, 20), o.wall_lamp(S, 'x', XA + F + .06, 9.35, 2.0, 34), o.wall_lamp(S, 'z', F, 10.15, 2.25, 32), o.wall_lamp(S, 'z', F + .1, 2.48, 2.15, 32), o.wall_lamp(S, 'x', F + .1, 4.9, 2.1, 32)


def yard(S):
    with part('base'):
        flat([(.3, -.07, 10.7), (XA - .25, -.07, 10.7), (XA - .25, -.07, ZB + .1), (.3, -.07, ZB + .1)], M.dirt.tinted(1.0, .88, .74))
        fa.litter(3.0, 9.9, 2.6, .7, -.05, 22), c.logs_pile(W + .08, -.08, 2.55, 1.9, .85, .42, 'z', .085)
    with part('front_wall'):
        place('wagon_full', 2.95, -.08, 8.85, 90, scale=1.45)
        f.barrel(S, at=(6.45, 7.52), plan=False, h=-.09), f.crate(S, None, at=(6.42, 8.38), h=-.08, s=.70, turn=6, plan=False)
    greens((W + .28, 1.0), (W + .30, 6.4), (.2, ZB + .25), (6.6, D + .1))


def make(plan, preview):
    S = Set('barn_corner', W, D, 1, seed=229, storey=H, height=9.0, types=['barn'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [7.95, 1.72, 2.02], [7.2, .8, 5.0]
    g = House(S, W, D, north=7.5, ZB=ZB, wing=(XA, W), H=H, roof='thatch', wall='board', wood=st.OLD, stone=st.STONE, gable='boards', pitch=1.10, wpitch=1.02, door=(10.0, 'wing'), door_h=3.02, shutter=None)
    S.room('animal_pens', (1, 1, 4, 3)), S.room('threshing_floor', 'auto', public=True)
    st.earth((F, F, W - .28, ZB - .02), (XA + F, ZB - .02, W - .28, D))
    g.inside(look='barn')
    st.row(S, 'S', (F, 2.48, 4.66), down=1, blanket=1, cloth=st.RED, ends=(False, False), first='trough')
    with part('in_furniture'):
        swung(lambda: fa.stall_side(F + .02, 3.80, 0), lambda a, h, b: (4.66 - b, h, a))
    st.loft(S, 4.82, 7.75, 8.12), work(S)
    st.back_light((2.4, 4.6, 140), (6.6, 4.0, 160), (10.4, 3.2, 160), (10.0, 8.6, 150))
    low = dict(low=1.30, high=.92, shutters=False, bars=(2, 2))
    spots = (('z', ZB, 1.7, .95), ('z', ZB, 4.6, .95), ('x', W, 2.1, .95), ('x', W, 5.5, .95), ('x', W, 8.9, .95))
    g.front(windows=tuple((*q, .8, 0, low) for q in spots), hood=False, door_w=3.2)
    st.gate_dress(S, g), st.flaps(g, tuple((*q, 2.22) for q in spots), st.OLD)
    yard(S)
    g.roofs(win=None, side=None)
    st.hay_door('z', g.GZ, g.RX, H + .80, st.OLD), st.louvre(3.4, g.TOP, g.RZ, g.sheet, st.OLD)
    if preview:
        g.preview()
    sun()
    return S


run(make)
