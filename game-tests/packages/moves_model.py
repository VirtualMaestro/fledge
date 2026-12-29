#!/usr/bin/env python3
"""moves_model.py FLEDGE PACKAGES FIRST COUNT: boxes that move (cells.swept, motion), voxels and bricks with rays, and
distances to a closed mesh (geometry/distance), against plain search with fractions."""
import math,os,random,shutil,struct,subprocess,sys,tempfile
from fractions import Fraction as Q
LONGEST=int(next(l for l in open(sys.argv[2]+"/spatial/motion.fdg") if l.startswith("const LONGEST")).split("=")[1].split()[0]) if len(sys.argv)>2 else 1
here=os.path.dirname(os.path.abspath(__file__)); L=2**62
f32=lambda x: struct.unpack('f',struct.pack('f',x))[0]
over=lambda a,b: all(a[i]<=b[i+3] and b[i]<=a[i+3] for i in range(3))
def slab(o,d,lo,hi,t0,t1):
    """the part of o+t*d, t0<=t<=t1, in a closed box, or None"""
    for i in range(3):
        if d[i]==0:
            if not lo[i]<=o[i]<=hi[i]: return None
            continue
        a,b=(lo[i]-o[i])/Q(d[i]),(hi[i]-o[i])/Q(d[i]); t0=max(t0,min(a,b)); t1=min(t1,max(a,b))
    return (t0,t1) if t0<=t1 else None
def world(seed):
    r=random.Random(seed); out=[]; ask=[]   # ask: a function that checks the words of an answer
    def q(line,check): out.append(line); ask.append((line,check))
    S=r.choice([8,30,200,10**6,L//8]); kind=seed%5
    co=lambda: r.randrange(-S,S+1)
    def box():
        p=[co() for _ in range(3)]; e=max(1,S//r.choice([4,10,30])); return p+[min(L,x+r.randrange(e+1)) for x in p]
    J=lambda *a: ' '.join(str(y) for x in a for y in (x if isinstance(x,(list,tuple)) else [x]))
    if kind==0:
        I={}; out.append(f'cells {r.choice([1,3,10,max(1,S//10),max(1,S//3)])}')
        for _ in range(r.choice([5,60,400,1500])): i=r.randrange(5000); I[i]=box(); out.append(J('put',i,I[i]))
        for _ in range(40):
            a,b=[co() for _ in range(3)],[co() for _ in range(3)]; h=[r.randrange(max(1,S//r.choice([5,20,100]))+1) for _ in range(3)]
            if r.random()<.2: b[r.randrange(3)]=a[0]
            def check(w,a=a,b=b,h=h):
                got=list(map(int,w)); way=[min(x,y)-z for x,y,z in zip(a,b,h)]+[max(x,y)+z for x,y,z in zip(a,b,h)]
                if got!=sorted(set(got)): return 'order'
                for i in got:
                    if not over(I[i],way): return f'{i} is not near the way'
                for i,x in I.items():
                    if slab(a,[y-z for y,z in zip(b,a)],[x[k]-h[k] for k in range(3)],[x[k+3]+h[k] for k in range(3)],Q(0),Q(1)) and i not in got: return f'{i} {x} is missing'
            q(J('swept',a,b,h),check)
    if kind==1:
        M={}; out.append('movers')
        for _ in range(r.choice([0,1,5,40,200])): i=r.choice([r.randrange(9999),r.randrange(-2**63,2**63)]); M[i]=(box(),box() if r.random()<.8 else None)
        for i,(a,b) in M.items(): M[i]=(a,b or a); out.append(J('mover',i,a,b or a))
        out.append('motion')
        when=lambda m,t: [x+(y-x)*t for x,y in zip(*m)]
        for _ in range(30):
            b=box(); w=r.choice([1,2,7,1000,2**20-1,LONGEST]); p=r.randint(0,w); t=Q(p,w)
            q(J('at',p,w,b),lambda g,b=b,t=t: None if list(map(int,g))==(e:=sorted(i for i,m in M.items() if over(when(m,t),b))) else f'want {e}')
            def ever(m,b):
                lo,hi=Q(0),Q(1)
                for k in range(3): # low(t)<=b.high and high(t)>=b.low
                    for x,y in ((b[k+3]-m[0][k],m[1][k]-m[0][k]),(m[0][k+3]-b[k],-(m[1][k+3]-m[0][k+3]))): # x-y*t>=0
                        if y==0:
                            if x<0: return False
                        elif y>0: hi=min(hi,Q(x,y))
                        else: lo=max(lo,Q(x,y))
                return lo<=hi
            q(J('during',b),lambda g,b=b: None if list(map(int,g))==(e:=sorted(i for i,m in M.items() if ever(m,b))) else f'want {e}')
            ask.append(('near',lambda g,b=b: None if set(i for i,m in M.items() if ever(m,b))<=set(map(int,g)) else 'near misses some'))
            o=[co() for _ in range(3)]; d=[r.choice([0,1,-1,r.randrange(-9,10)]) for _ in range(3)]
            def ray(g,o=o,d=d,t=t):
                h={}
                for i,m in M.items():
                    x=when(m,t); s=slab(o,d,x[:3],x[3:],Q(0),Q(10)**30)
                    if s: h[i]=s[0]
                if g[0]=='none': return 'want one of '+str(sorted((float(v),i) for i,v in h.items())[:3]) if h and S<2**40 else None
                if S>2**40: return None
                i=int(g[0]); best=min(h.values()) if h else None; near=1e-9*S
                if i not in h: return 'does not meet it' if min(((abs(float(v)),k) for k,v in h.items()),default=0) is not None and not slab(o,d,[y-Q(near) for y in when(M[i],t)[:3]],[y+Q(near) for y in when(M[i],t)[3:]],Q(0),Q(10)**30) else None
                if abs(float(h[i]-best))>near or abs(float(g[1])-float(best))>near*(1+abs(float(best))): return f'want {float(best)}'
            if any(d): q(J('mray',p,w,o,d,0,1e300),ray)
    if kind==2:
        n=r.randrange(1,6); s=2**n; V={}; vs=[]
        for _ in range(r.choice([0,1,5,40,400])): p=tuple(r.randrange(s) for _ in range(3)); v=r.randrange(-9,99); V.setdefault(p,v); vs+=[*p,v]
        z=lambda p: sum(((p[a]>>b)&1)<<(3*b+a) for a in range(3) for b in range(n))
        q(J('voxels',n,vs),lambda g: None if g[1:]==[f'{p[0]},{p[1]},{p[2]},{V[p]}' for p in sorted(V,key=z)] and int(g[0])==len(V) else 'other voxels')
        for _ in range(40):
            p=tuple(r.randrange(-1,s+1) for _ in range(3))
            def val(g,p=p):
                if p in V: return None if g==[str(V[p])] else f'want {V[p]}'
                if g[0]!='none': return 'want none'
                if not all(0<=x<s for x in p): return None
                k=-1-int(g[1]); return None if 0<=k<=n and not any(all(x>>k==y>>k for x,y in zip(p,u)) for u in V) else f'not empty around: {k}'
            q(J('voxel',p),val)
            ow=r.choice([lambda: r.uniform(-s,2*s),lambda: float(r.randrange(-1,s+2)),lambda: r.randrange(0,2*s+1)/2]); o=[f32(ow()) for _ in range(3)]; d=[f32(r.choice([0.0,1.0,-1.0,r.uniform(-1,1),r.uniform(-1,1)])) for _ in range(3)]
            if not any(d): continue
            a=f32(r.choice([0.0,0.0,r.uniform(0,s)])); b=f32(r.choice([3e38,r.uniform(0,3*s)])); e=Q(1,2000)
            def vray(g,o=o,d=d,a=a,b=b):
                O=list(map(Q,o)); D=list(map(Q,d)); big=max(abs(x) for x in d); inner={}
                for u in V: # through its inside for sure
                    h=slab(O,D,[x+e for x in u],[x+1-e for x in u],Q(a),Q(b))
                    if h and h[1]-h[0]>e: inner[u]=h[0]
                if g[0]=='none': return f'want {min(inner.items(),key=lambda x:x[1])[0]}' if inner else None
                u=tuple(map(int,g[:3])); h=slab(O,D,[x-e for x in u],[x+1+e for x in u],Q(a)-e,Q(b)+e)
                if V.get(u)!=int(g[3]): return 'wrong value'
                if not h: return 'the ray misses it'
                if inner and min(inner.values())<h[0]-e/Q(big)*4: return f'an earlier one: {min(inner.items(),key=lambda x:x[1])[0]}'
                at=float(g[4]); near=slab(O,D,u,[x+1 for x in u],Q(a),Q(b))
                if near and near[1]-near[0]>e and abs(at-float(near[0]))>0.002/big*(1+0): return f'at {float(near[0])}'
            q(J('vray',o,d,a,b),vray)
    if kind==3:
        out.append('bricks'); V={}; s=r.choice([5,20,100,2000]); base=[r.choice([0,0,-8388608+s,8388607-s,r.randrange(-10**6,10**6)]) for _ in range(3)]
        cell=lambda: tuple(x+r.randrange(-s,s+1) for x in base); ok=lambda c: all(-8388608<=x<8388608 for x in c)
        yes=lambda b: 'true' if b else 'false'
        def same(e): return lambda g: None if g==e.split() else f'want {e}'
        for _ in range(r.choice([10,100,300])):
            k=r.randrange(12); c=r.choice(list(V)) if V and r.random()<.4 else cell()
            if k<6:
                v=r.randrange(1000)
                if ok(c): V[c]=v
                q(J('set',c,v),same(f'{yes(ok(c))} {len(V)}'))
            elif k==6: h=c in V; V.pop(c,None); q(J('erase',c),same(f'{yes(h)} {len(V)}'))
            elif k==7: q(J('value',c),same(f'{V.get(c,-1)} {yes(c in V)}'))
            elif k==8:
                a,b=cell(),cell(); lo,hi=tuple(map(min,a,b)),tuple(map(max,a,b)); ins=[x for x in V if all(l<=y<=h for l,y,h in zip(lo,x,hi))]
                ins.sort(key=lambda x:(x[0]>>3,x[1]>>3,x[2]>>3,x[2],x[1],x[0])); q(J('inside',lo,hi),same(f'{len(ins)} '+' '.join(f'{x[0]},{x[1]},{x[2]},{V[x]}' for x in ins)))
            else:
                o=[r.choice([x+r.uniform(-s,s),float(x+r.randrange(-s,s+1))]) for x in base]; d=[r.choice([0.0,1.0,-1.0,r.uniform(-1,1),r.uniform(-1,1)]) for _ in range(3)]; b=r.choice([1.0,s*1.0,s*3.0])
                if V and r.random()<.5: u=r.choice(list(V)); d=[x+r.random()-y for x,y in zip(u,o)]; b=r.choice([1.0,0.5,2.0])
                if not any(d) or not all(-8388608<=x<8388608 for x in o): continue
                def bray(g,o=o,d=d,b=b):
                    W=dict(V_)
                    if g[0]!='done': return 'did not end'
                    O=list(map(Q,o)); D=list(map(Q,d)); big=float(max(abs(x) for x in d)); e=Q(1,10**6); last=0.0; seen=set()
                    for x in g[1:]:
                        *u,v,n,f=x.split(','); u=tuple(map(int,u)); n,f=float(n),float(f); seen.add(u)
                        if W.get(u)!=int(v): return f'wrong value of {u}'
                        if n<last-1e-9 or f<n: return f'order at {u}'
                        last=n; h=slab(O,D,[y-e for y in u],[y+1+e for y in u],Q(0),Q(b))
                        if not h: return f'the ray misses {u}'
                        h=slab(O,D,u,[y+1 for y in u],Q(0),Q(b))
                        if h and (abs(float(h[0])-n)>1e-6/big+1e-9 or abs(float(h[1])-f)>1e-6/big+1e-9): return f'{u} from {float(h[0])} to {float(h[1])}'
                    for u in W:
                        h=slab(O,D,[y+e for y in u],[y+1-e for y in u],Q(0),Q(b))
                        if h and h[1]-h[0]>0 and u not in seen: return f'{u} is missing'
                    if len(seen)!=len(g)-1: return 'one comes twice'
                V_=dict(V); bray.__defaults__=(o,d,b); q(J('bray',o,d,0.0,b),(lambda V_: (lambda g,o=o,d=d,b=b: check_bray(g,o,d,b,V_)))(V_))
    if kind==4: mesh(r,out,q)
    return out,ask,S
def mesh(r,out,q):
    import numpy as np
    P=[]; T=[]
    def body(c,size,shape,turn):
        n=len(P)
        if shape=='box':
            w=[size*r.choice([1,1,0.1,r.uniform(.2,2)]) for _ in range(3)]; P.extend([c[0]+w[0]*(i&1),c[1]+w[1]*(i>>1&1),c[2]+w[2]*(i>>2)] for i in range(8))
            F=[(0,2,3),(0,3,1),(4,5,7),(4,7,6),(0,1,5),(0,5,4),(2,6,7),(2,7,3),(0,4,6),(0,6,2),(1,3,7),(1,7,5)]
        else: # a star body: an octahedron cut finer, each point at a way of its own
            V=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]; F=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]; at={}
            def mid(a,b):
                k=(min(a,b),max(a,b))
                if k not in at: m=[(x+y)/2 for x,y in zip(V[a],V[b])]; l=math.sqrt(sum(x*x for x in m)); V.append(tuple(x/l for x in m)); at[k]=len(V)-1
                return at[k]
            for _ in range(r.choice([0,1,2,3])): F=[t for a,b,c_ in F for x,y,z in [(mid(a,b),mid(b,c_),mid(c_,a))] for t in ((a,x,z),(x,b,y),(z,y,c_),(x,y,z))]
            wild=r.choice([0,0.2,0.6]); P.extend([c[i]+size*x*k for i,x in enumerate(v)] for v in V for k in [1-wild*r.random()])
        T.extend(tuple(n+i for i in (f if not turn else (f[0],f[2],f[1]))) for f in F)
    size=r.choice([1.0,1.0,1e-3,1e4]); shift=r.choice([0,0,100*size])
    for k in range(r.choice([1,1,3])): body([shift+k*5*size,0.0,0.0],size,r.choice(['box','star','star']),False)
    if r.random()<.3: body([shift+4.4*size*0,0,0],size*0.05,'star',True) # a hole, if it is in the first body
    p=np.array(P,dtype=float); t=np.array(T); A,B,C=p[t[:,0]],p[t[:,1]],p[t[:,2]]
    def dist(x):
        ab,ac,ap=B-A,C-A,x-A; best=np.full(len(A),np.inf); N=np.cross(ab,ac); nn=(N*N).sum(1)
        for a,b in ((A,B),(B,C),(C,A)):
            e=b-a; k=np.clip(((x-a)*e).sum(1)/np.maximum((e*e).sum(1),1e-300),0,1); best=np.minimum(best,((x-a-e*k[:,None])**2).sum(1))
        u=(np.cross(ab,ap)*N).sum(1)/nn; w=(np.cross(ap,ac)*N).sum(1)/nn; ok=(u>=0)&(w>=0)&(u+w<=1); h=(ap*N).sum(1)**2/nn
        return math.sqrt(np.where(ok,np.minimum(best,h),best).min())
    def wind(x):
        a,b,c=A-x,B-x,C-x; la,lb,lc=(np.sqrt((v*v).sum(1)) for v in (a,b,c)); d=(a*np.cross(b,c)).sum(1)
        return (2*np.arctan2(d,la*lb*lc+(a*b).sum(1)*lc+(b*c).sum(1)*la+(c*a).sum(1)*lb)).sum()/(4*math.pi)
    J=lambda *a: ' '.join(repr(float(y)) if isinstance(y,float) else str(y) for x in a for y in (x if isinstance(x,(list,tuple)) else [x]))
    out.append(J('surface',len(P),[float(c) for v in P for c in v],[i for f in T for i in f])); eps=1e-7*(size+shift)
    def want(x,got):
        d=dist(np.array(x)); g=float(got)
        if abs(abs(g)-d)>eps*(1+0): return f'distance {d}'
        if d>eps*10 and (g<0)!=(abs(wind(np.array(x)))>.5): return f'side: winding {wind(np.array(x))}'
    lo,hi=p.min(0),p.max(0)
    for _ in range(40):
        x=[r.uniform(a-size,b+size) for a,b in zip(lo,hi)] if r.random()<.5 else [float(c+r.choice([0,0,1e-3,-1e-3,.3,-.3])*size) for c in r.choice(P)]
        if r.random()<.2: f=r.choice(T); x=[sum(P[i][k] for i in f)/3+r.choice([0,1e-4*size,-1e-4*size]) for k in range(3)]
        q(J('signed',x),lambda g,x=x: want(x,g[0]) if g[0]!='none' else (None if dist(np.array(x))<eps*10 else 'none'))
    n=r.randrange(2,7); o=[float(a-0.3*size) for a in lo]; st=float(max(hi-lo)/n*1.2)
    def grid(g):
        nonlocal eps
        if g[0]=='none': return 'none'
        k=0
        for z in range(n):
            for y in range(n):
                for x in range(n):
                    X=[o[0]+x*st,o[1]+y*st,o[2]+z*st]; old=eps; eps=max(eps,2e-7*(size*20+shift)); e=want(X,g[k]); eps=old; k+=1
                    if e: return f'at {x} {y} {z}: {e}'
    q(J('grid',o,st,n,n,n),grid)
def check_bray(g,o,d,b,W):
    if g[0]!='done': return 'did not end'
    O=list(map(Q,o)); D=list(map(Q,d)); big=float(max(abs(x) for x in d)); e=Q(1,10**6); last=0.0; seen=set()
    for x in g[1:]:
        *u,v,n,f=x.split(','); u=tuple(map(int,u)); n,f=float(n),float(f)
        if u in seen: return 'one comes twice'
        seen.add(u)
        if W.get(u)!=int(v): return f'wrong value of {u}'
        if n<last-1e-9 or f<n-1e-9: return f'order at {u}'
        last=n
        if not slab(O,D,[y-e for y in u],[y+1+e for y in u],Q(0),Q(b)): return f'the ray misses {u}'
        h=slab(O,D,u,[y+1 for y in u],Q(0),Q(b))
        if h and (abs(float(h[0])-n)>2e-6/big+1e-9 or abs(float(h[1])-f)>2e-6/big+1e-9): return f'{u} from {float(h[0])} to {float(h[1])}'
    for u in W:
        h=slab(O,D,[y+e for y in u],[y+1-e for y in u],Q(0),Q(b))
        if h and u not in seen: return f'{u} is missing'
def main(fl,pk,a,n):
    d=tempfile.mkdtemp(); W=[(s,)+world(s) for s in range(a,a+n)]
    for p in ('geometry','spatial'):
        for f in os.listdir(f'{pk}/{p}'):
            if f.endswith('.fdg'): shutil.copy(f'{pk}/{p}/{f}',d)
    shutil.copy(here+'/moves_run.fdg',d); open(d+'/c','w').write('\n'.join('\n'.join(w[1]) for w in W)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/moves_run.fdg',d+'/c'],capture_output=True,text=True); ls=x.stdout.split('\n'); at=0; bad=0
    if x.returncode: print('STOPPED',x.returncode,x.stderr[:500],x.stdout[-600:]); bad=1
    for s,out,ask,size in W:
        for (line,check),g in zip(ask,ls[at:at+len(ask)]):
            w=g.split(); e=check(w[1:]) if w and w[0]==line.split()[0] else 'another answer'
            if e: bad+=1; print('seed',s,line[:200],'\n  got ',g[:300],'\n  ',e[:300]); break
        at+=len(ask)
    shutil.rmtree(d); print(n,'worlds',len(ls)-1,'answers',bad,'wrong'); return bad
if __name__=='__main__': sys.exit(main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))>0)
