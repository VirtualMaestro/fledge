#!/usr/bin/env python3
"""volume_model.py FLEDGE PACKAGES FIRST COUNT: navigation/volume, volume_field and volume_regions against Dijkstra and lines in
fractions."""
import random,sys,os,subprocess,tempfile,shutil,collections,heapq,math
from fractions import Fraction as Q
here=os.path.dirname(os.path.abspath(__file__)); I=float('inf')
D=[(x,y,z) for x in(-1,0,1) for y in(-1,0,1) for z in(-1,0,1) if x or y or z]
def case(s):
    r=random.Random(s); S=[r.choice([1,3,8,9,14,17]) for _ in range(3)]; full=r.random()<.25; c=lambda:tuple(r.randrange(-1,k+1) if r.random()<.05 else r.randrange(k) for k in S); c0=lambda:tuple(r.randrange(k) for k in S)
    def box(big,v): a,b=c(),c(); b=b if big else tuple(x+r.randrange(3) for x in a); return *map(min,a,b),*map(max,a,b),v
    B=[]
    for _ in range(r.choice([0,2,6,14])):
        v=int(r.random()<.7)^full if r.random()<.9 else r.randrange(2)
        if r.random()<.5: # a wall with a hole
            k=r.randrange(3); a,b=[0]*3,[x-1 for x in S]; a[k]=b[k]=r.randrange(S[k]); B.append((*a,*b,1)); h=list(c0()); h[k]=a[k]; B.append((*h,*h,0))
        else: B.append(box(r.random()<.4,v))
    p=r.choice([0,0,.1,.3]); n=S[0]*S[1]*S[2]
    for _ in range(int(p*n)): x=c0(); B.append((*x,*x,int(not full)))
    def lk():
        a,b=c0(),c0(); return *a,*b,r.choice([1,10,60,500]),r.randrange(2)
    L=[l for l in (lk() for _ in range(r.choice([0,0,1,3]))) if l[:3]!=l[3:6]]
    G=[c() for _ in range(r.choice([1,1,2,4]))]; A=[c0() for _ in range(r.choice([0,0,0,2,3]))]
    P=[(*c0(),*c0()) for _ in range(3)]; C=[]
    for _ in range(r.choice([0,3,6])):
        t=r.randrange(5)
        if t<3: C.append((0,*(box(False,r.randrange(2)) if t else (lambda x:(*x,*x,r.randrange(2)))(c0()))))
        elif t==3: l=lk(); C.append((1,*l) if l[:3]!=l[3:6] else (3,0,0))
        else: C.append((2,r.randrange(5),r.randrange(2)))
    return S,full,r.choice([-1,-1,-1,0,1]),r.choice([0,1]),B,L,G,A,P,C
class Space:
    def __init__(s,S,full,B,L):
        s.S=S; s.free=set() if full else {(x,y,z) for x in range(S[0]) for y in range(S[1]) for z in range(S[2])}
        for b in B:
            for x in range(max(0,b[0]),min(S[0],b[3]+1)):
                for y in range(max(0,b[1]),min(S[1],b[4]+1)):
                    for z in range(max(0,b[2]),min(S[2],b[5]+1)): (s.free.discard if b[6] else s.free.add)((x,y,z))
        s.out=collections.defaultdict(list)
        for i,l in enumerate(L): s.out[l[:3]].append((l[3:6],l[6],i)); l[7] and s.out[l[3:6]].append((l[:3],l[6],i))
    def can(s,a,b,free=None):
        F=s.free if free is None else free
        if b not in F: return False
        d=[i for i in range(3) if a[i]!=b[i]]
        return len(d)<2 or all(tuple(b[j] if j==i else a[j] for j in range(3)) in F for i in d)
    def go(s,a,free=None):
        F=s.free if free is None else free
        for d in D:
            b=(a[0]+d[0],a[1]+d[1],a[2]+d[2])
            if b in F and s.can(a,b,F): yield b,(0,10,14,17)[sum(map(abs,d))],-1
        for b,k,i in s.out.get(a,()):
            if b in F: yield b,k,i
def dij(starts,go):
    d={x:0 for x in starts}; q=[(0,x) for x in starts]
    while q:
        k,u=heapq.heappop(q)
        if k>d[u]: continue
        for v,c,_ in go(u):
            if k+c<d.get(v,I): d[v]=k+c; heapq.heappush(q,(k+c,v))
    return d
def sight(s,a,b):
    if a not in s.free or b not in s.free: return False
    T=collections.defaultdict(list)
    for i in range(3):
        n=abs(b[i]-a[i])
        for k in range(n): T[Q(2*k+1,2*n)].append(i)
    c=list(a)
    for t in sorted(T):
        n=list(c)
        for i in T[t]: n[i]+=1 if b[i]>a[i] else -1
        if not s.can(tuple(c),tuple(n)): return False
        c=n
    return True
def parse(t):
    if t=='none': return None
    k,r,c,l=t.split('/'); return int(k),r=='true',[tuple(map(int,x.split())) for x in c.split(',')],list(map(int,l.split()))
def valid(s,p,a):
    k,_,C,L=p; t=0
    if C[0]!=a or len(C)!=len(L) or L[0]!=-1: return False
    for u,v,l in zip(C,C[1:],L[1:]):
        z=[c for w,c,i in s.go(u) if w==v and i==l]
        if not z: return False
        t+=min(z)
    return t==k
def lines(s,p,a,b,links):
    k,_,C,L=p; t=0
    if C[0]!=a or C[-1]!=b: return False
    for u,v,l in zip(C,C[1:],L[1:]):
        if l<0:
            if not sight(s,u,v): return False
            t+=int(math.sqrt(100*sum((x-y)**2 for x,y in zip(u,v))))
        else: t+=links[l][6]
    return t==k
def covered(S,near,wide,G,A):
    q=lambda x,d:int(x/d) # towards zero
    part=lambda f,by,i,n:q(2*n*f+2*by*i+n,2*n)
    line=set()
    for i in range(len(A)):
        a,b=[[x//8 for x in p] for p in (A[max(i-1,0)],A[i])]; d=[y-x for x,y in zip(a,b)]; n=max(1,*map(abs,d))
        for k in range(n+1):
            c=[part(a[j],d[j],k,n) for j in range(3)]
            for x in range(-wide,wide+1):
                for y in range(-wide,wide+1):
                    for z in range(-wide,wide+1): line.add((c[0]+x,c[1]+y,c[2]+z))
    G=[g for g in G if all(0<=g[i]<S[i] for i in range(3))]
    return lambda c:(not A or tuple(x//8 for x in c) in line) and (near<0 or any(max(abs(g[i]//8-c[i]//8) for i in range(3))<=near for g in G))
RATIO=collections.defaultdict(list)
def check(c,out):
    S,full,near,wide,B,L,G,A,P,C=c; s=Space(S,full,B,L); bad=[]; T=lambda k,v: v or bad.append(k); o=collections.defaultdict(list)
    for l in out: a,_,b=l.partition(' '); o[a].append(b)
    pulls=iter(o['pull'])
    for i,q in enumerate(P):
        a,b=q[:3],q[3:]; ok=a in s.free and b in s.free; d=dij([a],s.go) if ok else {}; best=d.get(b,I)
        p=parse(o['path'][i]); T('path none',(p is None)==(not ok)); w=parse(next(pulls)) if p else None
        few=parse(o['few'][i]); T('path few',few is None or valid(s,few,a) and (few[2][-1]==b)==few[1])
        if p:
            T('path',p[1]==(best<I) and valid(s,p,a) and p[0]==d[p[2][-1]] and (not p[1] or p[2][-1]==b and p[0]==best))
            T('pull',lines(s,w,a,p[2][-1],L) and w[0]<=p[0]*1.02+1 and w[1]==p[1]) # steps are rounded down
            for n in('free','lazy'):
                x=parse(o[n][i]); T(n,x is not None and x[1]==p[1] and lines(s,x,a,b if x[1] else x[2][-1],L))
                if x and x[1] and best>=100: RATIO[n].append((x[0]/best,-1))
            for n in('exact','quick'):
                x=parse(o[n][i]); T(n,x is not None and x[1]==p[1] and valid(s,x,a) and (not x[1] or x[2][-1]==b and x[0]>=best))
                if x and x[1] and best>=100: RATIO[n].append((x[0]/best,-1))
        T('sight',(o['see'][i]=='true')==sight(s,a,b))
    if 'field' in o:
        cov=covered(S,near,wide,G,A); F={x for x in s.free if cov(x)}; R=collections.defaultdict(list)
        for u in F:
            for v,k,i in s.go(u,F): R[v].append((u,k,i))
        d=dij({g for g in G if g in F},lambda u:R[u]); f=list(map(int,o['field'][0].split())); N=o['next'][0].split(','); i=0
        for x in range(S[0]):
            for y in range(S[1]):
                for z in range(S[2]):
                    u=(x,y,z); T('field',f[i]==d.get(u,-1)); n=tuple(map(int,N[i].split())); i+=1
                    if d.get(u,0)==0: T('next end',not n)
                    else: T('next',n and any(v==n[:3] and l==n[3] and d.get(v,I)+k==d[u] for v,k,l in s.go(u,F)))
    T('update',all(x=='true' for x in o['again']))
    for x in o['change']:
        h,_,full_=x.partition('|'); a,e,q,n=h.split('/',3)
        if a=='none': T('change none',e==q==n=='none'); continue
        z=lambda t:(t.split()[0],int(t.split()[1])); a,e,q=z(a),z(e),z(q); T('change reached',a[0]==e[0]==q[0]); T('change cost',a[0]!='true' or min(e[1],q[1])>=a[1]); T('regions as new',n.split('/')[0]==str(e[1]))
    return sorted(set(bad))
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; J=lambda x:' '.join(map(str,x)); K=lambda x:','.join(map(J,x))
    for f in ('volume','volume_field','volume_regions','flock'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/volume_run.fdg',d); open(d+'/c','w').write('\n'.join(f'{J(c[0])} {int(c[1])} {c[2]} {c[3]};'+';'.join(map(K,c[4:])) for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/volume_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.split('end\n')[:-1]
    if x.returncode: sys.exit(f'STOPPED at {a+len(O)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,o) in enumerate(zip(C,O)):
        for e in check(c,o.splitlines()): bad[e].append((c[0][0]*c[0][1]*c[0][2],a+i))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:5])
    for k,v in RATIO.items(): v=[x for x,_ in v]; print(k,'to the cheapest way over cells: mean %.3f worst %.3f'%(sum(v)/len(v),max(v)))
    print(len(O),'spaces',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
