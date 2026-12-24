import bpy, sys, math
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
def mat(n, layer, tint, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.5, .4, .3, 1)
    if emit: b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = emit
    m['layer'] = layer; m['tint'] = tint; return m
WOOD, WALL, ROOF, STONE = mat('wood', 0, (1, .8, .6)), mat('wall', 1, (1, .95, .85)), mat('roof', 2, (.6, .7, .9)), mat('stone', 3, (.8, .8, .8))
FA, FB = mat('emit_A', 3, (1, .6, .2), 20), mat('emit_B', 3, (1, .8, .4), 12)
def col(n):
    c = bpy.data.collections.get('part_' + n)
    if not c: c = bpy.data.collections.new('part_' + n); S.collection.children.link(c)
    return c
def box(part, a, b, m):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    o.scale = [b[i] - a[i] for i in range(3)]; o.location = [(a[i] + b[i]) / 2 for i in range(3)]
    for c in list(o.users_collection): c.objects.unlink(o)
    col(part).objects.link(o); o.data.materials.append(m)
def light(n, loc, e, r=.1):
    d = bpy.data.lights.new(n, 'POINT'); d.energy = e; d.shadow_soft_size = r; o = bpy.data.objects.new(n, d); o.location = loc; S.collection.objects.link(o)

import json, os
D = A[1]; J = json.load(open('models_in.json'))
W, L, H = 9, 7, 2.6
box('in_floor', (0, -L, -.1), (W, 0, 0), WOOD)
box('in_walls', (0, -.12, 0), (W, 0, H), WALL); box('in_walls', (0, -L, 0), (.12, 0, H), WALL)
for i in range(5): box('in_walls', (i * 2.2, -.2, 0), (i * 2.2 + .2, -.1, H), WOOD)
for i in range(4): box('in_walls', (.1, -i * 2.2 - .2, 0), (.2, -i * 2.2, H), WOOD)
box('front_wall', (0, -L, .35), (W, -L + .12, H), WALL); box('stub', (0, -L, 0), (5, -L + .12, .35), WALL); box('stub', (6, -L, 0), (W, -L + .12, .35), WALL); box('stub', (W - .12, -L, 0), (W, 0, .35), WALL)
have = {}
def put(i, at, turn=0, s=1):
    if i not in have:
        with bpy.data.libraries.load(os.path.join(D, i + '.blend')) as (a, b): b.objects = [i]
        have[i] = b.objects[0]; m = b.objects[0].data.materials[0]; m['layer'] = J[i]['layer']; m['tint'] = (1, 1, 1)
        ux, uy, us = J[i]['uv']; uv = b.objects[0].data.uv_layers[0].data
        for q in uv: q.uv = (ux + q.uv[0] * us, uy + q.uv[1] * us)
    o = have[i].copy(); o.location = at; o.rotation_euler = (0, 0, math.radians(turn)); o.scale = (s, s, s); col('in_furniture_m').objects.link(o)
put('fireplace', (.6, -3.6, 0), 90)
for i in range(5): put('bar', (4.2 + i * .77, -1.6, 0))
for i in range(4): put('stool', (4.4 + i * .85, -2.35, 0), i * 40)
put('shelf', (5.0, -.35, 1.25)); put('shelf', (6.6, -.35, 1.25)); put('bookshelf', (8.0, -.35, 0)); put('tapestry', (2.6, -.18, .9)); put('portrait', (.2, -1.6, 1.3), 90)
put('table_round', (3.2, -5.0, 0)); put('table_round', (6.4, -4.6, 0)); put('booth', (7.6, -6.2, 0) if 0 else (1.6, -6.1, 0) if 0 else (8.0, -4.6, 0), 90)
for cx, cy in ((3.2, -5.0), (6.4, -4.6)):
    for k in range(3): a = k * 120 + 25; put('chair', (cx + 1.05 * math.cos(math.radians(a)), cy + 1.05 * math.sin(math.radians(a)), 0), a - 90)
put('chicken', (3.2, -5.0, .8)); put('mug', (3.6, -4.7, .8), 30); put('mug', (2.8, -5.3, .8), 200); put('mug', (6.4, -4.4, .8)); put('mug', (5.0, -1.6, 1.1)); put('mug', (6.1, -1.7, 1.1), 90)
put('lantern', (4.1, -.3, 1.5)); put('lantern', (.3, -6.0, 1.5), 90)
light('A.hearth', (1.35, -3.6, .55), 130, .2); light('B.lamp', (4.1, -.55, 1.7), 22); light('B.lamp2', (.6, -6.0, 1.7), 14); light('B.bar', (6.5, -1.0, 1.9), 26)
s = bpy.data.lights.new('SUN', 'SUN'); s.energy = math.pi; s.angle = .03; so = bpy.data.objects.new('SUN', s); so.rotation_euler = (math.radians(38), math.radians(-28), 0); S.collection.objects.link(so)
bpy.ops.wm.save_as_mainfile(filepath=A[0])
