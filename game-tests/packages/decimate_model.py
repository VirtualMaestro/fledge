#!/usr/bin/env python3
"""decimate_model.py FLEDGE PACKAGES MESHOPTIMIZER_DIR FIRST COUNT: random meshes for packages/decimate and for the simplifier
of meshoptimizer 1.3 (npm pack meshoptimizer), which it says it follows to the bit."""
import random,sys,os,struct,subprocess,tempfile,shutil,math
here=os.path.dirname(os.path.abspath(__file__))
f32=lambda x: struct.unpack('f',struct.pack('f',x))[0]
def case(seed):
    r=random.Random(seed); kind=r.choice(['sheet','sheet','seam','seam','soup','sphere','holes','boxes']); P=[]; T=[]; V=[]
    k=r.choice([0,0,1,3,5]); rough=r.choice([0,0,.01,.3,1]); size=r.choice([1,1,8,1000,.001,3.7])
    def grid(n,m,f,holes=0):
        b=len(P)
        for y in range(m+1):
            for x in range(n+1): P.append(f(x,y))
        for y in range(m):
            for x in range(n):
                if r.random()<holes: continue
                a=b+y*(n+1)+x; T.extend([[a,a+1,a+n+1],[a+1,a+n+2,a+n+1]] if r.random()<.8 else [[a,a+1,a+n+2],[a,a+n+2,a+n+1]])
    n,m=r.randrange(1,14),r.randrange(1,14)
    if kind in('sheet','holes'): grid(n,m,lambda x,y:(x,y,rough*r.random()),.15 if kind=='holes' else 0)
    elif kind=='seam': # two or three sheets that meet: the points of the edge are there twice
        hs={}
        h=lambda x,y: hs.setdefault((x,y),rough*r.random())
        grid(n,m,lambda x,y:(x,y,h(x,y))); grid(r.randrange(1,8),m,lambda x,y:(x+n,y,h(x+n,y)))
        if r.random()<.4: grid(n,2,lambda x,y:(x,y+m,h(x,y+m)))
    elif kind=='sphere': n=max(n,3); m=max(m,2); grid(n,m,lambda x,y:(math.sin(math.pi*y/m)*math.cos(2*math.pi*(x%n)/n),math.sin(math.pi*y/m)*math.sin(2*math.pi*(x%n)/n),math.cos(math.pi*y/m)))
    elif kind=='boxes':
        for _ in range(r.randrange(1,4)):
            o=[r.randrange(5) for _ in range(3)]
            for s in range(6):
                a=s%3; grid(r.randrange(1,4),r.randrange(1,4),lambda x,y,s=s,a=a,o=o:tuple(o[j]+(x if j==(a+1)%3 else y if j==(a+2)%3 else 3*(s//3)) for j in range(3)))
    else:
        c=r.randrange(4,40); P=[tuple(r.choice([-1,0,-0.0,1,2,r.random()]) for _ in range(3)) for _ in range(c)]
        T=[[r.randrange(c) for _ in range(3)] for _ in range(r.randrange(1,60))]
    if r.random()<.3: # points of their own, as in a mesh of flat faces
        P=[P[i] for t in T for i in t]; T=[[i,i+1,i+2] for i in range(0,len(P),3)]
    if r.random()<.2: P+=[(9,9,9)]*2
    if not P: P=[(0,0,0),(1,0,0),(0,1,0)]
    if not T: T=[[0,1,2]]
    if r.random()<.3: r.shuffle(T)
    P=[[f32(x*size) for x in p] for p in P]
    V=[f32(r.choice([0,1,r.random(),p[0]])) for p in P for _ in range(k)]
    W=[f32(r.choice([1,.5,.1,.01]+([0] if r.random()<.15 else []))) for _ in range(k)]
    L=[int(r.random()<.1) for _ in P] if r.random()<.25 else []
    ab=int(r.random()<.25); lim=f32(r.choice([0,.001,.01,.05,.3,1,1e10])*(size if ab else 1))
    j=lambda a:' '.join(repr(x) for x in a)
    return kind,';'.join([j(x for p in P for x in p),j(V),j(W),j(L),j(i for t in T for i in t),str(min(len(T),r.choice([0,1,2,len(T)//2,len(T)//4,len(T)//8,len(T)]))),repr(lim),str(int(r.random()<.25)),str(ab)])
if __name__=='__main__':
    fl,pk,mo,a,n=*sys.argv[1:4],int(sys.argv[4]),int(sys.argv[5]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    open(d+'/c','w').write('\n'.join(c[1] for c in C)+'\n')
    shutil.copy(pk+'/decimate/decimate.fdg',d); shutil.copy(here+'/decimate_run.fdg',d)
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/decimate_run.fdg',d+'/c'],capture_output=True,text=True); y=subprocess.run(['node',here+'/decimate_original.mjs',mo,d+'/c'],capture_output=True,text=True)
    if x.returncode or y.returncode: print(x.stdout[-300:],x.stderr[-1500:],y.stderr[-800:],len(x.stdout.split('\n')),len(y.stdout.split('\n')))
    bad=0; kinds={}
    for i,(p,q) in enumerate(zip(x.stdout.split('\n'),y.stdout.split('\n'))):
        if p!=q:
            bad+=1; f=C[i][1].split(';'); key=(C[i][0],'values' if f[2] else '','weight0' if '0.0' in f[2].split() else '','lock' if f[3] else '','border' if f[7]=='1' else '','abs' if f[8]=='1' else '')
            kinds.setdefault(key,[]).append(a+i)
    for k,v in sorted(kinds.items()): print(*k,len(v),v[:5])
    print(n,'cases',bad,'differ'); shutil.rmtree(d); sys.exit(bad>0)
