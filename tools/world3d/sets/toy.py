"""The toy room: 6 x 5 cells, one of everything small. It tests the kit, the bake, the gate and the engine side in a minute.

  0 1 2 3 4 5      # wall row   F hearth   t table   c chair   D door   b barrel
0 # # F F # #
1 # . . . . #
2 # . t t . #
3 # . c . . b
4 # # # D # #
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
f, c, o = furniture, clutter, outside


def make(plan, preview):
    S = Set('toy', 6, 5, seed=1, height=3.4, types=['toy'], plan=plan, res=512)
    W, D, H = 6, 5, 2.2
    S.set_door(3, 4, (3, 3))
    S.room('taproom', public=True)
    S.focal = [3.0, .5, .6]
    S.view = [3.0, .6, 2.5]
    with part('in_floor'):
        planks(.15, .15, W - .15, D - .15)
    with part('in_walls'):
        timber_wall('z', .15, 0, W, 0, H, posts=(.1, 1.7, 4.3, 5.9))
        timber_wall('x', .15, 0, D, 0, H, posts=(.1, 2.4, 4.9), braces=((.2, .3, 1.2, 2.0),))
        stone_block(2.0, 0, .1, 4.0, 1.5, .7)
        stone_block(2.3, 1.5, .1, 3.7, H, .55)
    with part('in_props'):
        c.hearth_fire(S, 3.0, 0, 1.0, .2, 120, (0, 0, 1))
        f.table(S, (2, 2), (2, 1))
        f.chair(S, (2, 3), 'N')
        f.barrel(S, (4, 1), s=.8)
        c.candle(S, 4.9, 0, 3.7, 12, .6)
        c.bottles(2.2, 1.52, .35, .8)
    with part('front_wall'):
        timber_wall('z', D, 0, W, .35, H, posts=(.1, 2.9, 4.1, 5.9), holes=((3.0, 4.0, .35, 1.95),))
        timber_wall('x', W, 0, D, .35, H, posts=(.1, 2.5, 4.9))
    with part('stub'):
        stones((0, 0, D), (1, 0, 0), (0, 1, 0), 3.0, .35)
        stones((4, 0, D), (1, 0, 0), (0, 1, 0), 2.0, .35)
        stones((W, 0, D), (0, 0, -1), (0, 1, 0), D, .35)
        for q in (((0, D - .3, 3, D)), ((4, D - .3, 6, D)), ((W - .3, 0, W, D - .3))):
            flat([(q[0], .35, q[3]), (q[2], .35, q[3]), (q[2], .35, q[1]), (q[0], .35, q[1])], M.rough_stone)
    slope(-.3, W + .3, (H + 1.5, 1.6), (H - .1, D + .35), 'roof_%d', parts=5)
    S.spill((3.5, .5, 4.4))
    sun()
    return S


run(make)
