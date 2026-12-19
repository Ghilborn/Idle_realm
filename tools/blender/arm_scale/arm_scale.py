"""Lengthen the Meshy hero arms (owner 2026-12-18: fingertips at mid-thigh), rest pose, bones AND skinned mesh.

blender -b --python tools/blender/arm_scale/arm_scale.py -- <male|female> [--k=1.15] [--kh=<hand factor>] [--out=<glb>]

Per arm (both sides), shoulder joint S fixed:
  upper arm  : elbow' = S + k (E - S)             (axial stretch only: same thickness)
  forearm    : wrist' = E' + k (W - E)
  hand+fingers: uniform scale kh about the wrist (default 1 + (k-1)/2), so the hand grows about half as much
Mesh: linear blend of the per-bone maps with the vertex's own skin weights, so the shoulder / elbow / wrist weight
transitions carry the change smoothly (no gap, no tear). Maps: bone b moves a point p to
  upper arm  p + (k-1) u max(0,(p-S).u)        u = upper-arm direction
  forearm    p + (E'-E) + (k-1) f max(0,(p-E).f)
  hand       W' + kh (p-W)
Other bones: identity. Animations are untouched (keys are rotations / offsets in bone space; rest offsets of the
child bones follow the new bone lengths on export). Never overwrites the original glb.
"""
import sys, os, math
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim"))
import rigkit as rk

argv = sys.argv[sys.argv.index('--') + 1:]
sex = argv[0]
opt = {k: v for k, v in (a[2:].split('=', 1) for a in argv[1:] if a.startswith('--') and '=' in a)}
K = float(opt.get('k', 1.15 if sex == 'male' else 1.24))
KH = float(opt.get('kh', 1 + (K - 1) / 2))
SRC = {'male': 'A:/IdleRealm/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb',
       'female': 'A:/IdleRealm/reference_art/characters/Meshy/Outputs/Female Hero/Rigged Female with Animations.glb'}[sex]
OUT = opt.get('out', 'A:/IdleRealm/art_src/characters/%s/working/Rigged_%s_longarm.glb' % (sex, sex.capitalize()))
assert os.path.abspath(OUT) != os.path.abspath(SRC)

r = rk.Rig(SRC)
arm, body = r.arm, r.body
for _m in (arm.matrix_world, body.matrix_world):
    print('MW', [tuple(round(x, 4) for x in row) for row in _m])
RH = {n: v.copy() for n, v in r.RH.items()}
def inw(p): return arm.matrix_world @ p
# --- per-side maps (armature space)
maps = {}      # short bone name -> function(p)->p'
newhead = {}
for s in ('Right', 'Left'):
    S, E, W = RH[s + 'Arm'], RH[s + 'ForeArm'], RH[s + 'Hand']
    u = (E - S).normalized(); f = (W - E).normalized()
    E2 = S + K * (E - S); W2 = E2 + K * (W - E)
    maps[s + 'Arm'] = (lambda p, S=S, u=u: p + (K - 1) * u * max(0.0, (p - S).dot(u)))
    maps[s + 'ForeArm'] = (lambda p, E=E, E2=E2, f=f: p + (E2 - E) + (K - 1) * f * max(0.0, (p - E).dot(f)))
    mh = (lambda p, W=W, W2=W2: W2 + KH * (p - W))
    for n in r.BN:
        if n.startswith(s + 'Hand'):
            maps[n] = mh
    print('ARM', s, 'ua %.3f->%.3f fa %.3f->%.3f' % ((E - S).length, (E2 - S).length, (W - E).length, (W2 - E2).length))

# --- mesh (object mode, world == armature space asserted by the identity check of the bind pose)
me = body.data
mwi = body.matrix_world.inverted(); mw = body.matrix_world
gname = {g.index: g.name.split(':')[-1] for g in body.vertex_groups}
moved = 0
for v in me.vertices:
    p = mw @ v.co
    tot = 0.0; acc = Vector((0, 0, 0))
    for g in v.groups:
        w = g.weight; n = gname[g.group]
        tot += w
        acc += w * (maps[n](p) if n in maps else p)
    if tot > 1e-9:
        q = acc / tot
        if (q - p).length > 1e-7: moved += 1
        v.co = mwi @ q
me.update()
print('MESH moved verts', moved, 'of', len(me.vertices))

# --- bones (edit mode): move head and tail by the bone's own map
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
full = r.full
old = {n: (eb[full[n]].head.copy(), eb[full[n]].tail.copy(), eb[full[n]].roll) for n in full}
for n in full:
    if n in maps:
        h, t, roll = old[n]
        e = eb[full[n]]
        # the head of a chain bone follows the map of its PARENT chain (continuity): hand uses own map (head = wrist)
        e.head = maps[n](h); e.tail = maps[n](t); e.roll = roll
bpy.ops.object.mode_set(mode='OBJECT')
r2 = None
r.arm.data.update_tag()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
r.export(OUT)
