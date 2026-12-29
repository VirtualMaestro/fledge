"""ground_model.py FLEDGE PACKAGES FIRST COUNT: navigation/ground on slabs and boxes: an updated ground is the same as a new one; each floor
has support, room and distance to walls and edges, and floors with much space around them are there. MODE=--interpret for that mode."""
import sys,os,random,subprocess,tempfile,shutil,math
def solid(c,area):
    x0,y0,z0,x1,y1,z1=c; v=lambda i:((x0,x1)[i&1],(y0,y1)[i>>1&1],(z0,z1)[i>>2]); out=[]
    for a,b,c,d in((0,1,5,4),(2,3,7,6),(0,1,3,2),(4,5,7,6),(0,2,6,4),(1,3,7,5)):
        for t in((a,b,c),(a,c,d)): out.append([*v(t[0]),*v(t[1]),*v(t[2]),area])
    return out
def case(seed):
    r=random.Random(seed); w,d=r.choice((6,10,16)),r.choice((6,10,16)); h=r.choice((20,40)); cell,step=r.choice((.25,.5,1.)),r.choice((.125,.25)); low=(r.choice((0,-2.)),r.choice((0,-1.)),r.choice((0,3.)))
    tall,climb,radius=r.choice((3,6,8)),r.choice((0,1,2,4)),r.choice((0,0,1,1,2)); X=lambda a:low[0]+a*cell; Y=lambda a:low[1]+a*step; Z=lambda a:low[2]+a*cell; fine=r.choice((1,1,.25)); wide=r.random()<.3; local=[0]
    if wide: w,d=r.choice((24,40)),r.choice((24,40)); radius=r.choice((1,2,3,5)); low=(0,0,0); cell=step=1.
    def slab():
        big=r.random()<(.05 if local[0] and wide else .35); a=lambda n:r.randrange(int(-2/fine),int(n/fine))*fine; x,z=(-1,-1) if big else (a(w),a(d)); u,v=(w+2,d+2) if big else (r.randrange(1,9-4*wide),r.randrange(1,9-4*wide)); y=r.randrange(0,h-4); return (x,y,z,x+u,y+r.choice((1,2,2)),z+v)
    world=lambda c:(X(c[0]),Y(c[1]),Z(c[2]),X(c[3]),Y(c[4]),Z(c[5]))
    slabs=[(slab(),r.choice((0,0,0,1,2,-1))) for _ in range(r.randrange(1,7))]
    def box():
        c=slab(); return (c[0],c[1]-r.randrange(0,4),c[2],c[3],c[4]+r.randrange(0,9),c[5]),r.choice((-1,-1,0,3,5))
    boxes=[box() for _ in range(r.randrange(0,4))]; ops=[]; ids=dict(enumerate(boxes)); nxt=len(boxes); cur=list(slabs)
    T=lambda S:','.join(' '.join(map(repr,t)) for c,a in S for t in solid(world(c),a)); B=lambda b:' '.join(map(repr,(*world(b[0]),b[1])))
    local[0]=1
    for _ in range(r.randrange(0,7)):
        k=r.random()
        if k<.35: b=box(); ids[nxt]=b; nxt+=1; ops.append('put:'+B(b))
        elif k<.55 and ids: i=r.choice(list(ids)); ids[i]=box(); ops.append(f'move:{i}:{B(ids[i])}')
        elif k<.7 and ids: i=r.choice(list(ids)); del ids[i]; ops.append(f'erase:{i}')
        else:
            i=r.randrange(len(cur)+1); old=cur[i:i+1]; new=[] if i<len(cur) and r.random()<.3 else [(slab(),r.choice((0,0,1,-1)))]; cur[i:i+1]=new; q=[world(c) for c,_ in old+new]
            if not cur: cur=old; continue
            ops.append(f'build:{min(c[0] for c in q)!r} {min(c[2] for c in q)!r} {max(c[3] for c in q)!r} {max(c[5] for c in q)!r}:{T(cur)}')
        if r.random()<.6+.4*wide: ops.append('update:')
    ops.append('update:'); S=(X(0),Y(0),Z(0),X(w),Y(h),Z(d),cell,step,tall*step,climb*step,radius*cell,1.,r.choice((4,5,8,32)))
    line=f'{" ".join(map(repr,S))};{T(slabs)};{",".join(map(B,boxes))};{"!".join(ops)}'
    return line,(w,d,h,tall,climb,radius),(slabs,boxes),(cur,list(ids.values()))
def away(c,x,z): return math.hypot(max(c[0]-x,0,x-c[3]),max(c[2]-z,0,z-c[5]))
def inner(c,x,z): return min(x-c[0],c[3]-x,z-c[2],c[5]-z)
def check(o,slabs,boxes,text):
    w,d,h,tall,climb,radius=o; bad=set(); cols=text.split(' '); reach=radius-1.5
    if len(cols)!=w*d: return ['columns']
    for i,t in enumerate(cols):
        x,z=i%w+.5,i//w+.5; F=[tuple(map(int,f.split(':'))) for f in t.split('/') if f]
        for y,room,area in F:
            if room<tall: bad.add('no room')
            if not any(away(c,x,z)<=1 and c[4]==y and(a>=0 or any(b>=0 and away(q,x,z)<=1 and abs(q[4]-y)<=2*climb+2 for q,b in slabs))for c,a in slabs): bad.add('no support')
            if any(c[1]<y+tall and c[4]>y+climb and away(c,x,z)<reach for c,_ in slabs) or any(c[1]<y+tall and c[4]>y and inner(c,x,z)>=.5 for c,_ in slabs): bad.add('in a wall')
            if radius and reach>0:
                for k in range(16):
                    u,v=x+reach*math.cos(k*math.pi/8),z+reach*math.sin(k*math.pi/8)
                    if not any(away(c,u,v)<=1 and abs(c[4]-y)<=climb*(radius+1) for c,_ in slabs): bad.add('over an edge')
            over=[b for b in boxes if b[0][1]<=y<=b[0][4] and inner(b[0],x,z)>=1]
            if any(b[1]<0 for b in boxes if b[0][1]+1<=y<=b[0][4]-1 and inner(b[0],x,z)>=1 and b is [q for q in boxes if q[0][1]-1<=y<=q[0][4]+tall and away(q[0],x,z)<=1][-1]): bad.add('in a closed box')
        for c,a in slabs:
            y=c[4]; need=radius+2
            if a<0 or y>=h or not(need<=x<=w-need and need<=z<=d-need) or inner(c,x,z)<need: continue
            if any(q!=c and q[1]<=y+tall+1 and q[4]>=y-climb-1 and away(q,x,z)<=need for q,_ in slabs): continue
            near=[b for b in boxes if away(b[0],x,z)<=need and b[0][1]-tall-1<=y<=b[0][4]+1]
            if any(b[1]<0 for b in near): continue
            f=[f for f in F if f[0]==y]
            if not f: bad.add('floor missing'); continue
            inside=[b for b in near if inner(b[0],x,z)>=1 and b[0][1]+1<=y<=b[0][4]-1]
            if len(near)==len(inside) and f[0][2]!=(inside[-1][1] if inside else max(b for q,b in slabs if q==c)): bad.add('area')
    return sorted(bad)
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; here=os.path.dirname(os.path.abspath(__file__))
    for f in('mesh','ground','crowd'): shutil.copy(f'{pk}/navigation/{f}.fdg',d)
    shutil.copy(here+'/ground_run.fdg',d); open(d+'/c','w').write('\n'.join(c[0] for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/ground_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.split('done\n')[:-1]
    if len(O)!=n: print('STOPPED at',a+len(O),(x.stdout[-200:]+x.stderr[-600:])); sys.exit(1)
    W={}; there=0
    for i,(c,t) in enumerate(zip(C,O)):
        L=t.splitlines(); bad=set()
        if L==['none']: bad.add('none')
        else:
            G=[l[7:] for l in L if l.startswith('floors ')]; bad|=set(check(c[1],*c[2],G[0]))|{b+' later' for b in check(c[1],*c[3],G[1])}; there+=G[0].count(':')//2
            if any(l.startswith('again') and l!='again true' for l in L): bad.add('update')
        for b in bad: W.setdefault(b,[]).append((len(c[0]),a+i))
    for b,v in sorted(W.items()): print(b,len(v),sorted(v)[:5])
    print(n,'grounds,',there,'floors,',len({s for v in W.values() for _,s in v}),'wrong'); shutil.rmtree(d)
