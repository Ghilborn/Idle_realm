"""The crypt's sculpted pieces (tools/world3d/fine/tomb.py, tiles crypt_a and crypt_b) in place of the plain ones of crypt.py, under the same names.

  w3 blender tools/world3d/fine/bake.py -- crypt_a;  ... crypt_b;  w3 blender tools/world3d/pieces/crypt_fine_in.py;  w3 import"""
import bpy, json, os, shutil
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
MODELS, OUT = os.path.join(ROOT, 'build', 'world3d', 'models'), os.path.join(ROOT, 'assets', 'world3d', 'pieces')
WHAT = {'a': {'sarcophagus': 'cr_sarcophagus', 'angel': 'cr_angel_statue', 'alcove': 'cr_wall_alcove'},
        'b': {'bone_niche': 'cr_wall_niche_bones', 'grille': 'cr_wall_grille', 'tomb_open': 'cr_sarcophagus_open', 'pots': 'cr_urns', 'candles': 'cr_candle_cluster', 'ring_down': 'cr_chandelier_fallen',
              'grate': 'cr_floor_grate', 'rubble': 'cr_rubble', 'bones': 'cr_bones', 'cage': 'cr_cage'}}
path = os.path.join(ROOT, 'data', 'world3d', 'pieces', 'crypt.json')
data = json.load(open(path, encoding='utf-8'))
for tile, names in WHAT.items():
    for end in ('col', 'nrm'):
        im = bpy.data.images.load(os.path.join(MODELS, 'crypt_%s_%s.png' % (tile, end)))
        im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        if im.size[0] > 1024:
            im.scale(1024, 1024)
        im.filepath_raw, im.file_format = os.path.join(OUT, 'cr_fine_%s_%s.png' % (tile, end)), 'PNG'
        im.save()
    for n, pid in names.items():
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        with bpy.data.libraries.load(os.path.join(MODELS, n + '.blend')) as (_, b):
            b.objects = [n]
        o = b.objects[0]
        bpy.context.scene.collection.objects.link(o)
        o.name = o.data.name = pid
        v = np.array([p.co for p in o.data.vertices])
        v[:, 2] -= .008
        o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
        o.data.materials.clear()
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, pid + '.glb'), export_format='GLB', use_selection=True, export_tangents=True, export_materials='NONE', export_yup=True, export_apply=True)
        e = v.max(0) - v.min(0)
        data[pid] = {'atlas': 'cr_fine_' + tile, 'size': [round(float(e[k]), 3) for k in (0, 2, 1)], 'source': 'fine:tomb.py ' + n, 'tris': sum(p.loop_total - 2 for p in o.data.polygons)}
        print('CRYPT', pid, data[pid]['tris'], data[pid]['size'], flush=True)
json.dump(data, open(path, 'w', encoding='utf-8', newline='\n'), indent=2, sort_keys=True)
