"""Everything after the owner's models are converted (convert_models.py calls it).

  blender -b --python models_file.py -- join <tiles_dir> <library_dir>            all light meshes into <tiles_dir>/all.blend
  blender -b --python models_file.py -- sheet <tiles_dir> <library_dir> <out.png> [id ...]    the contact sheet

In all.blend each mesh has its material's layer and its UVs moved to its place in the array, and carries the array's name in
the property "array" (models_in, models_out, models_big). The set kit only has to copy it.
"""
import bpy, sys, os, json, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
DO, D, LIB = A[:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
CELL = 3.2  # units between two models on the sheet


def fetch(i):
    with bpy.data.libraries.load(os.path.join(D, i + '.blend')) as (_, b):
        b.objects = [i]
    ob = b.objects[0]
    S.collection.objects.link(ob)
    return ob


info = {}
for arr in ('models_in', 'models_out', 'models_big'):
    p = os.path.join(LIB, arr + '.json')
    if os.path.isfile(p):
        for i, v in json.load(open(p, encoding='utf-8')).items():
            info[i] = {'array': arr, **v}

if DO == 'join':
    for i, v in info.items():
        ob = fetch(i)
        m = ob.data.materials[0]
        m['layer'], m['tint'] = v['layer'], (1.0, 1.0, 1.0)
        ob['array'] = v['array']
        x, y, k = v['uv']
        for q in ob.data.uv_layers[0].data:
            q.uv = (x + q.uv[0] * k, y + q.uv[1] * k)
        ob.data.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, 'all.blend'), compress=True)
    print('MODELS OK', len(info), 'in all.blend', flush=True)
else:
    ids = A[4:] or list(info)
    ids = [i for i in ids if os.path.isfile(os.path.join(D, i + '.blend'))]
    n = max(1, round(math.sqrt(len(ids) * 1.6)))
    rows = math.ceil(len(ids) / n)
    grey = bpy.data.materials.new('grey')
    right, down = Vector((.7071, .7071, 0)), Vector((.7071, -.7071, 0))  # screen directions on the ground
    for k, i in enumerate(ids):
        at = right * (k % n) * CELL + down * (k // n) * CELL * 1.5
        ob = fetch(i)
        ob.location = at
        m = ob.data.materials[0]
        nt = m.node_tree
        im = nt.nodes.new('ShaderNodeTexImage')
        im.image = bpy.data.images.load(os.path.join(D, i + '_col.png'))
        nt.links.new(im.outputs[0], next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
        bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=1.65, location=at - right * (max(ob.dimensions.xy) * .5 + .35) + Vector((0, 0, .825)))
        bpy.context.object.data.materials.append(grey)
        c = bpy.data.curves.new('t', 'FONT')
        c.body, c.size, c.align_x = i, .26, 'CENTER'
        t = bpy.data.objects.new('t', c)
        t.location, t.rotation_euler = at + down * 1.7 + Vector((0, 0, .02)), (0, 0, math.radians(45))
        S.collection.objects.link(t)
        c.materials.append(grey)
    mid = right * (n - 1) * CELL / 2 + down * (rows - 1) * CELL * .75 + Vector((0, 0, .6))
    bpy.ops.mesh.primitive_plane_add(size=300)
    fl = bpy.data.materials.new('floor')
    fl.use_nodes = True
    fl.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .13, .16, 1)
    bpy.context.object.data.materials.append(fl)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    S.collection.objects.link(cam)
    S.camera = cam
    cam.data.type, cam.data.clip_end = 'ORTHO', 400
    back = Vector((.6124, -.6124, .5))
    cam.location, cam.rotation_euler = mid + back * 150, (math.radians(60), 0, math.radians(45))
    w, h = n * CELL + .6, rows * CELL * .75 + 2.4
    cam.data.ortho_scale = max(w, h)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.rotation_euler = 3.2, (math.radians(38), math.radians(-28), 0)
    S.collection.objects.link(sun)
    S.world = bpy.data.worlds.new('w')
    S.world.use_nodes = True
    next(x for x in S.world.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (.45, .5, .6, 1)
    S.render.engine = 'CYCLES'
    S.cycles.samples, S.cycles.use_denoising = 12, True
    S.view_settings.view_transform = 'Standard'
    k = 1900 / max(w, h)
    S.render.resolution_x, S.render.resolution_y = int(w * k), int(h * k)
    S.render.filepath = A[3]
    os.makedirs(os.path.dirname(A[3]), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print('SHEET OK', len(ids), 'models', A[3], flush=True)
