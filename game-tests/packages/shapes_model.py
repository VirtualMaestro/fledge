#!/usr/bin/env python3
"""shapes_model.py FLEDGE PACKAGES FIRST COUNT: geometry/ball, fit, distance and parts: the smallest ball by trying all sets of up to four points,
what must lie inside does, distances against all triangles, the side against the angles in space, convex parts against the
cubes they come from. Needs numpy. MODE=--interpret for that mode."""
import random,sys,os,subprocess,tempfile,shutil,collections,math,itertools
import numpy as np
from fractions import Fraction as Q
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mesh_model as MM
here=os.path.dirname(os.path.abspath(__file__))
def points(r):
    n=r.choice([1,2,3,4,5,8,12]); t=r.randrange(8); u=r.choice([1,1,1e-3,1e3,1e6]); o=[r.choice([0,0,r.uniform(-1,1)*1e3]) for _ in range(3)]
    if t==0: P=[[r.randrange(3) for _ in range(3)] for _ in range(n)]
    elif t==1: a=[r.gauss(0,1) for _ in range(3)]; P=[[x*h for x in a] for h in (r.random() for _ in range(n))]
    elif t==2: P=[[r.random(),r.random(),0] for _ in range(n)]
    elif t==3: P=[]; [P.append((v/np.linalg.norm(v)).tolist()) for v in (np.array([r.gauss(0,1) for _ in range(3)]) for _ in range(n))]
    elif t==4: a=[r.gauss(0,1) for _ in range(3)]; P=[[x*h+r.uniform(-1,1)*10**-r.randrange(3,14) for x in a] for h in (r.random() for _ in range(n))] # nearly on a line
    elif t==5: P=[[x,y,z] for x in (0,1) for y in (0,1) for z in (0,1)]
    else: P=[[r.gauss(0,1) for _ in range(3)] for _ in range(n)]
    return [[x*u+c for x,c in zip(p,o)] for p in P]
def case(s):
    r=random.Random(s); k=r.choice(['ball','ball','fit','distance','distance','parts'])
    if k=='ball': return k,points(r),[points(r)[0]+[r.choice([0,r.random()*10**r.randrange(-3,3)])] for _ in range(r.randrange(6))],[]
    if k=='fit':
        P=points(r); q=np.linalg.qr(np.array([[r.gauss(0,1) for _ in range(3)] for _ in range(3)]))[0]
        if r.random()<.5: h=[r.choice([.1,1,5]) for _ in range(3)]; P=(np.array([[x*h[0],y*h[1],z*h[2]] for x in(-1,1) for y in(-1,1) for z in(-1,1)]+[[r.uniform(-1,1)*h[i] for i in range(3)] for _ in range(r.randrange(20))])@q.T).tolist()
        return k,P,[],[]
    if k=='distance':
        P,T=MM.body(r); lo,hi=P.min(0),P.max(0); z=hi-lo; C=[]
        for _ in range(12):
            q=r.random()
            if q<.6: C.append((lo+z*[r.uniform(-.5,1.5) for _ in range(3)]).tolist())
            elif q<.8: C.append(P[r.randrange(len(P))].tolist())
            elif q<.9: t=T[r.randrange(len(T))]; C.append(((P[t[0]]+P[t[1]])/2).tolist())
            else: a=P[r.randrange(len(P))]; C.append([float(x)+r.choice([0,1,-1])*float(z.max()) for x in a]) # seen along edges
        C[0]=(lo-z*.13).tolist(); return k,P.tolist(),[list(t) for t in T],C+[[float(z.max())/r.choice([3,4,8])]]
    f=MM.cells(r) if r.random()<.6 else {(x,y,z) for x in range(6) for y in range(6) for z in range(6) if MM_ok(r,x,y,z)}
    while not MM.manifold(f): f=MM.cells(r)
    m=[min(c[i] for c in f) for i in range(3)]; f={tuple(c[i]-m[i]+1 for i in range(3)) for c in f}; e=r.choice([1,1,2,3]); f={(x*e+a,y*e+b,z*e+c) for x,y,z in f for a in range(e) for b in range(e) for c in range(e)}; P,T=MM.grid(f,1); N=[max(c[i] for c in f)+r.choice([1,2]) for i in range(3)]; return k,P.tolist(),[list(t) for t in T],[N+[r.choice([0,2,4,20]),r.choice([1,2,5,16,64]),r.choice([0,3,8]),r.choice([1,3,8])]]
def MM_ok(r,x,y,z): return x in(0,5) or z==0
def least(P): # the smallest ball by all sets of up to 4 points
    P=np.unique(np.array(P,float),axis=0); o=P.mean(0); X=P-o; z=np.abs(X).max() or 1.; X=X/z; best=None
    for n in range(1,5):
        for S in itertools.combinations(range(len(X)),n):
            a=X[S[0]]; A=X[list(S[1:])]-a
            if n==1: c=a
            else:
                G=A@A.T; b=(A*A).sum(1)/2
                try: w=np.linalg.solve(G,b)
                except np.linalg.LinAlgError: continue
                c=a+w@A
            R=np.linalg.norm(X-c,axis=1); q=R.max()
            if best is None or q<best: best=q
    return best*z
def tri(p,a,b,c):
    ab,ac,ap=b-a,c-a,p-a; n=np.cross(ab,ac); nn=n@n; best=min(seg(p,a,b),seg(p,b,c),seg(p,c,a))
    if nn>0:
        w=np.cross(ab,ap)@n/nn; v=np.cross(ap,ac)@n/nn
        if v>=0 and w>=0 and v+w<=1: best=min(best,abs(ap@n)/math.sqrt(nn))
    return best
def seg(p,a,b):
    d=b-a; q=d@d; t=min(1,max(0,(p-a)@d/q)) if q else 0; return float(np.linalg.norm(p-a-d*t))
def wind(p,A):
    A=A-p; l=np.linalg.norm(A,axis=2); d=np.einsum('ij,ij->i',A[:,0],np.cross(A[:,1],A[:,2])); e=l[:,0]*l[:,1]*l[:,2]+np.einsum('ij,ij->i',A[:,0],A[:,1])*l[:,2]+np.einsum('ij,ij->i',A[:,1],A[:,2])*l[:,0]+np.einsum('ij,ij->i',A[:,0],A[:,2])*l[:,1]
    return float(np.arctan2(d,e).sum()/(2*math.pi))
def check(k,A,B,C,l):
    G=l.split(';'); f=lambda s:list(map(float,s.split()))
    far=max([abs(x) for p in A for x in p]+[1e-300])
    if k=='ball':
        s=f(G[0]); q=f(G[1]); R=least(A)
        for n,b in (('smallest',s),('quick',q)):
            if any((p[0]-b[0])**2+(p[1]-b[1])**2+(p[2]-b[2])**2>b[3]*b[3] for p in A): return 'ball '+n+' does not hold a point'
        if s[3]>R*(1+1e-6)+far*1e-13: return 'ball smallest is larger %.2g'%(s[3]/R-1 if R else s[3])
        if q[3]>R*1.4+far*1e-13: return 'ball quick is much larger'
        if B:
            b=f(G[2])
            if any(math.sqrt(sum((x-y)**2 for x,y in zip(p[:3],b)))+p[3]>b[3]*(1+4e-16) for p in B): return 'ball around'
            for p,n in zip(B,G[3:]):
                n=f(n)
                if any(np.float32(x)!=x for x in n): return 'ball narrow is not f32'
                D=[Q(x)-Q(y) for x,y in zip(p[:3],n)]; e=Q(n[3])-Q(p[3])
                if e<0 or sum(d*d for d in D)>e*e: return 'ball narrow does not hold'
                if n[3]>(p[3]+math.sqrt(sum(float(d)**2 for d in D)))*(1+3e-7): return 'ball narrow is large'
        elif G[2]!='none': return 'ball around none'
        return None
    if k=='fit':
        t=np.array(f(G[0])).reshape(5,3); c,M,h=t[0],t[1:4],t[4]; P=np.array(A); z=np.ptp(P,0)
        if abs(M@M.T-np.eye(3)).max()>1e-14: return 'fit axes'
        if (abs((P-c)@M.T)-h).max()>0: return 'fit does not hold a point'
        if np.prod(h)>np.prod(z/2+far*4e-15)*(1+1e-9)+1e-300: return 'fit is larger than the plain box'
        return None
    if k=='distance':
        P=np.array(A); T=P[np.array(B)]; z=np.ptp(P,0).max(); S=C[-1][0]; eps=1e-12*z+4e-13*far; out=[]
        Y=C[:-1]+[[C[0][0]+i*S,C[0][1]+j*S,C[0][2]+m*S] for m in range(6) for j in range(4) for i in range(5)]
        if G[-1]=='none': return 'distance grid none'
        g=G[:-1]+G[-1].split()
        if len(g)!=len(Y): return 'distance number'
        for i,(y,d) in enumerate(zip(Y,g)):
            if d=='none': return 'distance none'
            d=float(d); y=np.array(y); w=min(tri(y,*t) for t in T); grid=i>=len(C)-1; e=eps+(2e-7*abs(w) if grid else 0)
            if abs(abs(d)-w)>e: return 'distance '+('grid ' if grid else '')+'value'
            if w>1e-9*z+eps and (d<0)!=(abs(wind(y,T))>.5): return 'distance '+('grid ' if grid else '')+'side'
        return None
    f_=set(); x,y,z=C[0][:3]; vol=lambda P:0
    for i,c in enumerate(G[0]):
        if c=='1': f_.add((i%x,i//x%y,i//x//y))
    P,T=MM.grid(f_,1) if f_ else (np.zeros((0,3)),[])
    if sorted(map(tuple,P.tolist()))!=sorted(map(tuple,A)): return 'parts cubes'
    tot=0; H=[]
    if len(G)-1>C[0][4]: return 'parts too many'
    for g in G[1:]:
        a,b,c=g.split('|'); n,h=a.split(); tot+=int(n); K=np.array(f(b)).reshape(-1,3); N=np.array(list(map(int,c.split()))).reshape(-1,3); H.append((K,N)); v=MM.vol(K,N)
        if abs(v-int(n)-float(h)*len(f_))>1e-6: return 'parts hollow'
        A3=K[N]; nn=np.cross(A3[:,1]-A3[:,0],A3[:,2]-A3[:,0])
        if (np.einsum('ij,kj->ik',nn,K)-np.einsum('ij,ij->i',nn,A3[:,0])[:,None]).max()>1e-9: return 'parts not convex'
    if tot!=len(f_): return 'parts lose cubes'
    for c in f_:
        q=np.array(c)+.5
        if not any((np.einsum('ij,j->i',np.cross(K[N][:,1]-K[N][:,0],K[N][:,2]-K[N][:,0]),q)<=np.einsum('ij,ij->i',np.cross(K[N][:,1]-K[N][:,0],K[N][:,2]-K[N][:,0]),K[N][:,0])).all() for K,N in H): return 'parts leave a cube out'
    return None
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in ('ball','fit','distance','parts','hull','space'): shutil.copy(f'{pk}/geometry/{f}.fdg',d)
    shutil.copy(here+'/shapes_run.fdg',d); T=lambda P:' '.join(repr(float(x)) for p in P for x in p); I=lambda P:' '.join(repr(x) for p in P for x in p)
    open(d+'/c','w').write('\n'.join(f'{c[0]};{T(c[1])};{I(c[2])};{I(c[3])}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/shapes_run.fdg',d+'/c'],capture_output=True,text=True); G=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(G)} {x.stdout[-300:]} {x.stderr[:600]}')
    k=collections.Counter(); bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,G)):
        k[c[0]]+=1; e=check(*c,l[2:])
        if e: bad[e].append((a+i,len(c[1])))
    for b,v in sorted(bad.items()): print(b,len(v),'of',k[b.split()[0]],v[:6])
    print(len(G),'cases',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
