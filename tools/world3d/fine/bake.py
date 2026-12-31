"""Makes fine models: models dense, thins, unwraps and bakes them down to one tile each with colour, bumps, roughness and shade.

  blender -b --python tools/world3d/fine/bake.py -- bench [crates ...] [--quick] [--keep]
Out: build/world3d/models/<id>.blend, <id>_col.png and <id>_nrm.png (normal x, normal y, roughness, shade), as model_in.py writes them; then
models_patch.py puts them into the picture array and all.blend. --quick: half the size and few rays, for a look."""
import math, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import bpy
import numpy as np
import paint, shapes, things

ARGS = sys.argv[sys.argv.index('--') + 1:]
QUICK, KEEP = '--quick' in ARGS, '--keep' in ARGS
OUT = os.path.join(HERE, '..', '..', '..', 'build', 'world3d', 'models')
t0 = time.time()
say = lambda *a: print('[fine %6.1fs]' % (time.time() - t0), *a, flush=True)


def mesh(name, v, f, smooth, grain=None, par=None):
    me = bpy.data.meshes.new(name)
    loops = np.fromiter((i for q in f for i in q), np.int32)
    sizes = np.fromiter((len(q) for q in f), np.int32)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.asarray(smooth, bool) if np.ndim(smooth) else np.full(len(f), bool(smooth)))
    if grain is not None:
        a = me.attributes.new('grain', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', np.asarray(grain, np.float32).ravel())
        a = me.attributes.new('par', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.asarray(par, np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def join(list_):
    n, V, F, S = 0, [], [], []
    for v, f, s in list_:
        V.append(v)
        F += [[i + n for i in q] for q in f]
        S += [s] * len(f)
        n += len(v)
    return np.concatenate(V), F, S


def make(i):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    spec = things.THINGS[i]
    tile = spec['tile'] // (2 if QUICK else 1)
    shapes.reset(spec.get('seed', 1))
    shapes.STEP[0] = spec.get('step', .008) * (1.6 if QUICK else 1)
    his, lo = [], None
    if 'build' in spec:  # one of the owner's models, worked on
        his, lo = spec['build'](mesh, join, paint, spec)
    else:
        spec['make']()
    for kind, parts in shapes.HI.items():
        v, f, _ = join([(p[0], p[1], p[4]) for p in parts])
        o = mesh('hi_' + kind, v, f, True, np.concatenate([p[2] for p in parts]), np.concatenate([p[3] for p in parts]))
        fn, kw = spec['paint'].get(kind, (kind, {}))
        o.data.materials.append(getattr(paint, fn)(**kw))
        his.append(o)
        say(i, kind, len(f), 'faces')
    if lo is None:
        v, f, sm = join(shapes.LO)
        lo = mesh(i, v, f, sm)
    if spec.get('floor', True):  # the ground shades its foot
        bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, -.004))
    bpy.ops.object.select_all(action='DESELECT')
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    lm = lo.data
    tris = sum(p.loop_total - 2 for p in lm.polygons)
    if not spec.get('laid'):  # (else its maker has given every face its place in the tile)
        lm.uv_layers.new(name='UVMap')
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(spec.get('angle', 50)), island_margin=0.0, area_weight=.2)
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin_method='ADD', margin=4 / tile, rotate=True, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(spec.get('smooth', 40)))
    say(i, 'light', tris, 'triangles')
    S.render.engine = 'CYCLES'
    if spec.get('unseen'):  # the light mesh lies a hair outside the dense one here and there: it must not darken it
        lo.visible_shadow = lo.visible_diffuse = lo.visible_glossy = lo.visible_transmission = False
    b = S.render.bake
    b.use_selected_to_active, b.margin, b.margin_type = True, 8, 'EXTEND'
    b.cage_extrusion, b.max_ray_distance = spec.get('cage', .014), spec.get('reach', .040)
    mat = bpy.data.materials.new('model_' + i)
    mat.use_nodes = True
    lm.materials.append(mat)
    img = mat.node_tree.nodes.new('ShaderNodeTexImage')
    mat.node_tree.nodes.active = img

    def bake(kind, samples, colour=False):
        im = bpy.data.images.new(kind, tile, tile, alpha=False, float_buffer=not colour)
        im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
        img.image = im
        S.cycles.samples = max(2, samples // 3) if QUICK or spec.get('half') else samples
        bpy.ops.object.select_all(action='DESELECT')
        for o in his:
            o.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        if colour:
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
        else:
            bpy.ops.object.bake(type=kind)
        px = np.empty(tile * tile * 4, np.float32)
        im.pixels.foreach_get(px)
        say(i, 'baked', kind)
        return px.reshape(tile, tile, 4)
    col = bake('COLOUR', 10, True)
    nrm = bake('NORMAL', 6)
    rough = bake('ROUGHNESS', 5)
    ao = bake('AO', 20)
    if spec.get('half'):  # its place in the picture is a quarter of a tile: drawn at twice the size, every four points made one
        tile //= 2
        col, nrm, rough, ao = (q.reshape(tile, 2, tile, 2, 4).mean((1, 3)) for q in (col, nrm, rough, ao))
    os.makedirs(OUT, exist_ok=True)

    def save(arr, name, alpha):
        im = bpy.data.images.new(name, tile, tile, alpha=alpha)
        im.colorspace_settings.name = 'Non-Color' if alpha else 'sRGB'
        im.alpha_mode = 'CHANNEL_PACKED' if alpha else 'NONE'
        im.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
        im.filepath_raw, im.file_format = os.path.join(OUT, name + '.png'), 'PNG'
        im.save()
    k = spec.get('light', 1.0)
    c = col.copy()
    c[:, :, :3] = np.clip(c[:, :, :3] * k, 0, 1)
    if 'calm' in spec:  # the game lifts dark paint to the light of its film, and dark brown comes out orange: so much of its colour goes first
        c[:, :, :3] += (c[:, :, :3] @ np.array([.30, .55, .15], np.float32))[:, :, None] * spec['calm'] - c[:, :, :3] * spec['calm']
    save(c, i + '_col', False)
    nrm[:, :, 2] = rough[:, :, 0]
    least = spec.get('shade', 0.0)  # how dark the deepest fold may get
    nrm[:, :, 3] = least + (1 - least) * ao[:, :, :3].mean(axis=2)
    save(nrm, i + '_nrm', True)
    mat['layer'], mat['tint'] = 0, (1.0, 1.0, 1.0)
    if KEEP:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, i + '_dense.blend'), copy=True)
    if 'poses' in spec:  # several meshes that share the tile, each saved as a model of its own
        for name, o in spec['poses'](lo).items():
            for end in ('_col.png', '_nrm.png'):
                shutil.copy(os.path.join(OUT, i + end), os.path.join(OUT, name + end))
            bpy.data.libraries.write(os.path.join(OUT, name + '.blend'), {o}, fake_user=True)
            say(name, sum(p.loop_total - 2 for p in o.data.polygons), 'triangles')
    for o in list(bpy.data.objects):
        if o is not lo:
            bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, i + '.blend'))
    say(i, 'done; %.0f%% of the tile is used' % (100 * float((col[:, :, :3].max(axis=2) > .004).mean())))


for i in [a for a in ARGS if not a.startswith('--')]:
    make(i)
