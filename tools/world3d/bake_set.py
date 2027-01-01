"""Bakes one set's light into two textures and a probe grid, and exports the set for the game.

  blender -b <set.blend> --python bake_set.py -- <out_dir> <name> [--res=768] [--spp=64] [--probe=1.0] [--no-denoise] [--quick]

  --lamps: a finished set again, its lamps only (_a.png and the probes); the shape and the light of sky and sun stay as they are. Only when the
  house still comes out in the same shape with the same places in the light map as the .glb there; else it says so and bakes everything.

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

# ---- 3. light groups ------------------------------------------------------------------------------------------------
S.render.engine = 'CYCLES'
S.cycles.samples = SPP
S.cycles.use_denoising = False
S.cycles.max_bounces = 6
S.render.bake.margin = 4
S.render.bake.use_clear = False
if S.world is None:
    S.world = bpy.data.worlds.new('w')
S.world.use_nodes = True
BG = next(n for n in S.world.node_tree.nodes if n.type == 'BACKGROUND')
lights = [o for o in S.objects if o.type == 'LIGHT']
glow = []
for m in bpy.data.materials:
    if m.name.startswith('emit_') and m.use_nodes:
        inp = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
        glow.append((m.name[5], inp, inp.default_value))


def switch(group):
    """Only this group shines: 'A', 'B', 'C', 'sky' or 'sun'."""
    for o in lights:
        o.hide_render = not (o.name[0] == group or (group == 'sun' and o.name.startswith('SUN')))
    for g, inp, v in glow:
        inp.default_value = v if g == group else 0.0
    BG.inputs[0].default_value = (1, 1, 1, 1)
    BG.inputs[1].default_value = 1.0 if group == 'sky' else 0.0


def target(img):
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        n = m.node_tree.nodes.get('BAKE') or m.node_tree.nodes.new('ShaderNodeTexImage')
        n.name = 'BAKE'
        n.image = img
        m.node_tree.nodes.active = n


def shoot(img, obs, direct, indirect):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    if not obs:
        return
    bpy.context.view_layer.objects.active = obs[0]
    pf = set(([] if not direct else ['DIRECT']) + ([] if not indirect else ['INDIRECT']))
    bpy.ops.object.bake(type='DIFFUSE', pass_filter=pf, margin=4, use_clear=False)


def denoise(img):
    """Intel's denoiser through the compositor (baking has no denoiser of its own)."""
    if OPT.get('no-denoise'):
        return
    sc = bpy.data.scenes.new('dn')
    ng = bpy.data.node_groups.new('dn', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    sc.compositing_node_group = ng
    a, d, o = ng.nodes.new('CompositorNodeImage'), ng.nodes.new('CompositorNodeDenoise'), ng.nodes.new('NodeGroupOutput')
    a.image = img
    ng.links.new(a.outputs[0], d.inputs[0])
    ng.links.new(d.outputs[0], o.inputs[0])
    sc.render.resolution_x, sc.render.resolution_y = img.size
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'OPEN_EXR'
    sc.camera = bpy.data.objects.new('dn', bpy.data.cameras.new('dn'))
    sc.collection.objects.link(sc.camera)
    sc.render.filepath = os.path.join(OUT, '_dn.exr')
    bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(sc.render.filepath)
    buf = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    r.pixels.foreach_get(buf)
    img.pixels.foreach_set(buf)
    bpy.data.images.remove(r)
    bpy.data.scenes.remove(sc)
    os.remove(os.path.join(OUT, '_dn.exr'))


SUN = next((o for o in lights if o.name.startswith('SUN')), None)
SUN_ROT = SUN.matrix_world.to_quaternion() if SUN else None


def aim_sun(mirrored):
    """The mirrored placement swaps game x and y: the set stays as it is and the sun is swapped instead."""
    if SUN is None:
        return
    from mathutils import Vector
    d = SUN_ROT @ Vector((0, 0, -1))
    if mirrored:
        d = Vector((-d.y, -d.x, d.z))
    SUN.rotation_mode = 'QUATERNION'
    SUN.rotation_quaternion = d.to_track_quat('-Z', 'Y')


# name, light group, direct, indirect, mirrored sun
PASSES = [('A', 'A', 1, 1, 0), ('B', 'B', 1, 1, 0), ('C', 'C', 1, 1, 0), ('sky', 'sky', 1, 1, 0),
          ('bounce', 'sun', 0, 1, 0), ('sun', 'sun', 1, 0, 0), ('bounce m', 'sun', 0, 1, 1), ('sun m', 'sun', 1, 0, 1)]


# ---- what one storey must not throw on the other ---------------------------------------------------------------------------
# The upstairs part has its own copy of the stair in a lining of boards, to look down into. Seen from downstairs it is not there, but while the
# lamps shone it stood round the stair like a shut box: the walls beside it stayed black (all two-storey houses up to 31 December 2026).
# And the ground floor's walls reach a little over the upper floor: black strips on it.
def upper_floor():
    """The height of the upper floor: where most of what faces up in up_in_room lies. None: one storey."""
    o = parts.get('up_in_room')
    if o is None:
        return None
    at = {}
    for q in o.data.polygons:
        if q.normal.z > .9:
            k = round((o.matrix_world @ q.center).z, 1)
            at[k] = at.get(k, 0) + q.area
    return max(at, key=at.get) if at else None


FLOOR2, CUT = upper_floor(), {}
if FLOOR2:
    import bmesh
    for n, o in list(parts.items()):
        if n.startswith('up_') and min((o.matrix_world @ v.co).z for v in o.data.vertices) < FLOOR2 - .5:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            low = [f for f in bm.faces if min((o.matrix_world @ v.co).z for v in f.verts) < FLOOR2 - .35]
            bmesh.ops.delete(bm, geom=low, context='FACES')
            me = bpy.data.meshes.new('cut_' + n)
            bm.to_mesh(me)
            bm.free()
            for m in o.data.materials:
                me.materials.append(m)
            CUT[n] = bpy.data.objects.new('cut_' + n, me)
            CUT[n].matrix_world = o.matrix_world
            S.collection.objects.link(CUT[n])
            CUT[n].hide_render = True
            log('upstairs without its stair, while the ground floor is lit:', n, len(low), 'faces less')


def storeys(state, obs, begin):
    """Before and after a state is baked: downstairs the upper part goes without its own stair, upstairs the ground floor sinks a little and its stair goes."""
    if not FLOOR2:
        return
    for n, o in parts.items():
        if o in obs:
            continue
        if state == 'in' and n in CUT:
            if begin and not o.hide_render:  # (hidden already for sky and sun)
                CUT[n].hide_render, o.hide_render = False, True
            elif not begin and not CUT[n].hide_render:
                CUT[n].hide_render, o.hide_render = True, False
        elif state == 'up_in' and n.startswith('in_'):
            o.location.z += -.10 if begin else .10
            o.hide_render = begin and n == 'in_stair'


def bake_all(jobs, res, clean=True):
    """jobs: {state: [objects]}. Returns the eight channels as a (res, res, 8) array of light arriving."""
    out = np.zeros((res, res, 8), np.float32)
    for i, (nm, g, di, ind, mir) in enumerate(PASSES):
        has = g == 'sky' or (g == 'sun' and SUN) or any(o.name.startswith(g + '.') for o in lights) or any(x[0] == g for x in glow)
        if not has:
            continue
        img = bpy.data.images.new('bake%d' % i, res, res, alpha=False, float_buffer=True)
        img.colorspace_settings.name = 'Non-Color'
        target(img)
        switch(g)
        if g == 'sun':
            aim_sun(mir)
        for state, obs in jobs.items():
            # flames keep their roof (light comes back from the ceiling); sky and sun come in where the room is cut open
            # (upstairs the lamps go without the roof: it lies across the lamps' way to the walls, and in the game it is off: a hard shadow with nothing to throw it)
            off = HIDDEN[state] if g in ('sky', 'sun') else ('roof',) if state == 'up_in' else ()
            hid = [o for n, o in parts.items() if n.startswith(off) and o not in obs]
            for o in hid:
                o.hide_render = True
            storeys(state, obs, True)
            shoot(img, obs, di, ind)
            storeys(state, obs, False)
            for o in hid:
                o.hide_render = False
        if clean:
            denoise(img)
        buf = np.empty(res * res * 4, np.float32)
        img.pixels.foreach_get(buf)
        out[:, :, i] = buf.reshape(res, res, 4)[:, :, :3].mean(axis=2)
        bpy.data.images.remove(img)
        log('baked', nm, 'peak %.2f' % out[:, :, i].max())
    return np.clip(out, 0, None)


def save(arr, path):
    """Three channels of light, stored as sqrt(value / range) so dark tones keep their steps. Returns the ranges."""
    rng = [max(1e-3, float(np.percentile(arr[:, :, k], 99.7))) for k in range(3)]
    enc = np.ones((*arr.shape[:2], 4), np.float32)
    for k in range(3):
        enc[:, :, k] = np.sqrt(np.clip(arr[:, :, k] / rng[k], 0, 1))
    im = bpy.data.images.new('o', arr.shape[1], arr.shape[0], alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(enc.ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    return rng


def same_as_before():
    """Nothing (the house is laid out as in the .glb there), or what differs."""
    base = os.path.join(OUT, NAME)
    lacks = [e for e in ('.glb', '.json', '_a.png', '_b.png', '_m.png') if not os.path.isfile(base + e)]
    if lacks:
        return 'there is no ' + ', '.join(lacks)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    argv, sys.argv = sys.argv, sys.argv[:1]
    import room_sun
    from mathutils.kdtree import KDTree
    sys.argv = argv
    old = room_sun.models(base + '.glb')
    if set(old) != set(parts):
        return 'other parts'
    for n, (at, _, uv) in old.items():
        me = parts[n].data
        me.calc_loop_triangles()
        tri = np.array([t.loops[:] for t in me.loop_triangles])
        u = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers['light'].data.foreach_get('uv', u)
        v = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', v)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        now = np.concatenate([co.reshape(-1, 3)[v][tri].mean(axis=1) * (1, -1, 1), (u.reshape(-1, 2) * (1, -1) + (0, 1))[tri].mean(axis=1)], axis=1)
        was = np.concatenate([at.mean(axis=1)[:, (0, 2, 1)], uv.mean(axis=1)], axis=1)
        if not len(now) >= len(was) >= len(now) * .98:  # (the export leaves out a triangle or two that have no surface)
            return '%s has %d triangles, had %d' % (n, len(now), len(was))
        tree = KDTree(len(now))
        for i, t in enumerate(now):
            tree.insert((t[3] * RES, t[4] * RES, 0), i)
        tree.balance()
        for t in was:  # each triangle of the .glb has its like here: at the same place in the light map and in the house
            near = [i for _, i, d in tree.find_range((t[3] * RES, t[4] * RES, 0), .25)]
            if not near or np.abs(now[near, :3] - t[:3]).max(axis=1).min() > .002:
                return '%s lies elsewhere' % n
    return ''


ALL, LAMPS = PASSES, False
if OPT.get('lamps'):
    why = same_as_before()
    LAMPS = not why
    log('LAMPS ONLY: the house is as it was' if LAMPS else 'LAMPS ONLY NOT POSSIBLE, everything is baked: ' + why)
jobs = {st: [o for n, o in parts.items() if state_of(n) == st] for st in HIDDEN}
if LAMPS:
    PASSES = [(nm if g in ('A', 'B', 'C') else '', g if g in ('A', 'B', 'C') else 'none', d, i, m) for nm, g, d, i, m in ALL]
L = bake_all({k: v for k, v in jobs.items() if v}, RES)
PASSES = ALL
os.makedirs(OUT, exist_ok=True)
ra = save(L[:, :, :3], os.path.join(OUT, NAME + '_a.png'))
if LAMPS:
    was = json.load(open(os.path.join(OUT, NAME + '.json')))
    rb, rm = was['range_b'], was['range_m']
else:
    rb = save(L[:, :, 3:6], os.path.join(OUT, NAME + '_b.png'))
    rm = save(L[:, :, [3, 6, 7]], os.path.join(OUT, NAME + '_m.png'))
used = 0.0
for o in parts.values():
    uv = np.empty(len(o.data.loops) * 2, np.float32)
    o.data.uv_layers['light'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    for q in o.data.polygons:
        c = uv[q.loop_start:q.loop_start + q.loop_total]
        used += abs(float(np.dot(c[:, 0], np.roll(c[:, 1], -1)) - np.dot(c[:, 1], np.roll(c[:, 0], -1)))) / 2
log('light map in use: %.0f%%' % (used * 100))

# ---- 4. probes: the light at points in the air, for people and movable props ----------------------------------------------
def probes(state):
    obs = jobs.get(state) or (jobs['closed'] if state == 'in' else [])
    if not obs:
        return None
    pts = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in obs])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    nx, ny, nz = [max(1, int(math.ceil((hi[k] - lo[k]) / STEP))) for k in (0, 1)] + [2]
    org = (float(lo[0]) + STEP / 2, float(lo[1]) + STEP / 2, float(lo[2]) + 0.45)
    zs = 1.0  # the two heights: knees and head
    n = nx * ny * nz
    side = int(math.ceil(math.sqrt(n * 6)))
    faces = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (1, 0, 0)), ((0, -1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 0)), ((0, 0, -1), (1, 0, 0))]
    vs, fs, uvs, k = [], [], [], 0
    for iz in range(nz):
        for iy in range(ny):
            for ix in range(nx):
                c = np.array((org[0] + ix * STEP, org[1] + iy * STEP, org[2] + iz * zs))
                for nrm, u in faces:
                    nrm, u = np.array(nrm, float), np.array(u, float)
                    w = np.cross(nrm, u)
                    b = len(vs)
                    for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        vs.append(tuple(c + nrm * .05 + (u * su + w * sw) * .05))
                    fs.append((b, b + 1, b + 2, b + 3))
                    cx, cy = k % side, k // side
                    uvs += [(cx / side, cy / side), ((cx + 1) / side, cy / side), ((cx + 1) / side, (cy + 1) / side), (cx / side, (cy + 1) / side)]
                    k += 1
    me = bpy.data.meshes.new('probes')
    me.from_pydata(vs, [], fs)
    me.uv_layers.new(name='light').data.foreach_set('uv', np.array(uvs, np.float32).ravel())
    pm = bpy.data.materials.new('probe')
    pm.use_nodes = True
    me.materials.append(pm)
    po = bpy.data.objects.new('probes', me)
    S.collection.objects.link(po)
    for a in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow'):
        setattr(po, a, False)
    P = bake_all({state: [po]}, side * 4, clean=False)  # 4 x 4 pixels a face, averaged
    P = P.reshape(side, 4, side, 4, 8).mean(axis=(1, 3)).reshape(side * side, 8)[:n * 6]  # [probe * 6 + face][channel]
    bpy.data.objects.remove(po)
    log('probes', state, (nx, ny, nz))
    # game axes: x = Blender x, y = Blender z, z = -Blender y
    return {'origin': [org[0], org[2], -org[1]], 'step': STEP, 'step_y': zs, 'size': [nx, nz, ny], 'channels': 8,
            'faces': ['+x', '-x', '-z', '+z', '+y', '-y'], 'data': [round(float(v), 3) for v in P.ravel()]}


found = {k: v for k, v in (('in', probes('in')), ('up_in', probes('up_in'))) if v}

# ---- 5. export --------------------------------------------------------------------------------------------------------
for o in S.objects:
    o.select_set(o.name in parts)
for ob in parts.values():
    ob.data.uv_layers.active_index = 0
if not LAMPS:
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NAME + '.glb'), use_selection=True, export_format='GLB', export_yup=True,
                              export_apply=False, export_materials='PLACEHOLDER', export_vertex_color='ACTIVE', export_animations=False)
json.dump({'name': NAME, 'range_a': [round(v, 4) for v in ra], 'range_b': [round(v, 4) for v in rb], 'range_m': [round(v, 4) for v in rm],
           'parts': {n: len(o.data.polygons) for n, o in parts.items()}, 'light_used': round(used, 3), 'probes': found},
          open(os.path.join(OUT, NAME + '.json'), 'w'))
tris = sum(sum(p.loop_total - 2 for p in o.data.polygons) for o in parts.values())
log('triangles', tris, 'light map', RES, 'use %.0f%%' % (used * 100))
print('BAKE OK' if used > .35 else 'BAKE POOR: less than 35% of the light map is used, look for one huge island', flush=True)
