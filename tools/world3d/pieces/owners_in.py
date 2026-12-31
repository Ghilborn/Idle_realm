"""The owner's indoor models, and the finely made things, as pieces for the rooms of any house (S3-19).

  w3 blender tools/world3d/pieces/owners_in.py
  eval "$(w3 env)"; "$BLENDER" -b build/world3d/pieces/owners_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48
  w3 import; w3 godot --headless --script res://tools/world3d/kit_numbers.gd

They all lie in tools/world3d/models_light/all.blend already (MODELS.md); this puts each on height 0 round the middle of its cell with its front to the south, and
what hangs on a wall with its back at z = -.5. Names: <id>_m wears models_in, fine_<id> models_fine, out_<id> models_out (kit.json "own").
"""
import bpy, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit.core import BUILD, PARTS, R, build, part
from setkit import models
from setkit.models import place

ROOM = {  # id: turn (its front to the south)
    'fireplace': 0, 'table_gambling': 0, 'shelf_bottles': 0, 'shelf_herbs': 0, 'shelf_plain': 0, 'st_alchemist': 0, 'st_cauldron': 0, 'st_cooking_pot': 0, 'st_enchanter': 0,
    'st_fletcher': 0, 'st_workbench': 0, 'st_oven': 0, 'st_flue': 0, 'st_quern': 0, 'st_tanning_rack': 0, 'st_cutting_table': 0, 'st_loom': 0, 'st_scribe': 0, 'st_spinning': 0, 'training_dummy': 0, 'archery_target': 0, 'chest': 0, 'floor_light': 0, 'skull_mounted': 0,
    'portrait_man': 0, 'portrait_woman': 0, 'shield_swords': 0, 'clock': 0, 'lantern_wall': 0, 'shackles': 0, 'tapestry': 0, 'torch_wall': 0}
FINE = ('barrow', 'bench', 'brazier', 'broom', 'bucket', 'chest_shut', 'chest_open', 'crates', 'ladder', 'log_stack', 'one_sack', 'ore_heap', 'sacks', 'tub', 'laundry')
OUT = ('hay_bale', 'rope_bundle', 'wood_pile', 'net_pile', 'trough_water', 'trough_feed')
WALL = {'shelf_bottles', 'shelf_herbs', 'shelf_plain', 'skull_mounted', 'portrait_man', 'portrait_woman', 'shield_swords', 'clock', 'lantern_wall', 'shackles', 'tapestry', 'torch_wall'}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    names = {}
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)  # (these alone)
    for i in list(ROOM) + list(FINE) + list(OUT):
        if only and i not in only:
            continue
        R.seed(i)
        v, array = models._load(i)[1], models._load(i)[5]
        lo, hi = v.min(0), v.max(0)
        x, h, z = -(lo[0] + hi[0]) / 2, -lo[1], -(lo[2] + hi[2]) / 2
        if i in WALL:
            z = -.5 - lo[2]
        name = {'models_in': '%s_m', 'models_fine': 'fine_%s', 'models_out': 'out_%s'}[array] % i
        with part('in_' + i):
            place(i, x, h, z, ROOM.get(i, 0), (1, 1, 1))
        names['in_' + i] = name
    for name, p in list(PARTS.items()):
        o = build(p)
        if o is not None:
            key = name if name in names else name[:-2]
            o.users_collection[0].name = 'piece_' + names[key]
            for m in o.data.materials:
                m['shade'] = .3
    out = os.path.join(BUILD, 'pieces', 'owners_in.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('OWNERS OK', len(names), flush=True)


main()
