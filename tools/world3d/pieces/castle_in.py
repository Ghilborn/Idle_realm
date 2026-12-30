"""The castle's own things as pieces of the asset list: the ruler's canopy, a heraldic banner, the great chandelier, the steps of a throne.

  blender -b --python tools/world3d/pieces/castle_in.py;  blender -b build/world3d/pieces/castle_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  then import"""
import bpy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit.core import BUILD, PARTS, build, part
from setkit import castle as k

MAKE = {'ca_canopy': lambda: k.canopy(0, 0, -.55, 2.5, 2.42, 1.05), 'ca_banner': lambda: k.banner(0, 2.2, -.05, .92, 1.9), 'ca_chandelier': lambda: k.chandelier(None, 0, .16, 0, .82, 0, chain=.6),
        'ca_dais': lambda: k.dais(-1.5, 1.5, -1.4, .6, 3, .14, .36)}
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
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'pieces', 'castle_in.blend'))
