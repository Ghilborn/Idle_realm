import json,struct,sys,collections
def load(p):
    d=open(p,'rb').read()
    n=struct.unpack('<I',d[12:16])[0]
    return json.loads(d[20:20+n]), d
if __name__=='__main__':
    j,_=load(sys.argv[1])
    print('meshes',[m.get('name') for m in j['meshes']],'skins',len(j.get('skins',[])),'joints',[len(s['joints']) for s in j['skins']])
    names=[n['name'] for n in j['nodes']]
    c=collections.Counter()
    for a in j['animations']:
        for ch in a['channels']:
            c[ch['target']['path']]+=1
    print('anims',[(a.get('name'),) for a in j['animations']][:30],len(j['animations']))
    print('paths',c)
    # which nodes have translation/scale channels
    t=collections.Counter()
    for a in j['animations']:
        for ch in a['channels']:
            if ch['target']['path']!='rotation': t[(names[ch['target']['node']].split(':')[-1],ch['target']['path'])]+=1
    print({k:v for k,v in t.items()})
