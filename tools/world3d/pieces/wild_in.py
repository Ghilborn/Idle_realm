"""The wild plants of fine/wild.py and the wreck of fine/wreck.py as pieces (layers 6 and 7 of models_home).

  w3 blender tools/world3d/fine/bake.py -- wild;  w3 blender tools/world3d/pieces/stead_in.py -- --pictures --only=none
  w3 blender tools/world3d/pieces/wild_in.py;  "$BLENDER" -b build/world3d/pieces/wild_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  w3 import"""
import bpy, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..')
BUILD = os.path.join(ROOT, 'build', 'world3d')
SIZE = {'wild_berries': .90, 'chanterelle': .60, 'aloe': .84, 'wreck': 1.0, 'gate': 1.0, **{n: 1.0 for n in ('gibbet', 'burnt_palm_a', 'burnt_palm_b', 'burnt_log', 'burnt_well', 'burnt_wall', 'maw_step')}}
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sizes = {}
for i, s in SIZE.items():
    with bpy.data.libraries.load(os.path.join(BUILD, 'models', i + '.blend')) as (_, b):
        b.objects = [i]
    o = b.objects[0]
    v = np.array([p.co for p in o.data.vertices]) * s
    v[:, 2] -= 0 if i == 'maw_step' else .012
    o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
    m = o.data.materials[0]
    i, layer = ('pl_' + i, 6) if i in ('wild_berries', 'chanterelle', 'aloe') else ('st_' + i, {'wreck': 7, 'gate': 13}.get(i, 12))
    m.name = 'home_wild_%d' % layer
    m['layer'], m['tint'], m['shade'] = layer, (1.0, 1.0, 1.0), .30
    k = bpy.data.collections.new('piece_' + i)
    bpy.context.scene.collection.children.link(k)
    k.objects.link(o)
    e = v.max(0) - v.min(0)
    sizes[i] = {'size': [round(float(e[q]), 2) for q in (0, 2, 1)], 'array': 'models_home'}
    print('WILD', i, sum(p.loop_total - 2 for p in o.data.polygons), sizes[i]['size'], flush=True)
path = os.path.join(ROOT, 'data', 'world3d', 'pieces', 'street.json')
old = open(path, encoding='utf-8').read()
lines = ''.join(',\n\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in sizes.items())
old = ''.join(l for l in old.splitlines(True) if '"pl_' not in l and not any('"st_%s"' % n in l for n in SIZE))
if lines:
    end = old.rstrip().rindex('}')
    open(path, 'w', encoding='utf-8', newline='\n').write(old[:end].rstrip().rstrip(',') + lines + '\n}\n')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'pieces', 'wild_in.blend'))
