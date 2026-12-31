#!/usr/bin/env python3
"""Stands in for `blender -b [file.blend] --python script.py -- args` with the bpy module (Blender 5.3.1)."""
import sys, os, runpy
a = sys.argv[1:]
import bpy
if hasattr(bpy.utils, 'expose_bundled_modules'):
    bpy.utils.expose_bundled_modules()  # (openvdb, which fine/small.py sculpts with: the bpy module hides it)
cut = a.index('--') if '--' in a else len(a)
head, i, script = a[:cut], 0, None
bpy.ops.wm.read_factory_settings(use_empty=False)
while i < len(head):
    x = head[i]
    if x == '--python':
        script = head[i + 1]; i += 1
    elif x == '--version':
        print('Blender', bpy.app.version_string); sys.exit()
    elif x.endswith('.blend'):
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(x))
    i += 1
sys.argv = ['blender'] + a
if script:
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    try:
        runpy.run_path(script, run_name='__main__')
    finally:
        sys.stdout.flush(); sys.stderr.flush()
sys.stdout.flush(); os._exit(0)
