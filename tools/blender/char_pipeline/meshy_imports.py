"""Sets the Meshy hero sheets' Godot import to lossy WebP 0.75 (size plan B, owner 2026-12-14).

python tools/blender/char_pipeline/meshy_imports.py      (after Godot --import has made the .import files; then
                                                           run --import again so the new setting takes effect)

Colour sheets (assets/rendered/layers/meshy_*.png) take hero_f_base's import [params] with lossy_quality 0.75; mask
sheets (*_mask.png) take hero_f_base_mask's unchanged. Only the [params] section is replaced.
"""
import glob, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "rendered", "layers")
QUALITY = 0.75


def params(name):
    s = open(os.path.join(ROOT, name), encoding="utf-8").read()
    return s[s.index("[params]"):]


colour = params("hero_f_base.png.import")
assert "compress/lossy_quality=0.85" in colour, "hero_f_base's import settings changed: check them"
colour = colour.replace("compress/lossy_quality=0.85", "compress/lossy_quality=%g" % QUALITY)
mask = params("hero_f_base_mask.png.import")
n = 0
for p in sorted(glob.glob(os.path.join(ROOT, "meshy_*.png.import"))):
    s = open(p, encoding="utf-8").read()
    new = s[:s.index("[params]")] + (mask if p.endswith("_mask.png.import") else colour)
    if new != s:
        open(p, "w", encoding="utf-8").write(new); n += 1
print("meshy imports set:", n, "changed")
