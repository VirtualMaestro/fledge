#!/usr/bin/env python3
"""bignum_model.py FLEDGE PACKAGES FIRST COUNT: packages/bignum against Python's exact numbers. Huge: 18 digits, half away from zero."""
import random,sys,os,subprocess,tempfile,shutil,collections
from fractions import Fraction as Q
from decimal import Decimal as D, getcontext
sys.set_int_max_str_digits(0); getcontext().prec=80; getcontext().Emax=10**17; getcontext().Emin=-10**17
here=os.path.dirname(os.path.abspath(__file__)); MAXE=10**15
def norm(neg,m,e): # m*10^e, m a Fraction or int >0, to 18 digits
    if m==0: return '0'
    m=Q(m)
    k=len(str(m.numerator))-len(str(m.denominator)); 
    while m>=Q(10)**(k+1): k+=1
    while m<Q(10)**k: k-=1
    d=m*Q(10)**(17-k); n=d.numerator//d.denominator
    if 2*(d-n)>=1: n+=1
    if n==10**18: n//=10; k+=1
    e+=k
    if e>MAXE: return 'none'
    if e<-MAXE: return '0'
    s=str(n).rstrip('0'); return ('-' if neg else '')+s[0]+('.'+s[1:] if len(s)>1 else '')+f'e{e}'
def val(s): # sign, integer m, exponent
    neg=s[0]=='-'; s=s.lstrip('+-'); a,_,e=s.lower().partition('e'); i,_,f=a.partition('.'); return neg,int(i+f),int(e or 0)-len(f)
def add(a,b):
    (na,ma,ea),(nb,mb,eb)=val(a),val(b)
    if ma==0: return norm(nb,mb,eb)
    if mb==0: return norm(na,ma,ea)
    if abs(ea-eb)>60: return norm(na,ma,ea) if ea>eb else norm(nb,mb,eb)
    e=min(ea,eb); x=(-ma if na else ma)*10**(ea-e)+(-mb if nb else mb)*10**(eb-e); return norm(x<0,abs(x),e)
def huge(r):
    d=r.choice([1,1,2,5,17,18,18,18,19,25]); k=r.randrange(6)
    m=''.join(r.choice('0123456789') for _ in range(d)) if k<3 else ''.join(r.choice('09') for _ in range(d)) if k==3 else '9'*d if k==4 else '1'+'0'*(d-1)
    if r.random()<.2 and d>1: m=m[:-1]+'5'
    e=r.choice([0,0,0,1,-1,3,-5,17,18,-18,r.randrange(-40,40),r.randrange(-40,40),300,308,309,-330,MAXE,-MAXE,r.randrange(-MAXE,MAXE)]); 
    if r.random()<.5: i=r.randrange(len(m)+1); m=m[:i]+'.'+m[i:]
    if m=='.' : m='0'
    return r.choice(['','','-','+'])+m+(f'e{e}' if e or r.random()<.1 else '')
def big(r): d=r.choice([1,2,8,9,10,17,18,19,27,40,300,2000,4104]); return str(int(r.choice(['9'*d,'1'+'0'*(d-1),''.join(r.choice('0123456789') for _ in range(d)),'1'+'0'*(d-1)])))
def case(s):
    r=random.Random(s); f=r.choice(['plus']*4+['minus']*4+['times']*3+['divided']*3+['compare','parse','floor','floor','rounded','root','root','power','log10','to_big','approx','bplus','bminus','btimes','bcompare','bdivided'])
    a,b=huge(r),huge(r)
    if r.random()<.5: # near each other
        n,m,e=val(a); b=f'{r.choice(["","-"])}{max(0,m+r.randrange(-3,4))}e{e-r.choice([0,0,0,1,2,3,16,17,18,19,20,21])}'
    if len(b.partition("e")[2].lstrip("-"))>16 or len(a.partition("e")[2].lstrip("-"))>16: a,b='1','2'
    # what parse keeps
    c=lambda x:norm(*val(x)); A,B=c(a),c(b); none='none' in(A,B)
    if none and f in('plus','minus','times','divided','compare','floor','rounded','root','power','log10','to_big','approx'): f='parse'
    va=vb=None
    if not none: va,vb=val(A),val(B)
    if f=='parse': return f'parse {a}',A
    if f=='plus': return f'plus {a} {b}',add(A,B)
    if f=='minus': return f'minus {a} {b}',add(A,(B[1:] if B[0]=='-' else '-'+B) if B!='0' else B)
    if f=='times': return f'times {a} {b}',norm(va[0]!=vb[0],va[1]*vb[1],va[2]+vb[2])
    if f=='divided': return f'divided {a} {b}',norm(va[0]!=vb[0],Q(va[1],vb[1]),va[2]-vb[2]) if vb[1] else 'none'
    sg=lambda v:(-1 if v[0] else 1)*(v[1]>0)
    if f=='compare':
        def key(z): # sign, then exponent and digits
            n,m,e=val(z); return (0,0,0) if not m else (-1,-e-len(str(m)),-Q(m,10**len(str(m)))) if n else (1,e+len(str(m)),Q(m,10**len(str(m))))
        x=(key(A)>key(B))-(key(A)<key(B)); return f'compare {a} {b}',lambda o,x=x:(int(o)>0)-(int(o)<0)==x
    if f=='floor':
        n,m,e=va
        if e>=0: return f'floor {a}',A
        q,z=(divmod(m,10**min(-e,60)) if -e<60 else (0,m)); q+=bool(n and z); return f'floor {a}',norm(n,q,0)
    if f=='rounded':
        k=r.randrange(1,20); n,m,e=va
        if not m or k>=18: return f'rounded {a} {k}',A
        l=len(str(m)); p=max(0,l-k); q=(2*m+10**p)//(2*10**p) if p else m; return f'rounded {a} {k}',(norm(n,q,e+p) if norm(n,q,e+p)!='none' else A)
    if f=='root':
        k=r.choice([1,2,2,2,3,5,64,0,65]); n,m,e=va
        if n or not 1<=k<=64: return f'root {a} {k}','none'
        if not m: return f'root {a} {k}','0'
        return f'root {a} {k}',('near',(D(m)*(D(10)**e))**(D(1)/k),D('4e-17')*k)
    if f=='power': k=r.choice([0,1,2,3,10,100,1000,10**6]); n,m,e=va; x=D(m)*D(10)**e; 
    if f=='power':
        if m==0: return f'power {a} {k}','0' if k else '1e0'
        L=k*(x.log10()); 
        if L>MAXE-2 or L<-MAXE+2: return f'power {a} 0','1e0'
        return f'power {a} {k}',('near',(x**k)*(-1 if n and k%2 else 1),D('2e-17')*(k+1))
    if f=='log10':
        n,m,e=va
        if n or not m: return f'log10 {a}','none'
        return f'log10 {a}',('abs',(D(m)*D(10)**e).log10(),D('6.1e-8'))
    if f=='to_big':
        n,m,e=va
        if n and m: return f'to_big {a}','none'
        if e+len(str(m))>4104: return f'to_big {a}','none'
        return f'to_big {a}',str(m*10**e if e>=0 else m//10**min(-e,60))
    if f=='approx': return f'approx {a}',lambda o,A=A:float(o)==float(A)
    a,b=big(r),big(r); x,y=int(a),int(b)
    if r.random()<.3: y=max(0,x+r.randrange(-2,3)); b=str(y)
    if len(b)>4104: b='1'; y=1
    T=lambda v:'none' if v<0 or len(str(v))>4104 else str(v)
    if f=='bplus': return f'bplus {a} {b}',T(x+y)
    if f=='bminus': return f'bminus {a} {b}',T(x-y)
    if f=='btimes': return f'btimes {a} {b}',T(x*y)
    if f=='bcompare': return f'bcompare {a} {b}',lambda o:(int(o)>0)-(int(o)<0)==(x>y)-(x<y)
    k=r.choice([0,-1,1,2,7,10,999999999,10**9,2**31-1,r.randrange(1,2**31)]); return f'bdivided {a} {k}',f'{x//k} {x%k}' if k>0 else 'none'
def right(o,w):
    if callable(w): return w(o)
    if isinstance(w,tuple):
        if o=='none': return False
        return abs(D(o)-w[1])<=w[2]*(abs(w[1]) if w[0]=='near' else 1)+(D('1e-17')*abs(w[1]) if w[0]=='abs' else 0)
    return o==w
if __name__=='__main__':
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); C=[case(s) for s in range(a,a+n)]
    for f in ('bignum','huge'): shutil.copy(f'{pk}/bignum/{f}.fdg',d)
    shutil.copy(here+'/bignum_run.fdg',d); open(d+'/c','w').write('\n'.join(c[0] for c in C)+'\n')
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/bignum_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: print('STOPPED at',a+len(L),x.stderr[:600],C[len(L)][0][:200] if len(L)<n else '')
    k=collections.Counter(); bad=collections.defaultdict(list)
    for i,((q,w),l) in enumerate(zip(C,L)):
        f=q.split()[0]; k[f]+=1
        if not right(l,w): bad[f].append((q[:90],l[:60],w if isinstance(w,str) and len(w)<80 else str(w)[:80]))
    for b,v in bad.items():
        print(b,len(v),'of',k[b]); [print('    ',z) for z in v[:5]]
    print(sum(k.values()),'questions',sum(map(len,bad.values())),'wrong'); shutil.rmtree(d); sys.exit(bool(bad) or x.returncode)
