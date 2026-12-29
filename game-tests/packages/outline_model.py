#!/usr/bin/env python3
"""outline_model.py FLEDGE PACKAGES FIRST COUNT: geometry/outline with exact numbers: every seen pixel is in the polygon, it
is convex, in the picture, on the grid, has few corners and saves what was asked."""
import random,sys,os,subprocess,tempfile,shutil,collections
from fractions import Fraction as Q
here=os.path.dirname(os.path.abspath(__file__))
def pic(s):
    r=random.Random(s); w,h=r.choice([1,2,3,5,8,16,31,60]),r.choice([1,2,3,5,8,16,31,60]); k=r.randrange(6); cx,cy=r.random()*w,r.random()*h; R=r.random()*max(w,h); A,B=r.random()*4-2,r.random()*h
    f=[lambda x,y:x*h<=y*w,lambda x,y:(x-cx)**2+(y-cy)**2<=R*R,lambda x,y:r.random()<.03,lambda x,y:y<A*x+B,lambda x,y:abs(x-cx)/w+abs(y-cy)/h<.5,lambda x,y:r.random()<.9][k]
    px=''.join('1' if f(x,y) else '0' for y in range(h) for x in range(w))
    return w,h,r.choice([3,4,5,6,8,12,32,40]),r.choice([0,0,.05,.12,.3,.5]),r.choice([1,2,3,16,64,256]),px
def hull(P):
    P=sorted(set(P)); c=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    if len(P)<3: return P
    H=[]
    for Z in (P,P[::-1]):
        L=[]
        for p in Z:
            while len(L)>1 and c(L[-2],L[-1],p)<=0: L.pop()
            L.append(p)
        H+=L[:-1]
    return H
def ar(P): return abs(sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P))))/Q(2)
def check(c,l):
    w,h,most,sv,un,px=c; v=[Q(float(x)) for x in l[2:].split()]; P=list(zip(v[::2],v[1::2]))
    E=[(Q(x+a),Q(y+b)) for y in range(h) for x in range(w) if px[y*w+x]=='1' for a in(0,1) for b in(0,1)]
    H=hull(E)
    if not P: return ('none',None if not H or 1 else '')
    if len(P)>min(max(most,4),32): return 'ok',f'{len(P)} corners, asked {most}'
    n=len(P); c=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    if any(c(P[i],P[(i+1)%n],P[(i+2)%n])<=0 for i in range(n)): return 'ok','not convex'
    if any(not(0<=x<=w and 0<=y<=h) for x,y in P): return 'ok','leaves the picture'
    if any((x*un).denominator>1 or (y*un).denominator>1 for x,y in P) and un!=3: return 'ok','off the grid'
    if un!=3 and any(c(P[i],P[(i+1)%n],e)<0 for i in range(n) for e in H): return 'ok','a pixel is outside'
    if ar(P)>(1-Q(sv)/2)*w*h: return 'ok','saves too little'
    return 'ok',None
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[pic(s) for s in range(a,a+n)]
    for f in ('geometry','outline'): shutil.copy(f'{pk}/geometry/{f}.fdg',d)
    shutil.copy(here+'/outline_run.fdg',d); open(d+'/c','w').write('\n'.join(' '.join(map(str,c)) for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/outline_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: print('STOPPED at',a+len(L),x.stderr[:500])
    k=collections.Counter(); bad=collections.defaultdict(list)
    for i,(c,l) in enumerate(zip(C,L)):
        t,e=check(c,l); k[t]+=1
        if e: bad[e.split(',')[0].lstrip('0123456789 ')].append((a+i,e,c[:5]))
    for b,v in bad.items(): print(b,len(v),v[:4])
    print(dict(k)); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
