"""Voxelise the TRELLIS-style 'Wendigo Crouching.glb' (single mesh, one texture) at 1/168 u, darkened to match
reference_art/desert_dungeon/Wendigo.png. Surface samples take the base-colour texture, the inside is filled by flooding
from outside. Saves build/mockups/wendigo_crouch_grid/wendigo_crouch_vox.npz (occ, rgb (linear), mat, part, origin, zmin, hv).
blender -b --python tools/blender/desert_boss/voxelise_wendigo_crouch.py -- <glb> [scale=1.25] [dark=0.45]
scale: model units -> game units (the glb is ~1.9 u tall, 1.8 u wide); dark: how much to take off the fur's brightness."""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; glb = a[0]
SCALE = float(a[1]) if len(a) > 1 else 1.25; DARK = float(a[2]) if len(a) > 2 else 0.45
VOX = 1.0 / 168.0; U = SCALE / VOX                         # model unit -> voxels
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(REPO, "build", "mockups", "wendigo_crouch_grid", "wendigo_crouch_vox.npz")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]; me = o.data; me.calc_loop_triangles()
vco = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", vco); vco = vco.reshape(-1, 3)
vco = (np.c_[vco, np.ones(len(vco))] @ np.array(o.matrix_world).T)[:, :3]
uvl = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
nt = len(me.loop_triangles)
tl = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
tv = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
img = None                                                   # the base colour: the texture wired to Base Color
for nd in me.materials[0].node_tree.nodes:
    if nd.type == "BSDF_PRINCIPLED":
        l = nd.inputs["Base Color"].links
        if l and l[0].from_node.type == "TEX_IMAGE": img = l[0].from_node.image
W, H = img.size; tex = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]
print("tris", nt, "base image", img.name, (W, H))
A = vco[tv[:, 0]]; B = vco[tv[:, 1]]; C = vco[tv[:, 2]]
zmin = float(vco[:, 2].min())
P = np.r_[A, B, C, (A + B + C) / 3, (A + B) / 2, (B + C) / 2, (C + A) / 2]
UVt = [uvl[tl[:, k]] for k in range(3)]
UV = np.r_[UVt[0], UVt[1], UVt[2], sum(UVt) / 3, (UVt[0] + UVt[1]) / 2, (UVt[1] + UVt[2]) / 2, (UVt[2] + UVt[0]) / 2]
del A, B, C
COL = tex[np.clip((UV[:, 1] * H).astype(int), 0, H - 1), np.clip((UV[:, 0] * W).astype(int), 0, W - 1)]
P = (P - np.array([vco[:, 0].mean(), vco[:, 1].mean(), zmin])) * U      # centred in x/y, feet on z = 0
lo = np.floor(P.min(0)) - 2; hi = np.ceil(P.max(0)) + 2
shape = (hi - lo).astype(int) + 1
flat = np.ravel_multi_index(np.floor(P - lo).astype(int).T, shape)
n = int(np.prod(shape)); print("grid", tuple(shape), "voxels", n)
cnt = np.bincount(flat, minlength=n).astype(np.float32)
rgb = np.stack([np.bincount(flat, COL[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1)[:, None]
shell = (cnt > 0).reshape(shape); rgb = rgb.reshape(tuple(shape) + (3,)).astype(np.float32)
del P, UV, COL, flat, cnt
# darken (sRGB): fur and skin go down, bone-white and the red ties/claws keep their colour
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
lum = 0.3 * r + 0.55 * g + 0.15 * b
redy = (r > 1.5 * np.maximum(g, b) + 0.04) & (r > 0.25)
bone = (lum > 0.5)
w = np.clip((0.55 - lum) / 0.2, 0, 1) * (~redy) * (~bone)
f = (1 - DARK * w)[..., None]
rgb = rgb * f
rgb[bone & ~redy] *= 0.92
print("darkened voxels", int((w[shell] > 0.01).sum()), "of", int(shell.sum()))
outside = np.zeros(shape, bool); outside[0] = outside[-1] = outside[:, 0] = outside[:, -1] = outside[:, :, 0] = outside[:, :, -1] = True
outside &= ~shell
while True:
    gg = outside.copy()
    gg[1:] |= outside[:-1]; gg[:-1] |= outside[1:]; gg[:, 1:] |= outside[:, :-1]; gg[:, :-1] |= outside[:, 1:]; gg[:, :, 1:] |= outside[:, :, :-1]; gg[:, :, :-1] |= outside[:, :, 1:]
    gg &= ~shell
    if gg.sum() == outside.sum(): break
    outside = gg
occ = ~outside
rgb[occ & ~shell] = (0.03, 0.02, 0.02)
lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4).astype(np.float32)
mat = np.where(occ, 4, 0).astype(np.uint8)                                         # MAT_CLOTH everywhere
part = np.where(occ, 1, 0).astype(np.uint8)
np.savez_compressed(OUT, occ=occ, rgb=lin, mat=mat, part=part, origin=lo, zmin=zmin, hv=U)
print("solid", int(occ.sum()), "shell", int(shell.sum()), "height_vox", int(np.nonzero(occ.any((0, 1)))[0].max()), "saved", OUT)
