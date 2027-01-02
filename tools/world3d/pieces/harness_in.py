"""What a horse wears before a wagon (fine/harness.py) as pieces hn_*, with a picture array of their own, models_harness. They keep the horse's own space: laid on its bones as they are.

  w3 blender tools/world3d/fine/bake.py -- harness
  w3 blender tools/world3d/pieces/harness_in.py;  "$BLENDER" -b build/world3d/pieces/harness_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  w3 import"""
import bpy, json, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BUILD = os.path.join(ROOT, 'build', 'world3d')
LIB = os.path.join(ROOT, 'assets', 'world3d', 'library')
ARRAY = 'models_harness'
PIECES = ['collar', 'back_pad', 'breeching', 'halter', 'trace']
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sizes = {}


def piece(name, o, layer, v):
    o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
    m = bpy.data.materials.new('%s_%d' % (ARRAY, layer))
    m['layer'], m['tint'], m['shade'] = layer, (1.0, 1.0, 1.0), .30
    o.data.materials.clear()
    o.data.materials.append(m)
    k = bpy.data.collections.new('piece_' + name)
    k['high'] = 1
    bpy.context.scene.collection.children.link(k)
    k.objects.link(o)
    e = v.max(0) - v.min(0)
    sizes[name] = {'size': [round(float(e[q]), 2) for q in (0, 2, 1)], 'array': ARRAY}
    print('HARNESS', name, sum(p.loop_total - 2 for p in o.data.polygons), sizes[name]['size'], flush=True)


for i in PIECES:
    with bpy.data.libraries.load(os.path.join(BUILD, 'models', i + '.blend')) as (_, b):
        b.objects = [i]
    o = b.objects[0]
    piece('hn_' + i, o, 0, np.array([p.co for p in o.data.vertices]))
path = os.path.join(ROOT, 'data', 'world3d', 'pieces', 'street.json')
old = ''.join(l for l in open(path, encoding='utf-8').read().splitlines(True) if not any('"%s"' % n in l for n in sizes))
end = old.rstrip().rindex('}')
open(path, 'w', encoding='utf-8', newline='\n').write(old[:end].rstrip().rstrip(',') + ''.join(',\n\t%s: %s' % (json.dumps(k), json.dumps(x)) for k, x in sizes.items()) + '\n}\n')


def read(file):
    im = bpy.data.images.load(file)
    im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    b = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(b)
    return b.reshape(im.size[1], im.size[0], 4)


for end, file in (('col', '_albedo.png'), ('nrm', '_nrm.png')):
    out = read(os.path.join(BUILD, 'models', 'harness_%s.png' % end))
    im = bpy.data.images.new(end, out.shape[1], out.shape[0], alpha=end == 'nrm')
    im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw, im.file_format = os.path.join(LIB, ARRAY + file), 'PNG'
    im.save()
    s = open(os.path.join(LIB, 'models_home' + file + '.import')).read()
    s = re.sub(r'slices/vertical=\d+', 'slices/vertical=1', re.sub(r'slices/horizontal=\d+', 'slices/horizontal=1', s[s.index('[params]'):]))
    if not os.path.exists(os.path.join(LIB, ARRAY + file + '.import')):
        open(os.path.join(LIB, ARRAY + file + '.import'), 'w', newline='\n').write('[remap]\n\nimporter="2d_array_texture"\ntype="CompressedTexture2DArray"\n\n' + s)
os.makedirs(os.path.join(BUILD, 'pieces'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'pieces', 'harness_in.blend'))
