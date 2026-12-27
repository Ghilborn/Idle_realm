"""Bakes one set's light into two textures and a probe grid, and exports the set for the game.

  blender -b <set.blend> --python bake_set.py -- <out_dir> <name> [--res=768] [--spp=64] [--probe=1.0] [--no-denoise] [--quick]

Scene rules (the set kit keeps them):
  - Every mesh is in a collection named part_<name>. The start of the name says when it is seen:
      roof*, front*   taken off when the hero is inside      up_in*   the upper room, seen with roof and front off
      in*, stub*      the ground floor room and the low wall left standing in front, seen with roof, front and up_* off
      anything else   always seen
  - Lights are named A.*, B.*, C.* (fire groups: hearth, lamps, other) or SUN. Glowing materials: emit_A*, emit_B*, emit_C*.
  - A material's custom property "layer" is its layer in the shared texture library; "tint" (r, g, b) multiplies it.
  - Blender axes: x = game x, y = -game y (the street side of a front plan is at the lowest y), z = up. 1 unit = 1 cell.
Writes <name>.glb, <name>_a.png (fire A, B, C), <name>_b.png (sky, sun bounce, sun direct), <name>_m.png (the same for the
mirrored placement: only the sun differs), <name>.json (ranges, probes).
"""
import bpy, sys, os, json, math, time
import numpy as np

ARG = sys.argv[sys.argv.index('--') + 1:]
OUT, NAME = ARG[0], ARG[1]
OPT = dict(a[2:].split('=') if '=' in a else (a[2:], '1') for a in ARG[2:])
RES, SPP, STEP = int(OPT.get('res', 768)), int(OPT.get('spp', 64)), float(OPT.get('probe', 1.0))
if OPT.get('quick'):  # a look in a minute, never for the game
    RES, SPP = 256, 16
HIDDEN = {'closed': (), 'in': ('roof', 'front', 'up_'), 'up_in': ('roof', 'up_front')}  # state -> parts taken off
S = bpy.context.scene
T0 = time.time()


def log(*a):
    print('[bake %6.1fs]' % (time.time() - T0), *a, flush=True)


# ---- 1. one mesh per part -------------------------------------------------------------------------------------------
parts = {}
for col in bpy.data.collections:
    if not col.name.startswith('part_'):
        continue
    obs = [o for o in col.objects if o.type == 'MESH']
    if not obs:
        continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        if o.data.users > 1:
            o.data = o.data.copy()
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.convert(target='MESH')
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.name = ob.data.name = col.name[5:]
    parts[ob.name] = ob
log('parts', {k: len(o.data.polygons) for k, o in parts.items()})
state_of = lambda n: 'up_in' if n.startswith('up_in') else 'in' if n.startswith(('in', 'stub')) else 'closed'
if not parts:
    sys.exit('FAIL no part_ collections in this file')

# ---- 2. layer and tint into the vertex colour, a second UV map for light -----------------------------------------------
for ob in parts.values():
    me = ob.data
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    info = [(m.get('layer', 0), tuple(m.get('tint', (1, 1, 1)))) if m else (0, (1, 1, 1)) for m in me.materials] or [(0, (1, 1, 1))]
    lt = np.zeros(len(me.loops), np.int32)
    for p in me.polygons:
        lt[p.loop_start:p.loop_start + p.loop_total] = p.material_index
    table = np.array([(*t, (l + .5) / 64.0) for l, t in info], np.float32)
    ca.data.foreach_set('color', table[np.clip(lt, 0, len(info) - 1)].ravel())
    me.color_attributes.active_color = ca
    while len(me.uv_layers) < 1:
        me.uv_layers.new(name='UVMap')
    uv = me.uv_layers.new(name='light')
    me.uv_layers.active = uv
bpy.ops.object.select_all(action='DESELECT')
for ob in parts.values():
    ob.select_set(True)
bpy.context.view_layer.objects.active = next(iter(parts.values()))
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin_method='ADD', margin=3.0 / RES)
bpy.ops.object.mode_set(mode='OBJECT')
log('light UVs packed')

used = 0.0
for o in parts.values():
    uv = np.empty(len(o.data.loops) * 2, np.float32)
    o.data.uv_layers['light'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    for q in o.data.polygons:
        c = uv[q.loop_start:q.loop_start + q.loop_total]
        used += abs(float(np.dot(c[:, 0], np.roll(c[:, 1], -1)) - np.dot(c[:, 1], np.roll(c[:, 0], -1)))) / 2
log('light map in use: %.0f%%' % (used * 100))

print('[bake USED %.4f'%used)
import collections
tot=0
for n,o in parts.items():
    me=o.data; uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers['light'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
    par={}
    def find(a):
        while par.setdefault(a,a)!=a: par[a]=par[par[a]]; a=par[a]
        return a
    ar=0
    for q in me.polygons:
        c=uv[q.loop_start:q.loop_start+q.loop_total]
        ar+=abs(float(np.dot(c[:,0],np.roll(c[:,1],-1))-np.dot(c[:,1],np.roll(c[:,0],-1))))/2
        k=[(me.loops[i].vertex_index,round(float(uv[i][0]),5),round(float(uv[i][1]),5)) for i in q.loop_indices]
        for z in k[1:]: par[find(z)]=find(k[0])
    m=len({find(a) for a in list(par)}); tot+=m
    print('[bake  ',n,'islands',m,'area %.4f'%ar,'px each %.0f'%(ar*1536**2/m))
print('[bake total islands',tot)
# which islands are where: small ones per square of the floor and part
o=parts.get('in_props')
