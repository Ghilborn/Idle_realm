import json,sys
d=json.load(open(sys.argv[1])); so=d['solid']; fu=d['front']['floors'][0]['furniture']
W=('carpet','banner','ring')
cells=lambda e:[(e['cell'][0]+i,e['cell'][1]+j) for i in range(e['size'][0]) for j in range(e['size'][1])]
bl={}
for e in fu:
    if e['tag'] not in W:
        for c in cells(e): bl[c]=e['tag']
free=lambda c:0<=c[0]<17 and 0<=c[1]<13 and so[c[1]][c[0]]=='.' and c not in bl
seen=set();todo=[tuple(d['front']['inside'])]
while todo:
    c=todo.pop()
    if c in seen or not free(c): continue
    seen.add(c); todo+=[(c[0]+a,c[1]+b) for a,b in((1,0),(-1,0),(0,1),(0,-1))]
D={'N':(0,-1),'S':(0,1),'E':(1,0),'W':(-1,0)}
n=bad=0
for e in fu:
    if e.get('role')!='seat': continue
    cs=cells(e); 
    if e['tag']=='booth':
        lx=e['size'][0]>=e['size'][1]
        k=max(e['size'])-1
        cs=[c for c in cs if (c[0]-e['cell'][0] if lx else c[1]-e['cell'][1]) in (0,k)]
    f=D[e['facing']]
    for c in cs:
        back=(-f[0],-f[1])
        ways=[v for v in D.values() if v!=back or e['tag'] in('stool','bench')]
        hit=[(c[0]+v[0],c[1]+v[1]) for v in ways if (c[0]+v[0],c[1]+v[1]) in seen]
        how='direct'
        if not hit and e['tag']=='bench':
            for v in D.values():
                q=(c[0]+v[0],c[1]+v[1])
                if q in cs and (q[0]+v[0],q[1]+v[1]) in seen: hit=[(q[0]+v[0],q[1]+v[1])]; how='slides over one seat'
        if e['tag']=='booth':  # its open end: the free cells along the side that it faces, beside the bench's end or before the gap to the table
            q=c
            while (q[0]+f[0],q[1]+f[1]) in cells(e): q=(q[0]+f[0],q[1]+f[1])
            mid=(e['cell'][0]+(e['size'][0]-1)/2,e['cell'][1]+(e['size'][1]-1)/2)
            t=(int((mid[0]>q[0])-(mid[0]<q[0])),0) if lx else (0,int((mid[1]>q[1])-(mid[1]<q[1])))
            hit=[p for p in ((q[0]+f[0],q[1]+f[1]),(q[0]+f[0]+t[0],q[1]+f[1]+t[1])) if p in seen]; how='by the open end'
        n+=1; bad+=not hit
        print('%-14s seat %-9s looks %s  %s %s %s'%(e['tag'],c,e['facing'],'terrace' if c[0]>7 and c[1]>5 else 'inside ', 'REACHED' if hit else 'NOT', (hit[:1],how) if hit else ''))
print('seats',n,'not reached',bad)
for z in range(13): print(''.join('+' if (x,z) in seen else (bl[(x,z)][0] if (x,z) in bl else so[z][x]) for x in range(17)))
