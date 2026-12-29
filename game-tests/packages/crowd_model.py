#!/usr/bin/env python3
"""crowd_model.py FLEDGE PACKAGES FIRST COUNT: navigation/crowd: `allowed` against all points that can be the best one, `limit` by what
it promises, `neighbours`, `spread`, `follow` and `moved` by what they say."""
import random,sys,os,subprocess,tempfile,shutil,collections,math
here=os.path.dirname(os.path.abspath(__file__)); H=math.hypot
def ag(r,b=5): return [r.uniform(-b,b),r.uniform(-b,b),r.uniform(-2,2),r.uniform(-2,2),r.uniform(.1,1),r.uniform(.5,3),r.uniform(.5,20)]
def case(s):
    r=random.Random(s); k=s%3
    if k==0:
        o=[r.uniform(.5,3),r.uniform(-3,3),r.uniform(-3,3)]
        for _ in range(r.randrange(7)): a=r.uniform(0,2*math.pi); o+=[r.uniform(-2,2)*(q:=r.choice([.3,1])),r.uniform(-2,2)*q,math.cos(a),math.sin(a)]
        return 'allowed',o
    if k==1: return 'limit',[r.uniform(.5,5),r.uniform(.05,.4),r.choice([.5,.5,1])]+ag(r)+ag(r,r.choice([1,5]))
    return 'near',[r.uniform(-3,3),r.uniform(-3,3),r.uniform(.5,6),r.uniform(0,3),r.uniform(0,3),r.uniform(-5,5),r.uniform(-5,5)]+sum((ag(r) for _ in range(r.randrange(1,9))),[])
def off(l,v): return l[2]*(l[1]-v[1])-l[3]*(l[0]-v[0]) # above 0: not allowed
def cross_points(L,R):
    P=[]
    for i,(px,py,dx,dy) in enumerate(L):
        m=px*dx+py*dy; q=m*m+R*R-px*px-py*py
        if q>=0: P+=[(px+dx*t,py+dy*t) for t in(-m-math.sqrt(q),-m+math.sqrt(q))]
        for a,b,c,d in L[:i]:
            t=dx*d-dy*c
            if abs(t)>1e-9: z=(c*(py-b)-d*(px-a))/t; P.append((px+dx*z,py+dy*z))
    return P
def least(L,R): # the smallest worst violation in the disc, by cutting it finer
    f=lambda v:max(off(l,v) for l in L); best=min(((f((R*a*math.cos(b/20*math.pi),R*a*math.sin(b/20*math.pi))),(R*a*math.cos(b/20*math.pi),R*a*math.sin(b/20*math.pi))) for a in [i/10 for i in range(11)] for b in range(40))); h=R/5
    while h>1e-9:
        b2=best
        for i in range(16):
            x,y=best[1][0]+h*math.cos(i*math.pi/8),best[1][1]+h*math.sin(i*math.pi/8); n=H(x,y)
            if n>R: x,y=x*R/n,y*R/n
            b2=min(b2,(f((x,y)),(x,y)))
        if b2[0]>=best[0]: h/=2
        best=b2
    return best[0]
def check(c,l):
    k,o=c; bad=[]; T=lambda n,v:v or bad.append(n)
    if k=='allowed':
        R,wx,wy=o[:3]; L=[o[i:i+4] for i in range(3,len(o),4)]; v=tuple(map(float,l.split())); d=lambda p:H(p[0]-wx,p[1]-wy); T('too fast',H(*v)<=R*(1+1e-9))
        W=H(wx,wy); P=cross_points(L,R)+[(wx,wy)]+([(wx/W*R,wy/W*R)] if W>R else [])+[(p[0]+p[2]*t,p[1]+p[3]*t) for p in L for t in[p[2]*(wx-p[0])+p[3]*(wy-p[1])]]
        ok=[p for p in P if H(*p)<=R*(1+1e-12) and all(off(x,p)<=1e-10 for x in L)]
        if ok: T('allowed breaks a line',all(off(x,v)<=1e-7 for x in L)); T('allowed not nearest',d(v)<=min(map(d,ok))+1e-6)
        elif L: T('least',max(off(x,v) for x in L)<=least(L,R)+1e-3)
        return bad
    if k=='limit':
        hor,dt,share=o[:3]; a,b=o[3:10],o[10:]; x,y,dx,dy=map(float,l.split()); r=a[4]+b[4]; px,py=b[0]-a[0],b[1]-a[1]; u=(x-a[2],y-a[3]); T('unit',abs(H(dx,dy)-1)<1e-9)
        # both on the edge of what is allowed: relative velocity = a-b + u/share along the normal
        n=(-dy,dx); g=(u[0]*n[0]+u[1]*n[1])/share; rnd=random.Random(1); touch=False
        for _ in range(12):
            t=rnd.uniform(-6,6); e=rnd.choice([0,0,rnd.uniform(0,2)]); vx=a[2]-b[2]+n[0]*(g+e)+dx*t; vy=a[3]-b[3]+n[1]*(g+e)+dy*t
            if H(px,py)<=r: d=H(px-vx*dt,py-vy*dt)
            else: q=vx*vx+vy*vy; z=min(max((px*vx+py*vy)/q,0),hor) if q else 0; d=H(px-vx*z,py-vy*z)
            T('limit touches',d>=r-1e-7)
        t=0; vx,vy=a[2]-b[2]+n[0]*(g-1e-3),a[3]-b[3]+n[1]*(g-1e-3) # a little less is not enough at the nearest point
        if H(px,py)<=r: d=H(px-vx*dt,py-vy*dt)
        else: q=vx*vx+vy*vy; z=min(max((px*vx+py*vy)/q,0),hor) if q else 0; d=H(px-vx*z,py-vy*z)
        T('limit too strict',d<r)
        return bad
    wx,wy,dist,st,slow,cx,cy=o[:7]; A=[o[i:i+7] for i in range(7,len(o),7)]; w=l.split(' '); N=[[int(x) for x in y.split(',') if x] for y in w[0].split(';')]; z=list(map(float,w[1:])); a=A[0]
    T('neighbours',N==[[j for j,q in enumerate(A) if j!=i and H(p[0]-q[0],p[1]-q[1])<=dist] for i,p in enumerate(A)])
    P=[]
    for j in N[0]: x,y=a[0]-A[j][0],a[1]-A[j][1]; q=H(x,y); P.append((x/q*st*(1-(q/dist)**2),y/q*st*(1-(q/dist)**2)))
    v=(wx,wy) if not P or st<=0 else (wx+sum(p[0] for p in P)/len(P),wy+sum(p[1] for p in P)/len(P)); m=H(*v)
    if P and st>0 and m>a[5]: v=(v[0]/m*a[5],v[1]/m*a[5])
    T('spread',H(z[0]-v[0],z[1]-v[1])<1e-6); q=H(cx-a[0],cy-a[1]); sp=a[5]*min(1,q/slow) if slow else a[5]; T('follow',H(z[2]-(cx-a[0])/q*sp,z[3]-(cy-a[1])/q*sp)<1e-6)
    x,y=wx-a[2],wy-a[3]; q=H(x,y); f=min(1,a[6]*.1/q); T('moved',H(z[4]-a[2]-x*f,z[5]-a[3]-y*f)<1e-6 and H(z[6]-a[0]-z[4]*.1,z[7]-a[1]-z[5]*.1)<1e-6)
    return bad
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in ('crowd','flock'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/crowd_run.fdg',d); open(d+'/c','w').write('\n'.join(k+' '+' '.join(map(repr,o)) for k,o in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/crowd_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: sys.exit(f'STOPPED at {a+len(L)} {x.stdout[-300:]} {x.stderr[:600]}')
    bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,L)):
        for e in set(check(c,l)): bad[e].append((len(c[1]),a+i))
    for b,v in bad.items(): print(b,len(v),sorted(v)[:5])
    print(len(L),'cases',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
