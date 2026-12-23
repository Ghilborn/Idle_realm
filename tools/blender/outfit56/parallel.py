"""Build an outfit with one Blender process per slot, then join the parts: same result as the plain run, in the time of its slowest slot.

  python tools/blender/outfit56/parallel.py <outfit script> <source folder> [--fast] [--nosolve] [--only=chest,waist] [--jobs=6]
  --only rebuilds just these slots and takes the other parts from the last run (same quality). Each slot is shaped with the slots it is worn over (NEEDS).
"""
import os
import subprocess
import sys
import time

NEEDS = {"legs": "legs", "waist": "legs,chest,waist", "chest": "chest", "head": "head", "neck": "chest,neck", "hands": "chest,hands", "ring": "ring", "feet": "legs,feet", "back": "legs,chest,waist,back"}


def join(folder, out, slots):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=f"{folder}/part_{slots[0]}.blend"); sc = bpy.context.scene; rig = next(o for o in sc.objects if o.type == "ARMATURE"); coll = next(o for o in sc.objects if "slot" in o).users_collection[0]
    for s in slots[1:]:
        with bpy.data.libraries.load(f"{folder}/part_{s}.blend") as (a, b):
            b.objects = [n for n in a.objects if n.startswith(f"{rig.name[-1]}_{s}_")]
        for o in b.objects:
            coll.objects.link(o); o.parent = rig
            for m in o.modifiers:
                if m.type == "ARMATURE":
                    m.object = rig
            for q in o.material_slots:
                k = q.material.name.rsplit(".", 1); old = bpy.data.materials.get(k[0]) if k[-1].isdigit() else None
                if old and old != q.material:
                    q.material = old
    for o in list(bpy.data.objects):                               # the second rigs that came along
        if o.name not in sc.objects:
            bpy.data.objects.remove(o)
    for _ in range(3):
        bpy.data.orphans_purge(do_recursive=True)
    print("JOINED", sorted((o.name, len(o.data.vertices)) for o in sc.objects if "slot" in o)); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)


if "--join" in sys.argv:
    k = sys.argv.index("--join"); join(sys.argv[k + 1], sys.argv[k + 2], sys.argv[k + 3].split(","))
elif __name__ == "__main__":
    script, folder = sys.argv[1:3]; opt = sys.argv[3:]; only = next((a[7:].split(",") for a in opt if a.startswith("--only=")), None); jobs = int(next((a[7:] for a in opt if a.startswith("--jobs=")), 6)); pas = [a for a in opt if a in ("--fast", "--nosolve")]
    B = "A:/Tools/blender/blender.exe"; src = open(script, encoding="utf-8").read(); slots = [s for s in NEEDS if f'("{s}",' in src[src.rindex("run("):]]; todo = [s for s in ("waist", "back", "chest", "feet", "hands", "legs", "head", "neck", "ring") if s in slots and (not only or s in only)]; live, bad, t0 = {}, [], time.time()
    while todo or live:
        while todo and len(live) < jobs:
            s = todo.pop(0); f = open(f"{folder}/part_{s}.log", "w"); live[s] = (subprocess.Popen([B, "-b", "--factory-startup", "--python-exit-code", "1", "--python", script, "--", *pas, f"--part={s}", f"--only={NEEDS[s]}"], stdout=f, stderr=f), f)
        time.sleep(0.5)
        for s, (p, f) in list(live.items()):
            if p.poll() is not None:
                f.close(); del live[s]; print(f"[{time.time() - t0:5.0f}s] {s} {'ok' if p.returncode == 0 else 'FAIL, see part_' + s + '.log'}", flush=True)
                if p.returncode:
                    bad.append(s)
    if bad:
        sys.exit(1)
    name = next(l.split('"')[1] for l in src.splitlines() if l.startswith(("OUTFIT =", 'run("'))); out = f"{folder}/" + ("fast.blend" if "--fast" in pas else f"outfit_{name}_rigged.blend")
    r = subprocess.run([B, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.abspath(__file__), "--", "--join", folder, out, ",".join(slots)], capture_output=True, text=True); print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if l.startswith(("JOINED", "Traceback")) or "Error" in l)); print(f"[{time.time() - t0:5.0f}s] {out}"); sys.exit(r.returncode)
