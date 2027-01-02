"""Pictures of the fish close up (Cycles): w3 blender has no numpy/scipy, so run it with the Python that holds bpy:
  ~/w3cloud/venv/bin/python tools/world3d/fish/look.py river OUT_DIR [--ids=a,b] [--icon=1] [--res=1080x560] [--samples=48] [--rough=1]
--icon=1: 256 x 256 on nothing, as the pictures of things in the bag are (items/fish_large); --rough=1: the light bodies that swim in the game."""
import sys; sys.dont_write_bytecode = True
import os, importlib, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils, numpy as np
import shape
from paint import W, H

o = dict(a[2:].split('=', 1) for a in sys.argv if a.startswith('--') and '=' in a)
args = [a for a in sys.argv[1:] if not a.startswith('--')]
mod, out = importlib.import_module(args[0]), args[1]
os.makedirs(out, exist_ok=True)
icon = o.get('icon') == '1'
rx, ry = (int(o.get('size', 256)),) * 2 if icon else map(int, o.get('res', '1080x560').split('x'))


def picture(name, a, data=False):
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True, float_buffer=data)
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(a[::-1].astype(np.float32).ravel())
    im.pack()
    return im


def body(f, fine=True, skin=None):
    v, uv, q, kind = shape.build(f, fine)
    if 'wave' in f:  # a long one lies in bends (only for its picture)
        much, waves = f['wave']
        u = .5 - v[:, 2]
        v[:, 1] += much * np.sin(u * 2 * np.pi * waves + .6) * (.35 + .65 * u)
    me = bpy.data.meshes.new(f['id'])
    me.from_pydata([(x, -z, y) for x, y, z in v], [], [list(dict.fromkeys(i)) for i in q.tolist()])
    lay = me.uv_layers.new(name='uv')
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', li)
    lay.data.foreach_set('uv', uv[li].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(f['id'], me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.00012)
    bpy.ops.object.mode_set(mode='OBJECT')
    print('FISH', f['id'], 'fine' if fine else 'rough', sum(p.loop_total - 2 for p in me.polygons), 'triangles')
    c, h, s = skin
    m = bpy.data.materials.new(f['id'])
    m.use_nodes = True
    t, l = m.node_tree.nodes, m.node_tree.links
    b = t['Principled BSDF']
    ci, xi = t.new('ShaderNodeTexImage'), t.new('ShaderNodeTexImage')
    ci.image = picture(f['id'] + '_c', c)
    xi.image = picture(f['id'] + '_x', np.dstack([h * .5 + .2, np.clip(s, 0, 1), np.zeros_like(h), np.ones_like(h)]), True)
    sep = t.new('ShaderNodeSeparateColor')
    l.new(xi.outputs[0], sep.inputs[0])
    l.new(ci.outputs[0], b.inputs['Base Color'])
    l.new(ci.outputs[1], b.inputs['Alpha'])
    bump = t.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .55
    bump.inputs['Distance'].default_value = .0035
    l.new(sep.outputs[0], bump.inputs['Height'])
    l.new(bump.outputs[0], b.inputs['Normal'])
    r = t.new('ShaderNodeMapRange')
    r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = .62, .20
    l.new(sep.outputs[1], r.inputs['Value'])
    l.new(r.outputs[0], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = .55
    b.inputs['Coat Weight'].default_value = .35
    b.inputs['Coat Roughness'].default_value = .16
    b.inputs['Subsurface Weight'].default_value = .0
    me.materials.append(m)
    return ob


sc = bpy.context.scene
for x in list(bpy.data.objects):
    bpy.data.objects.remove(x)
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(o.get('samples', 48))
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(o.get('light', .45 if icon else 0))
sc.render.film_transparent = icon
sc.render.image_settings.color_mode = 'RGBA' if icon else 'RGB'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.20, .27, .32, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .9


def lamp(at, size, power, tone):
    d = bpy.data.lights.new('l', 'AREA'); d.size, d.energy, d.color = size, power, tone
    x = bpy.data.objects.new('l', d); x.location = at
    x.rotation_euler = (-mathutils.Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(x)


# the fish looks to the left: its nose (+z in Godot, -y here) is turned to -x
lamp((-1.1, -1.5, 1.7), .9, 44, (1, .93, .82))
lamp((1.5, -1.3, .5), 1.4, 14, (.72, .86, 1))
lamp((.5, 1.4, 1.2), .8, 34, (.80, .92, 1))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
if not icon:
    me = bpy.data.meshes.new('back'); me.from_pydata([(-4, 1.2, -4), (4, 1.2, -4), (4, 1.2, 4), (-4, 1.2, 4)], [], [(0, 1, 2, 3)])
    b = bpy.data.objects.new('back', me); sc.collection.objects.link(b)
    m = bpy.data.materials.new('back'); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    g, ramp, co, mp = n.new('ShaderNodeTexGradient'), n.new('ShaderNodeValToRGB'), n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeMapping')
    g.gradient_type = 'SPHERICAL'; mp.inputs['Scale'].default_value = (.95, 0, 1.5)
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.006, .016, .024, 1), (.035, .085, .105, 1)
    l.new(co.outputs['Position'], mp.inputs[0]); l.new(mp.outputs[0], g.inputs[0]); l.new(g.outputs[1], ramp.inputs[0])
    em = n.new('ShaderNodeEmission'); l.new(ramp.outputs[0], em.inputs[0]); l.new(em.outputs[0], n['Material Output'].inputs[0])
    me.materials.append(m)
for make in mod.ALL:
    f = make()
    if 'ids' in o and f['id'] not in o['ids'].split(','):
        continue
    ob = body(f, o.get('rough') != '1', f['skin'](f))
    ob.rotation_euler = (0, 0, math.radians(-90 + 16))
    if icon:
        ob.rotation_euler = (math.radians(0), math.radians(0), math.radians(-90 + float(o.get('turn', 24))))
    cam.data.ortho_scale = 1.08 if icon else float(o.get('wide', 1.08))
    a = math.radians(14)
    cam.location = (0, -3 * math.cos(a), 3 * math.sin(a))
    cam.rotation_euler = (mathutils.Matrix.Rotation(math.radians(90) - a, 3, 'X') @ mathutils.Matrix.Rotation(math.radians(float(o.get('tilt', 12 if icon else 0))), 3, 'Z')).to_euler()
    sc.render.filepath = os.path.join(out, f['id'] + '.png')
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('LOOK', sc.render.filepath, '%.0f s' % (time.time() - t), flush=True)
    bpy.data.objects.remove(ob)
