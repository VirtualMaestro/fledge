#!/usr/bin/env python3
"""circles_model.py FLEDGE PACKAGES FIRST COUNT: navigation/circles against a graph of all lines that touch circles and all free arcs, and every way
that it gives is walked: no piece cuts a circle, the pieces join, the lengths add up. MODE=--interpret for that mode."""
import random,sys,os,subprocess,tempfile,shutil,collections,math,heapq
here=os.path.dirname(os.path.abspath(__file__)); TAU=2*math.pi
def case(s):
    r=random.Random(s); u=r.choice([1.,1.,1e-3,1e4]); n=r.choice([0,1,2,3,5,8,14,25]); t=r.randrange(5); C=[]
    for i in range(n):
        if t==0: C.append((r.randrange(12)+.0,r.randrange(12)+.0,r.choice([.4,.45,.7,1.1])))
        elif t==1: C.append((r.uniform(0,12),r.uniform(0,12),r.uniform(.05,3)))
        elif t==2: C.append((6+2.2*(i%5-2)+r.uniform(-.1,.1),6+2.2*(i//5-2)+r.uniform(-.1,.1),r.uniform(.9,1.3)))
        elif t==3: a=TAU*i/max(n,1); C.append((6+4*math.cos(a),6+4*math.sin(a),r.uniform(.4,1.4)))
        else: C.append((r.uniform(0,12),r.uniform(0,12),r.uniform(.2,.9)))
    if C and r.random()<.15: C.append(C[0])
    gap=r.choice([0.,0.,.1,.35]); L=[]
    for _ in range(r.choice([0,0,1,3])): L.append((*[r.uniform(-1,13) for _ in range(4)],r.choice([0.,.5,3.,20.]),float(r.random()<.5),float(r.random()<.8)))
    q=[[r.uniform(-1,13) for _ in range(4)] for _ in range(6)]
    if r.random()<.3: q[0][2:]=q[0][:2]
    if t==3: q[1][:2]=[6,6]
    return gap*u,u*r.choice([.5,.05,.001]),[tuple(x*u for x in c) for c in C],[tuple(x*u for x in l[:5])+l[5:] for l in L],[[x*u for x in p] for p in q],u
def seg(c,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; q=dx*dx+dy*dy; t=min(1,max(0,((c[0]-a[0])*dx+(c[1]-a[1])*dy)/q)) if q else 0; return math.hypot(a[0]+dx*t-c[0],a[1]+dy*t-c[1])
def graph(C,L,E):
    clear=lambda a,b,sk=():all(seg(c,a,b)>=c[2]-E for c in C)
    out=lambda p:all(math.hypot(p[0]-c[0],p[1]-c[1])>=c[2]-E for c in C)
    N=[];G=collections.defaultdict(list);on=[[] for _ in C]
    def node(p,c=-1,a=0): N.append(p); on[c].append((a%TAU,len(N)-1)) if c>=0 else None; return len(N)-1
    def link(a,b,w): G[a].append((b,w)); G[b].append((a,w))
    def tangents(p):
        i=node(p)
        for k,c in enumerate(C):
            d=math.hypot(p[0]-c[0],p[1]-c[1])
            if d<c[2]-E: continue
            b=math.atan2(p[1]-c[1],p[0]-c[0]); h=math.acos(min(1,c[2]/d)) if d else 0
            for s in (1,-1):
                a=b+s*h; q=(c[0]+c[2]*math.cos(a),c[1]+c[2]*math.sin(a))
                if out(q) and clear(p,q): link(i,node(q,k,a),math.dist(p,q))
        return i
    for i,c in enumerate(C):
        for j in range(i):
            e=C[j]; d=math.hypot(e[0]-c[0],e[1]-c[1]); b=math.atan2(e[1]-c[1],e[0]-c[0])
            if d==0: continue
            for m in (1,-1): # outer, inner
                h=(c[2]-m*e[2])/d
                if abs(h)>1: continue
                for s in (1,-1):
                    a=b+s*math.acos(h); f=a if m==1 else a+math.pi
                    p=(c[0]+c[2]*math.cos(a),c[1]+c[2]*math.sin(a)); q=(e[0]+e[2]*math.cos(f),e[1]+e[2]*math.sin(f))
                    if out(p) and out(q) and clear(p,q): link(node(p,i,a),node(q,j,f),math.dist(p,q))
    return N,G,on,out,clear,node,link,tangents
def covered(C,i,a,b,E): # whether the arc from a to b (against the clock) of circle i enters another circle
    c=C[i]
    for j,e in enumerate(C):
        if j==i: continue
        d=math.hypot(e[0]-c[0],e[1]-c[1])
        w=lambda t:math.hypot(c[0]+c[2]*math.cos(t)-e[0],c[1]+c[2]*math.sin(t)-e[1])<e[2]-E
        m=math.atan2(e[1]-c[1],e[0]-c[0]) # the point of i nearest to e
        T=[a,b]+([m+TAU*k for k in range(-2,4) if a<=m+TAU*k<=b] if d else [])
        if any(w(t) for t in T): return True
    return False
def solve(C,L,fr,to,E):
    N,G,on,out,clear,node,link,tangents=graph(C,L,E)
    if not out(fr) or not out(to): return None
    s,g=tangents(fr),tangents(to); P=[s,g]
    if clear(fr,to): link(s,g,math.dist(fr,to))
    J=[]
    for ax,ay,bx,by,cost,both,op in L:
        a,b=(ax,ay),(bx,by); i=tangents(a) if out(a) else None; j=tangents(b) if out(b) else None
        for k,p in ((i,a),(j,b)):
            if k is None: continue
            for q in P:
                if clear(N[q],p): link(q,k,math.dist(N[q],p))
        P+=[k for k in (i,j) if k is not None]
        if i is not None and j is not None and op:
            w=cost if cost>0 else math.dist(a,b); J.append((i,j,w)); J+=[(j,i,w)] if both else []
    for i,j,w in J: G[i].append((j,w))
    for i,o in enumerate(on):
        o.sort()
        for k in range(len(o)):
            (a,p),(b,q)=o[k-1],o[k]
            if k==0: a-=TAU
            if len(o)>1 and not covered(C,i,a,b,E): link(p,q,(b-a)*C[i][2])
    D={s:0.}; H=[(0.,s)]
    while H:
        d,x=heapq.heappop(H)
        if d>D[x]: continue
        if x==g: return d
        for y,w in G[x]:
            if d+w<D.get(y,1e300): D[y]=d+w; heapq.heappush(H,(d+w,y))
    return None
def check(c,l):
    gap,err,C,L,Qs,u=c; C=[(x,y,r+gap) for x,y,r in C]; size=14*u; E=2e-8*size; G=l.split(';')
    for q,g in zip(Qs,G):
        fr,to=tuple(q[:2]),tuple(q[2:]); w=solve(C,L,fr,to,2e-9*size)
        if (g=='none')!=(w is None):
            if solve(C,L,fr,to,-1e-7*size) is None and w is not None or w is None and solve(C,L,fr,to,1e-7*size) is not None: continue # just open or shut
            return 'way none' if g=='none' else 'way through nothing'
        if g=='none': continue
        le,st,co=g.split('|'); le=float(le)
        lo,hi=solve(C,L,fr,to,1e-7*size),solve(C,L,fr,to,-1e-7*size)
        if le<lo-1e-6*size: return 'way too short'
        if le>w+1e-6*size and (hi is None or le>hi+1e-6*size): return 'way too long'
        at=fr; tot=0
        for x in st.split(',') if st else []:
            x=x.split(); p=(float(x[0]),float(x[1])); ci,li,left=int(x[2]),int(x[3]),x[4]=='1'; d=float(x[5]); tot+=d
            if li>=0:
                a=L[li]; ok=[(a[:2],a[2:4])]+([(a[2:4],a[:2])] if a[5] else [])
                if not a[6] or not any(math.dist(m,at)<E and math.dist(n,p)<E for m,n in ok): return 'way wrong link'
                if abs(d-(a[4] if a[4]>0 else math.dist(a[:2],a[2:4])))>E: return 'way link cost'
            elif ci>=0:
                k=C[ci]; a,b=[math.atan2(z[1]-k[1],z[0]-k[0]) for z in (at,p)]
                if abs(math.dist(at,k[:2])-k[2])>E or abs(math.dist(p,k[:2])-k[2])>E: return 'way arc off the circle'
                if not left: a,b=b,a
                b=a+(b-a)%TAU
                if abs((b-a)*k[2]-d)>1e-6*size and abs(abs((b-a)*k[2]-d)-TAU*k[2])>1e-6*size: return 'way arc length'
                if (b-a)*k[2]<=d+1e-6*size and covered(C,ci,a,b,E*3): return 'way arc through a circle'
            else:
                if abs(math.dist(at,p)-d)>E: return 'way length of a line'
                if any(seg(k,at,p)<k[2]-E for k in C): return 'way line through a circle'
            at=p
        if math.dist(at,to)>E: return 'way ends elsewhere'
        if abs(tot-le)>1e-6*size: return 'way sum'
        if L: continue
        K=[tuple(map(float,x.split())) for x in co.split(',')] if co else []; K=[fr]+K
        if math.dist(K[-1],to)>E: return 'corners end elsewhere'
        len_=sum(math.dist(a,b) for a,b in zip(K,K[1:]))
        if len_<le-1e-6*size: return 'corners shorter than the way'
        ar=[C[int(x.split()[2])] for x in st.split(',') if x and int(x.split()[2])>=0]
        free=[tuple(map(float,x.split()[:2])) for x in st.split(',') if x] # ends of the pieces
        if any(seg(k,a,b)<k[2]-E for a,b in zip(K,K[1:]) for k in ar): return 'corners cut the circle of an arc'
        if any(min((abs(math.dist(p,k[:2])-k[2]) for k in ar),default=0)>err+E and min(math.dist(p,e) for e in free)>E for p in K[1:]): return 'corners leave the circle by more'
    return None
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in os.listdir(f'{pk}/navigation'):
        if f.endswith('.fdg'): shutil.copy(f'{pk}/navigation/{f}',d)
    shutil.copy(here+'/circles_run.fdg',d); T=lambda P:' '.join(repr(float(x)) for p in P for x in p)
    open(d+'/c','w').write('\n'.join(f'{c[0]!r} {c[1]!r};{T(c[2])};{T(c[3])};{T(c[4])}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/circles_run.fdg',d+'/c'],capture_output=True,text=True); G=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(G)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list); k=collections.Counter()
    for i,(c,l) in enumerate(zip(C,G)):
        e=check(c,l[2:]); k['found']+=sum(g!='none' for g in l[2:].split(';')); k['none']+=l.count('none')
        if e: bad[e].append((a+i,len(c[2]),len(c[3])))
    for b,v in sorted(bad.items()): print(b,len(v),v[:8])
    print(len(G),'maps',dict(k),sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
