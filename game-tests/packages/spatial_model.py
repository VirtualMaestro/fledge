#!/usr/bin/env python3
"""spatial_model.py FLEDGE PACKAGES FIRST COUNT: every index of packages/spatial against plain search with exact numbers."""
import random,sys,os,subprocess,tempfile,shutil,collections
from fractions import Fraction as Q
from functools import cmp_to_key
here=os.path.dirname(os.path.abspath(__file__)); L=2**62
def world(seed):
    r=random.Random(seed); out=[]; exp=[]
    size=r.choice([8,30,30,200,10**6,L//4,L]); flat=r.random()<.3; grid=r.choice([1,1,3,10])
    margin=r.choice([0,0,1,size//5]) if size<L//4 else 0
    def co():
        x=r.randrange(-size,size+1)//grid*grid if r.random()<.93 else r.choice([-size,size,0]); return max(-L,min(L,x))
    def pt(): p=[co(),co(),co()]; p[2]=0 if flat else p[2]; return p
    def box():
        k=r.random()
        if k<.15: p=pt(); return p+p
        if k<.7: p=pt(); e=max(1,size//r.choice([4,10,30])); return p+[min(L,x+(0 if flat and i==2 else r.randrange(e+1))) for i,x in enumerate(p)]
        a,b=pt(),pt(); return [min(x,y) for x,y in zip(a,b)]+[max(x,y) for x,y in zip(a,b)]
    over=lambda a,b: all(a[i]<=b[i+3] and b[i]<=a[i+3] for i in range(3))
    dist=lambda p,b: sum(max(b[i]-p[i],p[i]-b[i+3],0)**2 for i in range(3))
    I={}; T={}; SW={}; R={}; M={}; small=lambda b: all(-2**31<=x<2**31 for x in b) # rtree: its own limit
    yes=lambda b: ' true' if b else ' false'
    def way(p,q,b):
        lo,hi=Q(0),Q(1)
        for i in range(3):
            if p[i]==q[i]:
                if not b[i]<=p[i]<=b[i+3]: return None
                continue
            x,y=Q(b[i]-p[i],q[i]-p[i]),Q(b[i+3]-p[i],q[i]-p[i]); lo=max(lo,min(x,y)); hi=min(hi,max(x,y))
        return lo if lo<=hi else None
    say=lambda k,ids: exp.append((k+' '+' '.join(map(str,ids))))
    cs=r.choice([1,3,10,max(1,size//10),max(1,size//3),size,L]); out.append(f'new {min(cs,L)} {margin}'); exp.append('new')
    for _ in range(r.randrange(20,120)):
        k=r.randrange(20)
        if k<8 or len(I)<3:
            i=r.choice(list(I)) if I and r.random()<.3 else r.choice([r.randrange(200),r.randrange(-2**63,2**63)]); b=box(); ok=True
            if r.random()<.04: b[r.randrange(3)]=r.choice([L+1,-L-1,2**63-1,-2**63]); ok=all(-L<=b[j]<=b[j+3]<=L for j in range(3))
            if ok:
                I[i]=b # moving: a box inside its old one with the margin changes nothing
                if i not in M or not all(M[i][j]<=b[j] and b[j+3]<=M[i][j+3] for j in range(3)): M[i]=[x-margin for x in b[:3]]+[x+margin for x in b[3:]]
            out.append('put '+' '.join(map(str,[i]+b))); fine=ok and small(b); exp.append('put'+yes(ok)*2+yes(fine)); R.update({i:b} if fine else {})
        elif k<10:
            i=r.choice(list(I)) if r.random()<.9 else 777; out.append(f'erase {i}'); exp.append('erase'+yes(i in I)*2+yes(i in R)); I.pop(i,None); M.pop(i,None); R.pop(i,None)
        elif k==10: out.append(f'build {r.randrange(4)} {r.randrange(1,9)} {r.randrange(2,9)}'); exp.append('build true'); T=dict(I); SW=dict(I); R=dict(I) if all(map(small,I.values())) else R
        elif k==11:
            for i in T:
                if i in I: T[i]=I[i]
            out.append(f'refit {r.choice([0,100,150])}'); exp.append('refit true')
        elif k==12:
            out.append('pairs')
            pr=lambda A,B,f: ' '.join(f'{a},{b}' for a in sorted(A) for b in sorted(B) if f(a,b) and over(A[a],B[b]))
            exp.append('bvh '+pr(T,T,lambda a,b:a<b)); exp.append('sweep '+pr(SW,SW,lambda a,b:a<b)); half={i:b for i,b in I.items() if i%2==0}; exp.append('between '+pr(half,T,lambda a,b:True))
        elif k<16:
            b=box(); out.append('query '+' '.join(map(str,b)))
            for n,X in (('cells',I),('moving',M),('rtree',R),('bvh',T)): say(n,sorted(i for i in X if over(X[i],b)))
        elif k==16:
            p=pt(); n=r.choice([0,1,2,5,100]); out.append('near '+' '.join(map(str,p+[n])))
            for a,X in (('cells',I),('bvh',T)): say(a,sorted(X,key=lambda i:(dist(p,X[i]),i))[:n])
        elif k==17: p=pt(); d=r.choice([0,1,size//10,size//2,size]); out.append('within '+' '.join(map(str,p+[d]))); say('cells',sorted(i for i in I if dist(p,I[i])<=d*d))
        else:
            p,q=pt(),pt()
            if r.random()<.2: q[r.randrange(3)]=p[0]
            if r.random()<.1: q=list(p)
            out.append('way '+' '.join(map(str,p+q))); h={i:way(p,q,I[i]) for i in I}; say('cells',sorted((i for i in I if h[i] is not None),key=lambda i:(h[i],i)))
    return out,exp,size
def main(fl,pk,a,n):
    d=tempfile.mkdtemp(); W=[(s,)+world(s) for s in range(a,a+n)]
    for f in os.listdir(pk+'/spatial'):
        if f.endswith('.fdg'): shutil.copy(pk+'/spatial/'+f,d)
    shutil.copy(here+'/spatial_run.fdg',d); open(d+'/c','w').write('\n'.join('\n'.join(w[1]) for w in W)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/spatial_run.fdg',d+'/c'],capture_output=True,text=True); L_=x.stdout.split('\n'); at=0; bad=0
    if x.returncode: print('STOPPED',x.returncode,x.stderr[:500],x.stdout[-300:]); bad=1
    for s,out,exp,size in W:
        got=L_[at:at+len(exp)]; at+=len(exp)
        for j,(g,e) in enumerate(zip(got,exp)):
            if g.rstrip()!=e.rstrip():
                bad+=1; print('seed',s,'size',size,'answer',j,'\n  got ',g[:300],'\n  want',e[:300]); break
    shutil.rmtree(d); print(n,'worlds',len(L_)-1,'answers',bad,'wrong'); return bad
if __name__=='__main__': sys.exit(main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))>0)
