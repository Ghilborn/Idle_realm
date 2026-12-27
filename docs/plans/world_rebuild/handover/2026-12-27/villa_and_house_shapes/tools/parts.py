import bpy,sys,numpy as np
sys.path.insert(0,'tools/world3d')
from setkit import models as m
bpy.ops.wm.read_factory_settings(use_empty=True)
def hist(i,ax):
    _,v,f,uv,l,a=m._load(i); c=np.array([v[q].mean(0) for q in f]); print(i,'box',v.min(0).round(2),v.max(0).round(2))
    h,e=np.histogram(c[:,ax],24); print('  ax',ax,[(round(float(x),2),int(n)) for x,n in zip(e,h)])
hist('booth',0);hist('booth',2);hist('booth',1);hist('bed',2);hist('bed',1);hist('bar_straight',1);hist('bar_straight',2);hist('st_cooking_pot',1);hist('carpet',0)
hist('st_scribe',1)
def comps(i):
    _,v,f,uv,l,a=m._load(i); p=list(range(len(v)))
    def r(x):
        while p[x]!=x: p[x]=p[p[x]]; x=p[x]
        return x
    key={}
    for k,q in enumerate(v): 
        t=tuple(np.round(q,3))
        if t in key: p[r(k)]=r(key[t])
        else: key[t]=k
    for q in f:
        for x in q[1:]: p[r(x)]=r(q[0])
    g={}
    for q in f: g.setdefault(r(q[0]),[]).append(q)
    out=sorted(g.values(),key=len,reverse=True)[:10]
    print(i,[(len(q),v[sorted(set(sum(q,[])))].min(0).round(2).tolist(),v[sorted(set(sum(q,[])))].max(0).round(2).tolist()) for q in out],len(g))
for i in ('booth','bed','st_cooking_pot','bar_straight','bookshelf','shelf_bottles'): comps(i)
print('----'); comps('lantern_wall'); comps('floor_light'); hist('lantern_wall',1); hist('lantern_wall',2); hist('portrait_woman',0); hist('portrait_woman',2); hist('table_round',1); hist('clock',2); hist('tapestry',2); hist('shelf_bottles',2)
