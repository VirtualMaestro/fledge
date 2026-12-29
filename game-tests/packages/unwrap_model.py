"""unwrap_model.py FLEDGE PACKAGES FIRST COUNT: packages/unwrap on random meshes: every triangle has its place, none lies on another, charts keep
their distance and stay on the sheet, no triangle is turned over, flat charts keep their lengths. Needs numpy. MODE=--interpret for that mode, FANS=1 for flat fans."""
import sys,os,random,subprocess,tempfile,shutil,math
import numpy as np
def ball(r,n):
    P=[(0,0,1)]+[(math.sin(math.pi*i/n)*math.cos(2*math.pi*j/(2*n)),math.sin(math.pi*i/n)*math.sin(2*math.pi*j/(2*n)),math.cos(math.pi*i/n)) for i in range(1,n) for j in range(2*n)]+[(0,0,-1)]; T=[]; at=lambda i,j:1+(i-1)*2*n+j%(2*n)
    for j in range(2*n):
        T+=[(0,at(1,j),at(1,j+1)),(len(P)-1,at(n-1,j+1),at(n-1,j))]
        for i in range(1,n-1): T+=[(at(i,j),at(i+1,j),at(i+1,j+1)),(at(i,j),at(i+1,j+1),at(i,j+1))]
    return P,T
def hills(r,n,m,h): return [(x,y,h*(math.sin(x*.7+1)+math.cos(y*.9))+r.uniform(-h,h)*.2) for y in range(m+1) for x in range(n+1)],[t for y in range(m) for x in range(n) for a in[y*(n+1)+x] for t in((a,a+1,a+n+2),(a,a+n+2,a+n+1))]
def tube(r,n,m,R,q): # a ring; q: thickness
    P=[((R+q*math.cos(2*math.pi*j/m))*math.cos(2*math.pi*i/n),(R+q*math.cos(2*math.pi*j/m))*math.sin(2*math.pi*i/n),q*math.sin(2*math.pi*j/m)) for i in range(n) for j in range(m)]; at=lambda i,j:(i%n)*m+j%m
    return P,[t for i in range(n) for j in range(m) for t in((at(i,j),at(i+1,j),at(i+1,j+1)),(at(i,j),at(i+1,j+1),at(i,j+1)))]
def box(r,a,b,c):
    P=[(x*a,y*b,z*c) for z in(0,1) for y in(0,1) for x in(0,1)]; return P,[(0,2,3),(0,3,1),(4,5,7),(4,7,6),(0,1,5),(0,5,4),(2,6,7),(2,7,3),(0,4,6),(0,6,2),(1,3,7),(1,7,5)]
def comb(r,n): # flat, with teeth
    P=[(0,0,0),(2*n,0,0)]; T=[]
    for i in range(n):
        k=len(P); h=r.uniform(1,9); P+=[(2*i,1,0),(2*i+1,1,0),(2*i+1,1+h,0),(2*i,1+h,0),(2*i+2,1,0),(2*i,0,0),(2*i+2,0,0)]; T+=[(k,k+1,k+2),(k,k+2,k+3),(k+5,k+6,k+1),(k+5,k+1,k),(k+6,k+4,k+1)]
    return P,T
def soup(r,n): return [tuple(r.uniform(-3,3) for _ in range(3)) for _ in range(max(4,n))],[tuple(r.sample(range(max(4,n)),3)) for _ in range(n)]
def fan(r): # in one plane, turned in space, around its point up to twice; now and then with a second one at its edge
    e=[r.gauss(0,1) for _ in range(6)]; l=math.sqrt(sum(x*x for x in e[:3])); u=[x/l for x in e[:3]]; d=sum(a*b for a,b in zip(u,e[3:])); v=[b-d*a for a,b in zip(u,e[3:])]; l=math.sqrt(sum(x*x for x in v)); v=[x/l for x in v]
    n=r.randrange(3,12); all_=r.choice((2,4)) *math.pi if r.random()<.7 else r.uniform(1,12); a=0; at=[]
    w=[r.uniform(.2,1) for _ in range(n)]; k=all_/sum(w)
    for x in w: at.append(a); a+=min(x*k,3)
    P=[(0,0,0)]+[tuple(q*(math.cos(t)*u[i]+math.sin(t)*v[i]) for i in range(3)) for t in at for q in[r.uniform(1,20)]]; T=[(0,i,i%n+1) for i in range(1,n+1)]
    return P,T[:-1] if r.random()<.3 else T
def shape(r):
    if os.environ.get('FANS'):
        P,T=fan(r); s=r.choice((1,1,.05,30)); P=[tuple(float(np.float32(c*s)) for c in p) for p in P]; r.shuffle(T); return P,[],T
    k=r.randrange(8)
    P,T=(ball(r,r.randrange(3,9)),hills(r,r.randrange(1,12),r.randrange(1,12),r.choice((0,.1,.5,2))),tube(r,r.randrange(3,14),r.randrange(3,8),3,r.choice((.5,1,2.5))),box(r,*(r.choice((.2,1,1,3,10)) for _ in range(3))),comb(r,r.randrange(1,9)),soup(r,r.randrange(1,14)),ball(r,4),hills(r,3,3,1))[k]
    if r.random()<.25: P=[tuple(c+r.gauss(0,.15) for c in p) for p in P] # rough
    if r.random()<.2: q=len(P); P=P+[tuple(c+(5 if i==0 else 0) for i,c in enumerate(p)) for p in P]; T=T+[tuple(q+i for i in t) for t in T]
    if r.random()<.25: Q=[P[i] for t in T for i in t]; T=[(3*i,3*i+1,3*i+2) for i in range(len(T))]; P=Q # points of its own for each triangle
    if r.random()<.15: T=[t[::-1] if r.random()<.3 else t for t in T]
    if r.random()<.15: T=T+r.sample(T,min(len(T),r.randrange(1,4))) # twice
    if r.random()<.1: T=T+[tuple(r.choice(range(len(P))) for _ in range(3)) for _ in range(3)]
    if r.random()<.1: P=list(P); P[r.randrange(len(P))]=(1e30,0,0)
    s=r.choice((1,1,1,.05,30)); P=[tuple(float(np.float32(c*s)) for c in p) for p in P]; r.shuffle(T); N=[]
    if r.random()<.3: N=[tuple(r.gauss(0,1) for _ in range(3)) for _ in P] if r.random()<.3 else [tuple(x/(math.sqrt(sum(y*y for y in p)) or 1) for x in p) if abs(p[0])<1e20 else (0,0,1) for p in P]
    return P,N,T
def case(s):
    r=random.Random(s); M=[shape(r) for _ in range(r.choice((1,1,2,3)))]; ext=max([1e-3]+[abs(c) for P,_,_ in M for p in P for c in p if abs(c)<1e20]); size=r.choice((0,0,64,256,500)); scale=r.choice((0,r.choice((10,40,120))/ext)) if size else r.choice((10,40,120))/ext
    if not size and r.random()<.1: scale=0
    return [float(np.float32(scale)),size,r.choice((0,0,0,30)),r.choice((0,0,1,2,5)),r.randrange(2),int(r.random()<.2),int(r.random()<.2),r.randrange(2),r.randrange(2),int(r.random()<.3),r.choice((2.,2.,.5,8.)),r.choice((1,1,0,3))],M
def cover(A,W,H,eps=2e-3):
    """pixel centers inside a triangle, by more than eps"""
    x0,x1=max(0,int(A[:,0].min())),min(W-1,int(A[:,0].max())); y0,y1=max(0,int(A[:,1].min())),min(H-1,int(A[:,1].max()))
    if x1<x0 or y1<y0: return None
    X=np.arange(x0,x1+1)+.5; Y=np.arange(y0,y1+1)[:,None]+.5; a,b,c=A; k=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); 
    if abs(k)<1e-9: return None
    m=np.ones((len(Y),len(X)),bool)
    for p,q in((a,b),(b,c),(c,a)): l=math.hypot(q[0]-p[0],q[1]-p[1]) or 1; m&=((q[0]-p[0])*(Y-p[1])-(q[1]-p[1])*(X-p[0]))*(1 if k>0 else -1)>eps*l
    return y0,y1+1,x0,x1+1,m
def at3(t,u):
    (a,b,c),P=t; M=np.array([b-a,c-a]).T; k=np.linalg.solve(M,np.array(u)-a); return P[0]+k[0]*(P[1]-P[0])+k[1]*(P[2]-P[0])
def check(o,M,line,T):
    head,used,*parts=line.split(';'); W,H,scale,charts=head.split(); W,H,charts,scale=int(W),int(H),int(charts),float(scale); size,gap=o[1],o[3]; sheets=len(used.split())
    T('number of parts',len(parts)==len(M)); sign={}; owner=[np.full((H,W),-1,int) for _ in range(sheets)]; tri=[np.full((H,W),-1,int) for _ in range(sheets)]; TR=[]; seen=set(); total=[0,0]
    if size and o[0]: T('size of the sheet',(W,H)==(size,size) or not charts)
    for (P,N,Q),t in zip(M,parts):
        a,b=t.split('|'); pts=[q.split() for q in a.split(',') if q]; f=[int(q[0]) for q in pts]; ch=[int(q[1]) for q in pts]; sh=[int(q[2]) for q in pts]; xy=np.array([(float(q[3]),float(q[4])) for q in pts]).reshape(-1,2); C=list(map(int,b.split())); T('corners',[f[c] for c in C]==[i for t in Q for i in t]); p3=np.array([p if abs(p[0])<1e20 else (math.nan,)*3 for p in P],float)
        T('on the sheet',all(k<0 or -1e-3<=x<=W+1e-3 and -1e-3<=y<=H+1e-3 for k,(x,y) in zip(ch,xy)))
        for k,t in enumerate(Q):
            c=C[3*k:3*k+3]; own={ch[i] for i in c}; T('one chart',len(own)==1); own=own.pop(); A3=p3[list(t)]; ar=np.linalg.norm(np.cross(A3[1]-A3[0],A3[2]-A3[0]))/2
            if own<0: T('no place',not ar>1.3e-7); continue
            T('place for nothing',ar>1.0e-7); seen.add(own); A=xy[c]; g=((A[1]-A[0])[0]*(A[2]-A[0])[1]-(A[1]-A[0])[1]*(A[2]-A[0])[0])/2; total[0]+=ar*scale**2; total[1]+=abs(g)
            if abs(g)>1e-2: T('turned over',sign.setdefault(own,g>0)==(g>0))
            if ar*scale**2>4 and not o[2]: T('area',.05<abs(g)/(ar*scale**2)<20,round(float(abs(g)/(ar*scale**2)),3))
            m=cover(A,W,H)
            if m:
                O=owner[sh[c[0]]][m[0]:m[1],m[2]:m[3]]; hit=O[m[4]]; T('on another chart',not((hit>=0)&(hit!=own)).any()); O2=tri[sh[c[0]]][m[0]:m[1],m[2]:m[3]]; TR.append((A,A3)); same=(O==own)&m[4]
                if same.any(): # two places of the surface at one pixel; the same place twice is fine
                    ys,xs=np.nonzero(same); w=0
                    for y,x in list(zip(ys,xs))[:60]: u=(m[2]+x+.5,m[0]+y+.5); w=max(w,float(np.abs(at3(TR[O2[y,x]],u)-at3((A,A3),u)).max()))
                    T('on its own chart',w<.05*float(np.ptp(A3,axis=0).max())+2/scale*1e-2,(len(ys),round(w,3)))
                O[m[4]]=own; O2[m[4]]=len(TR)-1
    T('number of charts',len(seen)==charts and seen==set(range(charts)))
    for O in owner:
        d=np.full((H+2*gap,W+2*gap),-1,int); d[gap:gap+H,gap:gap+W]=O; ok=True; e=d
        for dy in range(gap+1):
            for dx in range(-gap,gap+1):
                if (dy,dx)<=(0,0): continue
                u=d[:d.shape[0]-dy,max(0,-dx):d.shape[1]-max(0,dx)]; v=d[dy:,max(0,dx):d.shape[1]-max(0,-dx)]; ok&=not((u>=0)&(v>=0)&(u!=v)).any()
        T('gap',ok)
    if total[0]>200 and not o[2]: T('whole area',.6<total[1]/total[0]<1.7,round(float(total[1]/total[0]),3))
def main():
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); here=os.path.dirname(os.path.abspath(__file__)); C=[case(s) for s in range(a,a+n)]; bad={}
    for f in os.listdir(pk+'/unwrap'):
        if f.endswith('.fdg'): shutil.copy(f'{pk}/unwrap/{f}',d)
    shutil.copy(here+'/unwrap_run.fdg',d); J=lambda L:' '.join(repr(x) for p in L for x in p); open(d+'/c','w').write('\n'.join(' '.join(map(repr,o))+';'+';'.join(f'{J(P)}|{J(N)}|{J(Q)}' for P,N,Q in M) for o,M in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/unwrap_run.fdg',d+'/c'],capture_output=True,text=True); O=[l for l in x.stdout.split('\n')[:-1] if l[0]!='{']; errs=0
    if x.returncode: print('STOPPED at seed',a+len(O),x.stdout[-300:],x.stderr[-400:])
    for i,((o,M),l) in enumerate(zip(C,O)):
        if l.startswith('error'): errs+=1; bad.setdefault(l,[]).append(a+i); continue
        B=set()
        def T(what,ok,x=None):
            if not ok and what not in B: B.add(what); bad.setdefault(what,[]).append((a+i,x) if x is not None else a+i)
        check(o,M,l,T)
    for k,v in sorted(bad.items()): print(k,len(v),v[:8])
    print(len(O),'cases,',errs,'refused'); shutil.rmtree(d)
if __name__=="__main__": main()
