"""Do the outfit pieces fit the long arm?  blender -b --python outfit_check.py -- <sex> <outfit> <mode> <outdir> [K] [KH]
mode old        : the rigged outfit as shipped
     new_unfit  : body mesh + rig lengthened, pieces NOT touched (= what the game would show without a refit)
     new_stretch: body, rig AND the pieces stretched by the same per-bone maps (approximation of a refit)
Renders (stance frame and rest pose; front, SE, close-up of the right forearm) and prints sleeve/cuff numbers:
   wrist-bone to the end of the chest piece (cm) and the hand-piece gap."""
import sys, os, math
import bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
sex, outfit, mode, out = a[:4]
tag = sex[0]
K = float(a[4]) if len(a) > 4 else (1.15 if sex == 'male' else 1.24)
KH = float(a[5]) if len(a) > 5 else 1 + (K - 1) / 2
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath='A:/IdleRealm/art_src/characters/%s/%s/outfit_%s_rigged.blend' % (sex, 'working_longarm' if os.environ.get('CP_BODY') else 'working', outfit))
rig = bpy.data.objects['rig_' + tag]; body = bpy.data.objects['body_' + tag]
pieces = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o is not body]
short = lambda n: n.split(':')[-1]
print('PIECES', [p.name for p in pieces])
if rig.animation_data: rig.animation_data.action = None
for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
bpy.context.view_layer.update()
RH = {short(b.name): b.head_local.copy() for b in rig.data.bones}
maps = {}
for s in ('Right', 'Left'):
    S, E, W = RH[s + 'Arm'], RH[s + 'ForeArm'], RH[s + 'Hand']
    u = (E - S).normalized(); f = (W - E).normalized(); E2 = S + K * (E - S); W2 = E2 + K * (W - E)
    maps[s + 'Arm'] = (lambda p, S=S, u=u: p + (K - 1) * u * max(0.0, (p - S).dot(u)))
    maps[s + 'ForeArm'] = (lambda p, E=E, E2=E2, f=f: p + (E2 - E) + (K - 1) * f * max(0.0, (p - E).dot(f)))
    mh = (lambda p, W=W, W2=W2: W2 + KH * (p - W))
    for b in rig.data.bones:
        if short(b.name).startswith(s + 'Hand'): maps[short(b.name)] = mh
def deform(ob):
    gname = {g.index: short(g.name) for g in ob.vertex_groups}
    mw = ob.matrix_world; mwi = mw.inverted()
    for v in ob.data.vertices:
        p = mw @ v.co; tot = 0.0; acc = Vector((0, 0, 0))
        for g in v.groups:
            n = gname[g.group]; tot += g.weight
            acc += g.weight * (maps[n](p) if n in maps else p)
        if tot > 1e-9: v.co = mwi @ (acc / tot)
    ob.data.update()
if mode != 'old':
    deform(body)
    if mode == 'new_stretch':
        for p in pieces: deform(p)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    eb = rig.data.edit_bones
    old = {e.name: (e.head.copy(), e.tail.copy(), e.roll) for e in eb}
    for n, (h, t, roll) in old.items():
        if short(n) in maps:
            e = eb[n]; e.head = maps[short(n)](h); e.tail = maps[short(n)](t); e.roll = roll
    bpy.ops.object.mode_set(mode='OBJECT')
for o in bpy.data.objects:
    if o.type == 'MESH' and o is not body:
        o.hide_render = not (o in pieces and any(k in o.name for k in ('_chest_', '_hands_', '_gloves', '_arms')))
for o in bpy.data.objects:
    if os.environ.get('OC_HIDE') and os.environ['OC_HIDE'] in o.name: o.hide_render = True
for m in body.modifiers:
    if m.type == 'MASK': m.show_render = m.show_viewport = False
act = bpy.data.actions.get('Combat_Stance')
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
sh.show_shadows = True; sh.shadow_intensity = 0.35; sc.display.light_direction = (0.45, -0.35, 0.82)
if sc.world is None: sc.world = bpy.data.worlds.new('w')
sc.world.color = (0.36, 0.43, 0.52)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
def shot(name, dv, tgt, scale, res=(500, 600)):
    dv = Vector(dv).normalized(); cam.location = Vector(tgt) + dv * 10
    cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = scale
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = '%s/%s_%s_%s_%s_%s.png' % (out, mode, sex, outfit, 'pose', name); bpy.ops.render.render(write_still=True)
for pose in ('rest', 'stance'):
    if pose == 'stance':
        if act is None: break
        rig.animation_data_create(); rig.animation_data.action = act; sc.frame_set(1)
    bpy.context.view_layer.update()
    wrist = rig.matrix_world @ rig.pose.bones[[b.name for b in rig.data.bones if short(b.name) == 'RightHand'][0]].head
    for vn, dv, tg, sc_ in (('front', (0, -1, 0), (0, 0, 0.95), 1.9), ('se', (1, -1, 0.1), (0, 0, 0.95), 1.9),
                            ('cuff', (0, -1, 0.1), wrist, 0.45), ('cuffS', (-1, 0, 0.1), wrist, 0.45), ('cuffT', (0.0, -0.15, 1), wrist, 0.45), ('cuffB', (0, 0.3, -1), wrist, 0.45)):
        sc.render.filepath = '%s/%s_%s_%s_%s_%s.png' % (out, mode, sex, outfit, pose, vn)
        dvn = Vector(dv).normalized(); cam.location = Vector(tg) + dvn * 10
        cam.rotation_euler = (-dvn).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = sc_
        sc.render.resolution_x, sc.render.resolution_y = (500, 600) if vn in ('front', 'se') else (500, 500)
        bpy.ops.render.render(write_still=True)
print('DONE', mode, sex, outfit)
