#!/usr/bin/env python3
"""Import settings of the people's pictures (assets/hero3d): small in the download and small in the phone's memory.

  python tools/hero3d_imports.py            sets them for every picture, says what changed, and clears what Godot
                                           had imported from it, so that the next `godot --headless --import` does it again
  python tools/hero3d_imports.py --check    only looks; exit 1 when a picture has other settings (run it after adding an outfit)

Godot's lossy WebP is small in the file but lies unpacked in graphics memory: 5.3 MB for one of 1024 x 1024. Basis Universal is
about as small in the file at half the width, and is unpacked into the form that the phone's chip reads directly (ASTC or ETC2):
0.35 MB. The masks stay as they are: ActorRig reads their pixels.
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL = ['body_']  # skin and face stay at 1024: one of them per person, and the paper doll shows the face large


def wanted(path):
    rel = os.path.relpath(path, os.path.join(ROOT, 'assets', 'hero3d')).replace(os.sep, '/')
    if rel.startswith('masks/'):
        return None
    return {'compress/mode': '4', 'compress/rdo_quality_loss': '2.0', 'process/size_limit': '1024' if any(rel.startswith(f) for f in FULL) else '512'}


def main():
    look, changed = '--check' in sys.argv, []
    for f in sorted(glob.glob(os.path.join(ROOT, 'assets', 'hero3d', '**', '*.import'), recursive=True)):
        s = open(f, encoding='utf-8').read()
        want = wanted(f) if 'importer="texture"' in s else None
        if not want:
            continue
        t = s
        for k, v in want.items():
            t = re.sub('^%s=.*$' % re.escape(k), '%s=%s' % (k, v), t, flags=re.M)
        if t != s:
            changed.append(f)
            if not look:
                open(f, 'w', encoding='utf-8', newline='\n').write(t)
                for d in re.findall(r'res://(\.godot/imported/[^"]+)', t):  # (Godot does not look at changed settings by itself)
                    for x in (d, re.sub(r'(\.s3tc|\.etc2)?\.ctex$', '.md5', d)):
                        if os.path.exists(os.path.join(ROOT, x)):
                            os.remove(os.path.join(ROOT, x))
    print('%d pictures %s' % (len(changed), 'have other settings' if look else 'changed'))
    sys.exit(1 if look and changed else 0)


if __name__ == '__main__':
    main()
