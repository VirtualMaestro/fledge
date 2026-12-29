#!/usr/bin/env python3
"""steps_model.py FLEDGE PACKAGES FIRST COUNT: spatial/neighbors, changes, contacts, bvh.moved, cells.swept and grid/nearest against
plain search with exact numbers, also at the largest coordinates. MODE=--interpret for that mode."""
import random,sys,os,subprocess,tempfile,shutil,collections
from fractions import Fraction as Q
here=os.path.dirname(os.path.abspath(__file__)); L=2**62
clamp=lambda x,l=L:max(-l,min(l,x))
meet=lambda a,b:all(a[i]<=b[i+3] and b[i]<=a[i+3] for i in range(3))
inside=lambda a,b:all(b[i]<=a[i] and a[i+3]<=b[i+3] for i in range(3))
def scale(r): return r.choice([1,10,1000,10**6,2**28,2**29,2**31,2**40,2**50,2**58,2**60])
def pt(r,s,n=12): return [clamp(r.randrange(-n*s,n*s+1)+r.choice([0,0,0,-1,1])) if r.random()<.8 else clamp(r.randrange(-n,n+1)*s) for _ in range(3)]
def bx(r,s,n=12,big=4):
    a=pt(r,s,n); return a+[clamp(x+r.randrange(0,r.choice([1,big])*s+1)) for x in a]
def ids(r,n): x=r.sample(range(-n*3-3,n*3+3),n) if r.random()<.7 else [2**63-1-i if i%2 else -2**63+i for i in range(n)]; return x
def case(s):
    r=random.Random(s); k=r.choice(['neighbors','heard','contacts','moved','swept','nearest']); s=scale(r); W=[]; n=r.choice([0,1,2,5,20,60])
    if k=='neighbors':
        W=[r.randrange(0,5*s+1),r.choice([0,1,r.randrange(0,3*s+1)])]
        if W[0]+W[1]>L//2: W=[L//4,L//8]
        I=ids(r,n); P={i:pt(r,s) for i in I}; steps=r.randrange(1,7); W.append(steps)
        for _ in range(steps):
            J=list(P); r.shuffle(J) if r.random()<.5 else None; W.append(len(J)+(J!=[] and r.random()<.08)); 
            for i in J: W+=[i,*P[i]]
            if W[-1-4*len(J)]>len(J): W+=[J[0],*P[J[0]]]
            q=r.choice([1,max(1,W[1]//2),max(1,W[1]//4),max(1,W[1]//5),s])
            for i in P:
                if r.random()<.8: P[i]=[clamp(x+r.randrange(-q,q+1)) for x in P[i]]
            if P and r.random()<.2: del P[r.choice(list(P))]
            if r.random()<.2: P[r.randrange(-99999,99999)]=pt(r,s)
        return k,W
    if k=='heard':
        steps=r.randrange(1,6); I=ids(r,n); w=r.sample(I,min(n,r.choice([0,1,3,10])))+[7777+i for i in range(r.randrange(2))]; B={i:bx(r,s) for i in I}; A={i:pt(r,s) for i in w}; R={i:sorted(clamp(r.randrange(0,8*s+1)) for _ in range(2)) for i in w}; W=[steps]
        for _ in range(steps):
            r.shuffle(w); W.append(len(w)); 
            for i in w: W+=[i,*A[i],*R[i]]
            J=list(B); r.shuffle(J); W.append(len(J)); 
            for i in J: W+=[i,*B[i]]
            for i in B:
                if r.random()<.5: d=r.randrange(-s,s+1); B[i]=[clamp(x+d) for x in B[i]]
            for i in A:
                if r.random()<.5: A[i]=[clamp(x+r.randrange(-s,s+1)) for x in A[i]]
            if B and r.random()<.3: del B[r.choice(list(B))]
        return k,W
    if k=='contacts':
        s=min(s,2**56); n=min(n,20); I=ids(r,n); W=[n]
        for i in I: W+=[i,*bx(r,s),*([0,0,0] if r.random()<.2 else [x*r.choice([0,1,1]) for x in pt(r,s,15)])]
        m=r.choice([0,1,20]); J=ids(r,m); W.append(m)
        for i in J: W+=[i,*bx(r,s)]
        return k,W
    if k=='moved':
        I=ids(r,n); W=[n]
        for i in I: W+=[i,*bx(r,s)]
        W+=[r.randrange(3),r.choice([1,2,8]),r.randrange(2,9),4]
        for _ in range(4):
            a=bx(r,s,12,20); d=[r.randrange(-3*s,3*s+1) for _ in range(3)]; b=[clamp(x+d[i%3]) for i,x in enumerate(a)] if r.random()<.7 else bx(r,s,12,20); W+=a+b
        return k,W
    if k=='swept':
        I=ids(r,n*r.choice([1,8])); W=[max(1,min(L,r.choice([1,2,s//3+1,s,3*s]))),len(I)]
        for i in I: W+=[i,*bx(r,s,12,r.choice([1,1,6]))]
        W.append(6)
        for _ in range(6): a=pt(r,s,15); b=pt(r,s,15); b=[y if r.random()<.8 else x for x,y in zip(a,b)]; W+=a+b+[r.randrange(0,r.choice([1,s//2+1,2*s])) for _ in range(3)]
        return k,W
    b=[r.choice([1,1,2,3,7,12]) for _ in range(3)]; c=b[0]*b[1]*b[2]; m=r.choice([0,1,2,3,8,30]); return k,b+[m]+[r.randrange(c) for _ in range(m)]
def check(k,W,l):
    G=l.split(';'); it=iter(W); nx=lambda:next(it); lst=lambda n:[nx() for _ in range(n)]
    if k=='neighbors':
        rad,skin,st=lst(3); g=iter(G); made=0; then=None; cur={}
        for _ in range(st):
            B=[(nx(),lst(3)) for _ in range(nx())]; good,m=next(g).split(); dup=len({i for i,_ in B})<len(B)
            if (good=='true')==dup: return 'neighbors answer'
            if not dup: cur=dict(B)
            for i in sorted(cur):
                w=sorted(j for j in cur if j!=i and sum((a-b)**2 for a,b in zip(cur[i],cur[j]))<=rad*rad)
                if list(map(int,next(g).split()))!=w: return 'neighbors who'
            if not dup:
                still=then is not None and len(cur) and set(then)==set(cur) and all(4*sum((a-b)**2 for a,b in zip(cur[i],then[i]))<=skin*skin for i in cur)
                if int(m)<made or int(m)>made+(not still): return 'neighbors made too often'
                if int(m)>made: then=dict(cur)
                made=int(m)
        return None
    if k=='heard':
        last=[]; 
        for j in range(nx()):
            w=[lst(6) for _ in range(nx())]; e=[lst(7) for _ in range(nx())]; now=[]
            for i,*p,a,b in w:
                for q,*c in e:
                    d=sum(max(c[z]-p[z],p[z]-c[z+3],0)**2 for z in range(3))
                    if q!=i and (d<=a*a or d<=b*b and (i,q) in last): now.append((i,q))
            now.sort(); f=lambda x:' '.join(f'{a} {b}' for a,b in x)
            if G[3*j]!=f(now): return 'heard'
            if G[3*j+1]!=f([x for x in now if x not in last]) or G[3*j+2]!=f([x for x in last if x not in now]): return 'heard changes'
            last=now
        return None
    if k=='contacts':
        M=[lst(10) for _ in range(nx())]; T=[lst(7) for _ in range(nx())]; F=2**60; w=[]
        if any(max(map(abs,m[1:]))>F for m in M): return None if G==['none'] else 'contacts none'
        def touch(a,by,b):
            lo,hi=Q(0),Q(1)
            for z in range(3):
                d=by[z]
                if d==0:
                    if a[z]>b[z+3] or a[z+3]<b[z]: return None
                    continue
                x,y=sorted((Q(b[z]-a[z+3],d),Q(b[z+3]-a[z],d))); lo=max(lo,x); hi=min(hi,y)
            return lo if lo<=hi else None
        for i,a in enumerate(M):
            for b in M[i+1:]:
                p,q=(a,b) if a[0]<b[0] else (b,a); t=touch(p[1:7],[x-y for x,y in zip(p[7:],q[7:])],q[1:7])
                if t is not None: w.append((t,0,p[0],q[0]))
            for b in T:
                t=touch(a[1:7],a[7:],b[1:])
                if t is not None: w.append((t,1,a[0],b[0]))
        g=[x.split() for x in G if x]; g=[(Q(int(x[4]),int(x[5]))*(-1 if x[3]=='true' else 1),int(x[2]=='true'),int(x[0]),int(x[1])) for x in g]
        return None if g==sorted(w) else 'contacts'
    if k=='moved':
        e=[lst(7) for _ in range(nx())]; lst(3)
        for j in range(nx()):
            a,b=lst(6),lst(6); s=lambda x:' '.join(map(str,sorted(x)))
            if G[2*j]!=s(i for i,*c in e if meet(c,b) and not meet(c,a)): return 'moved came'
            if G[2*j+1]!=s(i for i,*c in e if meet(c,a) and not meet(c,b)): return 'moved went'
        return None
    if k=='swept':
        nx(); e=[lst(7) for _ in range(nx())]
        for j in range(nx()):
            a,b,h=lst(3),lst(3),lst(3); g=list(map(int,G[j].split())); way=[min(x,y)-z for x,y,z in zip(a,b,h)]+[max(x,y)+z for x,y,z in zip(a,b,h)]
            if g!=sorted(set(g)): return 'swept order'
            for i,*c in e:
                lo,hi=Q(0),Q(1)
                for z in range(3):
                    d=b[z]-a[z]; u,v=c[z]-h[z]-a[z],c[z+3]+h[z]-a[z]
                    if d==0:
                        if u>0 or v<0: hi=-1
                    else: x,y=sorted((Q(u,d),Q(v,d))); lo=max(lo,x); hi=min(hi,y)
                if lo<=hi and i not in g: return 'swept missed'
                if i in g and not meet(c,way): return 'swept too much'
        return None
    b=lst(3); s=lst(nx()); c=b[0]*b[1]*b[2]; P=lambda i:(i%b[0],i//b[0]%b[1],i//b[0]//b[1]); w=[min(((sum((x-y)**2 for x,y in zip(P(i),P(q))),j) for j,q in enumerate(s)),default=(-1,-1)) for i in range(c)]
    if G[0]!=' '.join(str(x[1]) for x in w): return 'nearest seed'
    return None if G[1]==' '.join(str(x[0]) for x in w) else 'nearest square'
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in os.listdir(f'{pk}/spatial'):
        if f.endswith('.fdg'): shutil.copy(f'{pk}/spatial/{f}',d)
    for f in ('nearest','volume','grid'): shutil.copy(f'{pk}/grid/{f}.fdg',d)
    shutil.copy(here+'/steps_run.fdg',d); open(d+'/c','w').write('\n'.join(k+' '+' '.join(map(str,W)) for k,W in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/steps_run.fdg',d+'/c'],capture_output=True,text=True); G=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(G)} {x.stdout[-300:]} {x.stderr[:600]}')
    k=collections.Counter(); bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,G)):
        k[c[0]]+=1; e=check(*c,l[2:])
        if e: bad[e].append((a+i,len(c[1])))
    for b,v in sorted(bad.items()): print(b,len(v),'of',k[b.split()[0]],v[:6])
    print(len(G),'cases',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
