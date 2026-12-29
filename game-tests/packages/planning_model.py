"""planning_model.py FLEDGE PACKAGES FIRST COUNT: packages/planning: the cheapest plan against a search of all worlds, tasks and behavior trees
against short versions of their own. MODE=--interpret for that mode."""
import sys,os,random,subprocess,tempfile,shutil,heapq
sys.setrecursionlimit(9999)
def holds(c,f): return f&c[0]==c[0] and f&c[1]==0
def after(a,f): return (f|a[2])&~a[3]
def case(s):
    r=random.Random(s); B=r.choice((3,5,8)); top=r.choice((0,0,50)); bit=lambda k:sum(1<<(top+i) for i in r.sample(range(B),min(B,k)))
    def cond(k): y=bit(r.randrange(k+1)); return y,bit(r.randrange(k+1))&~y
    A=[]
    for _ in range(r.randrange(1,14)): x=bit(r.randrange(3)); A.append((r.choice((1,1,2,3,r.randrange(1,100),2147483647)),cond(2),x,bit(r.randrange(3))&~x))
    n=len(A); k=r.randrange(1,5); M=[(n+r.randrange(k),cond(1),[r.choice((r.randrange(n),r.randrange(n),n+r.randrange(k))) for _ in range(r.randrange(4))]) for _ in range(r.randrange(k,4*k+1))]; M+=[(n+i,cond(1),[r.randrange(n)]) for i in range(k)]
    N=[]
    def tree(d):
        i=len(N); N.append(None); z=r.random()
        if d<4 and z<.6: N[i]=(r.choice('sl'),[tree(d+1) for _ in range(r.randrange(1,5))])
        elif z<.8: N[i]=('c',cond(2))
        else: N[i]=('a',r.randrange(6))
        return i
    tree(0); return bit(r.randrange(B+1)),cond(3),A,M,n+r.randrange(k),N,[r.randrange(3) for _ in range(6)]
def best(f,g,A):
    D={f:0}; H=[(0,f)]
    while H:
        c,x=heapq.heappop(H)
        if D[x]!=c: continue
        if holds(g,x): return c
        for a in A:
            if holds(a[1],x):
                y=after(a,x)
                if D.get(y,1<<99)>c+a[0]: D[y]=c+a[0]; heapq.heappush(H,(c+a[0],y))
def split(f,todo,A,M,depth=0): # first way that works; 'deep' beyond the limits
    if not todo: return []
    if depth>=128 or len(todo)>256: raise OverflowError
    t,rest=todo[0],todo[1:]
    if t<len(A):
        if not holds(A[t][1],f): return None
        x=split(after(A[t],f),rest,A,M,depth+1); return None if x is None else [t]+x
    for m in M:
        if m[0]==t and holds(m[1],f):
            x=split(f,m[2]+rest,A,M,depth+1)
            if x is not None: return x
def tick(N,i,f,S):
    k,x=N[i]
    if k=='c': return ('yes' if holds(x,f) else 'no'),-1
    if k=='a': return (('yes',-1),('no',-1),('run',x))[S[x]]
    on='yes' if k=='s' else 'no'
    for c in x:
        s=tick(N,c,f,S)
        if s[0]!=on: return s
    return on,-1
def main():
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; bad={}
    shutil.copy(pk+'/planning/planning.fdg',d); shutil.copy(os.path.dirname(os.path.abspath(__file__))+'/planning_run.fdg',d); J=lambda *x:' '.join(map(str,x))
    open(d+'/c','w').write('\n'.join(';'.join((str(f),J(*g),','.join(J(c,*q,s,k) for c,q,s,k in A),','.join(J(t,*q,*p) for t,q,p in M),str(t0),','.join(J(k,*(x if k!='a' else (x,))) for k,x in N),J(*S))) for f,g,A,M,t0,N,S in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/planning_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.split('\n')[:-1]; stat={}
    if x.returncode: print('STOPPED at seed',a+len(O)-1,x.stdout[-300:],x.stderr[-300:])
    for i,((f,g,A,M,t0,N,S),l) in enumerate(zip(C,O)):
        def T(w,ok): ok or bad.setdefault(w,[]).append((a+i,l))
        p,h,b=l.split('|'); w=best(f,g,A); st=p.split()
        if w is None: T('plan found',st[0]=='no')
        elif st[0]!='found': T('no plan',False)
        else:
            y=f; c=0
            for k in map(int,p.split(' ')[2].split('.') if p.split(' ')[2] else []): T('action not possible',holds(A[k][1],y)); y=after(A[k],y); c+=A[k][0]
            T('goal',holds(g,y)); T('cheapest',c==w==int(st[1]))
        try: z=split(f,[t0],A,M)
        except OverflowError: z='deep'
        k=h.split(' '); stat[k[0]]=stat.get(k[0],0)+1
        if k[0]!='budget' and z!='deep': T('task',(z is None and k[0]=='no') or (z is not None and k[0]=='found' and k[2]=='.'.join(map(str,z)) and int(k[1])==sum(A[j][0] for j in z)))
        elif k[0]!='budget': T('task without a limit',False)
        q=tick(N,0,f,S); T('tree',b==f'{q[0]} {q[1]}')
    for k,v in bad.items(): print(k,len(v),v[:3])
    print(len(O),'cases',stat,sum(map(len,bad.values())),'wrong'); shutil.rmtree(d)
main()
