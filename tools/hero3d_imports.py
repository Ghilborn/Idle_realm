"""Set all Hero3D extracted .webp.import files to Lossy WebP (compress/mode=1, quality=0.80)
so Godot does not bloat the APK with dual ETC2+ASTC uncompressed VRAM blocks.
Matches tools/blender/kit_imports.py and tools/blender/char_pipeline/meshy_imports.py.
"""
import glob
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "hero3d")

def main() -> None:
    files = glob.glob(os.path.join(ROOT, "**", "*.webp.import"), recursive=True)
    changed = 0
    for path in files:
        with open(path, "r", encoding="utf-8") as fh:
            txt = fh.read()
        new = re.sub(r"compress/mode=\d+", "compress/mode=1", txt)
        new = re.sub(r"compress/lossy_quality=[0-9.]+", "compress/lossy_quality=0.8", new)
        if new != txt:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(new)
            changed += 1
    print(f"Updated {changed}/{len(files)} Hero3D .webp.import files to Lossy WebP 0.80")

if __name__ == "__main__":
    main()
