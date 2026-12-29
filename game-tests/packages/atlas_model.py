#!/usr/bin/env python3
"""atlas_model.py FLEDGE PACKAGES FIRST COUNT (needs numpy): packages/atlas, checked pixel by pixel: every picture with its
repeated edge is on a page, the padding between them is empty, the sides are as the settings say."""
import random,sys,os,subprocess,tempfile,shutil,collections,numpy as np
here=os.path.dirname(os.path.abspath(__file__))
def order(seed):
    r=random.Random(seed); most=r.choice([32,64,64,100,128,130]); pad=r.choice([0,1,2,2,5]); ext=r.choice([0,0,1,2,4]); al=r.choice([0,1,1,1,4,8]); least=r.choice([0,4,16,16,64,most,most*2]); p2=r.randrange(2); tight=int(r.random()<.6)
    n=r.choice([1,1,2,3,5,10,25]); big=r.choice([8,20,40,most]); sp=[]; rows=[]; pics=[]
    for _ in range(n):
        w,h=r.randrange(1,big+1),r.randrange(1,big+1); rot=int(r.random()<.5); first=last=0; m=None
        if sp and r.random()<.2: w,h=sp[-1][:2]
        if r.random()<.6:
            k=r.randrange(4); m=[]
            if r.random()<.3 and tight: w,h=r.randrange(1,most+20),r.randrange(1,most+20)
            c=r.randrange(w+1); 
            for y in range(h):
                if k==0: a,b=0,min(w,y+1)
                elif k==1: a=r.randrange(w+1); b=r.randrange(w+1)
                elif k==2: a,b=c//2,c
                else: a,b=(0,w) if y in(0,h-1) else (w//2,w//2+1)
                if r.random()<.05: a,b=0,0
                m+= [a,b]
            first=len(rows); rows+=m; last=len(rows)
        sp.append((w,h,rot,first,last)); pics.append(m)
    g=[f'g{r.randrange(3)}' for _ in sp] if r.random()<.4 and n>1 else []; nm=[f'n{r.randrange(9)}' for _ in sp] if r.random()<.4 and n>1 else []
    j=lambda a:' '.join(map(str,a))
    return (most,pad,ext,al,least,p2,tight),sp,pics,';'.join([j([most,pad,ext,al,least,p2,tight]),j(x for s in sp for x in s),j(rows),','.join(g),','.join(nm)])
def mask(s,m):
    w,h=s[:2]; a=np.zeros((h,w),bool)
    if m is None: a[:]=1
    else:
        for y in range(h): a[y,m[2*y]:m[2*y+1]]=m[2*y]<m[2*y+1]
    return a
def grow(a,k):
    if k<=0: return a
    h,w=a.shape; o=np.zeros((h+2*k,w+2*k),bool)
    for dy in range(2*k+1): o[dy:dy+h,:w]|=a
    b=o.copy()
    for dx in range(1,2*k+1): o[:,dx:]|=b[:,:w+2*k-dx]
    return o
def check(st,sp,pics,line):
    most,pad,ext,al,least,p2,tight=st; least=min(least,most)
    if line.startswith('err'):
        if 'internal' in line: return line
        if 'does not fit' not in line: return line
        def big(s,m): # what it writes: shapes repeat at least one pixel
            e=grow(mask(s,m if tight else None),max(ext,1) if m is not None and tight else ext); y,x=np.nonzero(e)
            return len(y) and max(y.max()-y.min(),x.max()-x.min())+1>most
        return None if al>1 or any(big(s,m) for s,m in zip(sp,pics)) else 'refused: '+line
    a,b=line[3:].split(';'); S=list(map(int,a.split())); P=list(map(int,b.split())); P=[P[i:i+4] for i in range(0,len(P),4)]
    if len(P)!=len(sp): return 'places'
    for x in S:
        if x>most: return f'side {x} above {most}'
        if x<least: return f'side {x} below least_page {least}'
        if x!=most and (p2 and x&(x-1) or not p2 and x%4): return f'side {x}'
    pg=[np.zeros((S[2*i+1]+400,S[2*i]+400),np.uint8) for i in range(len(S)//2)]; O=200
    used=set()
    for (p,x,y,t),s,m in zip(P,sp,pics):
        if t and not s[2]: return 'turned'
        shape=m is not None and tight; a=mask(s,m if shape else None)
        if t: a=np.rot90(a,-1)
        k=max(ext,1) if shape else ext; e=grow(a,k); ys,xs=np.nonzero(e)
        if not len(ys): return 'empty placed' if 0 else None
        used.add(p); Y,X=y-k+O,x-k+O
        if y-k+ys.min()<0 or x-k+xs.min()<0 or y-k+ys.max()>=S[2*p+1] or x-k+xs.max()>=S[2*p]: return 'leaves the page'
        if al>1 and not tight and ((x-ext)%al or (y-ext)%al): return 'align'
        q=grow(e,pad); Y2,X2=Y-pad,X-pad
        if (pg[p][Y2:Y2+q.shape[0],X2:X2+q.shape[1]][q]).any(): return 'too near'
        pg[p][Y:Y+e.shape[0],X:X+e.shape[1]][e]=1
    if used!=set(range(len(S)//2)): return 'empty page'
def main(fl,pk,a,n):
    d=tempfile.mkdtemp(); C=[order(s) for s in range(a,a+n)]
    shutil.copy(pk+'/atlas/atlas.fdg',d); shutil.copy(here+'/atlas_run.fdg',d); open(d+'/c','w').write('\n'.join(c[3] for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/atlas_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines(); bad=collections.defaultdict(list); tot=collections.Counter()
    if x.returncode: print('STOPPED at',a+len(L),x.stderr[:500],L[-1][:300] if L else '')
    for i,(c,l) in enumerate(zip(C,L)):
        tot[l[:3]]+=1; w=check(*c[:3],l)
        if w: bad[' '.join(z for z in w.split() if not z.isdigit())[:60]].append((a+i,w))
    for k,v in bad.items(): print(len(v),v[:4])
    shutil.rmtree(d); print(dict(tot),sum(map(len,bad.values())),'bad'); return bad or x.returncode
if __name__=='__main__': sys.exit(bool(main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))))
