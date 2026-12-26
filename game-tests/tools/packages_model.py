# random indexes of local git packages: minimal version selection against a model of my own, hash against sha256sum
# packages_model.py COMPILER SEED N; makes the folder w
import os,random,subprocess,json,shutil,hashlib,sys,re
F,seed,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); W=os.path.abspath('w'); shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
env=dict(os.environ,GIT_AUTHOR_NAME='t',GIT_AUTHOR_EMAIL='t@t',GIT_COMMITTER_NAME='t',GIT_COMMITTER_EMAIL='t@t')
def sh(*a,cwd,**k): 
    p=subprocess.run(a,cwd=cwd,capture_output=True,text=True,env=dict(env,**k)); return p.returncode,p.stdout+p.stderr
v2=lambda v: tuple(map(int,v.split('.')))
compat=lambda a,b: a[0]==b[0] and (a[0]>0 or a[1]==b[1])
bad=0; oks=0
for it in range(N):
    r=random.Random(seed*1000+it); d=f'{W}/{it}'; os.makedirs(d+'/idx/packages'); names=['geom','vecs','noise','tiles','quux'][:r.randint(2,5)]
    pool=['0.1.0','0.1.3','0.2.0','1.0.0','1.0.10','1.0.9','1.2.0','2.0.0']; G={}
    vs={n:sorted(r.sample(pool,r.randint(1,4)) if r.random()<.4 else r.sample(['1.0.0','1.0.10','1.0.9','1.2.0','1.10.0'],r.randint(1,4)),key=v2) for n in names}
    for n in names:
        g=f'{d}/{n}'; os.makedirs(g); sh('git','init','-q','-b','main',cwd=g); ent=[]
        for v in vs[n]:
            deps={m:r.choice(vs[m]) for m in names if m!=n and r.random()<.35}; G[n,v]=deps
            open(f'{g}/{n}.fdg','w').write(f'fn ver() -> str {{ return "{v}" }}\n'); open(f'{g}/a b.txt','w').write(v)
            open(f'{g}/fledge.toml','w').write(f'[package]\nname = "{n}"\nversion = "{v}"\n\n[dependencies]\n'+''.join(f'{a} = "{b}"\n' for a,b in deps.items()))
            sh('git','add','-A',cwd=g); sh('git','commit','-qm',v,cwd=g); sh('git','tag','v'+v,cwd=g); rev=sh('git','rev-parse','HEAD',cwd=g)[1].strip()
            fl=sorted(['a b.txt','fledge.toml',n+'.fdg'],key=lambda s:s.encode()); h=hashlib.sha256(''.join(hashlib.sha256(open(f'{g}/{x}','rb').read()).hexdigest()+'  '+x+'\n' for x in fl).encode()).hexdigest()
            ent.append(dict(version=v,git='file://'+g,tag='v'+v,rev=rev,hash='sha256-'+h,deps=deps,capabilities=[],yanked=False))
        json.dump(dict(name=n,description='x',repository='file://'+g,versions=ent),open(f'{d}/idx/packages/{n}.json','w'))
    open(d+'/idx/config.json','w').write('{}')
    root={n:r.choice(vs[n]) for n in names if r.random()<.6} or {names[0]:vs[names[0]][0]}
    p=d+'/app'; os.makedirs(p); open(p+'/fledge.toml','w').write('[package]\nname = "app"\nversion = "0.1.0"\n\n[dependencies]\n'+''.join(f'{a} = "{b}"\n' for a,b in root.items()))
    # model: visit every reachable version, take the highest minimum
    seen=set(); st=list(root.items()); req={}
    while st:
        x=st.pop(); req.setdefault(x[0],set()).add(x[1])
        if x in seen: continue
        seen.add(x); st+=G[x].items()
    clash=any(not compat(v2(a),v2(b)) for s in req.values() for a in s for b in s)
    want={n:max(s,key=v2) for n,s in req.items()}
    c,o=sh(F,'fetch',cwd=p,FLEDGE_INDEX='file://'+d+'/idx/',FLEDGE_HOME=d+'/home')
    if clash:
        if c==0 or 'FDG0025' not in o: bad+=1; print('CLASH not seen',it,root,G,o[:300])
        else: shutil.rmtree(d)
        continue
    lock=open(p+'/fledge.lock').read() if os.path.exists(p+'/fledge.lock') else ''
    got={}
    for b in lock.split('[[package]]')[1:]:
        q=dict(re.findall(r'^(\w+) = "(.*)"$',b,re.M)); got[q['name']]=q['version']
    # the model may keep packages that only a lower version needs: compare what the chosen versions reach
    reach=set(); st=list(root)
    while st:
        n=st.pop()
        if n in reach: continue
        reach.add(n); st+=G[n,want[n]]
    want={n:want[n] for n in reach}
    if c or got!=want: bad+=1; print('DIFF',it,root,G,'want',want,'got',got,o[:400]); continue
    n=next(iter(root)); open(p+'/m.fdg','w').write(f'use {n}\n\nfn main() {{\n\tprint({n}.ver())\n}}\n')
    o2=sh(F,'run','m.fdg',cwd=p,FLEDGE_HOME=d+'/home')[1].strip()
    if o2!=want[n]: bad+=1; print('RUN',it,o2,want[n]); continue
    oks+=1; shutil.rmtree(d)
print('ok',oks,'bad',bad)
