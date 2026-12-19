"""blender -b --python clipshot.py -- <glb> <outdir> <tag> <sex> clip:frame[,clip:frame...]  (front+side stills at a clip frame)"""
import sys, os
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim"))
import rigkit as rk
glb, out, tag, sex, spec = sys.argv[sys.argv.index('--') + 1:][:5]
r = rk.Rig(glb); H = r.height
r.arm.animation_data_create()
for cf in spec.split(','):
    c, f = cf.split(':')
    r.arm.animation_data.action = bpy.data.actions[c]; r.sc.frame_set(int(f))
    z = H * (0.5 if c != 'Sit_and_Drink' else 0.35)
    for vn, vd in (('F', (0, -1, 0)), ('S', (1, 0, 0))):
        r.camera(Vector(vd), H * 0.75, Vector((0, 0, z)), res=(450, 450))
        r.sc.render.filepath = '%s/%s_%s_%s_%s_%s.png' % (out, tag, sex, c, f, vn)
        bpy.ops.render.render(write_still=True)
