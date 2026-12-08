"""Repaint the unseen (black) back and sides of a TRELLIS GLB from the reference turnaround's back and side views.
Body: back-facing / dark texels take the reference back view (normal +y) and side view (normal +-x), blended by normal.
Anchor and lantern (same regions as split_props.py): back-facing texels take the prop's own front colour at the same (x, z).
Front-facing texels keep TRELLIS's texture. Writes <out>.glb with the new texture (and <out>_tex.png).
blender -b --python repaint_glb.py -- <in.glb> <out.glb>"""
import bpy, sys, os, math, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[0], a[1]
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
G = os.path.join(REPO, "build", "mockups", "mariner_grid")
S = 580.0; FEET = 710; CEN = dict(front=207, side=480, back=725)

def load_ppm(p):
    d = open(p, "rb").read(); parts = d.split(b"\n", 3); w, h = map(int, parts[1].split())
    return np.frombuffer(parts[3], np.uint8).reshape(h, w, 3).astype(np.float32) / 255.0
ref = load_ppm(os.path.join(G, "ref.ppm")); masks = np.load(os.path.join(G, "masks.npz"))

def filled(view):
    """reference with its background replaced by the nearest figure colour (so near-misses still get coat colour)"""
    m = masks[view].copy()
    r_, g_, b_ = ref[..., 0], ref[..., 1], ref[..., 2]
    glow = (b_ > r_ * 1.6) & (g_ > r_ * 1.4) & (b_ > 0.25)          # lantern glass and its cyan glow: not coat colour
    gl = glow.copy()
    for _ in range(4):                                                  # and a small rim round it
        gl = gl | np.roll(gl, 1, 0) | np.roll(gl, -1, 0) | np.roll(gl, 1, 1) | np.roll(gl, -1, 1)
    m &= ~gl
    col = ref.copy(); col[~m] = 0
    lo, hi = CEN[view] - 290, CEN[view] + 290               # keep to this view's panel of the sheet
    keep = np.zeros_like(m); keep[:, max(0, lo):hi] = True; m &= keep
    acc = col * m[..., None]; cnt = m.astype(np.float32)
    for _ in range(40):
        a_ = np.zeros_like(acc); c_ = np.zeros_like(cnt)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a_ += np.roll(np.roll(acc, dy, 0), dx, 1); c_ += np.roll(np.roll(cnt, dy, 0), dx, 1)
        grow = (cnt == 0) & (c_ > 0)
        acc[grow] = a_[grow]; cnt[grow] = c_[grow]
    out = np.where(cnt[..., None] > 0, acc / np.maximum(cnt, 1e-6)[..., None], 0.2)
    return out.astype(np.float32)
REF = {v: filled(v) for v in ("back", "side")}

def sample(view, x, y, z):
    img = REF[view]; row = np.clip(np.rint(FEET - (z + 0.5) * S).astype(int), 0, 1199)
    if view == "back": c = CEN["back"] - x * S
    else: c = CEN["side"] + y * S
    return img[row, np.clip(np.rint(c).astype(int), 0, 895)]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
o = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = o.data; me.calc_loop_triangles()
img = bpy.data.images[0]; W, H = img.size
tex = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
vco = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", vco); vco = vco.reshape(-1, 3)
uvl = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
nt = len(me.loop_triangles)
tl = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
tv = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
tn = np.zeros(nt * 3, np.float32); me.loop_triangles.foreach_get("normal", tn); tn = tn.reshape(-1, 3)
# rasterise every triangle into texture space: per texel position + normal
P = np.full((H, W, 3), np.nan, np.float32); N = np.zeros((H, W, 3), np.float32)
for t in range(nt):
    uv = uvl[tl[t]] * [W, H] - 0.5; p3 = vco[tv[t]]
    x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
    if x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    (ax, ay), (bx, by), (cx, cy) = uv
    d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-12: continue
    l0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d; l1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d; l2 = 1 - l0 - l1
    ins = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
    if not ins.any(): continue
    pos = l0[ins, None] * p3[0] + l1[ins, None] * p3[1] + l2[ins, None] * p3[2]
    P[gy[ins], gx[ins]] = pos; N[gy[ins], gx[ins]] = tn[t]
cov = ~np.isnan(P[..., 0]); print("texels covered", int(cov.sum()), "of", W * H)
yy, xx = np.nonzero(cov); p = P[yy, xx]; n = N[yy, xx]; old = tex[yy, xx, :3]
x, y, z = p.T; lum = old.mean(1)
# props (same regions as split_props.py, by position only)
anchor = ((x < -0.168) & (z < -0.072)) | ((x > -0.262) & (x < -0.218) & (z >= -0.072) & (z < 0.0)) \
    | ((x >= -0.168) & (x < -0.095) & (z < -0.285) & (z > -0.48) & (y < -0.06) & (x < -0.12 + 0.025 * (z > -0.40)))
lantern = (x > 0.110) & (x < 0.235) & (y < -0.098) & (y > -0.18) & (z > -0.15) & (z < 0.105)
prop = anchor | lantern
def ss(e0, e1, v): t = np.clip((v - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
new = old.copy()
# --- body
b = ~prop
wb = np.clip(n[:, 1], 0, 1) ** 1.5; ws = np.clip(np.abs(n[:, 0]) - 0.15, 0, 1) ** 1.5
cb = sample("back", x, y, z); cs = sample("side", x, y, z)
ref_c = (cb * wb[:, None] + cs * ws[:, None]) / np.maximum(wb + ws, 1e-4)[:, None]
k = np.maximum(ss(-0.15, 0.30, n[:, 1]), ss(0.075, 0.03, lum) * ss(-0.45, -0.2, n[:, 1]))
k *= ((wb + ws) > 1e-3)
new[b] = old[b] * (1 - k[b, None]) + ref_c[b] * k[b, None]
# --- props: front colour map in (x, z) from their own front-facing texels, applied to back-facing ones
for msk, name in ((anchor, "anchor"), (lantern, "lantern")):
    f = msk & (n[:, 1] < -0.3) & (lum > 0.04)
    if f.sum() < 50: print(name, "too few front texels"); continue
    R = 0.004                                     # map resolution (u per cell)
    xs, zs = x[msk], z[msk]; gx0, gz0 = xs.min(), zs.min()
    gw, gh = int((xs.max() - gx0) / R) + 2, int((zs.max() - gz0) / R) + 2
    acc = np.zeros((gh, gw, 3)); cnt = np.zeros((gh, gw))
    ix = ((x[f] - gx0) / R).astype(int); iz = ((z[f] - gz0) / R).astype(int)
    np.add.at(acc, (iz, ix), old[f]); np.add.at(cnt, (iz, ix), 1)
    for _ in range(25):
        a_ = np.zeros_like(acc); c_ = np.zeros_like(cnt)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a_ += np.roll(np.roll(acc * (cnt > 0)[..., None], dy, 0), dx, 1); c_ += np.roll(np.roll((cnt > 0) * 1.0, dy, 0), dx, 1)
        grow = (cnt == 0) & (c_ > 0); acc[grow] = a_[grow] / c_[grow][:, None]; cnt[grow] = 1
    mean = acc / np.maximum(cnt, 1)[..., None]
    cap = np.percentile(old[f], 80, axis=0); mean = np.minimum(mean, cap)   # no highlight speckles on the far side
    bk = msk & (n[:, 1] > -0.2)
    jx = np.clip(((x[bk] - gx0) / R).astype(int), 0, gw - 1); jz = np.clip(((z[bk] - gz0) / R).astype(int), 0, gh - 1)
    new[bk] = mean[jz, jx] * 0.85                  # a little darker on the far side
    print(name, "front texels", int(f.sum()), "repainted", int(bk.sum()))
print("body texels repainted >50%:", int((b & (k > 0.5)).sum()))
out = tex.copy(); out[yy, xx, :3] = new
# pad islands 4 px so bilinear filtering does not pull in black
filled_m = cov.copy()
for _ in range(4):
    a_ = np.zeros((H, W, 3), np.float32); c_ = np.zeros((H, W), np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a_ += np.roll(np.roll(out[..., :3] * filled_m[..., None], dy, 0), dx, 1); c_ += np.roll(np.roll(filled_m * 1.0, dy, 0), dx, 1)
    grow = (~filled_m) & (c_ > 0); out[grow, :3] = a_[grow] / c_[grow][:, None]; filled_m |= grow
out[..., 3] = 1.0                                   # opaque everywhere (padding had alpha 0 -> see-through spots)
img.pixels.foreach_set(out.ravel())
png = os.path.splitext(dst)[0] + "_tex.png"
img.filepath_raw = png; img.file_format = "PNG"; img.save()
new_img = bpy.data.images.load(png); new_img.pack()          # the exporter would otherwise re-embed the original bytes
for m in bpy.data.materials:
    if m.node_tree:
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image == img: nd.image = new_img
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=False)
print("saved", dst)
