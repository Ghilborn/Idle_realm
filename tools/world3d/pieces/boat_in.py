"""What the hero's boat carries (fine/boat_gear.py) as pieces bt_*, with a picture array of their own, models_boat: its tile and the one of the owner's wall lantern.

  w3 blender tools/world3d/fine/bake.py -- boat_gear
  w3 blender tools/world3d/pieces/boat_in.py;  "$BLENDER" -b build/world3d/pieces/boat_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  w3 import"""
import bpy, json, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BUILD = os.path.join(ROOT, 'build', 'world3d')
LIB = os.path.join(ROOT, 'assets', 'world3d', 'library')
ARRAY = 'models_boat'
PIECES = {'sweep_oar': 1.0, 'oar_pins': 1.0, 'stern_staff': 1.0, 'line_float': .25, 'stern_rim': 1.0}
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
    print('BOAT', name, sum(p.loop_total - 2 for p in o.data.polygons), sizes[name]['size'], flush=True)


for i, s in PIECES.items():
    with bpy.data.libraries.load(os.path.join(BUILD, 'models', i + '.blend')) as (_, b):
        b.objects = [i]
    o = b.objects[0]
    piece('bt_' + i, o, 0, np.array([p.co for p in o.data.vertices]) * s)
with bpy.data.libraries.load(os.path.join(ROOT, 'tools', 'world3d', 'models_light', 'all.blend')) as (_, b):
    b.objects = ['lantern_wall']
o = b.objects[0]
bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.objects.active = o
o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.context.scene.collection.objects.unlink(o)
v = np.array([p.co for p in o.data.vertices])
v -= [(v[:, 0].min() + v[:, 0].max()) / 2, v[:, 1].max(), v[:, 2].min()]  # its back at y = 0
about = json.load(open(os.path.join(LIB, 'models_in.json')))['lantern_wall']
uv = np.empty(len(o.data.loops) * 2, np.float32)
o.data.uv_layers[0].data.foreach_get('uv', uv)
uv = uv.reshape(-1, 2)
print('lantern uv', uv.min(0), uv.max(0), about)
piece('bt_lantern', o, 1, v)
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
    whole = read(os.path.join(LIB, 'models_in' + file))
    l = about['layer']
    GRID = int(next(q for q in open(os.path.join(LIB, 'models_in' + file + '.import')).read().splitlines() if q.startswith('slices/horizontal')).split('=')[1])
    side = whole.shape[1] // GRID
    y = whole.shape[0] - (l // GRID + 1) * side
    tile = whole[y:y + side, l % GRID * side:(l % GRID + 1) * side]
    if side != 1024:
        tile = np.repeat(np.repeat(tile, 1024 // side, 0), 1024 // side, 1)
    out = np.concatenate([read(os.path.join(BUILD, 'models', 'boat_gear_%s.png' % end)), tile], 1)
    im = bpy.data.images.new(end, out.shape[1], 1024, alpha=end == 'nrm')
    im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw, im.file_format = os.path.join(LIB, ARRAY + file), 'PNG'
    im.save()
    s = open(os.path.join(LIB, 'models_home' + file + '.import')).read()
    s = re.sub(r'slices/vertical=\d+', 'slices/vertical=1', re.sub(r'slices/horizontal=\d+', 'slices/horizontal=2', s[s.index('[params]'):]))
    if not os.path.exists(os.path.join(LIB, ARRAY + file + '.import')):
        open(os.path.join(LIB, ARRAY + file + '.import'), 'w', newline='\n').write('[remap]\n\nimporter="2d_array_texture"\ntype="CompressedTexture2DArray"\n\n' + s)
os.makedirs(os.path.join(BUILD, 'pieces'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'pieces', 'boat_in.blend'))
