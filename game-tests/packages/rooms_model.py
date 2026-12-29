#!/usr/bin/env python3
"""rooms_model.py FLEDGE PACKAGES FIRST COUNT: geometry/rooms: blocks of rooms, sheared and turned, with windows of any convex shape; straight
lines through two windows and beyond must only enter rooms that are in the sets and that the eye sees. Needs numpy."""
import random,sys,os,subprocess,tempfile,shutil,collections,math
import numpy as np
here=os.path.dirname(os.path.abspath(__file__))
def case(s):
    r=random.Random(s); n=[r.randrange(1,5) for _ in range(3)]; g=[]; R=lambda x,y,z:x+n[0]*(y+n[1]*z); share=r.choice([.4,.8,1.]); big=r.choice([.05,.3,1.])
    for z in range(n[2]):
        for y in range(n[1]):
            for x in range(n[0]):
                for a in range(3):
                    c=[x,y,z]; d=c[:]; d[a]+=1
                    if d[a]>=n[a] or r.random()>share: continue
                    for _ in range(r.choice([1,1,1,2])):
                        k=r.randrange(3,8); m=[r.uniform(.1,.9),r.uniform(.1,.9)]; T=sorted(r.uniform(0,2*math.pi) for _ in range(k)); h=[r.uniform(.02,1)*big for _ in range(2)]
                        if r.random()<.2: W=[(0,0),(1,0),(1,1),(0,1)] # the whole wall is open
                        else: W=[(min(1,max(0,m[0]+h[0]*math.cos(t))),min(1,max(0,m[1]+h[1]*math.sin(t)))) for t in T]
                        if r.random()<.5: W=W[::-1]
                        P=[]
                        for u,v in W: p=[float(q) for q in c]; p[a]+=1; p[(a+1)%3]+=u; p[(a+2)%3]+=v; P.append(p)
                        e=(R(*c),R(*d)); g.append((*(e if r.random()<.5 else e[::-1]),a,x*(a==0)+y*(a==1)+z*(a==2)+1,P))
    M=np.eye(3)
    if r.random()<.7: M=np.linalg.qr(np.array([[r.gauss(0,1) for _ in range(3)] for _ in range(3)]))[0]
    if r.random()<.4: M=M@np.array([[1,r.uniform(-.5,.5),0],[0,1,r.uniform(-.5,.5)],[0,0,r.uniform(.3,3)]])
    M=M*r.choice([1,1,.01,500]); o=np.array([r.choice([0,r.uniform(-1,1)*1000]) for _ in range(3)]); L=[]
    for _ in range(60 if g else 0):
        A,B=r.choice(g),r.choice(g)
        def on(G): w=np.array([r.random()**r.choice([1,8]) for _ in G[4]]); w/=w.sum(); return w@np.array(G[4])
        p,q=on(A),on(B); d=q-p
        if np.abs(d).max()<1e-6 or np.abs(d).min()<1e-9: continue
        t=-r.random()*.999/np.abs(d).max(); L.append((p+d*t if r.random()<.6 else p+d*r.uniform(-2,2),d))
    return n,g,M,o,L
def sideok(P,a,x): # strictly inside of the polygon, by some room
    Q=np.array(P)[:,[(a+1)%3,(a+2)%3]]; y=x[[(a+1)%3,(a+2)%3]]; E=np.roll(Q,-1,0)-Q; c=E[:,0]*(y[1]-Q[:,1])-E[:,1]*(y[0]-Q[:,0]); l=np.hypot(E[:,0],E[:,1]); c=c[l>1e-12]
    return len(c)>2 and (c>1e-9).all() or len(c)>2 and (c<-1e-9).all()
def trace(n,by,p,d): # the rooms that the line from p along d enters
    c=np.floor(p).astype(int)
    if (c<0).any() or (c>=n).any(): return []
    out=[]; t=0
    while True:
        out.append(int(c[0]+n[0]*(c[1]+n[1]*c[2]))); T=[((c[i]+(d[i]>0))-p[i])/d[i] for i in range(3)]; a=int(np.argmin(T)); x=p+d*T[a]; e=c.copy(); e[a]+=1 if d[a]>0 else -1
        if e[a]<0 or e[a]>=n[a]: return out
        w=int(e[0]+n[0]*(e[1]+n[1]*e[2])); k=(min(out[-1],w),max(out[-1],w))
        if not any(sideok(P,a,x) for P in by.get(k,[])): return out
        c=e
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; W=[]
    for f in ('rooms','space'): shutil.copy(f'{pk}/geometry/{f}.fdg',d)
    shutil.copy(here+'/rooms_run.fdg',d); f=lambda v:' '.join(repr(float(x)) for x in v); X=[]
    for m,g,M,o,L in C:
        by=collections.defaultdict(list); [by[min(G[0],G[1]),max(G[0],G[1])].append(G[4]) for G in g]; T=[(p,t) for p,q in L for t in [trace(np.array(m),by,p,q)] if t]; X.append(T)
        W.append(f'{m[0]*m[1]*m[2]};'+','.join(f'{G[0]} {G[1]} '+f(np.array(G[4]).dot(M.T).__add__(o).ravel()) for G in g)+';'+' '.join(f'{t[0]} '+f(M@p+o) for p,t in T))
    open(d+'/c','w').write('\n'.join(W)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/rooms_run.fdg',d+'/c'],capture_output=True,text=True); G=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(G)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list); k=collections.Counter()
    for i,((m,g,M,o,L),T,l) in enumerate(zip(C,X,G)):
        A=l[2:].split(';'); c=m[0]*m[1]*m[2]; S=[set(map(int,z.split())) for z in A[1:1+c]]
        if A[1+c]!='true': bad['pack'].append(a+i)
        if any((j in S[q])!=(q in S[j]) for j in range(c) for q in range(c)): bad['not both ways'].append(a+i)
        k['pairs']+=sum(map(len,S)); k['of']+=c*c
        for (p,t),z in zip(T,A[2+c:]):
            k[f'rooms {min(len(t),6)}']+=1; z=z.split()
            if not set(t)<=S[t[0]]: bad['sets leave out'].append((a+i,t))
            if not set(t)<=set(map(int,z[1:])): bad['seen leaves out'].append((a+i,t))
    for b,v in sorted(bad.items()): print(b,len(v),v[:6])
    print(len(G),'houses',dict(sorted(k.items())),sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
