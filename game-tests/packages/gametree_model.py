#!/usr/bin/env python3
"""gametree_model.py FLEDGE PACKAGES FIRST COUNT: best_move of packages/gametree against looking at every line of play."""
import random,sys,os,subprocess,tempfile,shutil,collections
here=os.path.dirname(os.path.abspath(__file__)); WIN=1099511627776; sys.setrecursionlimit(10000)
def case(s):
    r=random.Random(s); n=r.choice([1,2,5,20,80]); k=r.choice([1,3,20,1000]); turns=r.random()<.6; T=[[0,0,0,[]] for _ in range(n)]; lev=[0]*n
    for i in range(1,n): p=r.randrange(max(0,i-r.choice([2,5,40])),i); T[p][3].append(i); lev[i]=lev[p]+1
    for i,t in enumerate(T):
        t[0]=(lev[i]&1) if turns else r.randrange(2); t[1]=r.randrange(-k,k+1); t[2]=int(not t[3] and r.random()<.7 or r.random()<.03)
        if t[2] and r.random()<.2: t[1]=r.choice([-WIN,WIN,WIN//2,-WIN//2])
    if r.random()<.2: # some states come from several others
        for _ in range(5):
            a,b=sorted((r.randrange(n),r.randrange(n)))
            if a<b and (not turns or (lev[a]^lev[b])&1): T[a][3].append(b)
    return r.choice([0,1,2,3,5,30]),r.choice([10**9,10**9,1,10,100]),T
def best(T,i,d): # for the side to move, and the first best line
    s,v,e,K=T[i]; g=1 if s==0 else -1
    if e or d==0 or not K: return g*v,[]
    b=None
    for k,j in enumerate(K):
        x,l=best(T,j,d-1); x=x if T[j][0]==s else -x
        if b is None or x>b[0]: b=(x,[k]+l)
    return b
def check(c,t):
    D,N,T=c; K=T[0][3]
    if not K or D<1: return None if t=='none' else 'none'
    a,sc,li=t.split(';'); a=a.split(); mv,score,dep,cut,nodes=int(a[0]),int(a[1]),int(a[2]),a[3]=='true',int(a[4]); sc=list(map(int,sc.split())); li=list(map(int,li.split()))
    if cut!=(nodes>N): return 'cut'
    if dep==0: return None if cut and mv==0 else 'depth 0'
    W=[(lambda x:x if T[j][0]==T[0][0] else -x)(best(T,j,dep-1)[0]) for j in K]
    if sc!=W or score!=max(W) or mv!=W.index(max(W)): return 'scores'
    if not cut and dep<D and abs(score)<WIN//2: return 'stopped early'
    for d in range(1,dep):
        if abs(max((x if T[j][0]==T[0][0] else -x) for j in K for x in [best(T,j,d-1)[0]]))>=WIN//2: return 'went on after a win'
    # the line must lead to the score
    i,d=0,dep
    for m in li:
        if m>=len(T[i][3]) or d==0 or (T[i][2] and i): return 'line'
        i=T[i][3][m]; d-=1
    if not(T[i][2] or d==0 or not T[i][3]) or T[i][1]*(1 if T[0][0]==0 else -1)!=score or li[0]!=mv: return 'line'
    return None
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    shutil.copy(f'{pk}/gametree/gametree.fdg',d); shutil.copy(here+'/gametree_run.fdg',d)
    open(d+'/c','w').write('\n'.join(f'{D} {N};'+';'.join(' '.join(map(str,[s,v,e,*K])) for s,v,e,K in T) for D,N,T in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/gametree_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,L)):
        e=check(c,l)
        if e: bad[e].append((len(c[2]),a+i,l[:90]))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:3])
    print(len(L),'games',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
