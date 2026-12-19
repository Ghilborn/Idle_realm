"""Phase 2 (2026-12-15): build the MALE split blends of the whimsical pieces from the owner-approved FEMALE split blends.

blender -b --factory-startup --python tools/blender/char_pipeline/male_whim_src.py

Writes male working/outfit_{farmer,magic,brothel,fancy3}_split.blend + .json (pieces renamed f_ -> m_, still in the sheet frame).
Never overwrites an existing male file. The female files are only read."""
import bpy, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C

PIECES = {"farmer": ["f_head_farmer"], "magic": ["f_head_magic", "f_neck_magic", "f_ring_magic.L", "f_ring_magic.R"],
          "brothel": ["f_feet_brothel.L", "f_feet_brothel.R"], "fancy3": ["f_feet_fancy3.L", "f_feet_fancy3.R"]}
FW = C.paths("female")["working"]; MW = C.paths("male")["working"]
for outfit, names in PIECES.items():
    out = f"{MW}/outfit_{outfit}_split.blend"
    if os.path.exists(out):
        print("EXISTS, skipped", out); continue
    bpy.ops.wm.open_mainfile(filepath=f"{FW}/outfit_{outfit}_split.blend")
    for o in list(bpy.data.objects):
        if o.name not in names: bpy.data.objects.remove(o, do_unlink=True)
    meta = {"sex": "male", "outfit": outfit, "source": f"from female outfit_{outfit}_split.blend (approved whimsical pieces)", "pieces": {}}
    for o in bpy.data.objects:
        o.name = "m_" + o.name[2:]; o.data.name = o.name
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        meta["pieces"][o.name] = {"verts": len(co), "faces": len(o.data.polygons), "clusters": 1, "min": [round(float(x), 4) for x in co.min(0)], "max": [round(float(x), 4) for x in co.max(0)]}
    for im in bpy.data.images:
        if im.source == "FILE" and not im.packed_file:
            try: im.pack()
            except Exception as ex: print("pack fail", im.name, ex)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    json.dump(meta, open(f"{MW}/outfit_{outfit}_split.json", "w"), indent=1)
    print("WROTE", out, list(meta["pieces"]))
