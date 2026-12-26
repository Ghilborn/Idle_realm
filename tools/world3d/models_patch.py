"""Puts single models that were converted anew into the arrays that are there, without the other models' tiles.

  blender -b --python tools/world3d/models_patch.py -- build/world3d/models trough_water wood_pile

Their pictures go to their old places in assets/world3d/library/<array>_albedo.png and _nrm.png, their meshes into tools/world3d/models_light/all.blend.
Before that look who has the model baked in already (grep for its name): the piece or set has to be built again with the new mesh.
"""
import bpy, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, '..', '..', 'assets', 'world3d', 'library')
ALL = os.path.join(HERE, 'models_light', 'all.blend')
D, *IDS = sys.argv[sys.argv.index('--') + 1:]
where = {}
for a in ('models_in', 'models_out', 'models_big', 'models_fine'):
    for i, v in json.load(open(os.path.join(LIB, a + '.json'))).items():
        where[i] = (a, v)


def read(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    w, h = im.size
    p = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(p)
    return im, p.reshape(h, w, 4)


for a in sorted({where[i][0] for i in IDS}):
    for kind, end in (('col', '_albedo.png'), ('nrm', '_nrm.png')):
        big, p = read(os.path.join(LIB, a + end))
        T = 1024 if a in ('models_big', 'models_fine') else 512
        N = p.shape[1] // T
        for i in IDS:
            if where[i][0] != a:
                continue
            _, q = read(os.path.join(D, i + '_%s.png' % kind))
            r, c = divmod(where[i][1]['layer'], N)
            u, v, k = where[i][1]['uv']
            x, y = c * T + round(u * T), p.shape[0] - (r + 1) * T + round(v * T)  # (rows from below)
            assert q.shape[0] == round(k * T), (i, q.shape, k)
            p[y:y + q.shape[0], x:x + q.shape[1]] = q
        im = bpy.data.images.new(kind, p.shape[1], p.shape[0], alpha=kind == 'nrm')
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        im.pixels.foreach_set(p.ravel())
        im.filepath_raw, im.file_format = os.path.join(LIB, a + end), 'PNG'
        im.save()
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(ALL) as (there, here):
    here.objects = [i for i in there.objects if i not in IDS]
for i in IDS:
    with bpy.data.libraries.load(os.path.join(D, i + '.blend')) as (_, b):
        b.objects = [i]
    o, (a, v) = b.objects[0], where[i]
    o.name = i
    m = o.data.materials[0]
    m['layer'], m['tint'], o['array'] = v['layer'], (1.0, 1.0, 1.0), a
    x, y, k = v['uv']
    for q in o.data.uv_layers[0].data:
        q.uv = (x + q.uv[0] * k, y + q.uv[1] * k)
for o in bpy.data.objects:
    bpy.context.scene.collection.objects.link(o)
    o.data.use_fake_user = True
for l in list(bpy.data.libraries):
    bpy.data.libraries.remove(l)
bpy.ops.wm.save_as_mainfile(filepath=ALL + '.new', compress=True, copy=True)
os.replace(ALL + '.new', ALL)
print('PATCHED', *IDS, 'of', len(bpy.data.objects), flush=True)
