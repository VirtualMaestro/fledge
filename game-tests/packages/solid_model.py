#!/usr/bin/env python3
"""solid_model.py FLEDGE PACKAGES FIRST COUNT: geometry/exact, geometry/delaunay and geometry/hull against exact fractions: signs, empty circles and
spheres, that the cells fill the hull, neighbours, where a point is, corners, planes and volume of a hull. MODE=--interpret for that mode."""
import random,sys,os,subprocess,tempfile,shutil,collections,math
from fractions import Fraction as Q
from math import gcd
here=os.path.dirname(os.path.abspath(__file__))
sg=lambda x:(x>0)-(x<0)
sub=lambda a,b:tuple(x-y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
def vol(a,b,c,d): return dot(cross(sub(b,a),sub(c,a)),sub(d,a))
def turn(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def det(m):
    if len(m)==1: return m[0][0]
    return sum((-1)**i*m[0][i]*det([r[:i]+r[i+1:] for r in m[1:]]) for i in range(len(m)))
def sphere(a,b,c,d,e): # as the page says for a positive side: -1 inside, 1 outside
    rows=[(*(v:=sub(p,e)),dot(v,v)) for p in (a,b,c,d)]
    return sg(det(rows)) # sign checked by a known case below
def case(s):
    r=random.Random(s); k=r.choice(['exact','plane','space','space','hull','hull']); f=[]
    if k=='exact':
        P=[]
        for _ in range(12):
            t=r.randrange(6); u=r.choice([1,1e-3,1e6,1e-20,1e20,0.1])
            if t==0: g=[tuple(r.gauss(0,1)*u for _ in range(3)) for _ in range(5)]
            elif t==1: g=[tuple(r.randrange(-3,4)*u for _ in range(3)) for _ in range(5)]
            elif t==2: o=[r.uniform(-1,1)*1e8 for _ in range(3)]; g=[tuple(x+r.randrange(-2,3) for x in o) for _ in range(5)]
            elif t==3: # nearly on one line or plane
                a,b=[tuple(r.random() for _ in range(3)) for _ in range(2)]; g=[a,b]+[tuple(x+(y-x)*h for x,y in zip(a,b)) for h in (r.random(),r.random()*3,-r.random())]
            elif t==4: # nearly on one sphere
                g=[]
                for _ in range(5): v=[r.gauss(0,1) for _ in range(3)]; n=math.sqrt(sum(x*x for x in v)); g.append(tuple(x/n*u for x in v))
            else: # one bit off
                g=[tuple(r.choice([0.,1.,.5]) for _ in range(3)) for _ in range(5)]; i=r.randrange(5); g[i]=tuple(math.nextafter(x,r.choice([-9,9])) if x else x for x in g[i])
            P+=g
        return k,P,[]
    n=r.choice([0,1,2,3,4,5,8,20,40,60]); t=r.randrange(7)
    if k=='plane':
        z=r.choice([2,4,10,1000,1048576])
        if t==0: P=[(x,x*2//3) for x in (r.randrange(-z//2,z//2+1) for _ in range(n))]
        elif t==1: a=r.choice([5,25,65,325]); P=[(x*b,y*c) for x in range(a+1) for y in [math.isqrt(a*a-x*x)] if x*x+y*y==a*a for b in (1,-1) for c in (1,-1)]; r.shuffle(P)
        elif t==2: P=[(r.choice([-z,z,0,z-1]),r.choice([-z,z,0,1-z])) for _ in range(n)]
        elif t==3: P=[(x,y) for x in range(6) for y in range(6)]; r.shuffle(P); P=P[:n]
        else: P=[(r.randrange(-z,z+1),r.randrange(-z,z+1)) for _ in range(n)]
        return k,[(float(x),float(y),0.) for x,y in P],[]
    if k=='space':
        n=min(n,30); u=r.choice([1,.1,1e5,1e-4])
        if t==0: P=[tuple(r.randrange(4)*u for _ in range(3)) for _ in range(n)]
        elif t==1: P=[(x*u,y*u,z*u) for x in range(3) for y in range(3) for z in range(3)]; r.shuffle(P)
        elif t==2: P=[(r.random(),r.random(),.3) for _ in range(n)]+([(.5,.5,r.choice([.3,.4,math.nextafter(.3,1)]))] if n else [])
        elif t==3:
            P=[]
            for _ in range(n): v=[r.gauss(0,1) for _ in range(3)]; q=math.sqrt(sum(x*x for x in v)); P.append(tuple(x/q*u for x in v))
        elif t==4: a=[r.random() for _ in range(3)]; b=[r.random() for _ in range(3)]; P=[tuple(x+y*h for x,y in zip(a,b)) for h in (r.randrange(8)/r.choice([4,3]) for _ in range(n))]
        else: P=[tuple(r.gauss(0,1)*u for _ in range(3)) for _ in range(n)]
        if P and r.random()<.3: P+=[r.choice(P) for _ in range(3)]
        lo,hi=[min([p[i] for p in P]+[0]) for i in range(3)],[max([p[i] for p in P]+[1e-9]) for i in range(3)]
        F=[tuple(a-(b-a)*.2+(b-a)*1.4*r.random() for a,b in zip(lo,hi)) for _ in range(8)]+[r.choice(P) for _ in range(3) if P]+[tuple((a+b)/2 for a,b in zip(r.choice(P),r.choice(P))) for _ in range(3) if P]
        return k,P,F
    z=r.choice([1,2,4,30,131072])
    if t==0: P=[(x,y,x+y if r.random()<.95 else x) for x,y in ((r.randrange(-z//2,z//2+1),r.randrange(-z//2,z//2+1)) for _ in range(n))]
    elif t==1: P=[tuple(r.choice([-z,z,0]) for _ in range(3)) for _ in range(n)]
    elif t==2: a=r.choice([9,33,51]); P=[(x*b,y*c,w*d) for x in range(a+1) for y in range(a+1) if x*x+y*y<=a*a for w in [math.isqrt(a*a-x*x-y*y)] if w*w+x*x+y*y==a*a for b in(1,-1) for c in (1,-1) for d in (1,-1)]; P=r.sample(P,min(len(P),max(n,8)))
    else: P=[tuple(r.randrange(-z,z+1) for _ in range(3)) for _ in range(n)]
    return k,[tuple(map(float,p)) for p in P],[]
def check(k,P,F,l):
    L=l.split(';') if l else []
    if k=='exact':
        X=[tuple(map(Q,p)) for p in P]
        for i,g in enumerate(L):
            a,b,c,d,e=X[5*i:5*i+5]; t,s1,s2,o1,o2=map(int,g.split())
            if t!=sg(turn(a,b,c)): return 'turn'
            v=sg(vol(a,b,c,d))
            if s1!=v: return 'side'
            if s2!=v: return 'side_slow'
            w=sphere(a,b,c,d,e)*SIGN
            if o1!=w: return 'sphere'
            if o2!=w: return 'sphere_slow'
        return None
    if k=='plane':
        X=[(int(x),int(y)) for x,y,_ in P]; T=[tuple(map(int,g.split())) for g in L]; first={}
        for i,p in enumerate(X): first.setdefault(p,i)
        U=sorted(set(X)); H=[]
        def half(U):
            h=[]
            for p in U:
                while len(h)>1 and turn(h[-2],h[-1],p)<=0: h.pop()
                h.append(p)
            return h[:-1]
        H=half(U)+half(U[::-1]) if len(U)>2 else []; area=sum(H[i-1][0]*H[i][1]-H[i-1][1]*H[i][0] for i in range(len(H)))
        if T!=sorted(T): return 'plane order'
        if any(t[0]!=min(t) for t in T): return 'plane lowest first'
        if any(first[X[i]]!=i for t in T for i in t): return 'plane equal points'
        if any(turn(*(X[i] for i in t))<=0 for t in T): return 'plane turned'
        if sum(turn(*(X[i] for i in t)) for t in T)!=area: return 'plane area'
        if area and {i for t in T for i in t}!=set(first.values()): return 'plane left out'
        for t in T:
            a,b,c=(X[i] for i in t)
            for p in U:
                m=[(*(v:=sub(q,p)),dot(v,v)) for q in (a,b,c)]
                if det(m)>0: return 'plane circle'
        return None
    if k=='space':
        X=[tuple(map(Q,p)) for p in P]; h=list(map(int,L[0].split())); C=[tuple(map(int,g.split())) for g in L[1:] if g[0]!='F']; first={}
        for i,p in enumerate(X): first.setdefault(p,i)
        if h[1]!=len(first): return 'space places'
        for i,p in enumerate(X):
            if X[h[2+i]]!=p or h[2+h[2+i]]!=h[2+i]: return 'space first'
        U=list(first); flat=True
        if len(U)>=4:
            a=U[0]; b=U[1]; c=next((c for c in U if any(cross(sub(b,a),sub(c,a)))),None)
            if c: flat=not any(vol(a,b,c,d) for d in U)
        want=1 if len(U)<4 else 2 if flat else 0
        if h[0]!=want: return 'space failure'
        if want: return 'space cells' if C else None
        if C!=sorted(C): return 'space order'
        V=0
        for i,c in enumerate(C):
            v=vol(*(X[j] for j in c[:4]))
            if v<=0: return 'space turned'
            V+=v
            if not (c[0]<c[1]<c[2] and c[1]<c[3]): return 'space rise'
            for j in range(4):
                n=c[4+j]
                if n>=0:
                    if i not in C[n][4:] or len(set(c[:4])&set(C[n][:4]))!=3 or c[j] in C[n][:4]: return 'space neighbour'
                else:
                    f=[X[c[q]] for q in range(4) if q!=j]; w=[sg(vol(*f,p)) for p in U]
                    if 1 in w and -1 in w: return 'space rim'
            for p in U:
                if sphere(*(X[j] for j in c[:4]),p)*SIGN<0: return 'space sphere'
        if {j for c in C for j in c[:4]}!={h[2+i] for i in range(len(X))}: return 'space left out'
        lo=[min(p[i] for p in X) for i in range(3)] # volume of the hull: fan of the rim
        o=X[C[0][0]]; W=0
        for c in C:
            for j in range(4):
                if c[4+j]<0:
                    f=[X[c[q]] for q in range(4) if q!=j]; W+=abs(vol(*f,o))
        if V!=W: return 'space volume'
        size=max(float(max(p[i] for p in X)-lo[i]) for i in range(3))
        rim=[[X[c[q]] for q in range(4) if q!=j] for c in C for j in range(4) if c[4+j]<0]
        for g,p in zip([g for g in L if g[0]=='F'],F):
            g=g.split()[1:]; ins,ce=int(g[0]),int(g[1]); ids=list(map(int,g[2:6])); w=list(map(float,g[6:10])); d=float(g[10]); y=tuple(map(Q,p))
            inside=[i for i,c in enumerate(C) if all(vol(*[y if q==j else X[c[q]] for q in range(4)])>=0 for j in range(4))]
            if bool(inside)!=bool(ins): return 'find inside'
            if min(w)<0 or abs(sum(w)-1)>1e-5: return 'find weights'
            at=[sum(v*float(P[i][q]) for v,i in zip(w,ids) if i>=0) for q in range(3)]; off=math.dist(at,p)
            if ins and (ce not in inside or off>2e-6*(size+max(map(abs,p)))): 
                c=C[ce]; b=float(vol(*(X[j] for j in c[:4])))
                if b>1e-9*size**3: return 'find place'
            if not ins:
                if abs(off-d)>3e-6*(size+max(map(abs,p))): return 'find distance'
                for a,b,c in rim: # no other point of the mesh is nearer
                    for (u,v) in ((1/3,1/3),(1,0),(0,1),(0,0),(.5,.5),(.5,0),(0,.5),(.2,.6)):
                        q=[float(a[i])*(1-u-v)+float(b[i])*u+float(c[i])*v for i in range(3)]
                        if math.dist(q,p)<d-3e-6*(size+max(map(abs,p))): return 'find nearest'
        return None
    X=[tuple(map(int,p)) for p in P]; U=list(dict.fromkeys(X)); flat=True
    if len(U)>=4:
        a=U[0]; b=U[1]; c=next((c for c in U if any(cross(sub(b,a),sub(c,a)))),None)
        if c: flat=not any(vol(a,b,c,d) for d in U)
    if (L==['none'])!=flat: return 'hull none'
    if flat: return None
    K=list(map(int,L[0].split())); A=[tuple(map(int,g.split())) for g in L[3:]]; pl=set(); E=collections.Counter()
    for f in A:
        a,b,c=(X[i] for i in f); n=cross(sub(b,a),sub(c,a))
        if not any(n): return 'hull flat face'
        if any(vol(a,b,c,p)>0 for p in U): return 'hull outside'
        q=dot(n,a); g=gcd(gcd(n[0],n[1]),gcd(n[2],q)); pl.add((n[0]//g,n[1]//g,n[2]//g,q//g))
        for i in range(3): E[f[i],f[(i+1)%3]]+=1
    if any(v!=1 or E[b,a]!=1 for (a,b),v in E.items()): return 'hull open'
    if K!=sorted({i for f in A for i in f}): return 'hull corners'
    if L[2]!=','.join(' '.join(map(str,p)) for p in sorted(pl)): return 'hull planes'
    if int(L[1])!=-sum(vol(*(X[i] for i in f),X[A[0][0]]) for f in A): return 'hull volume'
    for i in K: # a corner is no mix of others: it is alone on a plane that touches; its planes' normals must span space
        N=[p[:3] for p in pl if dot(p[:3],X[i])==p[3]]
        if not any(det([a,b,c]) for a in N[:1] for b in N for c in N) and not any(det([a,b,c]) for a in N for b in N for c in N): return 'hull corner on an edge'
    return None
SIGN=1
SIGN=-1*sphere((0,0,0),(1,0,0),(0,1,0),(0,0,1),(Q(1,4),Q(1,4),Q(1,4)))
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in ('exact','delaunay','hull'): shutil.copy(f'{pk}/geometry/{f}.fdg',d)
    shutil.copy(here+'/solid_run.fdg',d); T=lambda P:' '.join(repr(float(x)) for p in P for x in p)
    open(d+'/c','w').write('\n'.join(f'{k};{T(P)};{T(F)}' for k,P,F in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/solid_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(L)} {x.stdout[-300:]} {x.stderr[:600]}')
    k=collections.Counter(); bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,L)):
        k[c[0]]+=1; e=check(*c,l[2:])
        if e: bad[e].append((a+i,len(c[1])))
    for b,v in sorted(bad.items()): print(b,len(v),'of',k[b.split()[0]],v[:6])
    print(len(L),'cases',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
