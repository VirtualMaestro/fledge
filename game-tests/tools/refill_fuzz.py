#!/usr/bin/env python3
"""Random programs around `x.items = filter(x.items, f)`: arrays that are filtered or cut in place while loops, calls and
variables hold their items, or now and then the array itself. The interpreter gives the right answer.
Usage: python3 refill_fuzz.py COMPILER FROM TO [run|release|asan]    (env: ROUNDS, J (jobs), SECS (stops after), SHOW=1 prints one,
GEN=leave: small programs where functions drop what the round of the caller still holds)
asan: C of a release build under AddressSanitizer, where freed memory is poisoned. Counts "active": tn_drop_rest is used."""
import concurrent.futures as cf,os,random,resource,subprocess,sys,tempfile,time
HEAD='''struct %(T)s { n: int, xs: [int], sub: Sub, name: str, mate: %(T)s? }
struct Has%(T)s { all: [%(T)s], pool: [%(T)s], best: %(T)s?, last: %(T)s, sum: int }
fn new%(T)s(i: int) -> %(T)s = %(T)s { n: i, xs: i%%7==3 ? array(1500, i) : [i, i+1], sub: Sub { ys: [i], tag: "t"+str(i) }, name: "n"+str(i), mate: none }
fn see%(T)s(g: G, x: %(T)s) {
	g.h = (g.h*7+x.n+x.xs[0]*3+len(x.xs)+x.sub.ys[0]*5+len(x.sub.tag)+len(x.name))%%1000003
	if let m = x.mate { g.h = (g.h*3+m.xs[0]+m.sub.ys[0])%%1000003 }
}
'''
class P:
    def __init__(s,seed):
        s.r=random.Random(seed); s.k=0; s.nf=s.r.randint(1,4); s.ts=['A','B'][:s.r.randint(1,2)]
        s.alias=s.r.choice([0,0,0,.05,.15]); s.links=s.r.choice([0,.3,.7]); s.linker=[s.r.random()<s.links for _ in range(s.nf)]; s.ret=[s.r.choice(['','',*s.ts]) for _ in range(s.nf)]; s.item=[s.r.choice(['',*s.ts]) for _ in range(s.nf)]
        s.w=[s.r.choice([0,1,1,2]) for _ in range(14)]; s.w[0]+=2; s.w[1]+=1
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
        t=s.r.choice(s.ts); a=s.arr(c,t); k=s.r.choices(range(14),s.w)[0]; v=s.v(); some=f'len({a})>0'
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
        if k==12:
            # an array made here takes items of another one, which the caller may hold
            b=s.arr(c,t); r=f'{a} = [{s.c("new%s(i)"%t,"new%s(i), new%s(i+1)"%(t,t),"")}]'
            if a==b: return r+'\n'+s.fill(a,t)
            return s.c(r+'\n','')+f'if len({b})>0 && {some} {{ {a}[0] = {s.c("pop(%s)","remove(%s, 0)")%b} }}'+s.c('',f'\nif {some} {{ push({a}[0].xs, i) }}',f'\nif len({b})>0 {{ push({a}, pop({b})) }}')+s.c('','\n'+s.fill(b,t))
        if k==13 and d<3:
            p=s.c('xs','sub.ys'); return f'if {some} {{\nlet {v} = {a}[{s.c("0","len(%s)-1"%a)}].{p}\n{s.block(c,d+1)}\ng.h = (g.h*3+{v}[0]+{v}[len({v})-1])%1000003\n}}'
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
class Leave:
    '''Small programs: functions with loops move and drop what the round of the caller made and still holds.'''
    def __init__(s,seed): s.r=random.Random(seed); s.k=0; s.nf=s.r.randint(1,3); s.big=s.r.choice([1,2,3,9,1500]); s.on=[x for x in range(18) if s.r.random()<.45] or [0]
    def c(s,*a): return s.r.choice(a)
    def new(s): return f'U {{ id: i, path: array({s.c(1,2,3,s.big)}, i) }}'
    def row(s): return s.c('[i]','[i, i+1]',f'array({s.big}, i)')
    def st(s,d,me):
        s.k+=1; v=f'v{s.k}'; a,b=s.r.sample(['g.q','g.l'],2); x=s.r.choice(s.on+[18,19,20])
        return [lambda: f'if len({b})>0 && len({a})>0 {{ {a}[0] = pop({b}) }}',lambda: f'if len({b})>0 {{ push({a}, {s.c("pop(%s)","remove(%s, 0)")%b}) }}',lambda: f'if len({b})>0 {{ {a} = [{s.new()}, pop({b})] }}',
          lambda: f'{a} = filter({a}, x => {s.c("x.id>=0","(x.id+i)%2==0","len(x.path)<3")})',lambda: f'if len({a})>1 {{ {a} = {a}[{s.c("1..","0..1","..len(%s)-1"%a)}] }}',lambda: f'if len({b})>0 {{ g.cur = pop({b}) }}',lambda: 'if len(g.rows)>0 { g.cur.path = pop(g.rows) }',
          lambda: 'if len(g.rows)>0 { g.cur = U { id: i, path: remove(g.rows, 0) } }',lambda: f'if len({a})>0 {{ push({a}[0].path, i) }}',lambda: 'push(g.cur.path, i)',lambda: f'if len({a})>0 {{ {a}[0].path = {s.row()} }}',lambda: f'if len({a})>0 {{ {a}[0] = {s.new()} }}',
          lambda: f'if len({a})>0 {{ let {v} = pop({a})\npush({v}.path, i)\n{s.c("g.cur = "+v,f"push({b}, {v})",f"g.h += {v}.path[0]")} }}',lambda: f'if len({a})>1 {{ {a}[0] = pop({a}) }}',
          lambda: f'g.m = {{}}\ng.m["k"+str(i%{s.c(3,10,100)})] = {s.new()}\ng.t["q"+str(i)] = "v"+str(i)',lambda: f'if len({b})>0 {{ g.m["p"+str(i%3)] = pop({b}) }}',lambda: s.c('g.t = {}','g.t["k"+str(i%7)] = str(i*1001)','g.tags = [str(i), "a"+str(i*77)]\ng.t[g.tags[0]] = g.tags[1]'),lambda: s.c('if has(g.m, "p1") { g.cur = g.m["p1"]\nremove(g.m, "p1") }','if has(g.m, "p0") { push(g.m["p0"].path, i) }','if len(g.m)>4 { g.m = {} }'),
          lambda: f'{a} = [{s.c(s.new(),"")}]',lambda: f'push({a}, {s.new()})\nif len({a})>6 {{ {a} = [] }}',lambda: s.c(f'g.cur = {s.new()}',f'push(g.rows, {s.row()})\nif len(g.rows)>5 {{ g.rows = [] }}')][x]() if s.r.random()<.8 or d>2 else (f'for {v} in 0..{s.c(2,3)} {{\n{s.b(d+1,me)}\n}}' if not me or s.r.random()<.5 else f'f{s.r.randrange(me)}(g, i)')
    def b(s,d,me): return '\n'.join(s.st(d,me) for _ in range(s.r.randint(1,3)))
    def prog(s,n):
        o='struct U { id: int, path: [int] }\nstruct G { q: [U], l: [U], cur: U, rows: [[int]], m: {str: U}, t: {str: str}, tags: [str], h: int }\nfn see(g: G, a: [int]) { g.h = (g.h*31+len(a)+a[0]*7+a[len(a)-1])%1000003 }\n'
        for f in range(s.nf): o+=f'fn f{f}(g: G, i: int) {{\n{s.c("",s.b(1,f)+chr(10))}for k in 0..{s.c(2,3,4)} {{\n{s.b(1,f)}\n}}\n}}\n'
        o+=f'fn main() {{\nlet g = G {{ q: [], l: [], cur: U {{ id: 0, path: [0] }}, rows: [], m: {{}}, t: {{}}, tags: [], h: 1 }}\nfor i in 0..{n} {{\n'
        o+=s.c(f'g.q = [{s.new()}, {s.new()}]\n',f'push(g.q, {s.new()})\n')+s.c('',f'g.rows = [{s.row()}, {s.row()}]\n',f'g.cur = {s.new()}\n')+s.c('',s.b(0,0)+'\n')
        hs=[]
        for k in range(s.r.randint(1,3)):
            e=s.c('g.q[len(g.q)-1].path','g.cur.path','(len(g.rows)>0 ? g.rows[0] : g.cur.path)','(len(g.l)>0 ? g.l[0].path : g.cur.path)','(has(g.m, "p1") ? g.m["p1"].path : g.cur.path)','(len(g.q)>0 ? g.q[0].path : g.cur.path)') if k or s.r.random()<.5 else '(len(g.q)>0 ? g.q[0].path : g.cur.path)'
            if e.startswith('g.q'): e='(len(g.q)>0 ? g.q[len(g.q)-1].path : g.cur.path)'
            o+=f'let h{k} = {e}\n'; hs.append(f'h{k}')
        for _ in range(s.r.randint(1,3)): o+=s.c(f'f{s.nf-1}(g, i)',f'f{s.r.randrange(s.nf)}(g, i)')+'\n'+s.c('',''.join(f'push({h}, 7)\n' for h in hs)*s.c(1,3))+s.c('',f'let w{s.r.random():.9f} = map(range(0, 5), k => array({s.c(2,3,4,s.big)}, 77))\n'.replace('0.','',1))
        o+=''.join(f'see(g, {h})\n' for h in hs)+'for k in keys(g.m) { g.h += len(k)\nsee(g, g.m[k].path) }\nfor k in keys(g.t) { g.h += len(k)*3+len(g.t[k]) }\nfor u in g.q { see(g, u.path) }\nfor u in g.l { see(g, u.path) }\nsee(g, g.cur.path)\nfor r in g.rows { see(g, r) }\n'
        return o+f'if len(g.q)>9 {{ g.q = [] }}\nif len(g.l)>9 {{ g.l = [] }}\nif len(g.cur.path)>50+{s.big} {{ g.cur.path = [i] }}\nif i%{max(1,n//8)}==0 {{ print(g.h) }}\n}}\nprint(g.h)\n}}\n'
GEN={'refill':P,'leave':Leave}[os.environ.get('GEN','refill')]
C,A,B=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); MODE=sys.argv[4] if len(sys.argv)>4 else 'run'; N=int(os.environ.get('ROUNDS','80'))
if os.environ.get('SHOW'): print(GEN(A).prog(N)); sys.exit()
def run(c,d,t=20):
    e=dict(os.environ,ASAN_OPTIONS='detect_leaks=0',FLEDGE_THREADS='1')
    try: r=subprocess.run(c,cwd=d,capture_output=True,text=True,timeout=t,env=e,preexec_fn=None if MODE=='asan' and c[0].endswith('/x') else (lambda: resource.setrlimit(resource.RLIMIT_AS,(3<<30,3<<30)))); return r.returncode,r.stdout[-3000:],r.stderr[-1500:]
    except subprocess.TimeoutExpired: return 'slow','',''
def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg','w').write(GEN(seed).prog(N)); w=run([C,'run','--interpret','x.fdg'],d)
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
