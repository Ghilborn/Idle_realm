#!/usr/bin/env python3
"""Linux stand-in for tools/check.ps1: import, list, pick, sharded tests, two boots. check.py <project> [--only a,b] [--full] [--jobs N] [--no-import] [--no-boot]"""
import argparse,os,re,subprocess,sys,time,tempfile,json
P=argparse.ArgumentParser();P.add_argument('project');P.add_argument('--only',default='');P.add_argument('--full',action='store_true');P.add_argument('--jobs',type=int,default=3);P.add_argument('--no-import',action='store_true');P.add_argument('--no-boot',action='store_true');P.add_argument('--timeout',type=int,default=3000)
a=P.parse_args();G=os.environ.get('GODOT') or os.path.expanduser('~/tools/godot');pr=os.path.abspath(a.project);tmp=tempfile.mkdtemp(prefix='w3check');bad=False;t0=time.time()
ERR=re.compile(r'SCRIPT ERROR|Parse Error|^ERROR:|Failed to load script')
env=dict(os.environ,IDLEREALM_TEST_CACHE=pr+'/.godot/test_worlds');os.makedirs(env['IDLEREALM_TEST_CACHE'],exist_ok=True)
def start(n,args):
    f=open(f'{tmp}/{n}.log','w');return n,subprocess.Popen(['timeout',str(a.timeout),G,'--headless','--path',pr]+args,stdout=f,stderr=subprocess.STDOUT,env=env,cwd=tmp)
def end(x):
    global bad
    n,p=x;c=p.wait();L=open(f'{tmp}/{n}.log',encoding='utf-8',errors='replace').read().splitlines();e=[l for l in L if ERR.search(l)]
    if c or e: bad=True;print(f'[{n}] exit {c}, {len(e)} error lines');[print('   ',l[:300]) for l in e[:12]];[print('   |',l[:300]) for l in (L[-6:] if c else [])]
    return L
if not a.no_import: end(start('import',['--import']));print('import done %.0fs'%(time.time()-t0),flush=True)
L=end(start('list',['--script','res://tests/run_tests.gd','--','--list']))
names={int(m[1]):m[2] for m in (re.match(r'^TEST\t(\d+)\t[^\t]*\t[^\t]*\t(.+)$',l) for l in L) if m}
known={}
for l in open(pr+'/tests/test_times.txt',encoding='utf-8-sig'):
    m=re.match(r'^([\d.]+)\t(.+)$',l.rstrip('\n'));
    if m: known[m[2]]=float(m[1])
sel=list(names)
if a.only: w=[x.strip().lower() for x in a.only.split(',')];sel=[i for i in sel if any(x in names[i].lower() for x in w)]
elif not a.full:
    open(tmp+'/tests.txt','w').write('\n'.join(L));o=subprocess.run([sys.executable,'-I',pr+'/tools/test_select.py','--list',tmp+'/tests.txt','--base','main','--jobs',str(a.jobs),'--budget','5'],capture_output=True,text=True,cwd=pr)
    try: j=json.loads(o.stdout);sel=[int(k) for k in j['selected']];print('deferred:',[names[int(k)] for k in j['deferred']])
    except Exception as e: print('select failed, running all',o.stderr[-300:])
cost=lambda i:known.get(names[i],5.)
sh=[[0,[]] for _ in range(a.jobs)];grp=[i for i in sel if names[i].startswith('open cities:')];units=[[i] for i in sel if i not in grp]+([grp] if grp else [])
for u in sorted(units,key=lambda u:-sum(map(cost,u))): s=min(sh,key=lambda s:s[0]);s[0]+=sum(map(cost,u));s[1]+=u
print(f'{len(sel)} of {len(names)} tests, about {max(s[0] for s in sh)/60:.0f} min by the PC times',flush=True)
R=[start(f'tests{k}',['--script','res://tests/run_tests.gd','--','--pick='+','.join(map(str,s[1]))]) for k,s in enumerate(sh) if s[1]]
ok=[];fail=[]
for x in R:
    for l in end(x):
        m=re.match(r'^\s+(PASS|FAIL)\s+#(\d+)\s+([\d.]+)s\s+(.*)$',l)
        if m: (ok if m[1]=='PASS' else fail).append((m[4],float(m[3])))
        elif re.match(r'^\s+\[',l) and 'continent' not in l: print(l[:300])
print(f'{len(ok)} passed, {len(fail)} failed');[print('  FAIL',n,s) for n,s in fail]
if len(ok)+len(fail)<len(sel): bad=True;print('missing results:',len(sel)-len(ok)-len(fail))
if fail: bad=True
if not a.no_boot and not a.only:
    for n,x in (('boot1',['--new']),('boot2',['--away=7200'])):
        L=end(start(n,['--quit-after','300','--','--save-file=check.dat']+x));print(n,[l for l in L if 'Idle Realm' in l][:2])
print('logs',tmp,'%.0fs'%(time.time()-t0));print('CHECK FAILED' if bad else 'CHECK PASSED');sys.exit(bad)
