#!/usr/bin/env python3
"""mesh_model.py FLEDGE PACKAGES FIRST COUNT: geometry/mesh: both parts of a cut and all shards are closed, lie where they
should and have the volume of the body (needs numpy)."""
import random,sys,os,subprocess,tempfile,shutil,collections,math
import numpy as np
here=os.path.dirname(os.path.abspath(__file__))
def grid(f,n): # surface of a set of cells of 1
    P={};T=[]
    def pt(p): return P.setdefault(p,len(P))
    for c in f:
        for e in range(3):
            for s in(0,1):
                q=list(c); q[e]+=2*s-1
                if tuple(q) in f: continue
                u,v=(e+1)%3,(e+2)%3; k=[]
                for a,b in((0,0),(1,0),(1,1),(0,1)): z=list(c); z[e]+=s; z[u]+=a; z[v]+=b; k.append(pt(tuple(z)))
                if not s: k=k[::-1]
                T+=[(k[0],k[1],k[2]),(k[0],k[2],k[3])]
    return np.array(list(P),float),T
def ring(n,m,R,r): # a torus
    P=[((R+r*math.cos(math.tau*j/m))*math.cos(math.tau*i/n),(R+r*math.cos(math.tau*j/m))*math.sin(math.tau*i/n),r*math.sin(math.tau*j/m)) for i in range(n) for j in range(m)]
    T=[]
    for i in range(n):
        for j in range(m): a,b,c,d=i*m+j,(i+1)%n*m+j,(i+1)%n*m+(j+1)%m,i*m+(j+1)%m; T+=[(a,b,c),(a,c,d)]
    return np.array(P),T
def ball(n,m):
    P=[(0,0,1.)]+[(math.sin(math.pi*i/m)*math.cos(math.tau*j/n),math.sin(math.pi*i/m)*math.sin(math.tau*j/n),math.cos(math.pi*i/m)) for i in range(1,m) for j in range(n)]+[(0,0,-1.)]; e=len(P)-1; g=lambda i,j:1+(i-1)*n+j%n
    T=[(0,g(1,j),g(1,j+1)) for j in range(n)]+[(e,g(m-1,j+1),g(m-1,j)) for j in range(n)]
    for i in range(1,m-1):
        for j in range(n): T+=[(g(i,j),g(i+1,j),g(i+1,j+1)),(g(i,j),g(i+1,j+1),g(i,j+1))]
    return np.array(P),T
def manifold(f): # no two cells that only share an edge or a corner
    for (x,y,z) in f:
        for d in ((1,1,0),(1,-1,0),(1,0,1),(1,0,-1),(0,1,1),(0,1,-1)):
            q=(x+d[0],y+d[1],z+d[2])
            if q in f:
                i=[k for k in range(3) if d[k]]; a=[x,y,z]; b=[x,y,z]; a[i[0]]+=d[i[0]]; b[i[1]]+=d[i[1]]
                if tuple(a) not in f and tuple(b) not in f: return False
    return True
def cells(r):
    while True:
        f={(0,0,0)}; n=r.randrange(1,14)
        while len(f)<n: q=list(r.choice(sorted(f))); q[r.randrange(3)]+=r.choice([-1,1]); f.add(tuple(q))
        if manifold(f): return f
def body(r):
    k=r.randrange(6)
    if k==0: P,T=grid({(0,0,0)},1); P=P*[r.choice([1,2,.1,5]) for _ in range(3)]
    elif k<3: P,T=grid(cells(r),1)
    elif k==3: P,T=ring(r.choice([5,8,16]),r.choice([4,6,8]),2.,.7)
    elif k==4: P,T=ball(r.choice([5,8,16]),r.choice([3,6,9]))
    else: P,T=grid(cells(r),1); P=P+np.array([[r.uniform(-.15,.15) for _ in range(3)] for _ in P])
    if r.random()<.4: q=np.linalg.qr(np.array([[r.gauss(0,1) for _ in range(3)] for _ in range(3)]))[0]; q=q if np.linalg.det(q)>0 else -q; P=P@q.T
    if r.random()<.3: P=P*r.choice([.1,10,100])
    if r.random()<.2: P=P+[r.uniform(-1e3,1e3) for _ in range(3)]
    if r.random()<.3: P=np.array([P[i] for t in T for i in t]); T=[(3*i,3*i+1,3*i+2) for i in range(len(T))] # each triangle its own points
    return P,T
def case(s):
    r=random.Random(s); P,T=body(r); lo,hi=P.min(0),P.max(0); z=hi-lo; k=r.choice(['cut','cut','cut','shatter','mass','parts']); w=[]
    if k=='cut':
        q=P[r.randrange(len(P))] if r.random()<.5 else lo+z*[r.random() for _ in range(3)]; e=[0.,0.,0.]; e[r.randrange(3)]=r.choice([1.,-1.,3.])
        if r.random()<.3: a=T[r.randrange(len(T))]; e=np.cross(P[a[1]]-P[a[0]],P[a[2]]-P[a[0]]); q=P[a[0]]*1.; # in the plane of a triangle
        elif r.random()<.5: e=[r.gauss(0,1) for _ in range(3)]
        elif r.random()<.2: a=T[r.randrange(len(T))]; q=P[a[0]]; e=np.cross(P[a[1]]-P[a[0]],[r.gauss(0,1) for _ in range(3)]) # through an edge
        if np.dot(e,e)<1e-10: e=[1.,0.,0.]
        w=[*q,*e]
    if k=='shatter': w=[c for _ in range(r.choice([1,2,3,8,20])) for c in lo+z*[r.random() for _ in range(3)]] if r.random()<.7 else [c for x in range(2) for y in range(2) for c in lo+z*[(x+.5)/2,(y+.5)/2,.5]]
    return k,P,T,[float(x) for x in w]
def vol(P,T): 
    if not len(T): return 0.
    P=P-P.mean(0); A=P[np.array(T)]; return float(np.einsum('ij,ij->',A[:,0],np.cross(A[:,1],A[:,2]))/6)
def area(P,T): A=P[np.array(T)]; return float(np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1).sum()/2) if len(T) else 0.
def parse(t):
    p,c,m,v,f=t.split('|'); P=np.array(list(map(float,p.split()))).reshape(-1,3); T=np.array(list(map(int,c.split()))).reshape(-1,3); return P,T,list(map(int,m.split())),np.array(list(map(float,v.split()))).reshape(-1,3),f
def sound(M,size):
    P,T,m,v,f=M
    if not len(T): return None
    o,c,_=map(int,f.split())
    if o: return 'open'
    if c: return 'crowded'
    if len(P) and abs(v-P*[1,1,2]-[0,0,1]).max()>5e-5+1e-6*size: return "values" # points nearer than 0.00001 count as one
def check(k,P,T,w,t):
    z=np.ptp(P,0).max(); V,A=vol(P,T),area(P,T); eps=1e-4*A+1e-9*abs(V)+1e-12; far=abs(P).max()
    if t=='none': return 'refused'
    if k=='mass':
        v=list(map(float,t.split())); c=P.mean(0); X=(P-c)[np.array(T)]; d=np.einsum('ij,ij->i',X[:,0],np.cross(X[:,1],X[:,2])); cen=(X.sum(1)*d[:,None]).sum(0)/(4*d.sum())
        X=X-cen; d=np.einsum('ij,ij->i',X[:,0],np.cross(X[:,1],X[:,2])); S=X.sum(1); C=np.einsum('i,ija,ijb->ab',d,X,X)+np.einsum('i,ia,ib->ab',d,S,S); C/=120
        I=np.trace(C)*np.eye(3)-C; W=[V,A,*(cen+c),I[0,0],I[1,1],I[2,2],I[0,1],I[0,2],I[1,2]]; q=[z**3,z*z,far,far,far]+[z**5]*6
        return 'mass' if any(abs(a-b)>1e-9*x for a,b,x in zip(v,W,q)) else None
    M=[parse(x.split('|',1)[1] if k=='shatter' else x) for x in t.split(';')] if t else []
    for m in M:
        e=sound(m,far)
        if e: return k+' '+e
    if abs(sum(vol(m[0],m[1]) for m in M)-V)>eps: return k+' volume'
    near=2e-5+1e-9*far
    if k=='cut':
        n=np.array(w[3:]); n/=np.linalg.norm(n); q=np.array(w[:3])
        for m,s in zip(M,(1,-1)):
            if len(m[1]) and ((m[0][np.unique(m[1])]-q)@n*s).min()<-near: return 'cut side'
            c=m[1][np.array(m[2])==7] if len(m[1]) else []
            if len(c) and abs((m[0][np.unique(c)]-q)@n).max()>near: return 'cut lid'
        if min(vol(M[0][0],M[0][1]),vol(M[1][0],M[1][1]))<-eps: return 'cut turned'
        a=[area(m[0],m[1][np.array(m[2])==7]) if len(m[1]) else 0 for m in M]
        if abs(a[0]-a[1])>eps*10/max(z,1e-3) and abs(a[0]-a[1])>1e-3*z*z: return 'cut lids differ'
    if k=='shatter':
        S=np.array(w).reshape(-1,3); I=[int(x.split('|',1)[0]) for x in t.split(';')]
        for i,m in zip(I,M):
            p=m[0]; d=np.linalg.norm(p[:,None]-S[None],axis=2)
            if (d[:,i]-d.min(1)).max()>near*3: return 'shard side'
            if vol(m[0],m[1])<-eps: return 'shard turned'
    return None
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in ('mesh','space','geometry'): shutil.copy(f'{pk}/geometry/{f}.fdg',d)
    shutil.copy(here+'/mesh_run.fdg',d)
    open(d+'/c','w').write('\n'.join(f'{k};{" ".join(repr(float(x)) for x in P.ravel())};{" ".join(str(i) for t in T for i in t)};{" ".join(map(repr,w))}' for k,P,T,w in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/mesh_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(L)} {x.stdout[-300:]} {x.stderr[:600]}')
    k=collections.Counter(); bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,L)):
        k[c[0]]+=1; e=check(*c,l[2:])
        if e: bad[e].append((a+i,len(c[2])))
    for b,v in sorted(bad.items()): print(b,len(v),'of',k[b.split()[0]],v[:6])
    print(len(L),'bodies',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
