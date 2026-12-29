#!/usr/bin/env python3
"""agents_model.py FLEDGE PACKAGES FIRST COUNT: navigation/agents: tracks that never meet, and `best` against a search over the
places of all agents at once."""
import random,sys,os,subprocess,tempfile,shutil,collections,heapq,itertools
import nav_model as nav
here=os.path.dirname(os.path.abspath(__file__)); I=float('inf'); GAVE=[]
def case(s):
    r=random.Random(s); w,h=r.choice([(2,1),(3,1),(5,1),(2,2),(3,2),(3,3),(4,2),(4,3)]); n=w*h; c=[r.choice([1,1,1,1,2,3]) if r.random()>.2 else 0 for _ in range(n)]
    k=min(r.choice([1,2,2,2,3]),n); 
    if n>9: k=min(k,2)
    S,G=r.sample(range(n),k),r.sample(range(n),k)
    if r.random()<.05: G[-1]=G[0]
    for x in S+G: c[x]=c[x] or 1
    L=[(a,b,r.choice([1,10,30]),r.randrange(2),r.choice([1,1,2,3])) for a,b in ((r.randrange(n),r.randrange(n)) for _ in range(r.choice([0,0,1,2]))) if a!=b]
    return w,h,r.choice([0,5,10,10]),c,L,list(zip(S,G))
def moves(c): # for each cell: next cell, cost, ticks, link
    w,h,wait,cost,L,A=c; M=[[(v,k,1) for v,k in nav.steps(w,h,cost,u)] if cost[u] else [] for u in range(w*h)]
    for a,b,k,two,t in L:
        if cost[a] and cost[b]: M[a].append((b,k,t)); two and M[b].append((a,k,t))
    return M
def joint(c,limit):
    """the least cost of all together. A place: (cell, 0), (to, ticks left) on a link, or 'done' at the goal."""
    M=moves(c); A=c[5]; wait=c[2]; n=len(A); start=tuple((a,0) for a,_ in A); d={}; q=[(0,0,(start))]; t=0
    def at(p,i): return -1 if p[1]>0 else p[0] if p[1]==0 else A[i][1]
    def fits(S,T):
        for i in range(n):
            for j in range(i):
                a,b,x,y=at(S[i],i),at(S[j],j),at(T[i],i),at(T[j],j)
                if x>=0 and x==y or a>=0 and b>=0 and a==y and b==x: return False
        return True
    if any(at(start[i],i)==at(start[j],j) for i in range(n) for j in range(i)): return I
    d[start]=0; cnt=itertools.count(1)
    while q:
        x,_,S=heapq.heappop(q)
        if x>d[S]: continue
        if all(p[1]<0 for p in S): return x
        # finishing takes no time and no money
        for i,p in enumerate(S):
            if p[1]==0 and p[0]==A[i][1]:
                T=S[:i]+((A[i][1],-1),)+S[i+1:]
                if x<d.get(T,I): d[T]=x; heapq.heappush(q,(x,next(cnt),T))
        O=[]
        for i,p in enumerate(S):
            if p[1]<0: O.append([(p,0)])
            elif p[1]>0: O.append([((p[0],p[1]-1),0)])
            else: O.append([(p,wait)]+[((v,t-1),k) for v,k,t in M[p[0]]])
        for z in itertools.product(*O):
            T=tuple(p for p,_ in z); y=x+sum(k for _,k in z)
            if y<d.get(T,I) and fits(S,T): d[T]=y; heapq.heappush(q,(y,next(cnt),T))
        if len(d)>limit: return None
    return I
def tracks(c,t): # an error, or none
    M=moves(c); w,h,wait,cost,L,A=c; a,*R=t.split('/'); full,total=a.split(); total=int(total)
    if len(R)!=len(A): return 'count'
    C=[]; s=0
    for (st,g),x in zip(A,R):
        k,*v=map(int,x.split()); s+=k; C.append(v)
        if not v:
            if full=='true': return 'complete'
            continue
        if v[0]!=st or v[-1]!=g: return 'ends'
        # the cheapest reading of the track
        best={0:0}
        for i in range(len(v)):
            if i not in best: continue
            u=v[i]; 
            if i+1<len(v) and v[i+1]==u: best[i+1]=min(best.get(i+1,I),best[i]+wait)
            for y,q,tk in M[u] if u>=0 else []:
                if i+tk<len(v) and v[i+tk]==y and all(z==-1 for z in v[i+1:i+tk]): best[i+tk]=min(best.get(i+tk,I),best[i]+q)
        if best.get(len(v)-1)!=k: return 'track cost'
    if s!=total: return 'sum'
    p=lambda v,t:v[min(t,len(v)-1)] if v else -1
    for i in range(len(C)):
        for j in range(i):
            for t in range(max(len(C[i]),len(C[j]))+1):
                a,b,x,y=p(C[i],t),p(C[j],t),p(C[i],t+1),p(C[j],t+1)
                if a>=0 and a==b or a>=0 and b>=0 and a==y and b==x: return 'meet'
    return None
def check(c,l):
    a,b=l.split('|'); bad=[]; e=tracks(c,a)
    if e: bad.append('in_turn '+e)
    want=joint(c,200000)
    if b!='none':
        e=tracks(c,b)
        if e: bad.append('best '+e)
        if want is not None and int(b.split('/')[0].split()[1])!=want: bad.append('best cost')
    elif want not in(None,I) and c[2]>=10: GAVE.append(1) # it may give up after `tries`
    if want==I and a.startswith('true'): bad.append('in_turn cannot be')
    if a.startswith('true') and want is not None and int(a.split('/')[0].split()[1])<want: bad.append('in_turn too cheap')
    return bad
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; J=lambda x:' '.join(map(str,x))
    for f in ('navigation','agents'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/agents_run.fdg',d); open(d+'/c','w').write('\n'.join(f'{J(c[:3])};{J(c[3])};{",".join(map(J,c[4]))};{",".join(map(J,c[5]))}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/agents_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(L)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,L)):
        for e in check(c,l): bad[e].append((len(c[5]),len(c[3]),a+i))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:5])
    print(len(L),'plans',sum(map(len,bad.values())),'wrong,',len(GAVE),'given up'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
