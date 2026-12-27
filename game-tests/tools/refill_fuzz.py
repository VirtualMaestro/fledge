#!/usr/bin/env python3
"""Random programs around `x.items = filter(x.items, f)`: arrays that are filtered or cut in place while loops, calls and
variables hold their items, or now and then the array itself. The interpreter gives the right answer.
Usage: python3 refill_fuzz.py COMPILER FROM TO [run|release|asan]    (env: ROUNDS, J (jobs), SECS (stops after), SHOW=1 prints one)
asan: C of a release build under AddressSanitizer, where freed memory is poisoned. Counts "active": tn_drop_rest is used."""
import concurrent.futures as cf,os,random,resource,subprocess,sys,tempfile,time
HEAD='''struct %(T)s { n: int, xs: [int], sub: Sub, name: str, mate: %(T)s? }
struct Has%(T)s { all: [%(T)s], pool: [%(T)s], best: %(T)s?, last: %(T)s, sum: int }
fn new%(T)s(i: int) -> %(T)s = %(T)s { n: i, xs: [i, i+1], sub: Sub { ys: [i], tag: "t"+str(i) }, name: "n"+str(i), mate: none }
fn see%(T)s(g: G, x: %(T)s) {
	g.h = (g.h*7+x.n+x.xs[0]*3+len(x.xs)+x.sub.ys[0]*5+len(x.sub.tag)+len(x.name))%%1000003
	if let m = x.mate { g.h = (g.h*3+m.xs[0]+m.sub.ys[0])%%1000003 }
}
'''
class P:
    def __init__(s,seed):
        s.r=random.Random(seed); s.k=0; s.nf=s.r.randint(1,4); s.ts=['A','B'][:s.r.randint(1,2)]
        s.alias=s.r.choice([0,0,0,.05,.15]); s.links=s.r.choice([0,.3,.7]); s.linker=[s.r.random()<s.links for _ in range(s.nf)]; s.ret=[s.r.choice(['','',*s.ts]) for _ in range(s.nf)]; s.item=[s.r.choice(['',*s.ts]) for _ in range(s.nf)]
        s.w=[s.r.choice([0,1,1,2]) for _ in range(12)]; s.w[0]+=2; s.w[1]+=1
    def c(s,*a): return s.r.choice(a)
    def v(s,p='v'): s.k+=1; return f'{p}{s.k}'
    def arr(s,c,t):
        return s.c(f'g.{t.lower()}.all',f'g.{t.lower()}.all',f'g.{t.lower()}.pool') if s.r.random()<.75 or not c['hosts'] else s.r.choice(c['hosts'])+f'.{t.lower()}s'
    def it(s,c,t,new=.4):
        own=[v for v,q in c['items'] if q==t]; x=s.r.random()
        if own and x<.35: return s.r.choice(own)
        if x<.35+new:
            f=[k for k in range(c['me']) if s.ret[k]==t]
            return s.call(c,s.r.choice(f)) if f and s.r.random()<.4 else f'new{t}(i)'
        a=s.arr(c,t); return f'{a}[i%len({a})]' if False else f'pick{t}({a}, i)' if s.r.random()<s.alias else f'new{t}(i+{s.r.randint(1,9)})'
    def call(s,c,k):
        q=s.item[k]
        if q and s.linker[k] and s.r.random()<.85: return f'f{k}(g, i, {s.c("g.%s.last"%q.lower(),"g.hosts[0].%ss[0]"%q.lower())})'
        return f'f{k}(g, i'+(f', {s.it(c,q)}' if q else '')+')'
    def refill(s,a):
        v=s.v('x')
        return s.c(f'{a} = filter({a}, {v} => ({v}.n+i)%{s.c(2,3,4)}!={s.c(0,1)})',f'{a} = filter({a}, {v} => {v}.n%3!=i%3)',f'{a} = filter({a}, {v} => len({v}.xs)<{s.c(3,4)})',f'if len({a})>2 {{ {a} = {a}[1..] }}',f'if len({a})>2 {{ {a} = {a}[..len({a})-1] }}',f'if len({a})>3 {{ {a} = {a}[1..3] }}')
    def fill(s,a,t): return f'while len({a})<{s.c(3,4,5)} {{ push({a}, new{t}(i{s.c("","+len("+a+")")})) }}'
    def stmt(s,c,d):
        t=s.r.choice(s.ts); a=s.arr(c,t); k=s.r.choices(range(12),s.w)[0]; v=s.v(); some=f'len({a})>0'
        if s.r.random()<s.alias:
            return s.c(f'let {v} = {a}\n{s.block({**c,"arrs":[]},d+1)}\nfor {v}e in {v} {{ see{t}(g, {v}e) }}',f'g.{t.lower()}.pool = {a}',f'push(g.old{t}, {a})\nif len(g.old{t})>2 {{ remove(g.old{t}, 0) }}',f'walk{t}(g, {a}, i)',f'if len(g.old{t})>0 {{ for {v} in g.old{t}[0] {{ see{t}(g, {v}) }} }}',f'let {v}: fn() -> int = () => len({a})\n{s.refill(a)}\ng.h += {v}()',f'g.by{t}["k"] = {a}',f'if {some} {{ g.{t.lower()}.best = {a}[0] }}')
        if k in (0,1): return s.refill(a)+('\n'+s.fill(a,t) if s.r.random()<.7 else '')
        if k==2: return f'if len({a})>1 {{ {a}[i%(len({a})-1)] = pop({a}) }}'
        if k==3: return s.c(f'push({a}, {s.it(c,t,.9)})',f'insert({a}, 0, {s.it(c,t,.9)})',f'if {some} {{ {s.c("pop(%s)","remove(%s, 0)")%a} }}')+f'\nwhile len({a})>9 {{ pop({a}) }}'
        if k==4: return f'if {some} {{ {a}[{s.c("0","i%%len(%s)"%a,"len(%s)-1"%a)}] = {s.it(c,t,.9)} }}'
        if k==5: return f'if {some} {{ {a}[0].{s.c("xs = [i, 2, 3]","sub = Sub { ys: [i], tag: str(i) }","name = str(i)","mate = none",f"mate = new{t}(i)")} }}'
        if k==6 and d<3:
            b=s.block({**c,'items':c['items']+[(v,t)]},d+1); e=s.c('','',f'if {v}.n%7==0 {{ break }}\n',f'if {v}.n%5==0 {{ continue }}\n')
            return f'for {v} in {a} {{\n{e}{b}\nsee{t}(g, {v})\n}}'
        if k==7 and d<3: return f'for {v} in 0..{s.c(2,3)} {{\n{s.block(c,d+1)}\n}}'
        if k==8 and d<3: return f'if {some} {{\nlet {v} = {a}[{s.c("0","len(%s)-1"%a)}]\n{s.block({**c,"items":c["items"]+[(v,t)]},d+1)}\nsee{t}(g, {v})\n}}'
        if k==9: return f'if {some} {{ let {v} = {s.c("pop(%s)","remove(%s, 0)")%a}\n{s.refill(a)}\nsee{t}(g, {v})\n{s.c("",f"push({a}, {v})")} }}'
        if k==10 and d<2: return f'for {v}h in g.hosts {{\n{s.block({**c,"hosts":c["hosts"]+[v+"h"]},d+1)}\n}}'
        if c['me']:
            f=s.r.randrange(c['me']); x=s.call(c,f); q=s.ret[f]
            return (s.c(f'see{q}(g, {x})',f'let {v} = {x}\n{s.stmt({**c,"items":c["items"]+[(v,q)]},d+1)}\nsee{q}(g, {v})') if q else x)
        return s.refill(a)
    def link(s,c):
        # stores of what exists, and now and then of something new, in a function that does little else
        t=s.r.choice(s.ts); v=s.v('t'); a=s.arr(c,t); old=[x for x,q in c['items'] if q==t]; e=s.r.choice(old) if old else None
        last=s.r.random()<.5; to=f'g.{t.lower()}.last' if last else s.c(f'g.{t.lower()}.best',f'{e}.mate' if e else f'g.{t.lower()}.best')
        val=s.r.choice([e]*4+[None]) if e else None
        if val is None and last: return s.c(f'let {v} = new{t}(i)\n{to} = {v}',f'if len({a})>0 {{ {to} = {a}[0] }}',*[f'{to} = {to}']*3,f'var {v} = {to}\nif i%3==1 {{ {v} = new{t}(i) }}\n{to} = {v}')
        if val is None: return s.c(f'let {v} = new{t}(i)\n{to} = {v}',f'{to} = none',f'{to} = g.{t.lower()}.best',f'if len({a})>0 {{ {to} = {a}[0] }}',f'var {v}: {t}? = g.{t.lower()}.best\nif i%3==1 {{ {v} = new{t}(i) }}\n{to} = {v}')
        return s.c(f'{to} = {val}',f'if i%2==0 {{ {to} = {val} }} else {{\nlet {v} = new{t}(i)\n{to} = {v}\n}}',f'let {v} = {val}\n{to} = {v}')
    def block(s,c,d): return '\n'.join(s.stmt(c,d) for _ in range(s.r.randint(1,3 if d else 5)))
    def prog(s,n):
        L=''.join(f'{t.lower()}s: [{t}], ' for t in s.ts)
        o='struct Sub { ys: [int], tag: str }\n'+''.join(HEAD%{'T':t} for t in s.ts)+f'struct Host {{ {L}k: int }}\nstruct G {{ '+''.join(f'{t.lower()}: Has{t}, old{t}: [[{t}]], by{t}: {{str: [{t}]}}, ' for t in s.ts)+'hosts: [Host], h: int }\n'
        for t in s.ts:
            if s.alias: o+=f'fn walk{t}(g: G, a: [{t}], i: int) {{\n{s.refill("g."+t.lower()+".all")}\nfor x in a {{ see{t}(g, x) }}\n}}\nfn pick{t}(a: [{t}], i: int) -> {t} = len(a)>0 ? a[i%len(a)] : new{t}(i)\n'
        for f in range(s.nf):
            q=s.item[f]; r=s.ret[f]; c={'me':f,'items':[('p',q)] if q else [],'hosts':[]}
            b='\n'.join(s.link(c) for _ in range(s.r.randint(1,3))) if s.linker[f] else s.block(c,0)
            o+=f'fn f{f}(g: G, i: int'+(f', p: {q}' if q else '')+')'+(f' -> {r}' if r else '')+f' {{\n{b}\n'+(f'if i%5==0 {{ return new{r}(i+1) }}\n' if r and s.r.random()<.3 else '')+(f'return {s.it(c,r,.9)}\n' if r else '')+'}\n'
        ini='' if s.r.random()<.7 else ''.join(f'g.{t.lower()}.pool = map(range(0, 3), i => new{t}(i))\n' for t in s.ts)
        H=lambda e:', '.join(f'{t.lower()}s: {e%t}' for t in s.ts)
        o+='fn main() {\nlet g = G { '+''.join(f'{t.lower()}: Has{t} {{ all: map(range(0, 4), i => new{t}(i)), pool: [], best: none, last: new{t}(0), sum: 0 }}, old{t}: [], by{t}: {{}}, ' for t in s.ts)+f'hosts: map(range(0, 2), k => Host {{ {H("map(range(0, 3), i => new%s(i))")}, k: k }}), h: 1 }}\n{ini}'
        o+=f'for i in 0..{n} {{\nlet waste = map(range(0, 9+i%30), k => new{s.ts[0]}(5000+k))\ng.h += len(waste)\n{s.block({"me":s.nf,"items":[],"hosts":[]},0)}\n'+''.join(f'while len({a})>12 {{ pop({a}) }}\nfor x in {a} {{ see{t}(g, x) }}\n' for t in s.ts for a in (f'g.{t.lower()}.all',f'g.{t.lower()}.pool'))+'for h in g.hosts { '+'; '.join(f'if len(h.{t.lower()}s)==0 {{ push(h.{t.lower()}s, new{t}(i)) }}; for x in h.{t.lower()}s {{ see{t}(g, x) }}; while len(h.{t.lower()}s)>12 {{ pop(h.{t.lower()}s) }}' for t in s.ts).replace('; ','\n')+' }\n'
        o+=''.join(f'if let b = g.{t.lower()}.best {{ see{t}(g, b) }}\nsee{t}(g, g.{t.lower()}.last)\n' for t in s.ts)+f'if i%{max(1,n//8)}==0 {{ print(g.h) }}\n}}\nprint(g.h)\n}}\n'
        return o
C,A,B=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); MODE=sys.argv[4] if len(sys.argv)>4 else 'run'; N=int(os.environ.get('ROUNDS','80'))
if os.environ.get('SHOW'): print(P(A).prog(N)); sys.exit()
def run(c,d,t=20):
    e=dict(os.environ,ASAN_OPTIONS='detect_leaks=0',FLEDGE_THREADS='1')
    try: r=subprocess.run(c,cwd=d,capture_output=True,text=True,timeout=t,env=e,preexec_fn=None if MODE=='asan' and c[0].endswith('/x') else (lambda: resource.setrlimit(resource.RLIMIT_AS,(3<<30,3<<30)))); return r.returncode,r.stdout[-3000:],r.stderr[-1500:]
    except subprocess.TimeoutExpired: return 'slow','',''
def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg','w').write(P(seed).prog(N)); w=run([C,'run','--interpret','x.fdg'],d)
        if w[0]=='slow': return seed,'slow'
        if '"errors"' in w[1]: return seed,'refused '+w[1][:200]
        if MODE=='run': g=run([C,'run','x.fdg'],d); act=''
        else:
            b=run([C,'build','--release','x.fdg','-o','x','--emit-c','x.c'],d,60)
            if b[0]: return seed,'WRONG build '+b[1][:200]
            act=' active' if open(d+'/x.c').read().count(' tn_drop_rest(')>1 else ''
            if MODE=='asan':
                b=run(['clang','-O0','-fwrapv','-fsanitize=address','-w','x.c','-o','x','-lm','-pthread'],d,60)
                if b[0]: return seed,'refused clang '+b[2][:200]
            g=run([d+'/x'],d)
        if g[0]=='slow': return seed,'slow'
        return seed,('ok'+act if g[:2]==w[:2] else 'refused' if 'out of memory' in w[1]+w[2]+g[1]+g[2] else 'WRONG '+(g[1][-100:]+g[2][:300]).replace('\n',' '))
END=time.time()+float(os.environ.get('SECS','1e9')); n={}
with cf.ThreadPoolExecutor(int(os.environ.get('J','4'))) as ex:
    for s,r in ex.map(lambda x: one(x) if time.time()<END else (x,'notrun'),range(A,B)):
        k=r if r.startswith('ok') else r.split()[0]; n[k]=n.get(k,0)+1
        if k=='WRONG' and n[k]<9 or k=='refused' and n[k]<4: print(s,r[:330],flush=True)
print(n)
