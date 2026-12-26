import random,subprocess,sys,math
from fractions import Fraction as Fr
try:
    import mpmath as mp; mp.mp.prec=200
except ImportError: sys.exit('no mpmath')
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); S=1<<32; LO=-(1<<63); HI=(1<<63)-1
def g():
    k=R.randrange(8)
    if k==0: return R.choice([0,1,-1,LO,HI,LO+1,S,-S,S//2,-S//2,S//4,3*S//4,S//2-1,S//2+1])
    if k<3: return R.randrange(LO,HI+1)
    if k<6: return R.randrange(-4*S,4*S)
    return R.randrange(-2000,2000)
T=[(g(),g(),R.choice([g(),R.randrange(-S,S+1)])) for _ in range(N)]
f='fx%s.txt'%sys.argv[1]; open(f,'w').write('\n'.join('%d %d %d'%t for t in T))
r=subprocess.run(['./fx',f],capture_output=True,text=True); L=r.stdout.split('\n')[:-1]; print(len(T),len(L),r.stderr[:300])
sat=lambda x,lo=LO,hi=HI:max(lo,min(hi,x))
tz=lambda q:int(q) # Fraction int truncates toward zero
def near(x): return int(mp.nint(x))
nm='add sub mul div neg abs floor round sqrt lerp whole sin cos atan2 asin acos tan ratio parse a16 s16 m16 d16 n16'.split()
bad={}
def rep(n,t,got,w): bad.setdefault(n,[]).append((t,got,w))
for (a,b,c),l in zip(T,L):
    p=l.split(' '); o=list(map(int,p[:-2])); A,B=Fr(a,S),Fr(b,S); C=max(Fr(0),min(Fr(1),Fr(c,S)))
    h=lambda x: int(math.floor(abs(x)+Fr(1,2)))*(1 if x>=0 else -1)
    w={'add':sat(a+b),'sub':sat(a-b),'mul':sat(tz(Fr(a*b,S))),'neg':sat(-a),'abs':sat(abs(a)),'floor':sat((a//S)*S),'round':sat(h(A)*S),'sqrt':math.isqrt(a*S) if a>0 else 0,
       'lerp':sat(tz((A+(B-A)*C)*S)),'whole':(tz(A),a//S),'parse':a}
    if b: w['div']=sat(tz(Fr(a*S,b))); w['ratio']=sat(tz(Fr(a*S,b)))
    th=mp.mpf(a%S)/S*2*mp.pi; w['sin']=near(mp.sin(th)*S); w['cos']=near(mp.cos(th)*S)
    if a or b: w['atan2']=near(mp.atan2(a,b)/(2*mp.pi)*S)
    C1=max(-S,min(S,c)); w['asin']=near(mp.asin(mp.mpf(C1)/S)/(2*mp.pi)*S); w['acos']=near(mp.acos(mp.mpf(C1)/S)/(2*mp.pi)*S)
    if abs(mp.cos(th))>1e-30:
        tv=mp.tan(th)
        if abs(tv)<16: w['tan']=near(tv*S)
    x,y=a>>32,b>>32; q=1<<16; l3,h3=-(1<<31),(1<<31)-1
    w.update(a16=sat(x+y,l3,h3),s16=sat(x-y,l3,h3),m16=sat(tz(Fr(x*y,q)),l3,h3),n16=sat(-x,l3,h3))
    if y: w['d16']=sat(tz(Fr(x*q,y)),l3,h3)
    for n,v in zip(nm,o):
        if n not in w: continue
        if isinstance(w[n],tuple):
            if v not in w[n]: rep(n,(a,b,c),v,w[n])
        elif v!=w[n]: rep(n+('~1' if abs(v-w[n])==1 else ''),(a,b,c),v,w[n])
    if float(p[-1])!=a/S: rep('float',(a,b,c),p[-1],a/S)
    if h(Fr(p[-2])*S)!=a: rep('text',a,p[-2],'')
for n,x in bad.items(): print(n,len(x),x[:3])
