import sys,bpy
sys.path.insert(0,'A:/IdleRealm/tools/blender/meshy_anim')
import rigkit as rk
glb=sys.argv[-1]
r=rk.Rig(glb)
print('BONES',[ (n,round(b.length,3),b.parent.name.split(':')[-1] if b.parent else None,b.use_connect) for n,b in r.BN.items() if 'Right' in n and not 'Hand' in n[5:] or n=='RightHand'])
print('HANDBONES',[n for n in r.BN if n.startswith('RightHand')])
print('objs',[(o.name,o.type,len(o.data.vertices) if o.type=='MESH' else 0, o.data.shape_keys is not None if o.type=='MESH' else '') for o in bpy.data.objects])
print('actions',[(a.name,len(a.fcurves)) for a in bpy.data.actions][:40])
import collections
c=collections.Counter()
for a in bpy.data.actions:
    for f in a.fcurves:
        c[f.data_path.split('.')[-1]]+=1
print('chan',c)
print('mw',r.body.matrix_world, r.arm.matrix_world)
print('H',r.height, 'RH arm',r.RH['RightArm'],r.RH['RightForeArm'],r.RH['RightHand'], r.RH['RightShoulder'], r.BN['RightShoulder'].tail_local)
print('vg',[g.name for g in r.body.vertex_groups][:80])
