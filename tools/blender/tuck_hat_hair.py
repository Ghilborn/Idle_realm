"""Pulls the parts of a hair style that come through a hat or kerchief inside it (installed .glb files in, _on_<outfit>.glb out).
  blender -b --factory-startup --python-exit-code 1 --python tools/blender/tuck_hat_hair.py -- <f|m> <style> <outfit> [<outfit> ...]"""
import bpy,sys,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","assets","hero3d"); sx,style,*outs=sys.argv[sys.argv.index("--")+1:]; GAP=0.010
for o in outs:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{R}/outfits/{sx}_{o}.glb")
    hat=next(b for b in bpy.data.objects if b.type=="MESH" and b.name.startswith(f"{sx}_head_")); old=set(bpy.data.objects)
    for b in old:
        if b.type=="ARMATURE": b.data.pose_position="REST"
    bpy.ops.import_scene.gltf(filepath=f"{R}/hair/{sx}_{style}.glb"); new=[b for b in bpy.data.objects if b not in old]
    arm=next(b for b in new if b.type=="ARMATURE"); arm.data.pose_position="REST"; hair=next(b for b in new if b.type=="MESH" and b.vertex_groups); bpy.context.view_layer.update()
    HV=[hat.matrix_world@v.co for v in hat.data.vertices]; T=BVHTree.FromPolygons(HV,[tuple(p.vertices) for p in hat.data.polygons]); top=max(v.z for v in HV)
    C=[v for v in HV if v.z>top-0.09]; ax=sum((v.x for v in C))/len(C); ay=sum((v.y for v in C))/len(C)
    bpy.ops.object.select_all(action="DESELECT"); hair.select_set(True); bpy.context.view_layer.objects.active=hair; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.mesh.subdivide(number_cuts=1); bpy.ops.object.mode_set(mode="OBJECT")
    M=hair.matrix_world; I=M.inverted(); n=0
    for v in hair.data.vertices:
        p=M@v.co
        if p.z>top-0.012: p.z=top-0.012-0.3*(p.z-top+0.012); v.co=I@p
        a=Vector((ax,ay,p.z)); d=p-a; L=d.length
        if L<1e-4: continue
        d/=L; hit=T.ray_cast(a,d,L+GAP)[0]       # the first cloth met on the way out from the middle of the head
        if hit is not None: v.co=I@(a+d*max((hit-a).length-GAP,0.0)); n+=1
    hair.data.update(); bpy.ops.object.shade_smooth(); bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); hair.select_set(True); bpy.context.view_layer.objects.active=arm; arm.data.pose_position="POSE"
    bpy.ops.export_scene.gltf(filepath=f"{R}/hair/{sx}_{style}_on_{o}.glb",export_format="GLB",use_selection=True,export_apply=False,export_image_format="WEBP",export_image_quality=88,export_skins=True,export_all_influences=False,export_animations=False)
    print("TUCKED",o,n,"of",len(hair.data.vertices),"tris",sum(len(p.vertices)-2 for p in hair.data.polygons),"axis",round(ax,3),round(ay,3))
