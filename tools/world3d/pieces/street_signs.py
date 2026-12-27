"""The 35 shop signs as pieces of the house kit: their models (fine/signs.py) from the light copies, ready for bake_piece.py.
  blender -b --python tools/world3d/pieces/street_signs.py         writes build/world3d/kit/signs.blend
  blender -b build/world3d/kit/signs.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=32
Then import, and tools/world3d/kit_numbers.gd. data/building_kit.json "kit4": "signs" and "signs3d" say which building has which."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import bpy
from setkit.core import BUILD, PARTS, R, build, part
from setkit.models import place

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for i in json.load(open(os.path.join(HERE, '..', '..', '..', 'assets', 'world3d', 'library', 'models_fine.json'))):
    if i.startswith('sign_'):
        R.seed(i)
        with part('in_' + i):
            place(i, 0, 0, 0)
for name, p in list(PARTS.items()):
    if p.f:
        o = build(p)
        o.users_collection[0].name = 'piece_' + name[3:-2]
        o.users_collection[0]['high'] = True
        print('SIGN', name[3:-2], sum(len(f) - 2 for f in p.f), flush=True)
os.makedirs(os.path.join(BUILD, 'kit'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'kit', 'signs.blend'))
