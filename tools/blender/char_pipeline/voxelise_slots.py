"""One voxelisation per outfit SLOT (owner 2026-12-15 slot sheets): the bald body (base underwear) plus ONLY that slot's
piece(s), natural dyed colours, REST pose.  A patched copy of voxelise_pilot.py (that file is not changed).

blender -b --factory-startup --python tools/blender/char_pipeline/voxelise_slots.py -- <sex> <outfit> [--slots=head,chest,..]
Writes working/voxel_pilot/<outfit>_REST_<slot>.npz (slot 'none' = body only) and <outfit>_slots_report.json
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "voxelise_pilot.py"), encoding="utf-8").read()
src = src.replace('opt = {k: v', 'a = [x for x in a if not x.startswith("--hair") and not x.startswith("--poses")] + ["--hair=none", "--poses=REST"]\nopt = {k: v', 1)
src = src.replace("for pose in poses:\n    t0 = time.time()", '''_slots = [s for s in opt.get("slots", "none,head,chest,waist,hands,legs,feet").split(",")]
_have = {slot_of(o) for o in pieces}
_slots = [s for s in _slots if s == "none" or s in _have]
print("SLOTS", _slots, "present", sorted(_have))
if "none" in _slots and True: pass
_grp = {g.index: g.name for g in body.vertex_groups}
_worn = body.vertex_groups["hide.worn"]
def _only(slot):
    shown = [o for o in pieces if slot_of(o) == slot]
    for o in pieces: o.hide_render = o not in shown
    names = {"hide." + o.name for o in shown}
    on = [v.index for v in body.data.vertices if any(_grp.get(g.group) in names and g.weight > 0.5 for g in v.groups)]
    _worn.remove(list(range(len(body.data.vertices))))
    if on: _worn.add(on, 1.0, "REPLACE")
    bpy.context.view_layer.update()
    print("SLOT", slot, [o.name for o in shown], "skin hidden", len(on), flush=True)
for pose, _slot in [(p, s) for s in _slots for p in poses]:
    t0 = time.time(); _only(_slot)''', 1)
src = src.replace('fr_lbl = fr_lbl + opt.get("suffix", "")', 'fr_lbl = fr_lbl + "_" + _slot', 1)
src = src.replace('f"{outfit}_report.json"', 'f"{outfit}_slots_report.json"', 1)
exec(compile(src, "voxelise_pilot_patched", "exec"))
