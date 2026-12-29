"""linear_model.py FLEDGE PACKAGES FIRST COUNT: packages/linear against exact fractions: `solve` gives an answer that is near the exact one, or
none where the page says so; vectors, rotations, places and curves are near the exact ones. MODE=--interpret for that mode."""
import sys,os,random,subprocess,tempfile,shutil,math
from fractions import Fraction as Q
ONE=1<<32; LIMIT=1<<62; SMALL=1<<16; TOP=(1<<63)-1
sat=lambda x:max(-TOP-1,min(TOP,x))
def cut(a,b): return abs(a)//abs(b)*(1 if (a<0)==(b<0) else -1)
def mat(r,h,w,kind):
    if kind==0: return [r.randint(-9,9)*ONE for _ in range(h*w)]
    if kind==1: return [r.randint(-ONE*4,ONE*4) for _ in range(h*w)]
    if kind==2: return [int(r.choice((-1,1))*2**r.uniform(10,62)) for _ in range(h*w)]
    if kind==3:
        a=[r.randint(-ONE,ONE) for _ in range(h*w)]
        for i in range(min(h,w)): a[i*w+i]+=r.choice((-1,1))*ONE*w
        return a
    k=2**r.uniform(0,29); return [int(r.uniform(-k,k)*ONE) for _ in range(h*w)]
def case(seed):
    r=random.Random(seed); op=r.choice(('solve','solve','least','least','multiply','inverse','determinant','cholesky','lu','qr','eigen','normal2','normal3','normal4','length','dot','cross','toward','turn','slerp','look','place','rotation','curve','ease','integrate','root')); k=r.randrange(5); n=r.choice((1,2,2,3,4,6,10))
    if op in('solve','lu','inverse','determinant'): h=w=n; m=r.randrange(1,3); a=mat(r,n,n,k); b=mat(r,n,m,r.randrange(5)); s=(n,n,n,m)
    elif op in('least','qr'): w=r.randrange(1,5); h=w+r.choice((0,1,3,60)); m=r.randrange(1,3); a=mat(r,h,w,k); b=mat(r,h,m,r.randrange(5)); s=(h,w,h,m)
    elif op=='multiply': w=n; h=r.randrange(1,4); m=r.randrange(1,4); a=mat(r,h,w,k); b=mat(r,w,m,r.randrange(5)); s=(h,w,w,m)
    elif op in('cholesky','eigen'):
        g=mat(r,n,n,r.choice((0,1,3))); a=[sum(g[i*n+l]*g[j*n+l] for l in range(n))//ONE for i in range(n) for j in range(n)]; b=[r.randint(1,ONE) for _ in range(n)]; s=(n,n,n,1)
        if r.random()<.3: q=mat(r,n,n,k); a=[q[min(i,j)*n+max(i,j)] for i in range(n) for j in range(n)]
    else:
        z=lambda:int(r.choice((-1,1))*2**r.uniform(0,63)) if r.random()<.2 else r.randint(-1000*ONE,1000*ONE); near=lambda:r.randint(-100*ONE,100*ONE); x=[near() for _ in range(13)]
        if op[:3] in('nor','len','dot','cro'): x=[sat(z()) for _ in range(13)]
        if op[:6]=='normal' and r.random()<.1: x=[r.choice((0,1,-1,-1,2,-2,TOP,-TOP-1)) for _ in range(13)]
        elif op[:6]=='normal' and r.random()<.4: e=r.randint(1,1<<r.randrange(1,40)); x=[r.randint(-e,e) for _ in range(13)]
        if op=='turn': x[6]=r.choice((r.randint(-3*ONE,3*ONE),r.randint(0,1000)))
        if op=='slerp':
            x[6],x[7]=r.randint(-ONE,ONE),r.randint(-ONE,ONE); x[8]=r.randint(0,ONE)
            if r.random()<.5: x[3:6]=x[:3]; x[7]=sat(x[6]+r.choice((1,-1))*int(2**r.uniform(0,31)))
        if op=='place': x[6:9]=[r.choice((-1,1))*int(2**r.uniform(24.5,36)) for _ in range(3)]; x[9]=r.randint(-ONE,ONE)
        if op=='rotation': x[3]=r.randint(-ONE,ONE)
        if op in('curve','ease'): x[12]=x[0]=r.choice((r.randint(0,ONE),r.randint(-ONE,2*ONE))); x[1]=r.randint(-100*ONE,100*ONE)
        if op=='integrate': x[2]=r.randint(-3*ONE,3*ONE); x[4]=r.choice((0,1,2,7,100,3000))
        if op=='root': x[2]=r.choice((-1,1))*r.randint(ONE//4,3*ONE); x[4]=r.choice((1,1,1000,0,ONE)); x[5]=r.choice((0,1,5,64,64,64))
        a,b,s=x,[],(1,)
    return op,s,a,b
class Beyond(Exception): pass
def ok(x):
    if abs(x)>LIMIT: raise Beyond
    return x
def lu(a,n):
    m=[[Q(a[i*n+j],ONE) for j in range(n)] for i in range(n)]; o=list(range(n)); odd=0; edge=False; L=Q(LIMIT,ONE)
    for k in range(n):
        p=max(range(k,n),key=lambda i:(abs(m[i][k]),-i)); v=abs(m[p][k])
        if v*ONE<SMALL*2:
            return None,(v*ONE<SMALL/2) and not edge
        if v*ONE<SMALL*16: edge=True
        if p!=k: m[k],m[p]=m[p],m[k]; o[k],o[p]=o[p],o[k]; odd^=1
        for i in range(k+1,n):
            f=m[i][k]/m[k][k]; m[i][k]=f
            for j in range(k+1,n):
                m[i][j]-=f*m[k][j]
                if abs(m[i][j])>L: return None,abs(m[i][j])>L*Q(1001,1000)
    return (m,o,odd),not edge
def check(c,t):
    op,s,a,b=c; bad=[]; none=t=='none'; G=None if none else t
    if op in('solve','inverse','determinant','lu','multiply','cholesky','qr','least','eigen'):
        h,w,_,m=s
        if any(abs(x)>LIMIT for x in a) or (op in('solve','multiply','least') and any(abs(x)>LIMIT for x in b)): return [] if none else ['takes too large values']
        A=[[Q(x,ONE) for x in a[i*w:i*w+w]] for i in range(h)]; big=max(1,max(abs(x) for x in a)/ONE)
        if not none: g=list(map(int,G.split()))
        if op=='multiply':
            e=[sum(a[i*w+k]*b[k*m+j] for k in range(w)) for i in range(h) for j in range(m)]; out=any(abs(x)>LIMIT*ONE*1.0000001 for x in e)
            if none: return [] if any(abs(x)>LIMIT*ONE*.9999999 for x in e) else ['no answer']
            return ['too large'] if out else [] if all(abs(x-y*ONE)<=2*ONE for x,y in zip(e,g)) else ['wrong']
        if op in('solve','inverse','determinant','lu'):
            f,sure=lu(a,h)
            if f is None: return ['answer without one'] if sure and not none else []
            M,o,odd=f; P=[M[i][i] for i in range(h)]; cond=float(big*max(1,max(1/abs(p) for p in P)))
            if op=='determinant':
                d=Q((-1)**odd); out=False
                for p in P: d*=p; out|=abs(d)*ONE>LIMIT*Q(999,1000)
                if none: return [] if out or not sure or cond>1e6 else ['no answer']
                if cond<1e4 and abs(float(d)-g[0]/ONE)>1e-9*h*h*cond*cond*max(1,abs(float(d))): return ['wrong']
                return []
            if op=='lu':
                if none: return [] if not sure or cond>1e6 or any(abs(x)*ONE>LIMIT*.99 for r in M for x in r) else ['no answer']
                x=g[:h*h]; o=g[h*h:h*h+h]; W=0
                for i in range(h):
                    for j in range(h):
                        v=sum((x[i*h+k] if k<i else ONE)*x[k*h+j] for k in range(min(i,j)+1)); W=max(W,abs(v/ONE-a[o[i]*h+j]))
                p=[i for i in range(h) for j in range(i) if o[j]>o[i]]
                return (['wrong'] if W>8*h*big+8 else [])+(['odd'] if len(p)%2!=g[-1] else [])
            if op=='inverse': m=h; b=[ONE*(i==j) for i in range(h) for j in range(h)]
            B=[Q(x,ONE) for x in b]; X=[0]*(h*m); out=False; L=Q(LIMIT,ONE)
            for j in range(m):
                y=[]
                for i in range(h): v=B[o[i]*m+j]-sum(M[i][k]*y[k] for k in range(i)); y.append(v); out|=abs(v)>L*Q(999,1000)
                z=[0]*h
                for i in range(h-1,-1,-1): v=y[i]-sum(M[i][k]*z[k] for k in range(i+1,h)); out|=abs(v)>L*Q(999,1000); z[i]=v/M[i][i]; out|=abs(z[i])>L*Q(999,1000)
                for i in range(h): X[i*m+j]=z[i]
            if none: return [] if out or not sure or cond>1e5 else ['no answer']
            xb=max(1,max(abs(float(v)) for v in X)); far=max(abs(sum(a[i*h+k]*g[k*m+j] for k in range(h))/ONE-b[i*m+j]) for i in range(h) for j in range(m))
            return ['wrong'] if far>64*h*h*big*(xb+big)*max(1,max(1/abs(float(p)) for p in P)) and far>16 else []
        if op=='cholesky':
            if any(a[i*h+j]!=a[j*h+i] for i in range(h) for j in range(i)): return [] if none else ['answer without one']
            f,sure=None,None; l=[[0.]*h for _ in range(h)]; low=1e99
            M=[r[:] for r in A]
            for k in range(h): # exact pivots without swaps
                low=min(low,float(M[k][k]))
                if low<=0: break
                for i in range(k+1,h):
                    f=M[i][k]/M[k][k]
                    for j in range(k,h): M[i][j]-=f*M[k][j]
            if none: return [] if low<1e-3*float(big) else ['no answer']
            if low<-1e-3*float(big): return ['answer without one']
            W=max(abs(sum(g[i*h+k]*g[j*h+k] for k in range(h))/ONE-a[i*h+j]) for i in range(h) for j in range(h))
            return ['wrong'] if W>8*h*(big+4) or any(g[i*h+j] for i in range(h) for j in range(i+1,h)) else []
        if op in('qr','least'):
            T=[[sum(A[k][i]*A[k][j] for k in range(h)) for j in range(w)] for i in range(w)]; v=[T[i][i] for i in range(w)]; M=[r[:] for r in T]; low=1e99
            for k in range(w):
                low=min(low,float(M[k][k])/max(1e-30,float(v[k])),float(M[k][k]))
                if M[k][k]==0: break
                for i in range(k+1,w):
                    f=M[i][k]/M[k][k]
                    for j in range(k,w): M[i][j]-=f*M[k][j]
            safe=low>1e-4 and float(max(v))<2**58
            if op=='qr':
                if none: return ['no answer'] if safe else []
                q=g[:h*w]; r=g[h*w:]; W=max(abs(sum(q[i*w+k]*r[k*w+j] for k in range(w))/ONE-a[i*w+j]) for i in range(h) for j in range(w)); O=max(abs(sum(q[k*w+i]*q[k*w+j] for k in range(h))/ONE-ONE*(i==j)) for i in range(w) for j in range(w)) if safe else 0
                return (['wrong'] if W>16*w*(big+1) else [])+(['not at right angles'] if O>1e7*h else [])
            y=[[sum(A[k][i]*Q(b[k*m+j],ONE) for k in range(h)) for j in range(m)] for i in range(w)]
            if not safe: return []
            M=[r[:]+z[:] for r,z in zip(T,y)]
            for k in range(w):
                for i in range(w):
                    if i!=k:
                        f=M[i][k]/M[k][k]
                        for j in range(k,w+m): M[i][j]-=f*M[k][j]
            X=[[float(M[i][w+j]/M[i][i]) for j in range(m)] for i in range(w)]; hard=max(1.,max(abs(x) for x in b)/ONE)*math.sqrt(h)*(1+max(map(max,[[abs(x) for x in r] for r in X])))*big
            if none: return [] if hard>2**28 else ['no answer']
            W=max(abs(X[i][j]-g[i*m+j]/ONE)/max(1,abs(X[i][j])) for i in range(w) for j in range(m)); B=max(1.,max(abs(x) for x in b)/ONE)
            return ['wrong'] if W>1e-8*h*float(big)*B/low else []
        if op=='eigen':
            if none: return [] if big>2**20 or any(a[i*h+j]!=a[j*h+i] for i in range(h) for j in range(i)) or not any(a) else ['no answer']
            val,res,conv,*x=g; W=max(abs(sum(a[i*h+k]*x[k] for k in range(h))-val*x[i])>>32 for i in range(h)); L=math.sqrt(sum(v*v for v in x))/ONE
            tr=sum(float(A[i][j])**2 for i in range(h) for j in range(h))
            return (['residual'] if abs(W-res)>4 and res<TOP else [])+(['converged'] if conv!=(res<=1000) else [])+(['length'] if abs(L-1)>1e-8*h+4/max(1,abs(val)) else [])+(['value'] if (val/ONE)**2>tr*1.0001+1e-6 else [])
    x=a; f=[v/ONE for v in x]; V=lambda i:f[3*i:3*i+3]; near=lambda p,q,e:all(abs(u-v)<=e for u,v in zip(p,q)); g=None if none else [v if v=='/' or v=='none' else int(v) for v in t.split()]
    dot=lambda p,q:sum(u*v for u,v in zip(p,q)); cross=lambda p,q:[p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0]]; L=lambda p:math.sqrt(dot(p,p)); U=lambda p:[v/L(p) for v in p]
    def rot(q,v): u=q[:3]; s=[2*k for k in cross(u,v)]; c=cross(u,s); return [v[i]+q[3]*s[i]+c[i] for i in range(3)]
    def quat(p,turns): p=U(p); h=math.pi*turns; return [k*math.sin(h) for k in p]+[math.cos(h)]
    mul=lambda a,b:[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]]
    if op[:6]=='normal':
        v=x[:int(op[6])]; n=sum(k*k for k in v)
        if not n: return [] if g==v else ['wrong']
        return [] if all((abs(q)-1.02)**2*n<=(p<<32)**2<=(abs(q)+1.02)**2*n or abs(q)<=1 and (p<<32)**2<=(abs(q)+1.02)**2*n for p,q in zip(v,g)) and all(p*q>=0 for p,q in zip(v,g)) else ['wrong']
    if op=='length': return [] if g[0]==min(TOP,math.isqrt(sum(k*k for k in x[:4]))) else ['wrong']
    if op=='dot': e=sum(p*q for p,q in zip(x[:4],x[4:8])); return [] if abs(g[0]-sat(cut(e,ONE)))<=1 else ['wrong']
    if op=='cross': return [] if all(abs(p-sat(cut(e,ONE)))<=1 for p,e in zip(g,cross(x[:3],x[3:6]))) else ['wrong']
    if op=='toward':
        d=[q-p for p,q in zip(V(0),V(1))]; l=L(d); k=0 if f[6]<=0 else min(1,f[6]/l) if l else 1; return [] if near([v/ONE for v in g],[p+q*k for p,q in zip(V(0),d)],2e-9) else ['wrong']
    if op in('turn','slerp','look','place','rotation'):
        if none: return [] if op=='look' and L(cross(U(V(0)),U(V(1))))<1e-4 else ['no answer']
        G=[v/ONE if isinstance(v,int) else v for v in g]
        if op=='turn': q=quat(V(0),f[6]); return [] if near(G[:4],q,3e-9) and near(G[4:],rot(q,V(1)),1e-6) else ['wrong']
        if op=='rotation': return [] if near(G[:4],G[4:],1e-8) or near(G[:4],[-v for v in G[4:]],1e-8) else ['wrong']
        if op=='look': z=U(V(0)); X=U(cross(V(1),V(0))); s=L(cross(U(V(1)),z)); return [] if near(rot(G,[0,0,1]),z,1e-7/s) and near(rot(G,[1,0,0]),X,1e-7/s) else ['wrong']
        if op=='slerp':
            a,b,s,n,m=[G[4*i:4*i+4] for i in range(5)]; c=dot(a,b); k=max(0,min(1,f[8]))
            if not near(m,U(mul(a,b)),4e-9): bad.append('product')
            if abs(c)>1e-6:
                e=[v*(1 if c>0 else -1) for v in b]; w=2*math.atan2(L([p-q for p,q in zip(a,e)]),L([p+q for p,q in zip(a,e)])); p=[u*(1-k)+v*k for u,v in zip(a,e)] if w<1e-6 else [(u*math.sin((1-k)*w)+v*math.sin(k*w))/math.sin(w) for u,v in zip(a,e)]
                if not near(s,U(p),2e-8): bad.append('slerp')
                if not near(n,U([u*(1-k)+v*k for u,v in zip(a,e)]),4e-9): bad.append('nlerp')
            return bad
        P=[]; cur=[]
        for v in G:
            if v=='/': P.append(cur); cur=[]
            else: cur.append(v)
        q,m,u,i=P; pt=cur; at,sc=V(0),V(2); ax=[rot(q,e) for e in([1,0,0],[0,1,0],[0,0,1])]
        if not near(m,[v for k in range(3) for v in [c*sc[k] for c in ax[k]]+[0]]+at+[1],1e-7): bad.append('place')
        if not near(pt,[p+a for p,a in zip(rot(q,[p*s for p,s in zip(V(1),sc)]),at)],1e-6+4e-9*100*max(map(abs,sc))): bad.append('point')
        tiny=min(map(abs,sc)); want=[c for k in range(3) for c in [ax[j][k]/sc[j] for j in range(3)]+[0]]+[-dot(ax[j],at)/sc[j] for j in range(3)]+[1]
        if u==['none']:
            if tiny>1/256: bad.append('unplace none')
        elif tiny<1/256-1e-9 or not near(u,want,1e-6/tiny): bad.append('unplace')
        if i==['none']:
            if tiny>1/100: bad.append('inverse none')
        elif not near(i,want,1e-5/tiny**2): bad.append('inverse')
        return bad
    if op=='curve':
        A,B,C,D=map(V,range(4)); u=max(0,min(1,f[12])); v=1-u; mix=lambda *w:[sum(k*p[i] for k,p in zip(w,(A,B,C,D))) for i in range(3)]; H=lambda a,b,c,d:[a[i]*(1-3*u*u+2*u**3)+b[i]*(3*u*u-2*u**3)+c[i]*(u**3-2*u*u+u)+d[i]*(u**3-u*u) for i in range(3)]; K=lambda a,b,c,d:[a[i]*(6*u*u-6*u)+b[i]*(6*u-6*u*u)+c[i]*(3*u*u-4*u+1)+d[i]*(3*u*u-2*u) for i in range(3)]; h=lambda p,q:[(j-i)/2 for i,j in zip(p,q)]
        want=H(A,B,C,D)+H(B,C,h(A,C),h(B,D))+mix(v**3/6,(3*u**3-6*u*u+4)/6,(3*v**3-6*v*v+4)/6,u**3/6)+mix(v**3,3*v*v*u,3*v*u*u,u**3)+K(A,B,C,D)+K(B,C,h(A,C),h(B,D))
        return [] if near([p/ONE for p in g],want,1e-6) else ['wrong']
    if op=='ease':
        u=max(0,min(1,f[0])); v=1-u; return [] if near([p/ONE for p in g],(u,u*u,1-v*v,2*u*u if u<v else 1-2*v*v,u*u*(3-2*u),u**3*(u*(6*u-15)+10)),1e-8) else ['wrong']
    if op=='integrate':
        if x[4]<1: return [] if none else ['wrong']
        p,q,k,c=f[:4]; return [] if abs(g[0]/ONE-(k*(q*q-p*p)/2+c*(q-p)))<1e-6 else ['wrong']
    if op=='root':
        p,q,k,c=f[:4]; F=lambda y:k*y+c
        if q<p or x[4]<=0 or x[5]<1 or F(p)*F(q)>1e-8: return [] if none else ['answer without one']
        if none: return ['no answer'] if F(p)*F(q)<-1e-8 else []
        z=-c/k; e=(max(x[4],2)/ONE+2e-9 if g[1] else (q-p)/2**min(x[5],62)+1e-8); return [] if abs(g[0]/ONE-z)<=e and (g[1] or x[5]<64) else ['wrong']
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]; here=os.path.dirname(os.path.abspath(__file__))
    for f in('linear','solve','numeric','curve'): shutil.copy(f'{pk}/linear/{f}.fdg',d)
    shutil.copy(here+'/linear_run.fdg',d); open(d+'/c','w').write('\n'.join(f'{o};{" ".join(map(str,s))};{" ".join(map(str,x+y))}' for o,s,x,y in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/linear_run.fdg',d+'/c'],capture_output=True,text=True); O=x.stdout.splitlines()
    if len(O)!=n: print('STOPPED at',a+len(O),C[min(len(O),n-1)][0],x.stdout[-200:]+x.stderr[-600:]); sys.exit(1)
    W={}; gave={}
    for i,(c,t) in enumerate(zip(C,O)):
        gave.setdefault(c[0],[0,0])[t!='none']+=1
        for b in check(c,t): W.setdefault((c[0],b),[]).append((len(c[2]),a+i))
    for b,v in sorted(W.items()): print(*b,len(v),sorted(v)[:5])
    print(n,'questions',len({s for v in W.values() for _,s in v}),'wrong; none/answer:',' '.join(f'{k} {u}/{v}' for k,(u,v) in sorted(gave.items()) if u)); shutil.rmtree(d)
