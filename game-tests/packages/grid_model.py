#!/usr/bin/env python3
"""grid_model.py FLEDGE PACKAGES FIRST COUNT: packages/grid against the words of its comments, done the slow way."""
import random,sys,os,subprocess,tempfile,shutil,collections
here=os.path.dirname(os.path.abspath(__file__)); INF=2**63-1
def case(s):
    r=random.Random(s); w,h=r.choice([1,2,3,5,8,13]),r.choice([1,2,3,5,8,13]); n=w*h; p=r.choice([0,.1,.5,.7,.9,1]); m=''.join('1' if r.random()<p else '0' for _ in range(n)); k=r.choice([1,3,9,1000])
    e=[r.randrange(-k if r.random()<.5 else 0,k+1) for _ in range(n)]; S=r.sample(range(n),min(n,r.choice([0,1,2,3,6]))); return w,h,r.randrange(2),r.choice([0,1,2,5]),r.choice([0,1,3]),m,e,S
def near(w,h,e): return [[(y+b)*w+x+a for b in(-1,0,1) for a in(-1,0,1) if (a or b) and (e or not(a and b)) and 0<=x+a<w and 0<=y+b<h] for y in range(h) for x in range(w)]
def bfs(N,ok,S):
    d=[-1]*len(N); q=[]
    for s in S:
        if ok[s] and d[s]<0: d[s]=0; q.append(s)
    for u in q:
        for v in N[u]:
            if ok[v] and d[v]<0: d[v]=d[u]+1; q.append(v)
    return d
def want(c):
    w,h,e8,it,loss,m,e,S=c; n=w*h; N=near(w,h,e8); M=[x=='1' for x in m]; o={}; xy=[(i%w,i//w) for i in range(n)]
    o['dis']=bfs(near(w,h,0),M,S); C=[-1]*n
    for i in range(n):
        if M[i] and C[i]<0:
            for j,x in enumerate(bfs(N,M,[i])):
                if x>=0: C[j]=i
    o['com']=C; b=lambda a:''.join('01'[x] for x in a)
    def step(a,grow):
        if grow: return [a[i] or any(a[j] for j in N[i]) for i in range(n)]
        return [a[i] and all(a[j] for j in N[i]) and 0<xy[i][0]<w-1 and 0<xy[i][1]<h-1 for i in range(n)]
    A=B=M
    for _ in range(it): A=step(A,1); B=step(B,0)
    o['dil']=b(A); o['ero']=b(B); E=step(M,0); o['bou']=b([x and not y for x,y in zip(M,E)])
    q=lambda f:[min([(x-xy[j][0])**2+(y-xy[j][1])**2 for j in range(n) if f(j)] or [INF]) for x,y in xy]; a=q(lambda j:M[j]); z=q(lambda j:not M[j]); o['squ']=a; o['sig']=[-z[i] if M[i] else a[i] for i in range(n)]
    v=[abs(x) if t else 0 for x,t in zip(e,M)]
    for _ in range(it): v=[max([v[i]]+[v[j]-loss for j in N[i]]) if M[i] else 0 for i in range(n)]
    o['pro']=v; O=M if loss else [True]*n; F=[s for s in S if O[s]]; best=[(INF,0,0)]*n
    # each cell takes its label from a neighbour: the best (pass, steps, label), so the parts stay connected
    for j,s in enumerate(F): best[s]=(e[s],0,j+1)
    ch=True
    while ch:
        ch=False
        for i in range(n):
            if not O[i] or i in F: continue
            z=min([(max(best[j][0],e[i]),best[j][1]+1,best[j][2]) for j in N[i] if best[j][2]] or [(INF,0,0)])
            if z!=best[i]: best[i]=z; ch=True
    L=[x[2] for x in best]
    o['wat']=L; return o
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    shutil.copy(f'{pk}/grid/grid.fdg',d); shutil.copy(here+'/grid_run.fdg',d); J=lambda x:' '.join(map(str,x))
    open(d+'/c','w').write('\n'.join(f'{J(c[:5])};{c[5]};{J(c[6])};{J(c[7])}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/grid_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,c in enumerate(C):
        o=want(c)
        for l in L[9*i:9*i+9]:
            k,t=l[:3],l[4:]; W=o[k]
            if t!=(W if isinstance(W,str) else J(W)): bad[k].append((c[0]*c[1],a+i))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:5])
    print(len(C),'grids',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
