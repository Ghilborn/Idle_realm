"""Turns a heavy TRELLIS (or other) model into a light piece: few triangles, one 512 or 256 tile, all detail kept in pictures.

  blender -b --python model_in.py -- <in.glb> <out_dir> <id> --height=1.0 [--long=1.6] --tris=900 [--tile=512]
                                     [--turn=0] [--tilt=0] [--floor=0.0] [--paint=palm] [--sheets=drop]

--height or --long: the real size in units (a person is 1.65). --turn: degrees about up, so its front looks to the street
(-y in Blender). --tilt=90 lays an upright model down (mine rails). --floor=0.03: cuts away the lowest 3% (a floor slab TRELLIS made under the thing).
--paint=palm: the model has no picture; trunk and leaves are told apart by their place and coloured.
--shell=0.015: a torn model gets one closed skin round it first, made of blocks of that size.
--sheets=drop: large flat loose sheets that TRELLIS left lying about go.
Writes <id>_col.png (RGB colour), <id>_nrm.png (normal x, normal y, roughness, cavity) and <id>.blend with the light
mesh and its UVs inside the tile. library_models.py puts the tiles into the big picture and gives each its layer.
"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT, ID = A[0], A[1], A[2]
O = dict((a[2:].split('=') + ['1'])[:2] for a in A[3:])
TILE, TRIS = int(O.get('tile', 512)), int(O.get('tris', 900))
t0 = time.time()
say = lambda *a: print('[model %5.1fs]' % (time.time() - t0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
obs = [o for o in S.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in obs:
    o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
if len(obs) > 1:
    bpy.ops.object.join()
hi = bpy.context.view_layer.objects.active
hi.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = hi.data
n = len(me.vertices)
co = np.empty(n * 3, np.float32)
me.vertices.foreach_get('co', co)
co = co.reshape(-1, 3)
if float(O.get('floor', 0)):  # the slab: everything below the cut goes
    cut = co[:, 2].min() + float(O['floor']) * np.ptp(co[:, 2])
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(me)
    bm.free()
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
if O.get('sheets') == 'drop':
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    todo, gone = set(bm.verts), []
    while todo:
        part, front = set(), [todo.pop()]
        while front:
            v = front.pop()
            part.add(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in todo:
                    todo.remove(w)
                    front.append(w)
        ext = np.ptp(np.array([v.co[:] for v in part]), axis=0)
        if ext[2] < .03 and ext[0] * ext[1] > .03:
            gone += list(part)
    say('sheets dropped,', len(gone), 'points')
    bmesh.ops.delete(bm, geom=gone, context='VERTS')
    bm.to_mesh(me)
    bm.free()
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
a = math.radians(float(O.get('tilt', 0)))
co = co @ np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]], np.float32)
a = math.radians(float(O.get('turn', 0)))
co = co @ np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]], np.float32)
lo, hi_ = co.min(0), co.max(0)
k = float(O['height']) / (hi_[2] - lo[2]) if 'height' in O else float(O.get('long', 1)) / max(hi_[0] - lo[0], hi_[1] - lo[1])
co = (co - np.array([(lo[0] + hi_[0]) / 2, (lo[1] + hi_[1]) / 2, lo[2]])) * k
me.vertices.foreach_set('co', co.astype(np.float32).ravel())
me.update()
size = np.ptp(co, 0)
say('heavy', sum(p.loop_total - 2 for p in me.polygons), 'size', [round(float(v), 2) for v in size])

if O.get('paint') == 'palm':  # no picture came with it: a brown trunk in rings, green leaves, yellower at their tips
    H = float(size[2])
    low = co[:, 2] < H * .55
    mids = np.array([np.median(co[low & (np.abs(co[:, 2] - H * h) < H * .03)][:, :2], axis=0) for h in np.linspace(.05, .5, 10)])
    fit = [np.polyfit(np.linspace(.05, .5, 10) * H, mids[:, q], 2) for q in (0, 1)]
    off = np.hypot(*[co[:, q] - np.polyval(fit[q], np.minimum(co[:, 2], H * .8)) for q in (0, 1)])
    thick = float(np.percentile(off[co[:, 2] < H * .3], 60))  # (the leaves hang down to under half its height)
    top = np.array([np.polyval(fit[0], H * .8), np.polyval(fit[1], H * .8)])
    wood = ((off < thick * 1.25) & (co[:, 2] < H * .7)) | (co[:, 2] < H * .3)
    out = np.clip(np.hypot(co[:, 0] - top[0], co[:, 1] - top[1]) / (max(size[0], size[1]) * .5), 0, 1)[:, None]
    ring = (.82 + .18 * np.sin(co[:, 2] * 38 + 1.5 * np.sin(co[:, 0] * 25)))[:, None]
    leaf = np.array([.052, .115, .022]) * (1 - out) + np.array([.20, .24, .055]) * out
    paint = np.where(wood[:, None], np.array([.215, .135, .078]) * ring, leaf)
    layer = me.color_attributes.new('paint', 'FLOAT_COLOR', 'POINT')
    layer.data.foreach_set('color', np.concatenate([paint, np.ones((n, 1))], 1).astype(np.float32).ravel())
    pm = bpy.data.materials.new('paint')
    pm.use_nodes = True
    at = pm.node_tree.nodes.new('ShaderNodeAttribute')
    at.attribute_name = 'paint'
    pm.node_tree.links.new(at.outputs['Color'], next(x for x in pm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    me.materials.clear()
    me.materials.append(pm)

# the light copy: weld, thin out, drop faces on the ground, unwrap
lo_ob = hi.copy()
lo_ob.data = me.copy()
S.collection.objects.link(lo_ob)
bpy.ops.object.select_all(action='DESELECT')
lo_ob.select_set(True)
bpy.context.view_layer.objects.active = lo_ob
m = lo_ob.modifiers.new('w', 'WELD')
m.merge_threshold = float(size.max()) * 1e-4
bpy.ops.object.modifier_apply(modifier='w')
if 'shell' in O:  # a torn or see-through model: one closed skin round all of it, made of blocks of this size
    m = lo_ob.modifiers.new('t', 'SOLIDIFY')  # (skins thinner than a block would be lost)
    m.thickness, m.offset = float(O['shell']) * 2.5, 0
    bpy.ops.object.modifier_apply(modifier='t')
    m = lo_ob.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size = 'VOXEL', float(O['shell'])
    bpy.ops.object.modifier_apply(modifier='r')
for ratio in (None, None):  # twice: the first pass welds loose shells badly, the second hits the number
    have = sum(p.loop_total - 2 for p in lo_ob.data.polygons)
    if have > TRIS:
        m = lo_ob.modifiers.new('d', 'DECIMATE')
        m.ratio = TRIS / have
        bpy.ops.object.modifier_apply(modifier='d')
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
lm = lo_ob.data
if O.get('turn_out', '1') != '0':  # loose shells: whatever looks inwards is turned round, what nobody can see from either side goes
    import bmesh
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    bm.from_mesh(lm)
    tree = BVHTree.FromBMesh(bm)
    g = math.pi * (3 - 5 ** .5)
    rays = [Vector((math.cos(g * i) * math.sqrt(1 - z * z), math.sin(g * i) * math.sqrt(1 - z * z), z)) for i in range(60) for z in (1 - (2 * i + 1) / 60,)]
    far, near = float(size.max()) * 3, float(size.max()) * 1.5e-3
    turned_, hidden = [], []
    for f in bm.faces:
        mid = f.calc_center_median()
        free = [sum(tree.ray_cast(mid + f.normal * s * near, r, far)[0] is None for r in rays if r.dot(f.normal * s) > .05) for s in (1, -1)]
        if max(free) == 0:
            hidden.append(f)
        elif free[1] > free[0]:
            turned_.append(f)
    if len(turned_) + len(hidden) > .02 * len(bm.faces):
        say('turned round', len(turned_), 'hidden', len(hidden), 'of', len(bm.faces))
        bmesh.ops.reverse_faces(bm, faces=turned_)
        bmesh.ops.delete(bm, geom=hidden, context='FACES')
        bm.to_mesh(lm)
    bm.free()
while lm.uv_layers:
    lm.uv_layers.remove(lm.uv_layers[0])
lm.uv_layers.new(name='UVMap')
lm.uv_layers[0].active_render = True
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=min(0.01, 0.12 / math.sqrt(TRIS)), area_weight=0.3)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
light = sum(p.loop_total - 2 for p in lm.polygons)
say('light', light, 'triangles')

# detail from the heavy one into pictures
S.render.engine = 'CYCLES'
S.cycles.samples = 16
S.render.bake.use_selected_to_active = True
S.render.bake.cage_extrusion = float(size.max()) * 0.03
S.render.bake.max_ray_distance = float(size.max()) * 0.08
S.render.bake.margin = 6
mat = bpy.data.materials.new('model_' + ID)
mat.use_nodes = True
lm.materials.clear()
lm.materials.append(mat)
img_node = mat.node_tree.nodes.new('ShaderNodeTexImage')
mat.node_tree.nodes.active = img_node


def bake(kind, res, colour, samples):
    im = bpy.data.images.new(kind, res, res, alpha=False, float_buffer=not colour)
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    img_node.image = im
    S.cycles.samples = samples
    bpy.ops.object.select_all(action='DESELECT')
    hi.select_set(True)
    lo_ob.select_set(True)
    bpy.context.view_layer.objects.active = lo_ob
    if colour:
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
    else:
        bpy.ops.object.bake(type=kind)
    px = np.empty(res * res * 4, np.float32)
    im.pixels.foreach_get(px)
    say('baked', kind)
    return px.reshape(res, res, 4)


for hm in hi.data.materials:  # metal has no diffuse colour: read the picture as plain paint
    for nd in hm.node_tree.nodes if hm and hm.use_nodes else []:
        if nd.type == 'BSDF_PRINCIPLED':
            for name in ('Metallic', 'Alpha'):
                for l in list(nd.inputs[name].links):
                    hm.node_tree.links.remove(l)
            nd.inputs['Metallic'].default_value = 0.0
            nd.inputs['Alpha'].default_value = 1.0
col = bake('COLOUR', TILE, True, 4)
nrm = bake('NORMAL', TILE, False, 4)
ao = bake('AO', TILE, False, 24)
os.makedirs(OUT, exist_ok=True)


def save(arr, name, alpha):
    im = bpy.data.images.new(name, TILE, TILE, alpha=alpha)
    im.colorspace_settings.name = 'Non-Color' if alpha else 'sRGB'
    im.alpha_mode = 'CHANNEL_PACKED' if alpha else 'NONE'
    im.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, name + '.png')
    im.file_format = 'PNG'
    im.save()


save(col, ID + '_col', False)
pack = nrm.copy()
pack[:, :, 2] = float(O.get('rough', 0.75))
pack[:, :, 3] = ao[:, :, :3].mean(axis=2)
save(pack, ID + '_nrm', True)
mat['layer'], mat['tint'] = 0, (1.0, 1.0, 1.0)
heavy_mesh = hi.data
if O.get('keep') is None:
    bpy.data.objects.remove(hi)
    bpy.data.meshes.remove(heavy_mesh)
lo_ob.name = lm.name = ID
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, ID + '.blend'))
full = float((col[:, :, :3].max(axis=2) >= .004).mean())
say('done; %.0f%% of the tile is used' % (full * 100))
print('MODEL OK' if light <= TRIS * 1.15 and full > .4 else 'MODEL POOR: more triangles than asked for, or a badly used tile', flush=True)
