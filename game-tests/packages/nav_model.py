#!/usr/bin/env python3
"""nav_model.py FLEDGE PACKAGES FIRST COUNT: ways through the grids of packages/navigation against Dijkstra and exact lines."""
import random,sys,os,subprocess,tempfile,shutil,collections,heapq,math
here=os.path.dirname(os.path.abspath(__file__)); I=float('inf')
def case(s):
    r=random.Random(s); w,h=r.choice([1,2,3,5,8,12,20,40]),r.choice([1,2,3,5,8,12,20,40]); n=w*h; k=r.randrange(4); p=r.choice([0,.1,.25,.4])
    c=[0 if r.random()<p else 1 if k<2 else r.choice([1,2,3,9]) if k==2 else r.randrange(1,256) for _ in range(n)]
    if k==0: u=r.randrange(1,9); c=[x*u for x in c]
    s,g=r.randrange(n),r.randrange(n); c[s]=c[s] or max(c) or 1; c[g]=c[g] or max(c) or 1
    L=[(a,b,r.choice([1,10,50,1000]),r.randrange(2)) for a,b in ((r.randrange(n),r.randrange(n)) for _ in range(r.choice([0,0,1,2,5]))) if a!=b]
    C=[]
    for _ in range(r.choice([0,3,12])):
        t=r.randrange(4); C.append((0,r.randrange(n),r.choice([0,0,1,2,5])) if t!=1 and t!=2 else (1,r.randrange(5),r.randrange(2)) if t==1 else (2,r.randrange(n),0))
    return w,h,s,g,c,L,C,[(r.randrange(n),r.randrange(n)) for _ in range(12)]
def steps(w,h,c,u):
    x,y=u%w,u//w; ok=lambda a,b:0<=a<w and 0<=b<h and c[b*w+a]
    for a,b in((1,0),(-1,0),(0,1),(0,-1)):
        if ok(x+a,y+b): yield u+a+b*w,10*c[u+a+b*w]
    for a in(1,-1):
        for b in(1,-1):
            if ok(x+a,y+b) and ok(x+a,y) and ok(x,y+b): yield u+a+b*w,14*c[u+a+b*w]
def graph(w,h,c,L,price=True):
    G=[[(v,k,-1) for v,k in steps(w,h,c,u)] if c[u] else [] for u in range(w*h)]
    for i,(a,b,k,two) in enumerate(L):
        if c[a] and c[b]: G[a].append((b,k,i)); two and G[b].append((a,k,i))
    return G
def dij(G,S):
    d=[I]*len(G); q=[]
    for s in S: d[s]=0; q.append((0,s))
    while q:
        x,u=heapq.heappop(q)
        if x>d[u]: continue
        for v,k,_ in G[u]:
            if x+k<d[v]: d[v]=x+k; heapq.heappush(q,(d[v],v))
    return d
def crossed(w,a,b): # all cells whose closed square the open line meets, but for touching at a corner both beside
    x0,y0,x1,y1=a%w,a//w,b%w,b//w; dx,dy=abs(x1-x0),abs(y1-y0); sx,sy=(x1>x0)-(x1<x0),(y1>y0)-(y1<y0); x,y=x0,y0; i=j=0; out=[(x,y)]
    while (x,y)!=(x1,y1):
        t=(2*i+1)*dy-(2*j+1)*dx if dx and dy else (-1 if dx else 1)
        if t<0: x+=sx; i+=1
        elif t>0: y+=sy; j+=1
        else: out+=[(x+sx,y),(x,y+sy)]; x+=sx; y+=sy; i+=1; j+=1
        out.append((x,y))
    return [q*w+p for p,q in out]
def parse(t):
    if t=='none': return None
    c,a,l=t.split('/'); return int(c),list(map(int,a.split())),list(map(int,l.split()))
def valid(G,p,s,g): # the cost of a way that really exists
    if p is None: return True
    k,C,K=p
    if C[0]!=s or C[-1]!=g or K[0]!=-1 or len(C)!=len(K): return False
    t=0
    for u,v,l in zip(C,C[1:],K[1:]):
        z=[q for a,q,i in G[u] if a==v and i==l]
        if not z: return False
        t+=min(z)
    return t==k
def check(c,out):
    w,h,s,g,cost,L,C,pairs=c; bad=[]; o=collections.defaultdict(list)
    for l in out: a,_,b=l.partition(' '); o[a].append(b)
    G=graph(w,h,cost,L); d=dij(G,[s])[g]; p=parse(o['path'][0])
    T=lambda k,v: v or bad.append(k)
    T('path',(p is None)==(d==I) and valid(G,p,s,g) and (p is None or p[0]==d))
    see=lambda a,b:all(cost[q] for q in crossed(w,a,b))
    if p: T('cost_of',o['cost'][0]==str(d))
    if p and max(p[2])<0: z=list(map(int,o['pull'][0].split())); T('pull',z[0]==s and z[-1]==g and all(see(a,b) for a,b in zip(z,z[1:])))
    R=[[] for _ in G]
    for u,e in enumerate(G):
        for v,k,i in e: R[v].append((u,k,i))
    D=dij(R,[x for x in {g,s//2} if cost[x]]); E=[I if x=='i' else int(x) for x in o['dist'][0].split()]; T('distances',E==D)
    N=list(map(int,o['next'][0].split())); T('next',all((x==-1)==(D[u] in(0,I)) and (x<0 or any(v==x and D[u]==k+D[v] for v,k,_ in G[u])) for u,x in enumerate(N)))
    f=parse(o['free'][0]); T('free none',(f is None)==(d==I))
    if f:
        t=0; ok=f[1][0]==s and f[1][-1]==g
        for a,b,l in zip(f[1],f[1][1:],f[2][1:]):
            if l<0: ok&=see(a,b); t+=10*math.hypot(a%w-b%w,a//w-b//w)
            else: ok&=any(v==b and i==l for v,_,i in G[a]); t+=L[l][2]
        T('free',ok and t-len(f[1])<=f[0]<=t+1e-6)
        one=graph(w,h,[min(x,1) for x in cost],L); T('free too long',f[0]<=dij(one,[s])[g]*1.02+20)
    for (a,b),x in zip(pairs,o['see'][0]):
        if x=='1': T('sight',cost[a] and cost[b] and see(a,b))
        elif cost[a] and cost[b] and see(a,b): bad.append('sight careful')
    if 'jump' in o: j=parse(o['jump'][0]); same=len({x for x in cost if x})==1; T('jump',j is None if not same else (j is None)==(d==I) and (j is None or j[0]==d and valid(G,j,s,g)))
    G2=graph(w,h,cost,[]); d2=dij(G2,[s])[g]; a=parse(o['areas'][0]); T('regions',(a is None)==(d2==I) and valid(G2,a,s,g))
    T('repair',o['fix'][0]==('none' if d==I else str(d)))
    for l in o['fix'][1:]:
        x,y=l.split(' = '); y=parse(y); q=parse(x) if '/' in x else x
        if isinstance(q,str): T('repair cost',q==('none' if y is None else str(y[0])))
        else: T('repair path',y is not None and q[0]==y[0] and q[1][0]==y[1][0] and q[1][-1]==y[1][-1])
    x,y,z=o['areas2'][0].split(' = '); T('regions refresh',x==y)
    return bad
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; J=lambda x:' '.join(map(str,x))
    for f in ('navigation','regions','repair'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/nav_run.fdg',d)
    open(d+'/c','w').write('\n'.join(f'{J(c[:4])};{J(c[4])};{",".join(map(J,c[5]))};{",".join(map(J,c[6]))};{",".join(map(J,c[7]))}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/nav_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.split('end\n')[:-1]
    if x.returncode: sys.exit(f'STOPPED at {a+len(O)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,o) in enumerate(zip(C,O)):
        for e in check(c,o.splitlines()): bad[e].append((c[0]*c[1],a+i))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:5])
    print(len(O),'grids',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
