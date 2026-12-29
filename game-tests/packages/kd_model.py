#!/usr/bin/env python3
"""kd_model.py FLEDGE PACKAGES FIRST COUNT: spatial/kd against looking at every point."""
import random,sys,os,subprocess,tempfile,shutil
here=os.path.dirname(os.path.abspath(__file__))
def world(s):
    r=random.Random(s); n=r.choice([0,1,2,8,9,17,40,200,900]); k=r.randrange(5)
    c=[lambda:float(r.randrange(4)),lambda:r.random()*100-50,lambda:r.choice([0.,1.,1e18,-1e18]),lambda:r.gauss(0,1)*10**r.randrange(-20,20),lambda:r.randrange(-40,40)/8][k]
    P=[(c(),r.choice([c,lambda:0.])() if k!=1 else c(),c()) for _ in range(n)]
    if k==0: P=[(x,y,1.) for x,y,_ in P]
    Q=[]
    for _ in range(12):
        p=r.choice(P) if P and r.random()<.4 else (c(),c(),c()); q=r.choice(P) if P else (0.,0.,0.)
        Q.append((p,r.choice([0.,1.,2.,abs(c()),sq(p,q)**.5,-1.]),r.choice([0,1,2,3,8,20,n,n+5])))
    return P,Q
def sq(a,b): x,y,z=a[0]-b[0],a[1]-b[1],a[2]-b[2]; return x*x+y*y+z*z
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); W=[world(s) for s in range(a,a+n)]
    shutil.copy(f'{pk}/spatial/kd.fdg',d); shutil.copy(here+'/kd_run.fdg',d)
    open(d+'/c','w').write('\n'.join(' '.join(map(repr,[len(P),*sum(P,())]+sum(([*p,x,k] for p,x,k in Q),[]))) for P,Q in W)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/kd_run.fdg',d+'/c'],capture_output=True,text=True); L=iter(x.stdout.splitlines()); bad=0; t=0
    if x.returncode: print('STOPPED',x.stderr[:600])
    for i,(P,Q) in enumerate(W):
        for p,rad,k in Q:
            l=next(L,'/'); u,v=l.split('/'); u=list(map(int,u.split())); v=v.split(); v=[(float(y),int(z)) for z,y in zip(v[::2],v[1::2])]; t+=1
            w=[j for j,q in enumerate(P) if rad>=0 and sq(p,q)<=rad*rad]; z=sorted((sq(p,q),j) for j,q in enumerate(P))[:k]
            if u!=w or v!=z:
                bad+=1
                if bad<5: print(a+i,len(P),p,rad,k,u[:5],w[:5],v[:3],z[:3])
    print(t,'questions',bad,'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
