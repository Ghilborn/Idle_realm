"""blender -b --python closeups.py -- <sex> <glb> <tag> <outdir>: shoulder / elbow / wrist close-ups in 3 arm poses."""
import sys, os
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim"))
import rigkit as rk
sex, glb, tag, out = sys.argv[sys.argv.index('--') + 1:][:4]
r = rk.Rig(glb); H = r.height; ua, fa = r.L['Right']
def setpose(P):
    r.new_action('s', 1); r.key(P, 0); bpy.context.scene.frame_set(0)
def poses():
    P = r.pose(); yield 'rest', P
    P = r.pose()
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1; S = P.pos(s + 'Arm')
        P.arm(s, S + Vector((sg * 0.12, -(ua + fa) * 0.55, (ua + fa) * 0.15)), Vector((sg * 0.5, 1, -0.3)))
        P.hand(s, Vector((sg * 0.1, -1, 0)).normalized(), Vector((0, 0, 1)))
    yield 'bent', P
    P = r.pose()
    for s in rk.SIDES:
        sg = -1 if s == 'Right' else 1; S = P.pos(s + 'Arm')
        P.arm(s, S + Vector((sg * 0.05, -0.1, (ua + fa) * 0.98)), Vector((sg * 0.6, 0.3, 0)))
    yield 'up', P
    P = r.pose()
    for s in rk.SIDES:   # overhead chop-like: arm raised and bent back
        sg = -1 if s == 'Right' else 1; S = P.pos(s + 'Arm')
        P.arm(s, S + Vector((sg * 0.05, 0.15, 0.30)), Vector((sg * 0.5, 0.2, -1)))
    yield 'back', P
for name, P in poses():
    setpose(P)
    for jn in ('Arm', 'ForeArm', 'Hand'):
        c = P.pos('Right' + jn)
        for vn, vd in (('F', (0, -1, 0)), ('T', (0, -0.05, 1))):
            r.camera(Vector(vd), 0.34, c, res=(400, 400))
            bpy.context.scene.render.filepath = '%s/%s_%s_%s_%s_%s.png' % (out, tag, sex, name, jn, vn)
            bpy.ops.render.render(write_still=True)
