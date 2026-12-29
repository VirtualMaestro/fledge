#!/usr/bin/env python3
"""events_model.py FLEDGE PACKAGES FIRST COUNT: spatial/contacts, changes and neighbors and grid/nearest against plain search with
fractions; navigation/circles against ways around polygons that are a little smaller and a little larger (needs numpy)."""
import heapq,math,os,random,shutil,subprocess,sys,tempfile
from fractions import Fraction as Q
import numpy as np
here=os.path.dirname(os.path.abspath(__file__)); L=2**62
over=lambda a,b: all(a[i]<=b[i+3] and b[i]<=a[i+3] for i in range(3))
J=lambda *a: ' '.join(repr(float(y)) if isinstance(y,float) else str(y) for x in a for y in (x if isinstance(x,(list,tuple)) else [x]))
def touch(a,by,b):
    lo,hi=Q(0),Q(1)
    for i in range(3):
        if by[i]==0:
            if a[i]>b[i+3] or a[i+3]<b[i]: return None
            continue
        x,y=Q(b[i]-a[i+3],by[i]),Q(b[i+3]-a[i],by[i]); lo=max(lo,min(x,y)); hi=min(hi,max(x,y))
    return lo if lo<=hi else None
def shortest(P,links,a,b,polys):
    """length of the shortest way from a to b that enters no polygon (each a list of points, convex)"""
    N=[a,b]+[p for q in polys for p in q]+[p for l in links for p in l[0]]; X=np.array(N); n=len(N); owner=[-1,-1]+[i for i,q in enumerate(polys) for _ in q]+[-1]*2*len(links)
    I,K=np.triu_indices(n,1); A,B=X[I],X[K]; free=np.ones(len(I),bool)
    for q in polys:
        q=np.array(q); e=np.roll(q,-1,0)-q; nrm=np.stack([e[:,1],-e[:,0]],1); off=(nrm*q).sum(1); t0=np.zeros(len(I)); t1=np.ones(len(I)); d=B-A; out=np.zeros(len(I),bool)
        for m,o in zip(nrm,off): # inside where m.x<o
            l=math.hypot(*m); den=d@m; num=o-1e-9*l-A@m
            with np.errstate(all='ignore'): t=num/den
            t1=np.where(den>0,np.minimum(t1,t),t1); t0=np.where(den<0,np.maximum(t0,t),t0); out|=(den==0)&(num<=0)
        free&=out|(t0>=t1-1e-12)
    W=np.full((n,n),np.inf); ln=np.hypot(*(B-A).T); W[I[free],K[free]]=ln[free]; W=np.minimum(W,W.T); at=n-2*len(links)
    for i,(p,c,both,opened) in enumerate(links):
        if opened:
            c=c if c>0 else math.dist(*p); u,v=at+2*i,at+2*i+1; W[u,v]=min(W[u,v],c)
            if both: W[v,u]=min(W[v,u],c)
    D=np.full(n,np.inf); D[0]=0; done=np.zeros(n,bool)
    for _ in range(n):
        u=int(np.argmin(np.where(done,np.inf,D)))
        if done[u] or not np.isfinite(D[u]): break
        done[u]=True; D=np.minimum(D,D[u]+W[u])
    return D[1]
def world(seed):
    r=random.Random(seed); out=[]; ask=[]; kind=seed%5
    def q(line,check): out.append(line); ask.append((line,check))
    S=r.choice([8,30,1000,10**9,2**58]); co=lambda: r.randrange(-S,S+1); pt=lambda: [co() for _ in range(3)]
    def box(k=5): p=pt(); return p+[x+r.randrange(max(1,S//r.choice([k,4*k]))+1) for x in p]
    if kind==0:
        for _ in range(6):
            out.append('new'); n=r.choice([0,1,5,30,80]); M={}; T={}
            for _ in range(n): i=r.choice([r.randrange(999),r.randrange(-2**63,2**63)]); M[i]=(box(),[r.choice([0,x]) if r.random()<.3 else x//r.choice([1,4,20]) for x in pt()])
            for _ in range(r.choice([0,3,40])): T[r.randrange(999)]=box()
            for i,(b,v) in M.items(): out.append(J('mover',i,b,v))
            for i,b in T.items(): out.append(J('still',i,b))
            E=[]; ids=sorted(M)
            for x,a in enumerate(ids):
                for b in ids[x+1:]:
                    t=touch(M[a][0],[p-s for p,s in zip(M[a][1],M[b][1])],M[b][0])
                    if t is not None: E.append((t,0,a,b))
                for b in T:
                    t=touch(*M[a],T[b])
                    if t is not None: E.append((t,1,a,b))
            E.sort()
            def check(g,E=E):
                got=[tuple(map(int,x.split(','))) for x in g]; got=[(Q((-1 if ng else 1)*u,v),s,a,b) for a,b,s,ng,u,v in got]
                if got!=E: return f'want {[(float(t),s,a,b) for t,s,a,b in E][:6]}'
            q('contacts',check)
    if kind==1:
        out.append('new'); old=[]; I={r.randrange(-99,999):box(9) for _ in range(r.choice([1,10,60]))}; A={r.choice(list(I)+[r.randrange(999)]):pt() for _ in range(r.choice([1,4,15]))}; R=r.randrange(S+1)
        for _ in range(8):
            for i in list(I):
                if r.random()<.6: d=[x//10 for x in pt()]; I[i]=[x+d[k%3] for k,x in enumerate(I[i])]
            for i in list(A):
                if r.random()<.6: A[i]=[x+co()//10 for x in A[i]]
            W={i:(p,R,min(L,R+r.choice([0,S//10]))) for i,p in A.items()}
            for i,(p,e,l) in r.sample(list(W.items()),len(W)): out.append(J('watcher',i,p,e,l))
            for i,b in r.sample(list(I.items()),len(I)): out.append(J('still',i,b))
            dist=lambda p,b: sum(max(b[i]-p[i],p[i]-b[i+3],0)**2 for i in range(3))
            now=sorted((a,b) for a,(p,e,l) in W.items() for b in I if a!=b and dist(p,I[b])<=(l*l if (a,b) in old else e*e))
            s=lambda x: [f'{a},{b}' for a,b in x]; want=s(now)+['+']+s(x for x in now if x not in old)+['-']+s(x for x in old if x not in now); old=now
            q('heard',lambda g,want=want: None if g==want else f'want {" ".join(want)}')
    if kind==2:
        R=r.randrange(S//2+1); out.append(J('crowd',R,r.choice([0,1,S//20,S//4]))); B={r.randrange(-99,9999):pt() for _ in range(r.choice([0,1,9,80]))}
        for _ in range(12):
            for i in list(B):
                if r.random()<.7: B[i]=[max(-L,min(L,x+r.choice([0,0,co()//r.choice([10,50])]))) for x in B[i]]
            if r.random()<.2: B[r.randrange(9999)]=pt()
            if r.random()<.2 and B: B.pop(r.choice(list(B)))
            ids=sorted(B); near=[[j for j in ids if j!=i and sum((x-y)**2 for x,y in zip(B[i],B[j]))<=R*R] for i in ids]
            want=' '.join(['true']+list(map(str,ids))+['|',';'.join(','.join(map(str,x)) for x in near)]).split()
            q(J('update',[y for i,p in r.sample(list(B.items()),len(B)) for y in [i]+p]),lambda g,want=want: None if g==want else f'want {" ".join(want)}')
    if kind==3:
        for _ in range(6):
            w,h,d=r.randrange(1,20),r.randrange(1,20),r.choice([1,1,r.randrange(1,9)]); n=r.choice([0,1,2,5,40]); s=[r.randrange(w*h*d) for _ in range(n)]; P=[(c%w,c//w%h,c//w//h) for c in s]
            best=[min(((x-p[0])**2+(y-p[1])**2+(z-p[2])**2,i) for i,p in enumerate(P)) if P else (-1,-1) for z in range(d) for y in range(h) for x in range(w)]
            want=[str(b[1]) for b in best]+['|']+[str(b[0]) for b in best]
            q(J('nearest',w,h,d,s),lambda g,want=want: None if g==want else 'other cells')
    if kind==4:
        size=r.choice([1.0,1.0,0.01,500.0]); n=r.choice([0,1,2,4,7]); gap=r.choice([0.0,0.1,0.5])*size; whole=r.random()<.3
        num=lambda a,b: (float(r.randint(math.ceil(a),math.floor(b))) if whole else r.uniform(a,b))*size
        C=[(num(-5,5),num(-5,5),num(0,3) if r.random()<.8 else 1.0*size) for _ in range(n)]
        K=[((((num(-7,7),num(-7,7)),(num(-7,7),num(-7,7)))),r.choice([0.0,num(0,4)]),r.random()<.5,r.random()<.8) for _ in range(r.choice([0,0,1,3]))]
        out.append(J('rounds',gap,float(n),[y for c in C for y in c],[y for (a,b),c,bo,op in K for y in (*a,*b,c,float(bo),float(op))]))
        G=[(x,y,z+gap) for x,y,z in C if z+gap>0]; NS=48
        ring=lambda k: [[(x+z*k*math.cos(2*math.pi*i/NS+.1),y+z*k*math.sin(2*math.pi*i/NS+.1)) for i in range(NS)] for x,y,z in G]
        small,large=ring(1-1e-6),ring((1+1e-6)/math.cos(math.pi/NS)); deep=lambda p,m=0: any(math.hypot(p[0]-x,p[1]-y)<z-m for x,y,z in G)
        for _ in range(6):
            a,b=(num(-8,8),num(-8,8)),(num(-8,8),num(-8,8)); e=1e-7*size
            if any(abs(math.hypot(p[0]-x,p[1]-y)-z)<e for p in (a,b) for x,y,z in G): continue
            def way(g,a=a,b=b):
                if deep(a) or deep(b): return None if g[0]=='none' else 'an end is inside'
                k=[l for l in K if not deep(l[0][0]) and not deep(l[0][1])]; lo=shortest(None,k,a,b,small)
                if g[0]=='none':
                    k2=[l for l in K if not any(math.hypot(p[0]-x,p[1]-y)<z/math.cos(math.pi/NS)*(1+1e-5) for p in l[0] for x,y,z in G)]
                    if any(math.hypot(p[0]-x,p[1]-y)<z/math.cos(math.pi/NS)*(1+1e-5) for p in (a,b) for x,y,z in G): return None
                    hi=shortest(None,k2,a,b,large); return None if not math.isfinite(hi) else f'there is one, at most {hi}'
                at=g.index('|'); total=float(g[0]); pos=a; s=0; W=1e-6*size
                for x in g[1:at]:
                    x,y,c,l,left,ln=x.split(','); to=(float(x),float(y)); c,l,ln=int(c),int(l),float(ln); s+=ln
                    if l>=0:
                        p,co_,both,op=K[l]; f=math.dist(pos,p[0])<W and math.dist(to,p[1])<W; bk=both and math.dist(pos,p[1])<W and math.dist(to,p[0])<W
                        if not op or not (f or bk) or abs(ln-(co_ if co_>0 else math.dist(*p)))>W: return 'a wrong link'
                    elif c>=0:
                        x0,y0,z0=C[c]; z0+=gap; t0=math.atan2(pos[1]-y0,pos[0]-x0); t1=math.atan2(to[1]-y0,to[0]-x0); sw=(t1-t0)%(2*math.pi) if left=='1' else -((t0-t1)%(2*math.pi))
                        if abs(math.hypot(pos[0]-x0,pos[1]-y0)-z0)>W or abs(math.hypot(to[0]-x0,to[1]-y0)-z0)>W: return 'not on the circle'
                        if abs(abs(sw)*z0-ln)>W and abs(abs(abs(sw)-2*math.pi)*z0-ln)>W: return f'arc of {abs(sw)*z0}, not {ln}'
                        for i in range(1,20):
                            p=(x0+z0*math.cos(t0+sw*i/20),y0+z0*math.sin(t0+sw*i/20))
                            if ln>W and deep(p,W): return 'the arc is in a circle'
                    else:
                        if abs(math.dist(pos,to)-ln)>W: return 'wrong length'
                        for i in range(201):
                            if deep((pos[0]+(to[0]-pos[0])*i/200,pos[1]+(to[1]-pos[1])*i/200),W): return 'the line is in a circle'
                    pos=to
                if math.dist(pos,b)>W: return 'does not end there'
                if abs(s-total)>W: return 'not the sum'
                if total<lo-W*(1+n): return f'shorter than possible: {lo}'
                hi=shortest(None,[l for l in K if not any(math.hypot(p[0]-x,p[1]-y)<z/math.cos(math.pi/NS)*(1+1e-5) for p in l[0] for x,y,z in G)],a,b,large)
                if total>hi+W: return f'there is a shorter one: {hi}, at least {lo}'
                pos=a
                for x in g[at+1:]:
                    to=tuple(map(float,x.split(',')))
                    if not any(l[3] and min(math.dist(pos,p)+math.dist(to,o) for p,o in (l[0],l[0][::-1]))<W for l in K):
                        for i in range(101):
                            if deep((pos[0]+(to[0]-pos[0])*i/100,pos[1]+(to[1]-pos[1])*i/100),W): return 'a corner line is in a circle'
                    pos=to
                if math.dist(pos,b)>W: return 'the corners do not end there'
            q(J('way',a,b),way)
    return out,ask,S
def main(fl,pk,a,n):
    d=tempfile.mkdtemp(); W=[(s,)+world(s) for s in range(a,a+n)]
    for p in ('grid','navigation','spatial'):
        for f in os.listdir(f'{pk}/{p}'):
            if f.endswith('.fdg') and not os.path.exists(d+'/'+f): shutil.copy(f'{pk}/{p}/{f}',d)
    shutil.copy(here+'/events_run.fdg',d); open(d+'/c','w').write('\n'.join('\n'.join(w[1]) for w in W)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/events_run.fdg',d+'/c'],capture_output=True,text=True); ls=x.stdout.split('\n'); at=0; bad=0
    if x.returncode: print('STOPPED',x.returncode,x.stderr[:500],x.stdout[-600:]); bad=1
    for s,out,ask,size in W:
        for (line,check),g in zip(ask,ls[at:at+len(ask)]):
            w=g.split(); e=check(w[1:]) if w and w[0]==line.split()[0] else 'another answer'
            if e: bad+=1; print('seed',s,line[:200],'\n  got ',g[:300],'\n  ',e[:300]); break
        at+=len(ask)
    shutil.rmtree(d); print(n,'worlds',len(ls)-1,'answers',bad,'wrong'); return bad
if __name__=='__main__': sys.exit(main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))>0)
