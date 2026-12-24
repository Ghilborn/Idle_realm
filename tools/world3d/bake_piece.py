"""Bakes how open to the sky each corner of a small piece is into its vertex colours, for pieces that are placed many
times and have no light map of their own (city walls, fences, kerbs, bridges, dungeon walls, props, trees).

  blender -b <pieces.blend> --python bake_piece.py -- <out_dir> [--spp=48]

Every collection piece_<id> becomes <out_dir>/<id>.glb. Material properties "layer" and "tint" as in bake_set.py.
COLOR.rgb = tint x openness, COLOR.a = layer. A floor is put under each piece so its foot darkens.
"""
import bpy, sys, os
import numpy as np
ARG = sys.argv[sys.argv.index('--') + 1:]
OUT = ARG[0]
OPT = dict(a[2:].split('=') for a in ARG[1:])
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.samples = int(OPT.get('spp', 48))
if S.world is None:
    S.world = bpy.data.worlds.new('w')
os.makedirs(OUT, exist_ok=True)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -.001))
floor = bpy.context.object
cols = [c for c in bpy.data.collections if c.name.startswith('piece_')]
for c in cols:
    for k in cols:
        for o in k.objects:
            o.hide_render = k != c
    floor.hide_render = bool(c.get('high'))  # (roofs, upper walls: nothing lies under them)
    obs = [o for o in c.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.data = o.data.copy()
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.convert(target='MESH')
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    ob.name = me.name = c.name[6:]
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    me.color_attributes.active_color = ca
    S.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='AO')
    v = np.empty(len(me.loops) * 4, np.float32)
    ca.data.foreach_get('color', v)
    v = v.reshape(-1, 4)
    info = [(m.get('layer', 0), tuple(m.get('tint', (1, 1, 1)))) if m else (0, (1, 1, 1)) for m in me.materials] or [(0, (1, 1, 1))]
    mi = np.zeros(len(me.loops), np.int32)
    for p in me.polygons:
        mi[p.loop_start:p.loop_start + p.loop_total] = p.material_index
    tint = np.array([t for _, t in info], np.float32)[mi]
    v[:, :3] = tint * (0.25 + 0.75 * np.clip(v[:, :3], 0, 1))
    v[:, 3] = np.array([(l + .5) / 64 for l, _ in info], np.float32)[mi]
    ca.data.foreach_set('color', v.ravel())
    me.materials.clear()  # one surface, one draw call: the layers are in the colours now
    me.polygons.foreach_set('material_index', [0] * len(me.polygons))
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ob.name + '.glb'), use_selection=True, export_format='GLB', export_yup=True,
                              export_materials='PLACEHOLDER', export_vertex_color='ACTIVE', export_animations=False)
    print('PIECE', ob.name, 'triangles', sum(p.loop_total - 2 for p in me.polygons), flush=True)
