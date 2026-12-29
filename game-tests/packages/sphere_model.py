#!/usr/bin/env python3
"""sphere_model.py FLEDGE PACKAGES FIRST COUNT: navigation/sphere against Dijkstra, the nearest center and the cells of an arc.
FINE=200 tries places and straight walks on finer spheres. Needs numpy."""
import random,sys,os,subprocess,tempfile,shutil,collections,heapq,math
import numpy as np
here=os.path.dirname(os.path.abspath(__file__)); I=float('inf'); UNIT=65536; FINE=int(os.environ.get('FINE','0'))
def case(s):
    r=random.Random(s); f=FINE or [1,2,3,5,8,12,16,20][s*8//SPAN%8]; n=10*f*f+2; c=[]; L=[]
    if not FINE:
        p=r.choice([0,.1,.3,.45]); k=r.randrange(3); c=[0 if r.random()<p else 1 if k==0 else r.choice([1,2,3]) if k==1 else r.randrange(1,256) for _ in range(n)]
        L=[l for l in ((r.randrange(n),r.randrange(n),r.choice([1,1000,50000,300000]),r.randrange(2)) for _ in range(r.choice([0,0,1,3]))) if l[0]!=l[1]]
    V=[tuple(r.gauss(0,1)*z for _ in range(3)) for z in [r.choice([1,1e-6,1e9]) for _ in range(20)]]
    return f,c,L,[r.randrange(n) for _ in range(r.choice([1,1,3]))],[(r.randrange(n),r.randrange(n)) for _ in range(40 if FINE else 4)],V
def dij(S,go):
    d={x:0 for x in S}; q=[(0,x) for x in S]
    while q:
        k,u=heapq.heappop(q)
        if k>d[u]: continue
        for v,c,_ in go[u]:
            if k+c<d.get(v,I): d[v]=k+c; heapq.heappush(q,(k+c,v))
    return d
def parse(t):
    if t=='none': return None
    k,r,c,l=t.split('/'); return int(k),r=='true',list(map(int,c.split())),list(map(int,l.split()))
def off(C,u): return np.sqrt(((C-u*UNIT)**2).sum(1)) # distance to each center
def arc(C,a,b): # cells on the arc with the length in each, by many points
    p,q=C[a]/np.linalg.norm(C[a]),C[b]/np.linalg.norm(C[b]); w=math.acos(max(-1,min(1,float(p@q)))); n=max(2,int(w*UNIT/SHORT*12)); near=np.where(abs(C@np.cross(p,q)/max(1e-12,math.sin(w)))<2*SHORT)[0]; X=C[near]
    t=np.arange(n+1)/n; P=(np.sin((1-t)*w)[:,None]*p+np.sin(t*w)[:,None]*q)/max(1e-12,math.sin(w)); out=collections.Counter()
    for i in range(0,n+1,512):
        for j in np.argmax(P[i:i+512]@(X/np.linalg.norm(X,axis=1)[:,None]).T,1): out[int(near[j])]+=w*UNIT/n
    return out,w
def check(c,out,C,N):
    global SHORT
    f,cost,L,goals,P,V=c; bad=[]; T=lambda k,v:v or bad.append(k); o=collections.defaultdict(list); n=len(C); cost=cost or [1]*n
    for l in out: a,_,b=l.partition(' '); o[a].append(b)
    D=lambda a,b:math.isqrt(int(((C[a]-C[b])**2).sum()))
    go=[[] for _ in range(n)]
    if not FINE:
        for u in range(n):
            if cost[u]: go[u]=[(v,(D(u,v)+1)*cost[v],-1) for v in N[u] if cost[v]]
        for i,(a,b,k,two) in enumerate(L):
            if cost[a] and cost[b]: go[a].append((b,k,i)); two and go[b].append((a,k,i))
        R=[[] for _ in range(n)]
        for u in range(n):
            for v,k,i in go[u]: R[v].append((u,k,i))
        d=dij([g for g in goals if cost[g]],R); T('distances',list(map(int,o['far'][0].split()))==[d.get(u,-1) for u in range(n)])
        T('next',all((x==-1)==(not d.get(u,0)) and (x<0 or any(v==x and d[u]==k+d.get(v,I) for v,k,_ in go[u])) for u,x in enumerate(map(int,o['next'][0].split()))))
    def valid(p,a):
        k,_,X,K=p; t=0
        if X[0]!=a or K[0]!=-1: return False
        for u,v,l in zip(X,X[1:],K[1:]):
            z=[c for w,c,i in go[u] if w==v and i==l]
            if not z: return False
            t+=min(z)
        return t==k
    pulls=iter(o['pull'])
    for i,(a,b) in enumerate(P):
        if not FINE:
            ok=cost[a] and cost[b]; d=dij([a],go) if ok else {}; best=d.get(b,I); p,q=parse(o['path'][i]),parse(o['long'][i]); T('path none',(p is None)==(not ok)==(q is None))
            if p:
                w=parse(next(pulls)); T('path',valid(p,a) and p[1]==(best<I) and (not p[1] or p[2][-1]==b and p[0]==best)); T('far_path',valid(q,a) and q[1]==p[1] and (not q[1] or q[2][-1]==b and q[0]>=best)); T('pull',w[0]<=p[0] and w[2][0]==a and w[2][-1]==p[2][-1])
        k,clear,X=o['walk'][i].split('/'); X=list(map(int,X.split())); clear=clear=='true'
        if not(cost[a] and cost[b]): T('walk',not X); continue
        T('walk cells',X[0]==a and all(v in N[u] and cost[v] for u,v in zip(X,X[1:])) and int(k)==sum((D(u,v)+1)*cost[v] for u,v in zip(X,X[1:])) and clear==(X[-1]==b))
        if a!=b:
            on,w=arc(C,a,b)
            if w>3.05: continue
            if clear: T('walk beside the arc',all(l<SHORT*.55 or u in X for u,l in on.items()) and all(u in on or min(off(C[[u]],C[v]/np.linalg.norm(C[v]))[0] for v in on)<1.7*SHORT for u in X))
            elif all(cost[u] for u in set(on)|{v for u in on for v in N[u]}) and (f<=200 or w<2): bad.append('walk does not arrive')
    for v,x in zip(V,map(int,o['at'][0].split())): z=off(C,np.array(v)/np.linalg.norm(v)); T('cell_at',z[x]<=z.min()+1)
    return sorted(set(bad))
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); SPAN=max(n,1); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; J=lambda x:' '.join(map(str,x)); K=lambda x:','.join(map(J,x))
    for f in ('navigation','sphere','flock'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/sphere_run.fdg',d); open(d+'/c','w').write('\n'.join(f'{c[0]};{J(c[1])};{K(c[2])};{J(c[3])};{K(c[4])};{K(c[5])}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/sphere_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.split('end\n')[:-1]
    if x.returncode: sys.exit(f'STOPPED at {a+len(O)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,o) in enumerate(zip(C,O)):
        o=o.splitlines(); z=[l.split()[1:] for l in o if l[:2]=='c ']
        if z: X=np.array([list(map(float,l[:3])) for l in z]); N=[list(map(int,l[3:])) for l in z]; SHORT=min(math.dist(X[0:n1+1][-1],X[v]) for n1 in range(len(X)) for v in N[n1]) if len(X)<50000 else 1.107*.85*UNIT/c[0]
        for e in check(c,o,X,N): bad[e].append((c[0],a+i))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:5])
    print(len(O),'planets',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
