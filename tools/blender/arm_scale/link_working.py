"""Make art_src/characters/<sex>/working_longarm/ for the long-arm pipeline (CP_BODY=longarm): hard-links of the
body-independent sources (outfit *_split.blend/.json, hair *_dec.blend, hair/head json rules) so that
body_ref.py -> auto_place.py -> fit_outfit.py -> skin_outfit.py (run_outfit.sh) can rebuild everything on the long arm.
python tools/blender/arm_scale/link_working.py"""
import os, glob, shutil
ROOT = "A:/IdleRealm/art_src/characters"
for sex in ("female", "male"):
    src, dst = f"{ROOT}/{sex}/working", f"{ROOT}/{sex}/working_longarm"
    os.makedirs(dst, exist_ok=True)
    n = 0
    for pat in ("outfit_*_split.blend", "outfit_*_split.json", "hair_*_dec.blend", "hair_*_rigged.blend", "hair_*.json", "head_gate.json"):
        for f in glob.glob(f"{src}/{pat}"):
            d = f"{dst}/{os.path.basename(f)}"
            if not os.path.exists(d):
                try: os.link(f, d)
                except OSError: shutil.copy2(f, d)
                n += 1
    print(sex, "linked", n, "->", dst)
