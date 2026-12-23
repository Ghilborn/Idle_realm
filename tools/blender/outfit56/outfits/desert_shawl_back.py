"""Desert (female), step after desert.py: carries the shawl round behind the upper arms, where the sleeve showed bare between the shawl and the woven
triangle. The added cloth is the sleeve's own surface lifted 5 mm with the sleeve's weights, so it moves with the sleeve. Run once per build:
  blender -b <working>/female/desert/source/outfit_desert_rigged.blend --python-exit-code 1 --python tools/blender/outfit56/outfits/desert_shawl_back.py"""
import bpy,bmesh,math
from mathutils import Vector
LIFT,X0,X1=.005,.195,.388
back,chest=bpy.data.objects["f_back_desert"],bpy.data.objects["f_chest_desert"]
assert not back.get("shawl_back"),"already added"
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); M=chest.matrix_world; B=back.matrix_world.inverted(); lin=[m.name.split(".")[0] for m in chest.data.materials].index("desert_dlinen"); mant=[m.name.split(".")[0] for m in back.data.materials].index("desert_dmantle")
V,F,UV,W=[],[],[],[]
for sg,side in ((1,"Left"),(-1,"Right")):
    b=arm.data.bones["mixamorig:"+side+"Arm"]; h,t=arm.matrix_world@b.head_local,arm.matrix_world@b.tail_local
    ax=lambda x: h+(t-h)*((abs(x)-abs(h.x))/(abs(t.x)-abs(h.x)))
    ang=lambda p: (math.degrees(math.atan2(p.y-ax(p.x).y,p.z-ax(p.x).z))+90)%360-90          # 0 top of the arm, 90 behind it, 180 under it (T-pose)
    bm=bmesh.new(); bm.from_mesh(chest.data); bm.transform(M); bm.normal_update()
    def keep(f):
        c=f.calc_center_median(); r=c-ax(c.x); r.x=0
        return f.material_index==lin and c.x*sg>.14 and c.x*sg<.42 and r.length<.15 and abs(f.normal.dot(r.normalized()))>.25 and -30<ang(c)<225
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if not keep(f)],context="FACES")
    for x,s in ((X0,-1),(X1,1)):
        bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(sg*x,0,0),plane_no=(sg*s,0,0),clear_outer=True)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=2e-5); bm.normal_update(); seen=set(); parts=[]     # the sleeve is the largest connected sheet
    for f in bm.faces:
        if f in seen: continue
        st,q=[f],[]; seen.add(f)
        while st:
            g=st.pop(); q.append(g)
            for e in g.edges:
                for k in e.link_faces:
                    if k not in seen: seen.add(k); st.append(k)
        parts.append(q)
    rad=lambda q: sum((f.calc_center_median()-ax(f.calc_center_median().x)).length for f in q)/len(q)
    top=max(map(len,parts)); best=max((q for q in parts if len(q)>.6*top),key=rad); print("SHEETS",side,[(len(q),round(rad(q),4)) for q in parts if len(q)>.2*top],"took",len(best)); keepf=set(best)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f not in keepf],context="FACES"); bm.normal_update()
    if sum(f.normal.dot(f.calc_center_median()-ax(f.calc_center_median().x)) for f in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:]); bm.normal_update()
    dl=bm.verts.layers.deform.active; N={v:v.normal.copy() for v in bm.verts}; base=len(V); ix={}
    def uv(p):
        a=max(ang(p),-30); u=.012+.62*math.radians(a+30)*.055; return (u if sg<0 else 1-u, .42+.56*(abs(p.x)-X0)/(X1-X0))
    def put(p,v): V.append(B@p); UV.append(uv(p)); W.append({chest.vertex_groups[g].name:w for g,w in v[dl].items()}); return len(V)-1
    for v in bm.verts:
        p=v.co.copy()
        if abs(p.x)>X1-.003: p.x+=sg*(.005*math.sin(ang(p)*.16)+.003*math.sin(ang(p)*.41+1))       # worn, uneven hem
        ix[v]=put(p+N[v]*LIFT,v)
    for f in bm.faces: F.append([ix[v] for v in f.verts])
    low={}
    for e in bm.edges:                                                                          # edges turned in to the sleeve, so the cloth has a thickness
        if len(e.link_faces)!=1: continue
        l=next(l for l in e.link_faces[0].loops if l.edge==e); a,c=l.vert,l.link_loop_next.vert
        for v in (a,c):
            if v not in low: low[v]=put(v.co+N[v]*.0004,v)
        F.append([ix[c],ix[a],low[a],low[c]])
    bm.free()
me=bpy.data.meshes.new("shawl_back"); me.from_pydata(V,[],F); lay=me.uv_layers.new(name=back.data.uv_layers.active.name)
for l in me.loops: lay.data[l.index].uv=UV[l.vertex_index]
for m in back.data.materials: me.materials.append(m)
for p in me.polygons: p.material_index=mant; p.use_smooth=True
o=bpy.data.objects.new("shawl_back",me); bpy.context.scene.collection.objects.link(o); o.matrix_world=back.matrix_world
for i,w in enumerate(W):
    for n,x in w.items(): (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i],x,"REPLACE")
n=len(back.data.polygons); bpy.ops.object.select_all(action="DESELECT"); back.hide_set(False); o.select_set(True); back.select_set(True); bpy.context.view_layer.objects.active=back; bpy.ops.object.join(); back["shawl_back"]=1
print("SHAWL BACK",n,"->",len(back.data.polygons)); bpy.ops.wm.save_mainfile()
