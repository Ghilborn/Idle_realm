"""The fish for the game: assets/world3d/fish/fish_skins.png (one picture for all thirty, 4 x 8 tiles of 256 x 128) and fish_<kind>.glb (the light bodies that swim, named by id;
with --show also <id>_show, a finer one to be looked at close up).
  ~/w3cloud/venv/bin/python tools/world3d/fish/make_game.py [river lake ...] [--show]      (without a name: all that are there)"""
import sys; sys.dont_write_bytecode = True
import os, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy, numpy as np
from PIL import Image
import shape
from paint import W, H

OUT = os.path.join(HERE, '..', '..', '..', 'assets', 'world3d', 'fish')
KINDS = ['ocean', 'deep_ocean', 'river', 'lake', 'oasis', 'marsh']  # Fishing.KINDS
TILE = (256, 128)
os.makedirs(OUT, exist_ok=True)
atlas = os.path.join(OUT, 'fish_skins.png')
sheet = np.zeros((TILE[1] * 8, TILE[0] * 4, 4), np.uint8)
if os.path.exists(atlas):
    old = np.array(Image.open(atlas).convert('RGBA'))
    sheet = old if old.shape == sheet.shape else sheet
for kind in [a for a in sys.argv[1:] if a[0] != '-'] or [k for k in KINDS if os.path.exists(os.path.join(HERE, k + '.py'))]:
    for x in list(bpy.data.objects):
        bpy.data.objects.remove(x)
    for i, make in enumerate(importlib.import_module(kind).ALL):
        f = make()
        n = KINDS.index(kind) * 5 + i
        col, row = n % 4, n // 4
        c = f['skin'](f)[0]
        # colours run out under the cut edges, so that no dark rim shows when it is drawn small
        a = c[..., 3:]
        rgb = c[..., :3]
        big = Image.fromarray((np.clip(np.dstack([rgb, a]), 0, 1) * 255).astype(np.uint8))
        small = np.array(Image.merge('RGBA', [x.resize(TILE, Image.LANCZOS) for x in big.split()]))
        sheet[row * TILE[1]:(row + 1) * TILE[1], col * TILE[0]:(col + 1) * TILE[0]] = small
        for what, name in ((False, f['id']), (True, f['id'] + '_show'))[:2 if '--show' in sys.argv else 1]:
            f['tail_fine'] = what
            v, uv, q, k = shape.build(f, 'show' if what else False)
            if f.get('flat') and not what:  # lies on its side, its right side up
                v = np.stack([-v[:, 1], v[:, 0], v[:, 2]], -1)
            me = bpy.data.meshes.new(name)
            tris = []
            for p in q.tolist():
                p = list(dict.fromkeys(p))
                tris += [p] if len(p) == 3 else [[p[0], p[1], p[2]], [p[0], p[2], p[3]]]
            tris = [t for t in tris if np.linalg.norm(np.cross(v[t[1]] - v[t[0]], v[t[2]] - v[t[0]])) > 1e-8]
            me.from_pydata([(x, -z, y) for x, y, z in v], [], tris)
            li = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get('vertex_index', li)
            at = np.stack([(col + np.clip(uv[:, 0], .001, .999)) / 4, 1 - (row + np.clip(1 - uv[:, 1], .003, .997)) / 8], -1)
            me.uv_layers.new(name='uv').data.foreach_set('uv', at[li].astype(np.float32).ravel())
            me.uv_layers.new(name='kind').data.foreach_set('uv', np.stack([k / 2, np.full_like(k, float(bool(f.get('flat'))))], -1)[li].astype(np.float32).ravel())
            me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            print('FISH', kind, name, len(tris), 'triangles', len(v), 'points')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'fish_%s.glb' % kind), export_format='GLB', export_materials='NONE', export_animations=False, export_yup=True, export_normals=True)
Image.fromarray(sheet).save(atlas, optimize=True)
print('atlas', os.path.getsize(atlas))
