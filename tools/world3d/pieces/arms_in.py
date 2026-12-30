"""The pieces of fine/arms2.py (weapons and armour of the second tier on show) into the game: their two tiles become layers 16 and 17 of models_home, a fifth row of the picture; the
sixteen layers before them stay as they are.

  "$BLENDER" -b --python tools/world3d/fine/bake.py -- arms_b;   ... -- arms_c
  "$BLENDER" -b --python tools/world3d/pieces/arms_in.py
  "$BLENDER" -b build/world3d/pieces/arms_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48;   then Godot --import and kit_numbers.gd"""
import bpy, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
D, LIB = os.path.join(ROOT, 'build', 'world3d', 'models'), os.path.join(ROOT, 'assets', 'world3d', 'library', 'models_home')
LAYERS = {'arms_b': (16, ('suit_plate', 'suit_leather', 'armour_table', 'shield_wall', 'axe_wall', 'bow_wall')),
          'arms_c': (17, ('blade_wall', 'spear_wall', 'weapon_rack', 'sword_table', 'bow_table', 'quiver')),
          'clothes_a': (18, ('wear_gown_table', 'wear_coat_table', 'armour_flat'))}                                   # fine/clothes.py
if '--' in sys.argv:                                               # only these:  ... arms_in.py -- clothes_a
    LAYERS = {t: LAYERS[t] for t in sys.argv[sys.argv.index('--') + 1:]}


def read(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    return im


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for end, file in (('col', '_albedo.png'), ('nrm', '_nrm.png')):
    old = read(LIB + file)
    w, h = old.size
    a = np.empty(w * h * 4, np.float32)
    old.pixels.foreach_get(a)
    out = np.zeros((5120, 4096, 4), np.float32)
    out[..., 3] = 1
    out[1024:] = a.reshape(h, w, 4)[h - 4096:]                 # (rows from below: the first four rows of layers are the upper ones)
    if h == 5120:
        out[:1024] = a.reshape(h, w, 4)[:1024]
    for t, (l, _) in LAYERS.items():
        im = read(os.path.join(D, '%s_%s.png' % (t, end)))
        im.scale(1024, 1024)
        b = np.empty(1024 * 1024 * 4, np.float32)
        im.pixels.foreach_get(b)
        x = 1024 * (l % 4)
        out[:1024, x:x + 1024] = b.reshape(1024, 1024, 4)
    im = bpy.data.images.new(end, 4096, 5120, alpha=end == 'nrm')
    im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw, im.file_format = LIB + file, 'PNG'
    im.save()
    s = open(LIB + file + '.import').read()
    open(LIB + file + '.import', 'w', newline='\n').write(re.sub(r'slices/vertical=\d+', 'slices/vertical=5', s))
for t, (l, names) in LAYERS.items():
    for n in names:
        n = n if n.startswith('wear_') else 't2_' + n
        with bpy.data.libraries.load(os.path.join(D, n + '.blend')) as (_, b):
            b.objects = [n]
        o = b.objects[0]
        m = o.data.materials[0]
        m['layer'], m['tint'], m['shade'] = l, (1.0, 1.0, 1.0), .25
        k = bpy.data.collections.new('piece_home_' + n)
        bpy.context.scene.collection.children.link(k)
        k.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'build', 'world3d', 'pieces', 'arms_in.blend'))
print('ARMS OK', flush=True)
