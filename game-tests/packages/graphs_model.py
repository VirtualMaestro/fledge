#!/usr/bin/env python3
"""graphs_model.py FLEDGE PACKAGES FIRST COUNT: packages/graphs against simple solutions and proofs of the best answer."""
import random,sys,os,subprocess,tempfile,shutil,collections,heapq
here=os.path.dirname(os.path.abspath(__file__)); I=float('inf')
def case(s):
    r=random.Random(s); n=r.choice([2,2,3,4,5,6,7,8,9,12,20,40]); m=r.randrange(0,r.choice([n,2*n,3*n,n*n+1])+1); st,go=r.sample(range(n),2)
    big=r.choice([0,1,3,10,1000,10**6]); neg=r.choice([0,0,.1,.5]); cap=r.choice([1,3,10,1000,10**9//40]); dag=r.random()<.3; L=[]
    for _ in range(m):
        a,b=r.randrange(n),r.randrange(n)
        if dag:
            if a==b: continue
            a,b=min(a,b),max(a,b)
        c=r.randrange(big+1); L.append((a,b,-c if r.random()<neg else c,r.randrange(cap+1)))
    if r.random()<.3: # costs from potentials: negative ones without a negative cycle
        p=[r.randrange(big+1) for _ in range(n)]; L=[(a,b,max(-10**6,min(10**6,abs(c)+p[a]-p[b])),q) for a,b,c,q in L]
    most=r.choice([0,1,2,5,100,10**7]); 
    to=dist(n,[(b,a,abs(c)) for a,b,c,_ in L],go) # true cost to the goal; the guess is below
    f=r.choice([0,.5,1]); h=[0 if x==I else int(x*f) for x in to]
    if f==.5: h=[r.randrange(x+1) for x in h]
    return n,st,go,most,h,L
def dist(n,E,s,k=None):
    d=[I]*n; d[s]=0; q=[(0,s)]; g=[[] for _ in range(n)]
    for a,b,c in E: g[a].append((b,c))
    while q:
        x,u=heapq.heappop(q)
        if x>d[u]: continue
        for v,c in g[u]:
            if x+c<d[v]: d[v]=x+c; heapq.heappush(q,(d[v],v))
    return d
def bf(n,E,s): # distances; whether a negative cycle is in reach
    d=[I]*n; d[s]=0
    for i in range(n+1):
        ch=False
        for a,b,c in E:
            if d[a]+c<d[b]: d[b]=d[a]+c; ch=True
        if not ch: return d,False
    return d,True
def reach(n,E,s):
    g=[[] for _ in range(n)]; [g[a].append(b) for a,b in E]; seen={s}; q=[s]
    for u in q:
        for v in g[u]:
            if v not in seen: seen.add(v); q.append(v)
    return seen
def comps(n,E):
    lab=list(range(n)); ch=True
    while ch:
        ch=False
        for a,b in E:
            m=min(lab[a],lab[b])
            if lab[a]!=m or lab[b]!=m: lab[a]=lab[b]=m; ch=True
    return lab
def nums(t): return [I if x=='i' else int(x) for x in t.split()]
def way(t,E,s,g,d): # a real way with the right cost
    if t=='none': return d==I
    w=nums(t)
    if w[0]!=s or w[-1]!=g: return False
    best={}
    for a,b,c in E: best[a,b]=min(c,best.get((a,b),I))
    return sum(best.get(x,I) for x in zip(w,w[1:]))==d
def flow(t,n,P,s,g,cheap,most):
    R=[(a,b,c) for a,b,c,q in P if q]
    if t=='none': return cheap and most>0 and bf(n,R,s)[1]
    x=t.split(); f,c,st,u=int(x[0]),int(x[1]),x[2],list(map(int,x[3:]))
    if st!='false' or len(u)!=len(P) or any(not 0<=y<=q[3] for y,q in zip(u,P)): return False
    net=[0]*n
    for y,(a,b,_,_) in zip(u,P): net[a]-=y; net[b]+=y
    if net[g]!=f or net[s]!=-f or any(net[v] for v in range(n) if v not in(s,g)): return False
    if c!=(sum(y*q[2] for y,q in zip(u,P)) if cheap else 0) or f>most: return False
    left=[(a,b,c) for y,(a,b,c,q) in zip(u,P) if y<q]+[(b,a,-c) for y,(a,b,c,q) in zip(u,P) if y]
    if f<most and g in reach(n,[(a,b) for a,b,_ in left],s): return False
    return not(cheap and most and bf(n,left,s)[1])
def check(C,out):
    n,s,g,most,h,L=C; E=[(a,b,abs(c)) for a,b,c,_ in L]; S=[(a,b,c) for a,b,c,_ in L]; U=[(a,b) for a,b,_,_ in L]; O=[(a,b,1) for a,b in U]; bad=[]
    adj=[[] for _ in range(n)]; [adj[a].append(b) for a,b in U]; o={l[:3]:l[4:] for l in out}; d=dist(n,E,s); b=dist(n,O,s)
    def T(k,v):
        if not v: bad.append(k)
    def two(k,D,W): x,y=o[k].split(' / '); T(k,nums(x)==D); T(k+' way',way(y,W,s,g,D[g] if len(D)>1 else D[0]))
    two('bfs',b,O); two('dij',d,E); two('ast',[d[g]],E)
    seen=[]
    def go(u):
        seen.append(u)
        for v in adj[u]:
            if v not in seen: go(v)
    go(s); T('dfs',nums(o['dfs'])==seen)
    deg=collections.Counter(b for _,b in U); left=set(range(n)); w=[]
    while True:
        z=[v for v in left if not deg[v]]
        if not z: break
        v=min(z); left.remove(v); w.append(v)
        for x in adj[v]: deg[x]-=1
    T('top',o['top']==('none' if left else ' '.join(map(str,w))))
    A=[dist(n,E,v) for v in(s,g,n//2)]; D=[];J=[]
    for v in range(n): x=min((A[0][v]+1,7),(A[1][v],9),(A[2][v]+1,3)); D.append(x[0] if x[0]<=most else I); J.append(x[1] if x[0]<=most else -1)
    if most>=1: x,y=o['nea'].split(' / '); T('nea',nums(x)==D and nums(y)==J)
    x,neg=bf(n,S,s); q=o['bel'].split(' ',1); T('bel',q[0]==str(neg).lower() and (neg or nums(q[1])==x))
    M=[bf(n,S,v) for v in range(n)] if n<13 else None
    if M: neg=any(m[1] for m in M); q=o['all'].split(' ',1); T('all',q[0]=='none' and neg or q[0]==str(neg).lower() and (neg or nums(q[1])==sum((m[0] for m in M),[])))
    T('wea',nums(o['wea'])==comps(n,U)); R=[reach(n,U,v) for v in range(n)]; T('str',nums(o['str'])==[min(v for v in range(n) if v in R[u] and u in R[v]) for u in range(n)])
    c0=len(set(comps(n,U))); br=[i for i in range(len(U)) if len(set(comps(n,U[:i]+U[i+1:])))>c0]
    vs=[v for v in range(n) if len(set(comps(n,[e for e in U if v not in e])))-1>c0]
    T('cut',o['cut']==' '.join(map(str,br))+' / '+' '.join(map(str,vs)))
    lab=list(range(n)); F=[]
    for c,a,b in sorted((c,min(a,b),max(a,b)) for a,b,c in E):
        if lab[a]!=lab[b]: x,y=lab[a],lab[b]; lab=[x if z==y else z for z in lab]; F.append(f'{a},{b},{c}')
    T('for',o['for'].split()==[str(n-len(F)),str(sum(int(f.split(',')[2]) for f in F))]+F)
    P=[l for l in L if l[0]!=l[1]]; T('max',flow(o['max'],n,P,s,g,False,10**9)); T('min',flow(o['min'],n,P,s,g,True,10**9)); T('lim',flow(o['lim'],n,P,s,g,True,min(most,1000)))
    return bad
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    shutil.copy(f'{pk}/graphs/graphs.fdg',d); shutil.copy(here+'/graphs_run.fdg',d)
    open(d+'/c','w').write('\n'.join(' '.join(map(str,[*c[:4],*c[4],*(','.join(map(str,l)) for l in c[5])])) for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/graphs_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines(); G=[]
    if x.returncode: print('STOPPED',x.stdout[-300:],x.stderr[:600])
    for l in L:
        if l[:3]=='bfs': G.append([])
        G[-1].append(l)
    bad=collections.defaultdict(list)
    for i,(c,o) in enumerate(zip(C,G)):
        if len(o)<15: 
            if c[3]>=1: bad['lines'].append(a+i); 
            if c[3]>=1: continue
        for k in check(c,o): bad[k].append(a+i)
    for b,v in bad.items(): print(b,len(v),v[:6])
    print(len(G),'graphs',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
