"""The trade stations of setkit/craft.py as pieces of the asset list: bread oven, quern, tanning rack, the tailor's cutting table.

  blender -b --python tools/world3d/pieces/craft_in.py;  blender -b build/world3d/pieces/craft_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  then import"""
import bpy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit.core import BUILD, PARTS, build, part
from setkit import craft as t


def oven():
    t.oven(True), t.oven_props(True)


MAKE = {'tr_oven': oven, 'tr_quern': t.quern, 'tr_tanning_rack': t.tanning_rack, 'tr_cutting_table': t.cutting_table}
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for i, make in MAKE.items():
    with part('in_' + i):
        make()
    o = build(PARTS['in_' + i])
    c = bpy.data.collections.new('piece_' + i)
    bpy.context.scene.collection.children.link(c)
    for q in list(o.users_collection):
        q.objects.unlink(o)
    c.objects.link(o)
    print('PIECE', i, sum(p.loop_total - 2 for p in o.data.polygons), [round(v, 2) for v in o.dimensions], flush=True)
os.makedirs(os.path.join(BUILD, 'pieces'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'pieces', 'craft_in.blend'))
