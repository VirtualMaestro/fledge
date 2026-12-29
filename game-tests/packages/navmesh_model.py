#!/usr/bin/env python3
"""navmesh_model.py FLEDGE PACKAGES FIRST COUNT: navigation/mesh and corridor: there is a way exactly when the floors are joined, each
line of it is on them, straight walks are right, a changed mesh is as a new one, and a pushed agent stays on the floor and arrives."""
import random,sys,os,subprocess,tempfile,shutil,collections,math
here=os.path.dirname(os.path.abspath(__file__)); X0,Z0=-3.0,2.0; LAT=int(os.environ.get('LAT','0')); RATIO=[]
def case(s):
    r=random.Random(s); w,h=r.choice([1,4,7,12,20]),r.choice([1,4,7,12,20]); tile=r.choice([1,3,4,8,32]); cell=r.choice([1.0,0.5,0.7]); climb=r.choice([0.0,1.0]); level=r.randrange(2); holes=r.choice([0,.1,.25,.4]); up=r.choice([0,.2,.5]); two=r.random()<.3; ar=r.choice([0,0,.2])
    def col():
        if r.random()<holes: f=[]
        else: f=[(float(r.choice([0,1,2]) if r.random()<up else 0),1+r.randrange(3) if r.random()<ar else 0)]
        if two and r.random()<.7: f.append((10.0+(r.randrange(3) if r.random()<up else 0),0))
        return f
    C=[col() for _ in range(w*h)]; P=[]
    if r.random()<.4: # rooms
        for _ in range(r.randrange(6)):
            a,b=r.randrange(w),r.randrange(h)
            for x in range(a,min(w,a+r.randrange(1,8))): C[b*w+x]=[]
    def spot():
        i=r.randrange(w*h); 
        for _ in range(60):
            if C[i]: break
            i=r.randrange(w*h)
        f=r.choice(C[i]) if C[i] else (0.0,0); k=r.random()<.7; U=lambda:r.randrange(LAT)/LAT if LAT else r.uniform(.05,.95) if k else .5; return X0+cell*(i%w+U()),f[0]+(r.uniform(-.4,.4) if k else 0),Z0+cell*(i//w+U())
    P=[(*spot(),*spot()) for _ in range(4)]; L=[(*spot(),*spot(),r.choice([0.0,.5,3.0]),r.randrange(2),r.choice([0,0,1])) for _ in range(r.choice([0,0,1,3]))]
    H=[(r.randrange(w),r.randrange(h),col()) for _ in range(r.choice([0,2,5]))]
    return (w,h,tile,cell,climb,level,r.choice([0.0,.2,.5,2.0]),r.randrange(2)),C,L,([1.0]+[r.choice([1.0,.5,3.0,0.0]) for _ in range(3)] if r.random()<.6 else []),P,H,[(r.uniform(-2,2),r.uniform(-2,2)) for _ in range(r.choice([0,3,10]))]
class Floors:
    def __init__(s,o,C):
        s.w,s.h,_,s.cell,s.climb=o[:5]; s.C=C
    def at(s,x,z,e): # columns that a point is in, or closer than e
        u,v=(x-X0)/s.cell,(z-Z0)/s.cell; return [(a,b) for a in {math.floor(u-e),math.floor(u+e)} for b in {math.floor(v-e),math.floor(v+e)} if 0<=a<s.w and 0<=b<s.h]
    def joined(s,a,b): return abs(s.C[a[1]*s.w+a[0]][a[2]][0]-s.C[b[1]*s.w+b[0]][b[2]][0])<=s.climb
    def line(s,here,x,z,u,v,e=1e-6): # the floors one is on after a straight line; empty if something is in the way
        T=[0.0,1.0]
        for p,q,o in((x,u,X0),(z,v,Z0)):
            a,b=(p-o)/s.cell,(q-o)/s.cell
            for k in range(math.ceil(min(a,b)-e),math.floor(max(a,b)+e)+1):
                if abs(b-a)>1e-12: T.append(min(1,max(0,(k-a)/(b-a))))
        T=sorted(set(T)); now=set(here)
        M=sorted(set(T+[(a+b)/2 for a,b in zip(T,T[1:])]))
        for t in M:
            cols=set(s.at(x+(u-x)*t,z+(v-z)*t,e)); all_={(a,b,i) for a,b in cols for i in range(len(s.C[b*s.w+a]))}
            grow=set(now)
            while True: # over sides of columns at this place
                n={q for q in all_-grow if any(abs(q[0]-p[0])+abs(q[1]-p[1])==1 and s.joined(p,q) for p in grow)}
                if not n: break
                grow|=n
            now=grow&all_
            if not now: return now
        return now
    def start(s,x,y,z): # as `locate` with a tolerance of 1
        a=s.at(x,z,0)
        if not a: return None
        a=a[0]; F=s.C[a[1]*s.w+a[0]]; F=[(abs(f[0]-y),i) for i,f in enumerate(F) if abs(f[0]-y)<=1]
        return (*a,min(F)[1]) if F else None
def rects(s,R): # of each floor its rectangle, or none if they do not cover all once
    D={}
    for i,(x0,z0,x1,z1,h,a) in enumerate(R):
        # one floor of each column: spread from the first one
        F=[k for k,f in enumerate(s.C[z0*s.w+x0]) if (x0,z0,k) not in D and f==(h,a)]
        if not F: return None
        go=[(x0,z0,F[0])]; D[go[0]]=i
        while go:
            p=go.pop()
            for d in((1,0),(-1,0),(0,1),(0,-1)):
                x,z=p[0]+d[0],p[1]+d[1]
                if x0<=x<=x1 and z0<=z<=z1:
                    for k in range(len(s.C[z*s.w+x])):
                        if (x,z,k) not in D and s.joined(p,(x,z,k)) and s.C[z*s.w+x][k][1]==a: D[x,z,k]=i; go.append((x,z,k))
    return D if len(D)==sum(map(len,s.C)) else None
def check(c,out):
    o,C,L,cost,P,H,push=c; s=Floors(o,C); bad=[]; T=lambda k,v:v or bad.append(k); O=collections.defaultdict(list)
    for l in out: a,_,b=l.partition(' '); O[a].append(b)
    R=[[int(q) if i<4 else float(q) if i==4 else int(q) for i,q in enumerate(x.split())] for x in O['rects'][0].split(',') if x]; D=rects(s,R); T('rects',D is not None)
    if D is None: return bad
    shut=lambda a:a<len(cost) and cost[a]<=0; B=collections.defaultdict(set)
    for (x,z,k),i in D.items():
        for d in((1,0),(0,1)):
            u,v=x+d[0],z+d[1]
            if u<s.w and v<s.h:
                for j in range(len(C[v*s.w+u])):
                    if s.joined((x,z,k),(u,v,j)): B[i].add(D[u,v,j]); B[D[u,v,j]].add(i)
    J=collections.defaultdict(set)
    for l in L:
        a,b=s.start(*l[:3]),s.start(*l[3:6])
        if a and b and not shut(l[8]): J[D[a]].add(D[b]); l[7] and J[D[b]].add(D[a])
    def ways(a,b):
        seen={a}; go=[a]
        while go:
            u=go.pop()
            for v in B[u]|J[u]:
                if v==b: return True
                if v not in seen and not shut(R[v][5]): seen.add(v); go.append(v)
        return a==b
    W=O['ways'][0].split('|')
    for p,t,k in zip(P,W,O['walk']):
        a,b=s.start(*p[:3]),s.start(*p[3:]); there=bool(a and b) and ways(D[a],D[b]); T('way or none',(t!='none')==there)
        if a:
            r,ok,share,last=k.split(); T('locate',int(r)==D[a]); share=float(share); dx,dz=p[3]-p[0],p[5]-p[2]; far=math.hypot(dx,dz) or 1; q=(p[0]+dx*share,p[2]+dz*share); T('walk share',bool(s.line([a],p[0],p[2],*q)))
            # lines close to a corner may go either way
            see=[bool(s.line([a],p[0]-dz/far*e,p[2]+dx/far*e,p[3]-dz/far*e,p[5]+dx/far*e,1e-9)) for e in(-1e-4,-3e-5,0,3e-5,1e-4)]
            if len(set(see))==1:
                T('walk',(ok=='true')==see[0])
                if ok!='true': T('walk stops early',not s.line([a],p[0],p[2],p[0]+dx*min(1,share+1e-3),p[2]+dz*min(1,share+1e-3),1e-9))
        else: T('locate none',k=='none')
        if t=='none' or not there: continue
        k,*legs=t.split('/'); total=0; at=p[:3]; now=[a]
        for l in legs:
            n,back,*q=l.split(); q=[tuple(map(float,q[i:i+3])) for i in range(0,len(q),3)]; T('leg starts',q[0]==at)
            if int(n)<0:
                for x,y in zip(q,q[1:]):
                    now=s.line(now,x[0],x[2],y[0],y[2]); total+=math.hypot(x[0]-y[0],x[2]-y[2])
                    if not now: bad.append('way leaves the floor'); return bad
            else:
                l=L[int(n)]; u,v=(l[3:6],l[:3]) if back=='true' else (l[:3],l[3:6]); T('link',q==[u,v] and s.start(*u) in now); now=[s.start(*v)]; total+=l[6] or math.dist(u,v)
            at=q[-1]
        T('way ends',at==p[3:] and b in now); T('cost',abs(total-float(k))<1e-9*(1+total))
        if not L and not any(c[1] for F in C for c in F): RATIO.append((float(k),math.hypot(p[0]-p[3],p[2]-p[5])))
    e=O['end'][-1].split() if O['end'] else ['none']; a=s.start(*P[0][:3]); T('corridor none',(e[0]=='none')==(W[0]=='none'))
    if e[0]!='none':
        for l in O['push']:
            g,ST,_=l.split('/'); good,x,y,z=g.split(); st=[tuple(map(int,q.split())) for q in ST.split(',')]
            if good!='true': continue
            r=R[st[0][0]]; x,z=((float(x)-X0)/s.cell,(float(z)-Z0)/s.cell); T('pushed off the floor',r[0]-1e-6<=x<=r[2]+1+1e-6 and r[1]-1e-6<=z<=r[3]+1+1e-6); T('corridor broken',all(v[0] in B[u[0]] or v[2]>=0 for u,v in zip(st,st[1:])))
        if all(l.startswith('true') for l in O['push']): x,y,z=map(float,e[2:5]); T('does not arrive',e[5]=='1' and math.hypot(x-P[0][3],z-P[0][5])<.01)
    T('refresh',all(x=='true' for x in O['again'])); return sorted(set(bad))
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; J=lambda x:' '.join(map(repr,x)); K=lambda x:','.join(map(J,x)); Y=lambda F:'/'.join(f'{h}:{q}' for h,q in F) or '-'
    for f in ('mesh','corridor','crowd'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/navmesh_run.fdg',d); open(d+'/c','w').write('\n'.join(f'{J(c[0])};{" ".join(map(Y,c[1]))};{K(c[2])};{J(c[3])};{K(c[4])};{",".join(f"{x} {z} {Y(F)}" for x,z,F in c[5])};{K(c[6])}' for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/navmesh_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.split('done\n')[:-1]
    if x.returncode: sys.exit(f'STOPPED at {a+len(O)} {x.stdout[-600:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,o) in enumerate(zip(C,O)):
        for e in check(c,o.splitlines()): bad[e].append((c[0][0]*c[0][1],a+i))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:5])
    print(len(O),'meshes',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
