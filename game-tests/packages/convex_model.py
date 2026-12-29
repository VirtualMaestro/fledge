#!/usr/bin/env python3
"""convex_model.py FLEDGE PACKAGES FIRST COUNT: geometry/convex against the hull of all differences (needs numpy, scipy)."""
import random,sys,os,subprocess,tempfile,shutil,collections,math
import numpy as np
from scipy.spatial import ConvexHull
from scipy.optimize import nnls
here=os.path.dirname(os.path.abspath(__file__))
def rot(r):
    q=np.array([r.gauss(0,1) for _ in range(4)]); q/=np.linalg.norm(q); w,x,y,z=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def body(r):
    k=r.randrange(7)
    if k<3: h=[r.choice([.5,1,1,2,r.random()+.1]) for _ in range(3)]; P=np.array([[x*h[0],y*h[1],z*h[2]] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float)
    elif k==3: P=np.array([[r.gauss(0,1) for _ in range(3)] for _ in range(r.choice([4,5,8,20,60]))])
    elif k==4: P=np.array([[r.gauss(0,1) for _ in range(3)] for _ in range(3)])
    elif k==5: n=r.choice([6,12,24]); P=np.array([[math.cos(math.tau*i/n),z,math.sin(math.tau*i/n)] for i in range(n) for z in(-1,1)]) # a cylinder
    else: P=np.array([[r.gauss(0,1) for _ in range(3)] for _ in range(r.choice([1,2]))])
    if r.random()<.45: P=P@rot(r).T
    return P
def case(s):
    r=random.Random(s); A,B=body(r),body(r); k=r.randrange(4)
    if k==0: B=B+np.array([float(r.randrange(-3,4)) for _ in range(3)])
    elif k==1: B=B+np.array([r.uniform(-1,1) for _ in range(3)])*r.choice([1,3,20])
    elif k==2: e=r.randrange(3); B=B.copy(); B[:,e]+=A[:,e].max()-B[:,e].min()-r.choice([0,0,.01,1e-3,-.01,1e-5]) # rests on it
    c=r.choice([1,1,1,100,.01]); A,B=A*c,B*c
    if r.random()<.1: o=np.array([r.uniform(-1e4,1e4) for _ in range(3)]); A,B=A+o,B+o
    return A,B,r.choice([1e-6,1e-6,1e-8,1e-4]),r.choice([64,128])
def tri(a,b,c): # nearest point of a triangle to the origin
    best=None
    n=np.cross(b-a,c-a); nn=n@n
    if nn>0:
        q=n*(a@n)/nn
        if all(np.cross(v-u,q-u)@n>=0 for u,v in((a,b),(b,c),(c,a))): return q
    for u,v in((a,b),(b,c),(c,a)):
        d=v-u; t=min(1,max(0,-(u@d)/(d@d))) if d@d else 0; p=u+d*t
        if best is None or p@p<best@best: best=p
    return best
def truth(A,B): # signed distance: >0 apart, <0 depth; None if the differences are flat
    D=(A[:,None]-B[None]).reshape(-1,3)
    try: H=ConvexHull(D)
    except Exception: return None
    e=H.equations; m=e[:,3].max()
    if m<=0: return m
    return min(np.linalg.norm(tri(*D[t])) for t,q in zip(H.simplices,e) if q[3]>0)
def flat(A,B): # distance by least squares over weights
    D=(A[:,None]-B[None]).reshape(-1,3).T; w=1e3*max(1,abs(D).max()); M=np.vstack([D,np.full(D.shape[1],w)]); x,_=nnls(M,np.array([0,0,0,w]),maxiter=10000); x/=x.sum(); return np.linalg.norm(D@x)
def inside(P,p,t): return sup(P,p)<=t
def sup(P,p):
    D=(P-p); w=1e3*max(1,abs(D).max()); M=np.vstack([D.T,np.full(len(P),w)]); x,_=nnls(M,np.array([0,0,0,w]),maxiter=10000); x/=x.sum(); return np.linalg.norm(D.T@x)
def check(A,B,t,rounds,l):
    bad=[]; s=max(abs(A).max(),abs(B).max(),abs(A-A[0]).max()); eps=3*t+1e-9*s; d=truth(A,B); f=d is None
    if f: d=flat(A,B); eps=max(eps,1e-6*max(1,s))
    w=l.split(';'); apart,tog=d>eps,d<-eps
    def rel(k,x):
        if x=='U': bad.append(k+' unknown')
        elif x=='A' and tog or x=='T' and apart: bad.append(k+' wrong')
    rel('relation',w[0]); g=w[1].split(); rel('distance',g[0]); c=w[2].split(); rel('contact',c[0])
    if len(w)>3: rel('triangles',w[3])
    if g[0]=='A':
        v=list(map(float,g[1:])); a,b=np.array(v[1:4]),np.array(v[4:7])
        if abs(v[0]-max(d,0))>eps: bad.append('distance value')
        if abs(np.linalg.norm(a-b)-v[0])>eps or sup(A,a)>eps+1e-6*s or sup(B,b)>eps+1e-6*s: bad.append('distance points')
    if c[0]=='T' and not f:
        v=list(map(float,c[1:-1])); n=np.array(v[1:4]); 
        if abs(np.linalg.norm(n)-1)>1e-9: bad.append('normal')
        elif abs(v[0]-max(-d,0))>eps: bad.append('depth value')
        elif ((A@n).max()-(B@n).min())>v[0]+eps: bad.append('does not part')
        elif c[-1]=='true':
            a,b=np.array(v[4:7]),np.array(v[7:10])
            if sup(A,a)>eps+1e-6*s or sup(B,b)>eps+1e-6*s or np.linalg.norm(a-b-n*v[0])>eps+1e-6*s: bad.append('contact points')
    return bad
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in ('convex','space'): shutil.copy(f'{pk}/geometry/{f}.fdg',d)
    shutil.copy(here+'/convex_run.fdg',d); T=lambda P:' '.join(repr(float(z)) for z in P.ravel())
    open(d+'/c','w').write('\n'.join(f'{t} {q};{T(A)};{T(B)}' for A,B,t,q in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/convex_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(L)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,L)):
        for e in check(*c,l[2:]): bad[e].append((a+i,len(c[0]),len(c[1])))
    for b,v in sorted(bad.items()): print(b,len(v),v[:6])
    print(len(L),'pairs',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
