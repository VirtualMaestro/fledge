#!/usr/bin/env python3
"""cube_model.py FLEDGE PACKAGES FIRST COUNT: the cube of navigation/sphere: cells beside each other share a corner, diagonal steps need both cells
beside them open, then ways, distances and straight walks as in sphere_model.py. Needs numpy. MODE=--interpret for that mode."""
import random,sys,os,subprocess,tempfile,shutil,collections,heapq,math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sphere_model import dij,parse,UNIT,I
here=os.path.dirname(os.path.abspath(__file__))
def case(s):
    r=random.Random(s); f=[1,2,3,4,5,8,12,16,21][s*9//SPAN%9]; n=6*f*f
    p=r.choice([0,.1,.3,.45]); k=r.randrange(3); c=[0 if r.random()<p else 1 if k==0 else r.choice([1,2,3]) if k==1 else r.randrange(1,256) for _ in range(n)]
    L=[l for l in ((r.randrange(n),r.randrange(n),r.choice([1,1000,50000,300000]),r.randrange(2)) for _ in range(r.choice([0,0,1,3]))) if l[0]!=l[1]]
    V=[tuple(r.gauss(0,1)*z for _ in range(3)) for z in [r.choice([1,1e-6,1e9]) for _ in range(20)]]
    return -f,c,L,[r.randrange(n) for _ in range(r.choice([1,1,3]))],[(r.randrange(n),r.randrange(n)) for _ in range(6)],V
class Cube:
    def __init__(m,f,C):
        m.f=f; m.C=C; q=f*f; m.ax=[]
        for s in range(6):
            a=np.zeros(3,int); a[s//2]=1-2*(s%2); d=lambda i,j:np.array([int(round(t)) for t in (lambda w:np.sign(w)*(abs(w)==abs(w).max()))(((C[s*q+j]-C[s*q+i])*(np.arange(3)!=s//2)).astype(float))])
            m.ax.append((a,d(0,f-1),d(0,q-f)) if f>1 else None)
        if f==1: m.ax=[(np.eye(3,dtype=int)[s//2]*(1-2*(s%2)),np.eye(3,dtype=int)[(s//2+1)%3],np.eye(3,dtype=int)[(s//2+2)%3]) for s in range(6)]
        P=collections.defaultdict(list); m.of=[]
        for c in range(6*q):
            s,y,x=c//q,c//f%f,c%f; a,u,v=m.ax[s]; k=[tuple(a*f+u*(2*(x+i)-f)+v*(2*(y+j)-f)) for j in(0,1) for i in(0,1)]; m.of.append(k); [P[z].append(c) for z in k]
        m.N=[{} for _ in range(6*q)]
        for c in range(6*q):
            t=collections.defaultdict(list); [t[v].append(z) for z in m.of[c] for v in P[z] if v!=c]
            for v,z in t.items(): m.N[c][v]=[] if len(z)>1 else [w for w in P[z[0]] if w not in (c,v)]
    def at(m,d): # the cell, and how near it is to another one in parts of a cell
        a=np.abs(d); i=int(a.argmax()); s=2*i+(d[i]<0); b=np.sort(a); e=(b[2]-b[1])/b[2]*m.f; A=m.ax[s]; r=[]
        for u in A[1:]: t=(math.atan2(float(u@d),float(a[i]))*4/math.pi+1)/2*m.f; j=min(m.f-1,max(0,int(t))); r.append(j); e=min(e,abs(t-round(t))) if 0<round(t)<m.f else e
        return s*m.f*m.f+r[1]*m.f+r[0],e
def check(c,out,m):
    f,cost,L,goals,P,V=c; C=m.C; bad=[]; T=lambda k,v:v or bad.append(k); o=collections.defaultdict(list); n=len(C)
    for l in out: a,_,b=l.partition(' '); o[a].append(b)
    D=lambda a,b:math.isqrt(int(((C[a]-C[b])**2).sum())); go=[[] for _ in range(n)]
    for u in range(n):
        if cost[u]: go[u]=[(v,(D(u,v)+1)*cost[v],-1) for v,z in m.N[u].items() if cost[v] and all(cost[w] for w in z)]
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
        ok=cost[a] and cost[b]; d=dij([a],go) if ok else {}; best=d.get(b,I); p,q=parse(o['path'][i]),parse(o['long'][i]); T('path none',(p is None)==(not ok)==(q is None))
        if p:
            w=parse(next(pulls)); T('path',valid(p,a) and p[1]==(best<I) and (not p[1] or p[2][-1]==b and p[0]==best)); T('far_path',valid(q,a) and q[1]==p[1] and (not q[1] or q[2][-1]==b and q[0]>=best)); T('pull',w[0]<=p[0] and w[2][0]==a and w[2][-1]==p[2][-1])
        k,clear,X=o['walk'][i].split('/'); X=list(map(int,X.split())); clear=clear=='true'
        if not ok: T('walk',not X); continue
        T('walk cells',X[0]==a and all(any(w==v and l<0 for w,_,l in go[u]) for u,v in zip(X,X[1:])) and int(k)==sum((D(u,v)+1)*cost[v] for u,v in zip(X,X[1:])) and clear==(X[-1]==b))
        p,q=C[a]/np.linalg.norm(C[a]),C[b]/np.linalg.norm(C[b]); w=math.acos(max(-1,min(1,float(p@q))))
        if a!=b and w<3.05:
            on=collections.Counter(); e=[]
            for t in range(24*m.f*3+1):
                t/=24*m.f*3; z,g=m.at(math.sin((1-t)*w)*p+math.sin(t*w)*q); on[z]+=1; e.append((z,g))
            H=[z for z,g in e if g>.02]
            if clear: T('walk beside the arc',set(z for z in on if sum(1 for y,g in e if y==z and g>.02)>9)<=set(X) and all(u in on or any(u in m.N[z] for z in on) for u in X))
            elif all(cost[u] for u in set(on)|{v for u in on for v in m.N[u]}): bad.append('walk does not arrive')
    for v,x in zip(V,map(int,o['at'][0].split())): z,g=m.at(np.array(v)); T('cell_at',z==x or g<1e-3*m.f)
    return sorted(set(bad))
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); SPAN=max(n,1); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; J=lambda x:' '.join(map(str,x)); K=lambda x:','.join(map(J,x))
    for f in ('navigation','sphere','flock'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/sphere_run.fdg',d); open(d+'/c','w').write('\n'.join(f'{c[0]};{J(c[1])};{K(c[2])};{J(c[3])};{K(c[4])};{K(c[5])}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/sphere_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.split('end\n')[:-1]
    if x.returncode: sys.exit(f'STOPPED at {a+len(O)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list); m=None
    for i,(c,o) in enumerate(zip(C,O)):
        o=o.splitlines(); z=[l.split()[1:] for l in o if l[:2]=='c ']
        if z:
            m=Cube(-c[0],np.array([[int(q) for q in v[:3]] for v in z]))
            for u,v in enumerate(z):
                if sorted(map(int,v[3:]))!=sorted(m.N[u]): bad['neighbours'].append((-c[0],u,sorted(map(int,v[3:])),sorted(m.N[u])))
                if abs(np.linalg.norm(m.C[u])-UNIT)>1.5: bad['center'].append((-c[0],u))
                if m.at(m.C[u].astype(float))[0]!=u: bad['center elsewhere'].append((-c[0],u))
        for e in check(c,o,m): bad[e].append((a+i,-c[0]))
    for b,v in sorted(bad.items()): print(b,len(v),v[:6])
    print(len(O),'cubes',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
