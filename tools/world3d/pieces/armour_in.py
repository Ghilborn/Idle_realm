"""The heroes' armour as wares for the market stalls (S2-11): parts of the outfits, cut at the upper arm, and their weapons, each one light skin with a tile of its own.
The folder also holds assets/hero3d/items/<item>_t<1 to 4> (.glb and pictures), which are on main.

  w3 blender tools/world3d/pieces/armour_in.py -- <folder with the outfits' .glb> <out> [bust sword ...]     <out>/<id>.blend, _col.png and _nrm.png
  w3 blender tools/world3d/pieces/armour_in.py -- join <out>     then: tools/world3d/models_light/goods.blend and its tiles goods_<id>_*.png
"""
import bpy, math, os, shutil, sys
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
WARES = {'bust': ('m_plate_tier_1', ('chest',), ('mail',)), 'helm': ('m_plate_tier_1', ('head',), ('mail',)), 'suit': ('m_plate_tier_2', ('chest', 'waist', 'head'), ('wool', 'torn'))}
TRIS = {'bust': 480, 'helm': 260, 'suit': 800}
# the heroes' weapons (assets/hero3d/items/<item>_t<1 to 4>.glb, the owner's four tiers): the tier that lies on a stall, triangles, pixels of its tile
ARMS = {'sword': (3, 300, 256), 'battle_axe': (2, 320, 256), 'bardiche': (2, 260, 256), 'plate_shield': (3, 300, 256), 'mace': (2, 320, 128),
        'dagger': (3, 200, 128), 'spear': (2, 160, 128)}
LIGHT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models_light')


def cut(i):
    import bmesh
    if i in ARMS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(A[0], '%s_t%d.glb' % (i, ARMS[i][0])))
        o = next(o for o in bpy.data.objects if o.type == 'MESH')
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        return skin(i, o)
    outfit, parts, without = WARES[i]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(A[0], outfit + '.glb'))
    keep = []
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        if o.name[:2] != 'm_' or o.name.split('_')[1] not in parts:
            continue
        for m in [m for m in o.modifiers]:
            o.modifiers.remove(m)
        at = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = at
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bad = [k for k, m in enumerate(o.data.materials) if m.name.split('_')[-1].split('.')[0] in without]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context='FACES')
        for s in (-1, 1):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(s * .30, 0, 1.45), plane_no=(s, 0, -.35), clear_outer=True)
        bm.to_mesh(o.data)
        bm.free()
        keep.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in keep:
        o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    bpy.ops.object.join()
    skin(i, bpy.context.view_layer.objects.active)


def skin(i, hi):
    """One closed skin round all the layers of an outfit, few triangles, its picture baked from what lies under it."""
    S = bpy.context.scene
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    tris, tile = ARMS[i][1:] if i in ARMS else (TRIS[i], 256)
    low = min(v.co.z for v in hi.data.vertices) if i not in ARMS else 0
    mid = (min(v.co.y for v in hi.data.vertices) + max(v.co.y for v in hi.data.vertices)) / 2 if i not in ARMS else 0
    for v in hi.data.vertices:
        v.co.z -= low
        v.co.y -= mid
    lo = hi.copy()
    lo.data = hi.data.copy()
    S.collection.objects.link(lo)
    lo.data.materials.clear()
    bpy.ops.object.select_all(action='DESELECT')
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if i in ARMS:  # thin blades: their own faces, fewer
        bm = bmesh.new()
        bm.from_mesh(lo.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.0008)
        bm.to_mesh(lo.data)
        bm.free()
    else:
        # thick enough for a closed skin, then as few faces as it may have
        for kind, name, set_ in (('SOLIDIFY', 'a', {'thickness': .012, 'offset': 0}), ('REMESH', 'b', {'mode': 'VOXEL', 'voxel_size': .011}), ('SMOOTH', 'c', {'factor': .6, 'iterations': 3})):
            m = lo.modifiers.new(name, kind)
            for k, v in set_.items():
                setattr(m, k, v)
            bpy.ops.object.modifier_apply(modifier=name)
        bm = bmesh.new()
        bm.from_mesh(lo.data)
        tree = BVHTree.FromBMesh(bm)
        # what no ray from outside reaches goes: the inside of the skin
        ways = [Vector((x, y, z)).normalized() for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-.4, .2, 1)]
        seen = lambda f: any(f.normal.dot(w) > .05 and tree.ray_cast(f.calc_center_median() + f.normal * .002, w)[0] is None for w in ways)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not seen(f)], context='FACES')
        bm.to_mesh(lo.data)
        bm.free()
    m = lo.modifiers.new('d', 'DECIMATE')
    m.ratio = tris / sum(len(p.vertices) - 2 for p in lo.data.polygons)
    bpy.ops.object.modifier_apply(modifier='d')
    lo.data.polygons.foreach_set('use_smooth', [True] * len(lo.data.polygons))
    for u in list(lo.data.uv_layers):
        lo.data.uv_layers.remove(u)
    lo.data.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.012)
    bpy.ops.object.mode_set(mode='OBJECT')
    mat = bpy.data.materials.new('low')
    mat.use_nodes = True
    lo.data.materials.append(mat)
    tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
    mat.node_tree.nodes.active = tex
    S.render.engine = 'CYCLES'
    S.cycles.samples = 12
    if S.world is None:
        S.world = bpy.data.worlds.new('w')
    hi.select_set(True)
    b = S.render.bake
    b.use_selected_to_active, b.cage_extrusion, b.max_ray_distance, b.margin = True, .03 if i not in ARMS else .008, .07 if i not in ARMS else .02, 6
    got = {}
    # a bright rim, a softer sky and dark ground: what polished steel mirrors, painted on since the game's light has no mirror
    S.world.use_nodes = True
    nt = S.world.node_tree
    geo, sep, ramp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
    half = nt.nodes.new('ShaderNodeMapRange')
    half.inputs[1].default_value = -1
    nt.links.new(geo.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs[2], half.inputs[0])
    nt.links.new(half.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], next(n for n in nt.nodes if n.type == 'BACKGROUND').inputs[0])
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (.05, .04, .035, 1), (1.7, 1.8, 2.0, 1)
    for at, c in ((.47, (.12, .10, .09, 1)), (.56, (1.1, 1.0, .85, 1)), (.68, (.45, .52, .62, 1)), (.84, (.75, .85, 1.0, 1))):
        e.new(at).color = c
    for kind in ('NORMAL', 'ROUGHNESS', 'AO', 'COMBINED', 'EMIT'):
        S.cycles.samples = 64 if kind == 'COMBINED' else 12
        if kind == 'EMIT':  # metal has no diffuse colour: its base colour is read as light
            for m in hi.data.materials:
                nt = m.node_tree
                p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
                e, out = nt.nodes.new('ShaderNodeEmission'), next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
                if p.inputs['Base Color'].links:
                    nt.links.new(p.inputs['Base Color'].links[0].from_socket, e.inputs[0])
                else:
                    e.inputs[0].default_value = p.inputs['Base Color'].default_value
                nt.links.new(e.outputs[0], out.inputs[0])
        im = bpy.data.images.new(kind, 2 * tile, 2 * tile, float_buffer=True)
        im.colorspace_settings.name = 'Non-Color'
        tex.image = im
        bpy.ops.object.bake(type=kind)
        a = np.empty(4 * tile * tile * 4, np.float32)
        im.pixels.foreach_get(a)
        got[kind] = a.reshape(tile, 2, tile, 2, 4).mean((1, 3))
    base, shine = got['EMIT'][..., :3], got['COMBINED'][..., :3].mean(2)
    hit = base.max(2) > .004  # where the rays found nothing, what lies beside it goes on
    base[~hit] = 0
    for _ in range(40):
        if hit.all():
            break
        n = sum(np.roll(hit, d, a).astype(float) for d in (1, -1) for a in (0, 1))
        c = sum(np.roll(base * hit[..., None], d, a) for d in (1, -1) for a in (0, 1))
        new = ~hit & (n > 0)
        base[new] = c[new] / n[new][:, None]
        hit |= new
    lum = shine / max(shine[got['EMIT'][..., :3].max(2) > .004].mean(), 1e-3)
    base = base * np.clip(.62 + .75 * lum, 1.0, 2.2)[..., None] * 1.15
    col = np.ones((tile, tile, 4), np.float32)
    col[..., :3] = np.clip(base, .012, 1) ** (1 / 2.2)
    nrm = got['NORMAL'].copy()
    nrm[..., 2], nrm[..., 3] = got['ROUGHNESS'][..., 0], np.clip(got['AO'][..., 0], .55, 1)
    for a, kind in ((col, 'col'), (nrm, 'nrm')):
        if kind == 'col':
            a[..., 3] = 1
        im = bpy.data.images.new('out', tile, tile, alpha=kind == 'nrm')
        im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        im.pixels.foreach_set(a.ravel())
        im.filepath_raw, im.file_format = os.path.join(A[1], '%s_%s.png' % (i, kind)), 'PNG'
        im.save()
    lo.name = i
    bpy.data.objects.remove(hi)
    lo.data.materials.clear()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(A[1], i + '.blend'))
    print('SKIN', i, len(lo.data.polygons), [round(v, 2) for v in lo.dimensions], flush=True)


if A[0] == 'join':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i in (*WARES, *ARMS):
        with bpy.data.libraries.load(os.path.join(A[1], i + '.blend')) as (there, here):
            here.objects = [i]
        o = here.objects[0]
        o.data.materials.clear()
        bpy.context.scene.collection.objects.link(o)
        print('LIGHT', i, len(o.data.polygons), [round(v, 2) for v in o.dimensions], flush=True)
        for kind in ('col', 'nrm'):
            shutil.copy(os.path.join(A[1], '%s_%s.png' % (i, kind)), os.path.join(LIGHT, 'goods_%s_%s.png' % (i, kind)))
    for o in list(bpy.data.objects):
        if o.name not in WARES and o.name not in ARMS:
            bpy.data.objects.remove(o)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(LIGHT, 'goods.blend'), compress=True)
else:
    for i in A[2:] or (*WARES, *ARMS):
        cut(i)
