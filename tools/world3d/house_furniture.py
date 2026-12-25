"""What a home needs and the tavern kit did not have, as kit pieces (stages/stage_2.md, S2-27).

  eval "$(w3 env)"; "$BLENDER" -b --python tools/world3d/house_furniture.py
  "$BLENDER" -b build/world3d/kit/house_furniture.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48
  w3 import

Each stands with its middle at 0, 0 and its front to the south, as the pieces of kit/tavern_kit.py. KitHouse.MORE says which furniture of
the generator each one is. The bed is the owner's. Forge, smelter, counter and all else of the smithy and the store: tools/world3d/pieces/stations.py (S2-08).
"""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from setkit.core import BUILD, M, PARTS, R, build, part
from setkit.build import obox
from setkit.models import place

IRON = M.iron.tinted(.55, .50, .46)


def bed():
    place('bed', 0, 0, 0, 0, None, .92)


def chest():
    obox((0, .2, 0), (.78, .4, .46), M.oak.tinted(.8, .66, .5))
    obox((0, .47, 0), (.80, .14, .48), M.oak.tinted(.9, .75, .55), taper=.82)
    for u in (-.27, .27):
        obox((u, .275, 0), (.07, .56, .50), IRON)
    obox((0, .40, .24), (.10, .12, .03), M.brass)


PIECES = {'bed_m': bed, 'chest': chest}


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
