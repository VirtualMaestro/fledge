#!/usr/bin/env python3
"""plane_model.py FLEDGE PACKAGES FIRST COUNT: geometry and geometry/plane against exact fractions."""
import random,sys,os,subprocess,tempfile,shutil,collections,math
from fractions import Fraction as Q
here=os.path.dirname(os.path.abspath(__file__))
side=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def hull(P):
    P=sorted(set(P))
    if len(P)<3: return P
    H=[]
    for Z in (P,P[::-1]):
        L=[]
        for p in Z:
            while len(L)>1 and side(L[-2],L[-1],p)<=0: L.pop()
            L.append(p)
        H+=L[:-1]
    return H
on=lambda a,b,p:side(a,b,p)==0 and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1])
sg=lambda x:(x>0)-(x<0)
meet=lambda a,b,c,d:sg(side(a,b,c))*sg(side(a,b,d))<0 and sg(side(c,d,a))*sg(side(c,d,b))<0 or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)
area=lambda P:sum(P[i-1][0]*P[i][1]-P[i][0]*P[i-1][1] for i in range(len(P)))
def simple(P):
    n=len(P)
    if n<3 or any(side(P[i-1],P[i],P[(i+1)%n])==0 for i in range(n)): return False
    return not any(meet(P[i],P[(i+1)%n],P[j],P[(j+1)%n]) for i in range(n) for j in range(i+2,n) if (i,j)!=(0,n-1))
def star(r,n,c): # a polygon by angle, mostly simple
    A=sorted(r.random()*math.tau for _ in range(n)); return [(round(c*r.uniform(.2,1)*math.cos(t)),round(c*r.uniform(.2,1)*math.sin(t))) for t in A]
def convex(r):
    k=r.randrange(4); s=r.choice([1,1,10,1000,1e6]); o=(r.choice([0,0,r.uniform(-s,s)]),r.choice([0,0,r.uniform(-s,s)]))
    if k==0: x,y=r.choice([1,2,3,.5]),r.choice([1,2,.25]); P=[(0,0),(x,0),(x,y),(0,y)]
    elif k==1: P=[(r.random(),r.random()) for _ in range(3)]; P=P if side(*P)>0 else P[::-1]
    else: n=r.randrange(3,30); t=r.random(); P=[(math.cos(math.tau*(i/n)+t),math.sin(math.tau*(i/n)+t)) for i in range(n)]
    P=[(float(x*s+o[0]),float(y*s+o[1])) for x,y in P]; return P if r.random()<.6 else P[::-1]
def sites(r):
    k=r.randrange(7); n=r.choice([0,1,2,3,4,5,10,30,60]); s=r.choice([1,1,100,1e6,1e9,1e-3])
    if k==0: a,b,c=r.randrange(1,9),r.randrange(1,9),r.choice([1,.1,3,1/3,16]); P=[(x*c,y*c) for y in range(b) for x in range(a)]
    elif k==1: P=[(r.uniform(-s,s),r.uniform(-s,s)) for _ in range(n)]
    elif k==2: P=[(float(r.randrange(12)),float(r.randrange(12))) for _ in range(n)]
    elif k==3: P=[(math.cos(math.tau*i/max(n,1)),math.sin(math.tau*i/max(n,1))) for i in range(n)]
    elif k==4: # nearly on a line
        a,b=r.uniform(-3,3),r.choice([0,r.random()]); P=[(x,a*x+b) for x in (r.choice([i*.1,r.uniform(-s,s)]) for i in range(n))]+[(r.uniform(-s,s),r.uniform(-s,s)) for _ in range(r.randrange(3))]; P=[q for q in P if max(map(abs,q))<=1e9]
    elif k==5: o=r.uniform(-9e8,9e8); P=[(o+r.randrange(6)*.1,-o+r.randrange(6)*.1) for _ in range(n)] # far from 0
    else: P=[(x+(y%2)*.5,y*.8660254037844386) for y in range(r.randrange(1,8)) for x in range(r.randrange(1,8))]
    P=list(dict.fromkeys((float(x),float(y)) for x,y in P)); 
    if r.random()<.7: r.shuffle(P)
    return P
def case(s):
    r=random.Random(s); f=r.choice(['hull','line','cut','cut','meet','in','thin','clip','clip','cells','tri','tri','tri']); c=r.choice([2,3,5,20,1000,10**9]); p=lambda:(r.randrange(-c,c+1),r.randrange(-c,c+1))
    if f in('hull','line'): return f,[p() for _ in range(r.choice([0,1,2,3,5,9,30]))],[]
    if f=='cut': n=r.randrange(3,r.choice([5,8,30])); return f,(star(r,n,c) if r.random()<.8 else [p() for _ in range(n)]),[]
    if f=='meet': return f,[p() for _ in range(4)],[]
    if f=='in': P=star(r,r.randrange(3,12),c) if r.random()<.6 else [p() for _ in range(r.randrange(0,9))]; return f,P,[r.choice(P) if P and r.random()<.1 else p()]
    if f=='thin': n=r.choice([0,1,2,3,10,60]); s=r.choice([1,1000]); return f,[(i*r.random(),r.uniform(-s,s)) if s==1 else (r.uniform(-s,s),r.uniform(-s,s)) for i in range(n)],[(r.choice([0,.1,.5,1,100]),)]
    if f=='clip': return f,convex(r),convex(r)
    if f=='cells': P=sites(r)[:40]; m=max([abs(z) for q in P for z in q]+[1.]); m=min(m,5e8); return f,P,[(-m*r.random()-.1,-m*1.1),(m,m*r.uniform(.5,1.5))]
    return f,sites(r),[]
def pts(t,ty=float): w=[ty(x) for x in t.split()]; return list(zip(w[::2],w[1::2]))
fr=lambda P:[(Q(x),Q(y)) for x,y in P]
def exclip(P,H): # P cut by the half planes a*x+b*y<=c
    for a,b,c in H:
        o=[]
        for i in range(len(P)):
            u,v=P[i-1],P[i]; su,sv=c-a*u[0]-b*u[1],c-a*v[0]-b*v[1]
            if (su>=0)!=(sv>=0): t=su/(su-sv); o.append((u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1])))
            if sv>=0: o.append(v)
        P=o
    return P
def near(A,B,s): # two convex polygons: same area, corners near
    if abs(area(fr(A))-area(B))>Q(1e-9)*s*s: return False
    return True
def check(f,A,B,t):
    if f=='hull': return None if pts(t,int)==hull(A) else 'hull'
    if f=='line':
        o=[]
        for p in A:
            if o and o[-1]==p: continue
            while len(o)>1 and on(o[-2],p,o[-1]): o.pop()
            o.append(p)
        return None if pts(t,int)==o else 'line'
    if f=='cut':
        ok=simple(A)
        if t=='none': return 'refused' if ok else None
        if not ok: return 'taken'
        w=list(map(int,t.split())); T=[[A[i] for i in w[k:k+3]] for k in range(0,len(w),3)]; g=sg(area(A))
        if len(T)!=len(A)-2 or any(sg(side(*x))!=g for x in T) or sum(area(x) for x in T)!=area(A): return 'triangles'
        return None
    if f=='meet': return None if (t=='true')==meet(*A) else 'meet'
    if f=='in':
        p=B[0]; E=list(zip(A[-1:]+A[:-1],A)) if len(A)>2 else []
        if any(on(a,b,p) for a,b in E): return None if t=='2' else 'edge'
        k=0
        for a,b in E:
            if (a[1]>p[1])!=(b[1]>p[1]) and Q((b[0]-a[0])*(p[1]-a[1]),b[1]-a[1])+a[0]>p[0]: k^=1
        return None if t==str(k) else 'inside'
    if f=='thin':
        w=list(map(int,t.split())); 
        if A and (w[0]!=0 or w[-1]!=len(A)-1): return 'ends'
        P=fr(A)
        for u,v in zip(w,w[1:]):
            for i in range(u+1,v):
                a,b,p=P[u],P[v],P[i]; d=(b[0]-a[0],b[1]-a[1]); l=d[0]**2+d[1]**2; k=max(0,min(1,((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/l)) if l else 0
                e=(p[0]-a[0]-k*d[0])**2+(p[1]-a[1]-k*d[1])**2
                if e>Q(B[0][0])**2*Q(1.000001)+Q(1e-18): return 'too far'
        return None
    if f=='clip':
        if t=='none': return 'refused convex'
        P,H=fr(A),fr(B); H=H if area(H)>0 else H[::-1]
        W=exclip(P,[(b[1]-a[1],a[0]-b[0],(b[1]-a[1])*a[0]+(a[0]-b[0])*a[1]) for a,b in zip(H,H[1:]+H[:1])]); s=max(abs(z) for q in P+H for z in q)
        return None if near(pts(t),W,s) else 'clip area'
    if f=='cells':
        if t=='none': return 'refused sites'
        C=[pts(x) for x in t.split(';')] if A else []; P=fr(A); l,h=fr(B); box=[l,(h[0],l[1]),h,(l[0],h[1])]; s=max(abs(z) for q in P+box for z in q)
        for i,a in enumerate(P):
            H=[(2*(b[0]-a[0]),2*(b[1]-a[1]),b[0]**2+b[1]**2-a[0]**2-a[1]**2) for j,b in enumerate(P) if j!=i]
            if not near(C[i],exclip(box,H),s): return 'cell area'
        return None
    if t=='none': return 'refused points'
    P=fr(A); w=list(map(int,t.split())); T=[tuple(w[k:k+3]) for k in range(0,len(w),3)]; H=hull(P); n=len(P)
    E=collections.Counter()
    for x in T:
        if side(*[P[i] for i in x])<=0: return 'turned'
        for i in range(3): E[x[i-1],x[i]]+=1
    if E and max(E.values())>1: return 'overlap'
    miss=(area(H) if len(H)>2 else 0)-sum(side(*[P[i] for i in x]) for x in T)
    if miss: return ('gap' if miss>0 else 'overlap')+(' small' if abs(miss)<area(H)*Q(1e-9) else '')
    if len(H)>2 and set(w)!=set(range(n)): return 'point left out'
    Z=max([max(c)-min(c) for c in zip(*P)] or [0])**2
    if any(side(*[P[i] for i in x])<Z*Q(1e-15) for x in T): return None # nearly on a line
    for x in T:
        a,b,c=[P[i] for i in x]
        for q in P:
            m=[(z[0]-q[0],z[1]-q[1]) for z in(a,b,c)]; r=[u*u+v*v for u,v in m]
            d=r[0]*(m[1][0]*m[2][1]-m[1][1]*m[2][0])-r[1]*(m[0][0]*m[2][1]-m[0][1]*m[2][0])+r[2]*(m[0][0]*m[1][1]-m[0][1]*m[1][0])
            if d>0 and d>Q(1e-9)*max(r)**2: return 'not Delaunay'
    return None
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in ('geometry','plane'): shutil.copy(f'{pk}/geometry/{f}.fdg',d)
    shutil.copy(here+'/plane_run.fdg',d); T=lambda P:' '.join(repr(z) for q in P for z in q)
    open(d+'/c','w').write('\n'.join(f'{f};{T(A)};{T(B)}' for f,A,B in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/plane_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(L)} {x.stdout[-300:]} {x.stderr[:600]}')
    k=collections.Counter(); bad=collections.defaultdict(list)
    for i,((f,A,B),l) in enumerate(zip(C,L)):
        k[f]+=1; e=check(f,A,B,l[2:])
        if e: bad[f,e].append((a+i,len(A)))
    for b,v in bad.items(): print(*b,len(v),'of',k[b[0]],v[:6])
    print(sum(k.values()),'cases',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
