"""Pieces for the rooms of farms, trades and halls put together from the owner's own models and approved ones (S3-20 to S3-30): nothing here is modelled anew.

  w3 blender tools/world3d/pieces/stead_in.py
  "$BLENDER" -b build/world3d/pieces/stead_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48;  then w3 import and kit_numbers.gd

out_ wears models_out, fine_ models_fine, _m models_in, home_ models_home (its layers from 2 on: the saddle of the horses and what fine/ bakes for the rooms; --pictures writes them)."""
import bpy, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..'))
from setkit.core import BUILD, PARTS, R, build, part
from setkit import clutter, models
from setkit.models import place


def shaped(i, to, sx=1, sy=1, sz=1):
    """The owner's model squeezed one way: an iron fence as high as a cage."""
    h = models._load(i)
    models._have[to] = (h[0], h[1] * (sx, sy, sz), *h[2:])
    return to


def stall():
    """A horse's box: his fence on both sides, his feeding trough at the wall, a heap from his hay stack, a bale."""
    f = shaped('fence_wood', 'side', 1.17, 1.12, 1)
    place(f, -.45, 0, 0, 90)  # (the next box closes the other side)
    place('trough_feed', 0, 0, -.66, 90, None, .54)
    place('hay_stack', .10, 0, -.02, 30, None, .20)
    place('hay_bale', -.14, 0, .36, 74, None, .55)


def ring_side():
    place(shaped('fence_wood', 'low', .64, .72, 1), 0, 0, 0)


def ring():
    """The ring: his fence round three paces of floor, open at the corner toward the viewer."""
    f = shaped('fence_wood', 'low2', .93, .74, 1)
    for a in (-.75, .75):
        place(f, a, 0, -1.48, 0), place(f, -1.48, 0, a, 90)
    place(f, -.75, 0, 1.48, 0), place(f, 1.48, 0, -.75, 90)


def cell_bars():
    place(shaped('fence_iron', 'bars', .505, .98, .9), 0, 0, 0)


def flag():
    place('flag_market', 0, 0, 0, 0, None, .66)


def bed(tint, s=1.0):
    return lambda: place('bed', 0, 0, 0, 0, tint, s)


def boat():
    """His rowing boat drawn up for mending, a tub of pitch and a bucket beside it."""
    place('row_boat', 0, .04, 0, 0, None, .97, 7)
    place('tub', .95, 0, .70, 20, None, .62)
    place('bucket', -.80, 0, .66, 0, None, .8)


def own(path, scale, at, layer, turn=0, stand=None):
    """A model with a picture of its own that has become a layer of models_home."""
    def go(name):
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, path))
        o = max((q for q in bpy.context.selected_objects if q.type == 'MESH'), key=lambda q: len(q.data.polygons))
        for q in list(bpy.data.objects):
            if q.type != 'MESH' or (q != o and q.name.startswith('Icosphere')):
                bpy.data.objects.remove(q)
        bpy.context.view_layer.objects.active = o
        o.parent = None
        many = len(o.data.polygons)
        if many > 3000:
            m = o.modifiers.new('less', 'DECIMATE')
            m.ratio = 1500 / many
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True)
            bpy.ops.object.modifier_apply(modifier='less')
        me = o.data
        w = np.array([o.matrix_world @ v.co for v in me.vertices])
        c = (w.min(0) + w.max(0)) / 2
        a = np.radians(turn)
        w = (w - (c[0], c[1], w[:, 2].min())) @ np.array([(np.cos(a), np.sin(a), 0), (-np.sin(a), np.cos(a), 0), (0, 0, 1)]) * scale + at
        o.matrix_world.identity()
        me.vertices.foreach_set('co', w.astype(np.float32).ravel())
        me.materials.clear()
        mat = bpy.data.materials.new(name)
        mat['layer'], mat['tint'], mat['shade'] = layer, (1.0, 1.0, 1.0), .25
        me.materials.append(mat)
        me.polygons.foreach_set('material_index', [0] * len(me.polygons))
        o.name = name
        k = bpy.data.collections.new('piece_' + name)
        bpy.context.scene.collection.children.link(k)
        for q in list(o.users_collection):
            q.objects.unlink(o)
        k.objects.link(o)
        if stand:  # (the saddle on a bench of the approved home set)
            bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets', 'world3d', 'kit', stand + '.glb'))
            q = next(x for x in bpy.context.selected_objects if x.type == 'MESH')
            q.parent = None
            q.matrix_world.identity()
            q.data.materials.clear()
            m2 = bpy.data.materials.new(stand)
            m2['layer'], m2['tint'], m2['shade'] = 0, (.8, .8, .8), .25
            q.data.materials.append(m2)
            v = np.array([x.co for x in q.data.vertices])
            v = v[:, [1, 0, 2]] * (.62, .50, 1.28)
            q.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
            q.data.flip_normals()
            for c2 in list(q.users_collection):
                c2.objects.unlink(q)
            k.objects.link(q)
            bpy.ops.object.select_all(action='DESELECT')
            q.select_set(True), o.select_set(True)
            bpy.context.view_layer.objects.active = o
            o.data.uv_layers[0].name = q.data.uv_layers[0].name = 'UVMap'
            bpy.ops.object.join()
        return o
    return go


MADE = {'out_stall': stall, 'out_ring_side': ring_side, 'out_cell_bars': cell_bars, 'out_ring': ring, 'out_flag': flag, 'out_hay_stack': lambda: place('hay_stack', 0, 0, 0, 0, None, .62), 'fine_boat': boat,
        'sick_bed_m': bed((.90, 1.0, 1.12)), 'straw_bed_m': bed((.60, .47, .35), .92), 'bunk_m': bed((.80, .72, .66), .96)}
HALL = {**{n: 5 for n in ('fish_table', 'plank_stack', 'mirror', 'dress_form', 'altar', 'throne')}, 'column': 8, 'column_banner': 8, **{n: 9 for n in ('sideboard', 'wine_rack', 'folding_screen', 'potted_tree', 'globe', 'lectern')},
        **{n: 10 for n in ('brew_table', 'kitchen_table', 'jewel_case', 'map_table')},
        **{n: 11 for n in ('shield_wall', 'axe_wall', 'bow_wall', 'suit_plate', 'suit_steel', 'suit_leather')}, 'gibbet': 12, **{n: 14 for n in ('bow_table', 'wood_table', 'clothes_table', 'chains', 'stocks', 'cell_grille', 'cell_gate', 'stage', 'ring_rail', 'ring_gate')}, **{n: 15 for n in ('four_poster', 'hide_rug', 'key_board')}}  # fine/hall.py, castle.py and rooms.py -> layer
OWN = {'home_saddle': own('assets/hero3d/horse/saddles/trail.glb', .95, (0, .02, .46), 2, stand='home_dining_bench')}


def pictures():
    """The layers of models_home in one picture, four to a row: home, trade, saddle, then what fine/ bakes (--pictures)."""
    lib = os.path.join(ROOT, 'assets', 'world3d', 'library', 'models_home')
    from_ = [('saddle', 'assets/hero3d/horse/saddles/trail_saddle_%s.webp')] + [(n, 'build/world3d/models/%s_%%s.png' % n) for n in NEW]
    for end, file in (('col', '_albedo.png'), ('nrm', '_nrm.png')):
        def read(path):
            im = bpy.data.images.load(os.path.abspath(path))
            im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
            return im
        old = read(lib + file)
        a = np.empty(old.size[0] * old.size[1] * 4, np.float32)
        old.pixels.foreach_get(a)
        a = a.reshape(old.size[1], old.size[0], 4)
        rows = (len(from_) + 5) // 4
        out = np.zeros((1024 * rows, 4096, 4), np.float32)
        out[..., 3] = 1
        out[-1024:, :2048] = a[-1024:, :2048]  # (the first row is the upper one)
        for k, (n, path) in enumerate(from_):
            im = read(os.path.join(ROOT, path % end))
            im.scale(1024, 1024)
            b = np.empty(1024 * 1024 * 4, np.float32)
            im.pixels.foreach_get(b)
            b = b.reshape(1024, 1024, 4)
            if end == 'nrm' and n == 'saddle':  # (a plain normal map: roughness and shade as leather has them)
                b[..., 2], b[..., 3] = .62, 1
            l = k + 2
            out[1024 * (rows - 1 - l // 4):1024 * (rows - l // 4), 1024 * (l % 4):1024 * (l % 4 + 1)] = b
        im = bpy.data.images.new(end, 4096, 1024 * rows, alpha=end == 'nrm')
        im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        im.pixels.foreach_set(out.ravel())
        im.filepath_raw, im.file_format = os.path.abspath(lib + file), 'PNG'
        im.save()
        s = open(lib + file + '.import').read()
        import re
        open(lib + file + '.import', 'w', newline='\n').write(re.sub(r'slices/vertical=\d+', 'slices/vertical=%d' % rows, re.sub(r'slices/horizontal=\d+', 'slices/horizontal=4', s)))


NEW = ('goods_a', 'goods_b', 'hall', 'wild', 'wreck', 'castle_a', 'rooms_a', 'rooms_b', 'arms_a', 'deep_a', 'gate_a', 'show_a', 'lodge_a')  # tiles of fine/ that become layers 3 to 15


def main():
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for n, f in MADE.items():
        if not only or n in only:
            R.seed(n)
            with part('in_' + n):
                f()
    for name, p in list(PARTS.items()):
        o = build(p)
        if o is not None:
            key = name if name[3:] in MADE else name[:-2]
            o.users_collection[0].name = 'piece_' + key[3:]
            for m in o.data.materials:
                m['shade'] = .3
    for n, f in OWN.items():
        if not only or n in only:
            print('OWN', n, len(f(n).data.polygons), flush=True)
    for n in HALL:
        if not only or 'home_' + n in only:
            with bpy.data.libraries.load(os.path.join(BUILD, 'models', n + '.blend')) as (_, b):
                b.objects = [n]
            o = b.objects[0]
            m = o.data.materials[0]
            m['layer'], m['tint'], m['shade'] = HALL[n], (1.0, 1.0, 1.0), .25
            k = bpy.data.collections.new('piece_home_' + n)
            bpy.context.scene.collection.children.link(k)
            k.objects.link(o)
            if n == 'altar':  # (its candles burn)
                with part('in_f_altar'):
                    for x, y, h in ((.62, .18, .34), (.74, .04, .26), (.57, -.02, .19)):
                        for w in (-1, 1):
                            clutter.flame(w * x, .925 + .8 * h, -y, .62)
                f = build(PARTS['in_f_altar'])
                for q in list(f.users_collection):
                    q.objects.unlink(f)
                k.objects.link(f)
                f.data.uv_layers[0].name = o.data.uv_layers[0].name
                bpy.ops.object.select_all(action='DESELECT')
                f.select_set(True), o.select_set(True)
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.join()
    if '--pictures' in sys.argv:
        pictures()
    out = os.path.join(BUILD, 'pieces', 'stead_in.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('STEAD OK', flush=True)


main()
