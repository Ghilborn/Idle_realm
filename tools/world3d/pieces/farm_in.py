"""What a farm has inside as pieces of the asset list: a butter churn, a cradle, a ham in its net, a mat of straw;
and a barn: plough, hay fork, scythe, hurdle, hay rack, the side of a horse's stall.

  blender -b --python tools/world3d/pieces/farm_in.py;  blender -b build/world3d/pieces/farm_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  then import"""
import bpy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit.core import BUILD, PARTS, build, part
from setkit import farm as k

MAKE = {'fa_churn': lambda: k.churn(0, 0, 0), 'fa_cradle': lambda: k.cradle(None, 0, 0, 0), 'fa_ham': lambda: k.ham(0, .52, 0), 'fa_straw_mat': lambda: k.mat(0, 0, 1.2, 1.9),
        'fa_plough': lambda: k.plough(0, 0), 'fa_hay_fork': lambda: k.hay_fork((0, 0, 0), (.25, 1.65, 0)), 'fa_scythe': lambda: k.scythe(0, 0, .75), 'fa_hurdle': lambda: k.hurdle((-.45, 0), (.45, 0)),
        'fa_hay_rack': lambda: k.hay_rack(-.72, .72, 0), 'fa_stall_side': lambda: k.stall_side(0, 3.5, 0)}
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(MAKE)  # (names after -- : only these)
for i, make in ((i, MAKE[i]) for i in ONLY):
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
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'pieces', 'farm_in.blend'))
