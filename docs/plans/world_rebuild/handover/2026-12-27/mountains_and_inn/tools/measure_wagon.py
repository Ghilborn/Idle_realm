import bpy,numpy as np
p='tools/world3d/models_light/all.blend'
with bpy.data.libraries.load(p) as (a,b):
    b.objects=['wagon_empty']
o=b.objects[0]
v=np.array([tuple(q.co) for q in o.data.vertices])
# loose parts by welded position
import collections
key={}; idx=[]
for q in np.round(v,4):
    t=tuple(q); idx.append(key.setdefault(t,len(key)))
par=list(range(len(key)))
def f(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for p in o.data.polygons:
    vs=[idx[i] for i in p.vertices]
    for q in vs[1:]: par[f(q)]=f(vs[0])
c=collections.defaultdict(list)
for i in range(len(v)): c[f(idx[i])].append(i)
tri=collections.Counter(f(idx[p.vertices[0]]) for p in o.data.polygons)
print('PARTS',len(c))
for k,l in sorted(c.items(),key=lambda t:-tri[t[0]])[:40]:
    q=v[l]; print('L tri',tri[k],'lo',np.round(q.min(0),2),'hi',np.round(q.max(0),2))
# cross sections along y (blender y = -z)
for y in np.arange(-2,2.01,.25):
    q=v[abs(v[:,1]-y)<.12]
    if len(q): print('Y %.2f n %d x %.2f..%.2f z %.2f..%.2f'%(y,len(q),q[:,0].min(),q[:,0].max(),q[:,2].min(),q[:,2].max()))
