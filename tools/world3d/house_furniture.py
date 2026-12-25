"""What a home, a smithy and a shop need and the tavern kit did not have, as kit pieces (stages/stage_2.md, S2-27).

  eval "$(w3 env)"; "$BLENDER" -b --python tools/world3d/house_furniture.py
  "$BLENDER" -b build/world3d/kit/house_furniture.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48
  w3 import

Each stands with its middle at 0, 0 and its front to the south, as the pieces of kit/tavern_kit.py. KitHouse.MORE says which furniture of
the generator each one is. The bed is the owner's. Forge, smelter, chest and counter are plain stand-ins until the owner's stations are
here (S1-23) and S2-08 has made the smithy and the store.
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from setkit.core import BUILD, M, PARTS, R, build, glow, part
from setkit.build import beam, box, flat, lathe, obox, rock, stones
from setkit.models import place

IRON = M.iron.tinted(.55, .50, .46)
SOOT = M.brick.tinted(.38, .32, .30)


def bed():
    place('bed', 0, 0, 0, 0, None, .92)


def chest():
    obox((0, .2, 0), (.78, .4, .46), M.oak.tinted(.8, .66, .5))
    obox((0, .47, 0), (.80, .14, .48), M.oak.tinted(.9, .75, .55), taper=.82)
    for u in (-.27, .27):
        obox((u, .275, 0), (.07, .56, .50), IRON)
    obox((0, .40, .24), (.10, .12, .03), M.brass)


def shop_counter():
    """One cell of a counter: any number stand beside each other."""
    for i in range(4):
        beam((-.375 + i * .25, .06, .17), (-.375 + i * .25, .92, .17), .245, .05, M.oak.tinted(.86, .68, .52), sag=0, up=(0, 0, 1))
    box(-.5, .0, -.16, .5, .10, .20, M.beam, 'x')
    box(-.5, .84, -.18, .5, .92, .21, M.beam, 'x')
    box(-.5, .92, -.27, .5, .99, .29, M.oak.tinted(1.0, .80, .60), 'x')


def hood(w, d, h0, h1, top):
    """A chimney hood over a fire: four slanting faces, the back on the wall."""
    a = [(-w, h0, d), (w, h0, d), (w, h0, -.48), (-w, h0, -.48)]
    b = [(-top, h1, -.48 + top * 1.5), (top, h1, -.48 + top * 1.5), (top, h1, -.48), (-top, h1, -.48)]
    for i in (0, 1, 3):
        j = (i + 1) % 4
        flat([a[i], a[j], b[j], b[i]], M.iron.tinted(.50, .47, .46))
    beam((-w - .03, h0, d), (w + .03, h0, d), .06, .09, IRON, sag=0)
    for s in (-1, 1):
        beam((s * w, h0, d), (s * w, h0, -.48), .06, .09, IRON, sag=0)


def forge():
    """Two cells wide, its back on a wall: a stone hearth at working height, live coals, the bellows beside it."""
    stones((-.95, 0, .36), (1, 0, 0), (0, 1, 0), 1.42, .78, M.fieldstone, (.28, .18), .05, .02, skew=.02)
    stones((.47, 0, .36), (0, 0, -1), (0, 1, 0), .84, .78, M.fieldstone, (.28, .18), .05, .02, skew=.02)
    stones((-.95, 0, -.48), (0, 0, 1), (0, 1, 0), .84, .78, M.fieldstone, (.28, .18), .05, .02, skew=.02)
    for x0, z0, x1, z1 in ((-.98, .16, .50, .40), (-.98, -.48, -.74, .16), (.26, -.48, .50, .16)):
        box(x0, .76, z0, x1, .87, z1, M.rough_stone, 'x')
    flat([(-.74, .78, .16), (.26, .78, .16), (.26, .78, -.48), (-.74, .78, -.48)], SOOT)
    for i in range(15):  # coals, the middle ones alight
        a, r = R.uniform(0, 6.28), math.sqrt(i / 15)
        rock((-.24 + math.cos(a) * r * .40, .81, -.15 + math.sin(a) * r * .24), .11, glow('A', level=.17) if i < 7 else M.slate.tinted(.30, .28, .28))
    hood(.60, .10, 1.42, 1.95, .17)
    box(-.17, 1.95, -.48, .17, 2.40, -.20, M.iron.tinted(.50, .47, .46))
    for i, (y, w) in enumerate(((.42, .40), (.56, .36), (.70, .30))):  # the bellows
        obox((.74, y, -.10), (w, .10, .66), M.leather.tinted(.60, .42, .30) if i % 2 == 0 else M.leather.tinted(.44, .30, .22), rx=-4)
    obox((.74, .78, -.10), (.36, .05, .72), M.oak.tinted(.8, .62, .46), rx=-4)
    for s in (-1, 1):
        beam((.74 + s * .20, 0, -.10), (.74 + s * .20, .72, -.10), .06, .06, M.beam, sag=0)
    for i in range(3):  # tongs and a poker lean on it
        beam((-.70 + i * .13, .10, .46), (-.66 + i * .13, .92, .40), .022, .022, IRON, sag=0)


def smelter():
    """A round brick shaft with a glowing mouth, about one and a half cells wide."""
    lathe([(.66, 0), (.68, .30), (.62, .75), (.48, 1.15), (.34, 1.45), (.31, 1.72), (.36, 1.78), (.36, 1.84), (.25, 1.84), (.23, 1.60)], (0, 0, -.12), M.rough_stone.tinted(.62, .57, .53), 14)
    for y, r in ((.32, .69), (.98, .565)):
        lathe([(r, y - .035), (r + .015, y), (r, y + .035)], (0, 0, -.12), IRON, 14, cap=False)
    obox((0, .32, .54), (.62, .64, .14), M.rough_stone)
    obox((0, .30, .60), (.36, .40, .06), glow('A', level=.13))
    for i in range(7):
        rock((R.uniform(-.30, .30), .05, R.uniform(.68, .82)), .10, glow('A', level=.12) if i < 2 else M.slate.tinted(.30, .28, .28))
    box(-.20, .0, .62, .20, .06, .92, M.flagstone, 'x')


PIECES = {'bed_m': bed, 'chest': chest, 'shop_counter': shop_counter, 'forge': forge, 'smelter': smelter}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for n, (i, make) in enumerate(PIECES.items()):
        R.seed(n + 30)
        with part('in_' + i.removesuffix('_m')):
            make()
    for name, p in list(PARTS.items()):
        o = build(p)
        if o is not None:
            o.users_collection[0].name = 'piece_' + name[3:]
    out = os.path.join(BUILD, 'kit', 'house_furniture.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('FURNITURE OK', len(PIECES))


main()
