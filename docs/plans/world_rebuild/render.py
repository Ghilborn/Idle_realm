import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]
OUT, W, H, SPP, LAYERS = A[0], int(A[1]), int(A[2]), int(A[3]), A[4].split(',')
S = bpy.context.scene
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('CUDA',):
    try:
        pr.compute_device_type = t; pr.get_devices()
        for dv in pr.devices: dv.use = dv.type == t
        if not any(dv.type == t for dv in pr.devices): print('no', t); continue
        S.cycles.device = 'GPU'; print('GPU', t, [(d.name, d.type, d.use) for d in pr.devices]); break
    except Exception as e: print(t, e)
S.cycles.samples = SPP; S.render.resolution_x, S.render.resolution_y = W, H; S.render.use_persistent_data = True
BG = S.world.node_tree.nodes['Background']; EM = []
for m in bpy.data.materials:
    if m.name in ('flame', 'core', 'window', 'ember'):
        i = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; EM.append((i, i.default_value))
import time
for L in LAYERS:
    for o in S.objects:
        if o.type == 'LIGHT': o.hide_render = o.data.name.split('.')[0] != L
    for inp, s in EM: inp.default_value = s if L == 'fire' else 0
    BG.inputs[0].default_value = {'fire': (0, 0, 0, 1), 'sky': (.16, .27, .62, 1), 'sun': (.50, .66, 1, 1)}[L]; BG.inputs[1].default_value = {'fire': 0, 'sky': .5, 'sun': .75}[L]
    t = time.time(); S.render.filepath = OUT + L + '.exr'; bpy.ops.render.render(write_still=True); print('LAYER', L, round(time.time() - t, 1), 's')
# encode: value -> (x/(1+x))^(1/2.2), so the page can add the layers in linear light
for L in LAYERS:
    im = bpy.data.images.load(OUT + L + '.exr'); im.colorspace_settings.name = 'Non-Color'; import numpy as np
    a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); a = np.clip(a, 0, None); a[:] = (a / (1 + a)) ** (1 / 2.2); a[3::4] = 1
    o = bpy.data.images.new('o', W, H, alpha=False, float_buffer=False); o.colorspace_settings.name = 'Non-Color'; o.pixels.foreach_set(a); o.filepath_raw = OUT + L + '.png'; o.file_format = 'PNG'; o.save()
