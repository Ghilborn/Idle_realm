"""Puts converted model tiles into one big picture pair for the shader (4096 x 4096).

  A:/Tools/blender/blender.exe -b --python library_models.py -- <tiles_dir> <out_dir> <array> [--tile=512] id id id ...

<array> is models_in, models_out (8 x 8 tiles of 512) or models_big (4 x 4 tiles of 1024, --tile=1024). The first id gets
layer 0. An id written as a+b+c+d is four models of 256 sharing one tile (512 only). Writes <array>_albedo.png,
<array>_nrm.png and <array>.json: {id: {"layer": n, "uv": [x, y, size]}} (uv: where in the tile the model's 0..1 lies).
An id whose tiles are not there keeps its place empty and is left out of the json.
Always give the ids in the same order and add new ones at the end: baked sets remember their layers.
"""
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
D, OUT, NAME = A[:3]
O = dict(a[2:].split('=') for a in A[3:] if a.startswith('--'))
IDS = [a for a in A[3:] if not a.startswith('--')]
T = int(O.get('tile', 512))
N = 4096 // T
if len(IDS) > (61 if N == 8 else N * N):
    sys.exit('FAIL too many models for one picture (layers 61 to 63 are the glows)')


def read(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    w = im.size[0]
    p = np.empty(w * w * 4, np.float32)
    im.pixels.foreach_get(p)
    bpy.data.images.remove(im)
    return p.reshape(w, w, 4)[::-1]  # top row first


info = {}
for kind, blank in (('col', (1, 1, 1, 1)), ('nrm', (.5, .5, .8, 1))):
    big = np.empty((4096, 4096, 4), np.float32)
    big[:] = blank
    for n, entry in enumerate(IDS):
        r, c = divmod(n, N)
        for k, i in enumerate(entry.split('+')):
            path = os.path.join(D, i + '_' + kind + '.png')
            if not os.path.isfile(path):  # not converted yet: its place stays empty and nobody else moves
                if kind == 'col':
                    print('EMPTY', i)
                continue
            p = read(path)
            w = p.shape[0]
            x, y = (k % 2) * w, (k // 2) * w
            big[r * T + y:r * T + y + w, c * T + x:c * T + x + w] = p
            info[i] = {'layer': n, 'uv': [x / T, 1 - (y + w) / T, w / T]}
    im = bpy.data.images.new(kind, 4096, 4096, alpha=kind == 'nrm')
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(big[::-1].ravel())
    im.filepath_raw = os.path.join(OUT, NAME + ('_albedo.png' if kind == 'col' else '_nrm.png'))
    im.file_format = 'PNG'
    im.save()
json.dump(info, open(os.path.join(OUT, NAME + '.json'), 'w'), indent=1)
print('ARRAY OK', NAME, len(info), 'models in', len(IDS), 'layers', flush=True)
