"""render.py -- <dir with glbs and pictures> <out.png> <mode> w h upp <light> name@x,y[,turn] ...
mode: iso (game), front, left, back; upp: pixels per unit; light: day night black"""
import bpy, sys, math, os
import numpy as np
from mathutils import Vector, Matrix
A=sys.argv[sys.argv.index('--')+1:]
D,out,mode,W,H,ppu,light=A[0],A[1],A[2],int(A[3]),int(A[4]),float(A[5]),A[6]
centre=None
items=[]
for a in A[7:]:
    if a.startswith('at='): centre=[float(v) for v in a[3:].split(',')]; continue
    n,p=a.split('@'); items.append((n,[float(v) for v in p.split(',')]))
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
LIGHT={'day':((.39,.49,.7),(2.15,1.76,1.2),(-102,41),1.),'night':((.15,.195,.27),(.165,.215,.315),(-82,46),1.),'black':((.60,.62,.66),(2.2,2.05,1.8),(-75,42),1.)}
sky,sun,way,expo=LIGHT[light]
ALBP,NRMP=[os.path.join(D,'models_desert2_%s.png'%k) for k in ('albedo','nrm')]
def mat(sand=False):
    m=bpy.data.materials.new('m'); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links; N.clear()
    def nd(k,**kw):
        n=N.new(k)
        for a,b in kw.items(): setattr(n,a,b)
        return n
    def math_(op,a,b=None,c=None):
        n=nd('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    def vm(op,a,b=None,s=None):
        n=nd('ShaderNodeVectorMath',operation=op)
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,tuple): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        if s is not None:
            if isinstance(s,(int,float)): n.inputs['Scale'].default_value=s
            else: L.new(s,n.inputs['Scale'])
        return n.outputs['Value' if op=='DOT_PRODUCT' else 'Vector']
    geo=nd('ShaderNodeNewGeometry')
    if sand:
        nz=nd('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.2; nz.inputs['Detail'].default_value=8
        cr=nd('ShaderNodeMix',data_type='RGBA'); L.new(nz.outputs[0],cr.inputs[0])
        cr.inputs[6].default_value=(.41,.25,.112,1); cr.inputs[7].default_value=(.50,.32,.150,1)
        alb=cr.outputs[2]; nor=None; cav=None; painted=0.
    else:
        painted=1.
        uv=nd('ShaderNodeUVMap'); co=nd('ShaderNodeVertexColor',layer_name='Color')
        sep=nd('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0],sep.inputs[0])
        lay=math_('FLOOR',math_('MULTIPLY',co.outputs['Alpha'],64.))
        u=math_('DIVIDE',math_('ADD',sep.outputs[0],lay),4.)
        cb=nd('ShaderNodeCombineXYZ'); L.new(u,cb.inputs[0]); L.new(sep.outputs[1],cb.inputs[1])
        ia=bpy.data.images.load(ALBP,check_existing=True); ib=bpy.data.images.load(NRMP,check_existing=True); ib.colorspace_settings.name='Non-Color'; ib.alpha_mode='CHANNEL_PACKED'
        ta=nd('ShaderNodeTexImage',image=ia); tb=nd('ShaderNodeTexImage',image=ib)
        L.new(cb.outputs[0],ta.inputs[0]); L.new(cb.outputs[0],tb.inputs[0])
        s3=nd('ShaderNodeSeparateColor'); L.new(co.outputs[0],s3.inputs[0])
        cc=nd('ShaderNodeCombineXYZ')
        for i in range(3): L.new(math_('SQRT',s3.outputs[i]),cc.inputs[i])
        a=vm('MULTIPLY',ta.outputs[0],cc.outputs[0]); a=vm('ADD',a,(.020,.014,.010))
        lum=vm('DOT_PRODUCT',a,(.30,.55,.15))
        k=math_('MULTIPLY',math_('POWER',math_('DIVIDE',math_('ADD',lum,.012),.17),-.32),1.12)
        alb=vm('SCALE',a,None,k)
        s4=nd('ShaderNodeSeparateColor'); L.new(tb.outputs[0],s4.inputs[0])
        bz=nd('ShaderNodeCombineColor'); L.new(s4.outputs[0],bz.inputs[0]); L.new(s4.outputs[1],bz.inputs[1])
        nx=math_('SUBTRACT',math_('MULTIPLY',s4.outputs[0],2.),1.); ny=math_('SUBTRACT',math_('MULTIPLY',s4.outputs[1],2.),1.)
        z=math_('SQRT',math_('MAXIMUM',math_('SUBTRACT',1.,math_('ADD',math_('MULTIPLY',nx,nx),math_('MULTIPLY',ny,ny))),0.))
        L.new(math_('ADD',math_('MULTIPLY',z,.5),.5),bz.inputs[2])
        nm=nd('ShaderNodeNormalMap'); L.new(bz.outputs[0],nm.inputs['Color']); nor=nm.outputs[0]; cav=tb.outputs[1]
    wz=nd('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],wz.inputs[0]); wz=wz.outputs[2]
    A1=math_('ADD',math_('MULTIPLY',wz,.35),.65)
    B1=math_('ADD',math_('MULTIPLY',math_('SUBTRACT',1.,math_('MULTIPLY',math_('MAXIMUM',wz,0.),.6)),.20),.04*painted)
    lit=vm('ADD',vm('SCALE',tuple(sky),None,A1),vm('SCALE',tuple(sun),None,B1))
    if cav is not None: lit=vm('SCALE',lit,None,cav)
    em=nd('ShaderNodeEmission'); L.new(vm('MULTIPLY',alb,lit),em.inputs[0])
    df=nd('ShaderNodeBsdfDiffuse'); L.new(vm('SCALE',alb,None,1-.42*painted),df.inputs[0])
    if nor is not None: L.new(nor,df.inputs['Normal'])
    add=nd('ShaderNodeAddShader'); L.new(em.outputs[0],add.inputs[0]); L.new(df.outputs[0],add.inputs[1])
    # one sided, as the game draws it (for the camera only)
    tr=nd('ShaderNodeBsdfTransparent'); lp=nd('ShaderNodeLightPath'); mx=nd('ShaderNodeMixShader')
    L.new(math_('MULTIPLY',geo.outputs['Backfacing'],lp.outputs['Is Camera Ray']),mx.inputs[0]); L.new(add.outputs[0],mx.inputs[1]); L.new(tr.outputs[0],mx.inputs[2])
    o=nd('ShaderNodeOutputMaterial'); L.new(mx.outputs[0],o.inputs[0])
    return m
M=mat()
for n,p in items:
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=os.path.join(D,n+'.glb'))
    for o in [o for o in bpy.context.selected_objects if o.type=='MESH']:
        o.data.materials.clear(); o.data.materials.append(M)
        o.matrix_world=Matrix.Translation((p[0],p[1],0))@Matrix.Rotation(math.radians(p[2] if len(p)>2 else 0),4,'Z')@o.matrix_world
        if o==bpy.context.selected_objects[0]: print('ATTR',[a.name for a in o.data.color_attributes],[u.name for u in o.data.uv_layers])
if light!='black':
    bpy.ops.mesh.primitive_plane_add(size=200); bpy.context.object.data.materials.append(mat(True))
w=S.world=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0
r=math.radians(45+way[0]); up=math.radians(way[1])
if mode!='iso' :  # the sheets: light from before, above
    r+= {'front':math.radians(20),'left':math.radians(-70),'back':math.radians(200)}[mode]
g=(math.cos(r)*math.cos(up),-math.sin(up),math.sin(r)*math.cos(up)); d=Vector((g[0],-g[2],g[1]))
l=bpy.data.lights.new('s','SUN'); l.energy=math.pi*max(sun); l.color=[c/max(sun) for c in sun]; l.angle=.03
q=bpy.data.objects.new('s',l); q.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(q)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; k=bpy.data.objects.new('c',c); S.collection.objects.link(k); S.camera=k
v={'iso':Vector((1,-1,math.sqrt(2)*math.tan(math.radians(30)))),'front':Vector((1,-1,0)),'left':Vector((-1,-1,0)),'back':Vector((-1,1,0))}[mode].normalized()
c.ortho_scale=max(W,H)/ppu; c.clip_end=500
at=Vector(centre if centre else (0,0,1)); k.location=at+v*60; k.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
S.render.engine='CYCLES'; S.cycles.samples=24; S.cycles.use_denoising=False; S.cycles.max_bounces=0; S.cycles.transparent_max_bounces=32; S.cycles.device='CPU'; S.render.threads_mode='FIXED'; S.render.threads=3
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
S.render.resolution_x,S.render.resolution_y=W,H; S.render.filepath=out; S.render.image_settings.file_format='PNG'
bpy.ops.render.render(write_still=True)
