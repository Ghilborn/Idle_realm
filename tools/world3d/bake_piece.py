"""Bakes how open to the sky each corner of a small piece is into its vertex colours, for pieces that are placed many
times and have no light map of their own (city walls, fences, kerbs, bridges, dungeon walls, props, trees).

  blender -b <pieces.blend> --python bake_piece.py -- <out_dir> [--spp=48] [--inset]

inset: for faces whose corners lie under other parts (plaster behind beams), which would come out dark all over: each corner looks at
the sky from a little towards the middle of its face, and from further in where it still sees nothing.

Every collection piece_<id> becomes <out_dir>/<id>.glb. Material properties "layer" and "tint" as in bake_set.py.
COLOR.rgb = tint x openness, COLOR.a = layer. A property "shade" (.75) says how much darker its shut-in corners get. A floor is put under each piece so its foot darkens.
"""
import bpy, sys, os
import numpy as np
ARG = sys.argv[sys.argv.index('--') + 1:]
OUT = ARG[0]
OPT = dict((a[2:].split('=') + [''])[:2] for a in ARG[1:])
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.samples = int(OPT.get('spp', 48))
if S.world is None:
    S.world = bpy.data.worlds.new('w')
os.makedirs(OUT, exist_ok=True)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -.001))
floor = bpy.context.object


def bake_inset(ob, me, ca):
    n = len(me.loops)
    co, vi, no = np.empty(len(me.vertices) * 3), np.empty(n, int), np.empty(len(me.polygons) * 3)
    me.vertices.foreach_get('co', co), me.loops.foreach_get('vertex_index', vi), me.polygons.foreach_get('normal', no)
    corner, no = co.reshape(-1, 3)[vi], no.reshape(-1, 3)
    faces = [range(p.loop_start, p.loop_start + p.loop_total) for p in me.polygons]
    best = np.zeros((n, 4), np.float32)
    for inset in (.2, .45, .7):
        at = corner.copy()
        for f, nor in zip(faces, no):
            k = slice(f.start, f.stop)
            at[k] += (at[k].mean(0) - at[k]) * inset + nor * .003
        m = bpy.data.meshes.new('inset')
        m.from_pydata(at.tolist(), [], faces)
        a = m.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        m.color_attributes.active_color = a
        o = bpy.data.objects.new('inset', m)
        S.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='AO')
        v = np.empty(n * 4, np.float32)
        a.data.foreach_get('color', v)
        v = v.reshape(-1, 4)
        shut = best[:, 0] < .2
        best[shut] = np.maximum(best, v)[shut]
        bpy.data.objects.remove(o)
    ca.data.foreach_set('color', best.ravel())
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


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
    if 'inset' in OPT or c.get('inset'):
        bake_inset(ob, me, ca)
    else:
        bpy.ops.object.bake(type='AO')
    v = np.empty(len(me.loops) * 4, np.float32)
    ca.data.foreach_get('color', v)
    v = v.reshape(-1, 4)
    info = [(m.get('layer', 0), tuple(m.get('tint', (1, 1, 1)))) if m else (0, (1, 1, 1)) for m in me.materials] or [(0, (1, 1, 1))]
    shade = np.array([m.get('shade', .75) if m else .75 for m in me.materials] or [.75], np.float32)
    mi = np.zeros(len(me.loops), np.int32)
    for p in me.polygons:
        mi[p.loop_start:p.loop_start + p.loop_total] = p.material_index
    tint = np.array([t for _, t in info], np.float32)[mi]
    v[:, :3] = tint * (1 - shade[mi, None] * (1 - np.clip(v[:, :3], 0, 1)))
    if 'Tone' in me.attributes:  # (setkit.core.dress(): a colour for each corner)
        tone, vi = np.empty(len(me.vertices) * 4, np.float32), np.empty(len(me.loops), np.int32)
        me.attributes['Tone'].data.foreach_get('color', tone), me.loops.foreach_get('vertex_index', vi)
        v[:, :3] *= tone.reshape(-1, 4)[vi, :3]
        me.attributes.remove(me.attributes['Tone'])
        ca = me.color_attributes['Col']
    v[:, 3] = np.array([(l + .5) / 64 for l, _ in info], np.float32)[mi]
    ca.data.foreach_set('color', v.ravel())
    me.materials.clear()  # one surface, one draw call: the layers are in the colours now
    me.polygons.foreach_set('material_index', [0] * len(me.polygons))
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ob.name + '.glb'), use_selection=True, export_format='GLB', export_yup=True,
                              export_materials='PLACEHOLDER', export_vertex_color='ACTIVE', export_animations=False)
    print('PIECE', ob.name, 'triangles', sum(p.loop_total - 2 for p in me.polygons), flush=True)
