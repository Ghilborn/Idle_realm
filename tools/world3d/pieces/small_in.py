"""The loose things of fine/small.py as pieces: each takes the size, foot and middle of the piece it replaces (build/audit/old_goods, else what stands in the game now).

  w3 blender tools/world3d/fine/bake.py -- goods_a;  ... -- goods_b
  w3 blender tools/world3d/pieces/stead_in.py -- --pictures      (their two layers of models_home)
  w3 blender tools/world3d/pieces/small_in.py;  "$BLENDER" -b build/world3d/pieces/small_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  w3 import"""
import bpy, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..')
sys.path[:0] = [os.path.join(HERE, '..')]
from setkit.core import BUILD, PARTS, build, part
from setkit import clutter as c

GOODS = (('goods_a', 3, 'bowl bowl_stew bread cheese candle_stub candles_brass jug goblet wine basket apples mug_empty mug_full plate plate_pork plate_chicken'.split()),
         ('goods_b', 4, 'books dice coins cards sack keg lute cloak flowers cat map rag platter_pig bottle_wicker'.split()))
FLAMES = {'candle_stub': [(0, .372)], 'candles_brass': [(-.44, 1.128), (0, 1.253), (.44, 1.128)]}
OLD = os.path.join(ROOT, 'build', 'audit', 'old_goods')


def box(path):
    bpy.ops.import_scene.gltf(filepath=path)
    o = next(q for q in bpy.context.selected_objects if q.type == 'MESH')
    v = np.array([o.matrix_world @ p.co for p in o.data.vertices])
    for q in list(bpy.context.selected_objects):
        bpy.data.objects.remove(q)
    return v.min(0), v.max(0)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    list_ = os.path.join(ROOT, 'data', 'world3d', 'pieces', 'table_goods.json')
    about = json.load(open(list_))
    for _, layer, ids in GOODS:
        for i in ids:
            a = os.path.join(OLD, i + '.glb')
            lo, hi = box(a if os.path.exists(a) else os.path.join(ROOT, 'assets', 'world3d', 'pieces', i + '.glb'))
            with bpy.data.libraries.load(os.path.join(BUILD, 'models', i + '.blend')) as (_, b):
                b.objects = [i]
            o = b.objects[0]
            v = np.array([p.co for p in o.data.vertices])
            m0, m1 = v.min(0), v.max(0)
            s = float(np.max(hi - lo) / np.max(m1 - m0))
            off = np.array([*((lo + hi) / 2)[:2], lo[2]]) - np.array([*((m0 + m1) / 2)[:2], m0[2]]) * s
            if i == 'cloak':
                off[1] = hi[1] - m1[1] * s  # (it hangs against a wall)
            o.data.vertices.foreach_set('co', (v * s + off).astype(np.float32).ravel())
            m = o.data.materials[0]
            m.name = 'home_goods_%d' % layer
            m['layer'], m['tint'], m['shade'] = layer, (1.0, 1.0, 1.0), .30
            k = bpy.data.collections.new('piece_' + i)
            bpy.context.scene.collection.children.link(k)
            k.objects.link(o)
            if i in FLAMES:
                with part('in_f_' + i):
                    for x, h in FLAMES[i]:
                        c.flame(x * s + off[0], h * s + off[2], -off[1], .62)
                f = build(PARTS['in_f_' + i])
                for q in list(f.users_collection):
                    q.objects.unlink(f)
                k.objects.link(f)
                f.data.uv_layers[0].name = o.data.uv_layers[0].name
                bpy.ops.object.select_all(action='DESELECT')
                f.select_set(True), o.select_set(True)
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.join()
            v = np.array([p.co for p in o.data.vertices])
            e = v.max(0) - v.min(0)
            about[i] = {**about[i], 'size': [round(float(e[k_]), 2) for k_ in (0, 2, 1)], 'array': 'models_home'}
            print('GOOD', i, sum(p.loop_total - 2 for p in o.data.polygons), about[i]['size'], flush=True)
    with open(list_, 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in about.items()) + '\n}\n')
    out = os.path.join(BUILD, 'pieces', 'small_in.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SMALL OK', flush=True)


main()
