"""Give every PNG in assets/rendered/buildings/ the same import settings as the character sheets
(lossy WebP, quality 0.49, no mipmaps), so the kit stays small in the APK. Plain Python:

    python tools/blender/kit_imports.py          (v1 kit: assets/rendered/buildings/)
    python tools/blender/kit_imports.py --v2     (kit v2: assets/rendered/buildings2/, day and _glow sheets)
    python tools/blender/kit_imports.py --flora  (assets/rendered/swamp_flora.png)
    python tools/blender/kit_imports.py --mine   (cave and mine sheets: assets/rendered/mine/)
    python tools/blender/kit_imports.py --v3     (kit v3: assets/rendered/buildings3/, day, _glow and _shadow sheets)
    python tools/blender/kit_imports.py --v4     (kit v4: assets/rendered/kit4/, the 3D kit awaiting approval)
    python tools/blender/kit_imports.py --plants4 (the voxel plant sheets: assets/rendered/plants4/)

Existing .import files keep their uid and paths and get the [params] of
assets/rendered/characters/clothes.png.import; missing ones are written in full (the uid is left
for Godot to add on the next import, which keeps the params). Re-run after any re-render, since
an import of a new PNG writes default (lossless) settings.
"""
import glob
import hashlib
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REF = os.path.join(ROOT, "assets", "rendered", "characters", "clothes.png.import")
if not os.path.exists(REF):  # (the old character sheets are gone: any lossy kit sheet carries the same params)
    REF = os.path.join(ROOT, "assets", "rendered", "buildings3", "bog_dungeon.png.import")
ref = open(REF, encoding="utf-8").read()
params = ref[ref.index("[params]"):]

KIT_DIR = "plants4" if "--plants4" in sys.argv else "mine" if "--mine" in sys.argv else "kit4" if "--v4" in sys.argv else "buildings3" if "--v3" in sys.argv else ("buildings2" if "--v2" in sys.argv else "buildings")
changed = 0
PNGS = [os.path.join(ROOT, "assets", "rendered", "swamp_flora.png")] if "--flora" in sys.argv else sorted(glob.glob(os.path.join(ROOT, "assets", "rendered", KIT_DIR, "*.png")))
for png in PNGS:
    imp = png + ".import"
    res = "res://" + os.path.relpath(png, ROOT).replace("\\", "/")
    ctex = f"res://.godot/imported/{os.path.basename(png)}-{hashlib.md5(res.encode()).hexdigest()}.ctex"
    if os.path.exists(imp):
        old = open(imp, encoding="utf-8").read()
        new = old[:old.index("[params]")] + params if "[params]" in old else old + "\n" + params
    else:
        old = ""
        new = ("[remap]\n\nimporter=\"texture\"\ntype=\"CompressedTexture2D\"\n"
               f"path=\"{ctex}\"\nmetadata={{\n\"vram_texture\": false\n}}\n\n[deps]\n\n"
               f"source_file=\"{res}\"\ndest_files=[\"{ctex}\"]\n\n" + params)
    if new != old:
        open(imp, "w", encoding="utf-8", newline="\n").write(new)
        changed += 1
    mode = re.search(r"compress/mode=(\d)", new).group(1)
    print(f"{os.path.basename(imp)}: compress/mode={mode}{' (updated)' if new != old else ''}")
print(f"{changed} file(s) updated")
