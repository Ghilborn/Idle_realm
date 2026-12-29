"""Second, lighter meshes of kit pieces that stand many to a room (stores, smithies): same shape and same place in the picture, fewer faces.

  blender -b --python tools/world3d/pieces/lighter.py          then --import, kit_numbers.gd and kit_unseen.py

<piece>_lt.glb beside <piece>.glb, for the pieces and the share of faces in KEEP; run it again when one of them was baked anew."""
import bpy, os
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'assets', 'world3d', 'kit')
KEEP = {('fine_bench', '_min'): .45, ('sn_shelf_jars', '_min'): .55, ('sn_shelf_ropes', '_min'): .55, ('home_cask_rack', '_min'): .55, ('out_hay_bale', '_min'): .45, ('out_net_pile', '_min'): .5, ('out_rope_bundle', '_min'): .4, ('home_workbench', '_min'): .6,
        ('fine_crates', '_lt'): .34, ('fine_sacks', '_lt'): .38,
        ('fine_crates', '_min'): .15, ('fine_sacks', '_min'): .18, ('fine_log_stack', '_min'): .42, ('arms_swords', '_min'): .40, ('fine_chest_open', '_min'): .40, ('fine_chest_shut', '_min'): .40, ('fine_barrow', '_min'): .45, ('out_stall', '_min'): .55}  # _min: rooms of trades and halls, that hold many
for (i, end), share in KEEP.items():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=os.path.join(KIT, i + '.glb'))
    o = next(o for o in bpy.data.objects if o.type == 'MESH')
    o.name = o.data.name = i + end
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    o.modifiers.new('d', 'DECIMATE').ratio = share
    bpy.ops.object.modifier_apply(modifier='d')
    print('LIGHTER', i + end, n, sum(len(p.vertices) - 2 for p in o.data.polygons), [a.name for a in o.data.color_attributes], flush=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(KIT, i + end + '.glb'), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
