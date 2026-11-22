import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--")+1:]
ref, big, small, face, out = a
def load(p):
    im = bpy.data.images.load(p); w,h = im.size
    px = np.array(im.pixels[:]).reshape(h,w,4)[::-1]  # top-down
    return px
def rs(px, H):
    h,w,_ = px.shape; W = int(w*H/h)
    yi = (np.arange(H)*h/H).astype(int); xi = (np.arange(W)*h/H).astype(int).clip(0,w-1)
    return px[yi][:,xi]
def over(px):
    al = px[...,3:4]; return np.concatenate([px[...,:3]*al+(1-al), np.ones_like(al)],-1)
r = load(ref); h,w,_ = r.shape
r = r[int(h*0.27):int(h*0.84), int(w*0.2):int(w*0.97)]
b = over(load(big))[150:700, 200:560]
s = over(load(small))[30:260, 60:200]
f = over(load(face))
fh, fw, _ = f.shape
f = f[int(fh*0.2):int(fh*0.56), int(fw*0.3):int(fw*0.62)]
parts = [rs(r,768), rs(b,768), rs(f,768), rs(s,256)]
H = 768
canvas = np.ones((H, sum(p.shape[1] for p in parts[:3])+parts[3].shape[1], 4)); x=0
for p in parts:
    canvas[:p.shape[0], x:x+p.shape[1]] = p[:, :, :4]; x += p.shape[1]
o = bpy.data.images.new("o", canvas.shape[1], canvas.shape[0], alpha=True)
o.pixels = canvas[::-1].flatten(); o.filepath_raw = out; o.file_format="PNG"; o.save()
print("ok", canvas.shape)
