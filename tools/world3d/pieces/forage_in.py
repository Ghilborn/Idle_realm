"""What grows and stands in the wild (fine/forage.py, fine/woods.py, fine/wayside.py) as pieces: pl_* the plants to gather, wo_* what lies in a wood and beside a road. Each
lot has a picture array of its own: models_wild, models_woods, models_wayside; co_* the beach, ca_* and de_* the desert, ha_* the harbour.

  w3 blender tools/world3d/fine/bake.py -- wild_b wild_c woods wayside
  w3 blender tools/world3d/pieces/forage_in.py;  "$BLENDER" -b build/world3d/pieces/forage_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces;  w3 import"""
import bpy, json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BUILD = os.path.join(ROOT, 'build', 'world3d')
LIB = os.path.join(ROOT, 'assets', 'world3d', 'library')
ARRAYS = {'models_wild': ['wild_b', 'wild_c'], 'models_woods': ['woods'], 'models_wayside': ['wayside'], 'models_strand': ['strand', 'shells'], 'models_caravan': ['caravan'], 'models_ruins': ['ruins', 'ruins_b', 'ruins_c'], 'models_dock': ['dock', 'boats', 'quay']}
HARBOUR = ('dock', 'boats', 'quay')
PACKED = {'shells': ['shell_a', 'shell_b', 'starfish']}  # layers made of up to four small tiles
SIZE = {'nightshade': ('wild_b', .86), 'cattail': ('wild_b', .84), 'morel': ('wild_b', .78), 'skunk_cabbage': ('wild_b', .78), 'desert_truffle': ('wild_c', .80), 'ginseng': ('wild_c', .92), 'blood_moss': ('wild_c', .74), 'silk_cocoon': ('wild_c', .86),
        'fallen_log': ('woods', 1.0), 'old_stump': ('woods', 1.15), 'cut_stump': ('woods', 1.0), 'bough': ('woods', 1.0), 'bramble': ('woods', 1.15),
        'shrine': ('wayside', 1.0), 'milestone': ('wayside', 1.0),
        'driftwood': ('strand', 1.1), 'kelp': ('strand', .80), 'crab': ('strand', .30), 'tide_rocks': ('strand', 1.35), 'cattails': ('strand', 1.0), 'shell_a': ('shells', .26), 'shell_b': ('shells', .24), 'starfish': ('shells', .30),
        'nomad_tent': ('caravan', 1.0), 'tea_rug': ('caravan', 1.0), 'packs': ('caravan', 1.0), 'palm_lantern': ('caravan', .80), 'cook_fire': ('caravan', 1.0), 'seats': ('caravan', 1.0), 'ruin_gate': ('ruins', 1.0), 'ruin_tower': ('ruins_b', 1.0), 'ruin_fallen_shrine': ('ruins_b', 1.0), 'ruin_pyramid': ('ruins_c', 1.0), 'ruin_colonnade': ('ruins_c', 1.0),
        'deck_a': ('dock', 1.0), 'deck_b': ('dock', 1.0), 'pier_beam': ('dock', 1.0), 'pier_post': ('dock', 1.0), 'pier_rope': ('dock', 1.0), 'pier_rail': ('dock', 1.0), 'pier_ladder': ('dock', 1.0), 'cog': ('boats', 1.0), 'rowboat': ('boats', 1.0),
        **{i: ('quay', 1.0) for i in ('pier_ramp', 'gate_post', 'gate_beam', 'gate_sign', 'quay_a', 'quay_b', 'quay_corner')}}  # tile, how large
ARRAY = {t: (a, l) for a, tiles in ARRAYS.items() for l, t in enumerate(tiles)}
name = lambda i: ('pl_' if SIZE[i][0].startswith('wild') else 'co_' if ARRAY[SIZE[i][0]][0] == 'models_strand' else 'ca_' if SIZE[i][0] == 'caravan' else 'de_' if SIZE[i][0].startswith('ruins') else 'ha_' if SIZE[i][0] in HARBOUR else 'wo_') + i
quarter = lambda k: (.5 * (k % 2), .5 * (k // 2))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sizes = {}
for i, (tile, s) in SIZE.items():
    array, layer = ARRAY[tile]
    with bpy.data.libraries.load(os.path.join(BUILD, 'models', i + '.blend')) as (_, b):
        b.objects = [i]
    o = b.objects[0]
    v = np.array([p.co for p in o.data.vertices]) * s
    v[:, 2] -= .012 * (tile not in HARBOUR)
    o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
    if tile in PACKED:
        a, b = quarter(PACKED[tile].index(i))
        uv = np.empty(len(o.data.loops) * 2, np.float32)
        o.data.uv_layers[0].data.foreach_get('uv', uv)
        o.data.uv_layers[0].data.foreach_set('uv', (uv.reshape(-1, 2) * .5 + (a, b)).astype(np.float32).ravel())
    m = o.data.materials[0]
    m.name = '%s_%d' % (array, layer)
    m['layer'], m['tint'], m['shade'] = layer, (1.0, 1.0, 1.0), .30
    k = bpy.data.collections.new('piece_' + name(i))
    bpy.context.scene.collection.children.link(k)
    k.objects.link(o)
    e = v.max(0) - v.min(0)
    sizes[name(i)] = {'size': [round(float(e[q]), 2) for q in (0, 2, 1)], 'array': array}
    print('FORAGE', i, sum(p.loop_total - 2 for p in o.data.polygons), sizes[name(i)]['size'], flush=True)
path = os.path.join(ROOT, 'data', 'world3d', 'pieces', 'street.json')
old = ''.join(l for l in open(path, encoding='utf-8').read().splitlines(True) if not any('"%s"' % n in l for n in sizes))
end = old.rstrip().rindex('}')
open(path, 'w', encoding='utf-8', newline='\n').write(old[:end].rstrip().rstrip(',') + ''.join(',\n\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in sizes.items()) + '\n}\n')
for array, tiles in ARRAYS.items():
    path = os.path.join(LIB, array)
    for end, file in (('col', '_albedo.png'), ('nrm', '_nrm.png')):
        out = np.zeros((1024, 1024 * len(tiles), 4), np.float32)
        out[..., 3] = 1
        for l, n in enumerate(tiles):
            for k, part in enumerate(PACKED.get(n, [n])):
                w = 512 if n in PACKED else 1024
                x, y = (round(q * 1024) for q in quarter(k)) if n in PACKED else (0, 0)
                im = bpy.data.images.load(os.path.join(BUILD, 'models', '%s_%s.png' % (part, end)))
                im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
                im.scale(w, w)
                b = np.empty(w * w * 4, np.float32)
                im.pixels.foreach_get(b)
                out[y:y + w, 1024 * l + x:1024 * l + x + w] = b.reshape(w, w, 4)
        im = bpy.data.images.new(end, out.shape[1], 1024, alpha=end == 'nrm')
        im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        im.pixels.foreach_set(out.ravel())
        im.filepath_raw, im.file_format = path + file, 'PNG'
        im.save()
        old = open(path + file + '.import').read() if os.path.exists(path + file + '.import') else ''
        if 'slices/horizontal=%d\n' % len(tiles) not in old:  # (as the other arrays are imported)
            s = open(os.path.join(ROOT, 'assets', 'world3d', 'library', 'models_home' + file + '.import')).read()
            s = s[s.index('[params]'):].replace('slices/horizontal=4', 'slices/horizontal=%d' % len(tiles)).replace('slices/vertical=4', 'slices/vertical=1')
            open(path + file + '.import', 'w', newline='\n').write('[remap]\n\nimporter="2d_array_texture"\ntype="CompressedTexture2DArray"\n\n' + s)
os.makedirs(os.path.join(BUILD, 'pieces'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'pieces', 'forage_in.blend'))
