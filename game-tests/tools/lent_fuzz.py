#!/usr/bin/env python3
"""lent_fuzz.py COMPILER FROM TO [run|release|asan]: functions that store what they get as it is (targets, pools, lists of
near units, second places) next to stores and removals that free. Compares with `run --interpret`; prints each seed that
differs and a count. FRAMES, J (jobs), SECS (stops after), KEEP=1 (keeps the files) in the environment."""
import concurrent.futures as cf, os, random, re, resource, subprocess, sys, tempfile
C,A,B=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); MODE=sys.argv[4] if len(sys.argv)>4 else 'run'
HEAD='''struct Node { v: int, xs: [int], name: str, next: Node?, f: fn(int) -> int }
struct Ev { who: Unit, node: Node, at: [int], n: int }
struct Unit { id: int, path: [int], node: Node, target: Unit?, held: Node?, near: [Unit], evs: [Ev], grid: [[int]] }
struct Game { units: [Unit], pool: [Unit], nodes: [Node], evs: [Ev], best: Unit?, cur: Node, free: Node?, used: Node?, m: {int: Node}, rows: [[int]], sum: int }

fn add(g: Game, x: int) { g.sum = (g.sum*31+x)%1000003 }
fn show(g: Game, xs: [int]) {
	for x in xs { add(g, x) }
	add(g, len(xs))
}
fn shown(g: Game, n: Node) {
	add(g, n.v+n.f(3)%1000)
	show(g, n.xs)
	add(g, len(n.name))
	if let m = n.next { add(g, m.v+len(m.xs)) }
}
fn showu(g: Game, u: Unit) {
	add(g, u.id)
	show(g, u.path)
	shown(g, u.node)
	if let t = u.target { show(g, t.path) }
	if let t = u.held { shown(g, t) }
	for v in u.near { add(g, v.id+len(v.path)) }
	for e in u.evs { show(g, e.at) }
	for r in u.grid { show(g, r) }
}
fn all(g: Game) {
	for u in g.units { showu(g, u) }
	for u in g.pool { showu(g, u) }
	for n in g.nodes { shown(g, n) }
	for e in g.evs {
		shown(g, e.node)
		show(g, e.at)
		add(g, e.who.id+len(e.who.path))
	}
	if let b = g.best { showu(g, b) }
	shown(g, g.cur)
	if let n = g.free { shown(g, n) }
	if let n = g.used { shown(g, n) }
	for k in 0..3 { if has(g.m, k) { shown(g, g.m[k]) } }
	for r in g.rows { show(g, r) }
}
fn mkn(i: int) -> Node = Node { v: i, xs: [i, i+1], name: "n"+str(i), next: none, f: x => x+1 }
fn rfu(g: Game, i: int) -> Unit {
	g.units = filter(g.units, u => (u.id+i)%3!=0)
	while len(g.units)<4 { push(g.units, mku(i+len(g.units))) }
	return mku(i)
}

fn rfr(g: Game, i: int) -> [int] {
	g.rows = g.rows[1..]
	while len(g.rows)<4 { push(g.rows, [i, len(g.rows)]) }
	return [i, i+1]
}

fn mku(i: int) -> Unit = Unit { id: i, path: [i], node: mkn(i), target: none, held: none, near: [], evs: [], grid: [[i], [1, i]] }
'''
class G:
    def __init__(s,seed):
        s.r=random.Random(seed); s.n=0; s.nf=s.r.randint(1,4); s.sig=[]; s.few={}; s.focus=s.r.choice(['unit','node','arr']); s.fresh=s.r.choice([0,.15,.4]); s.easy=s.p(.8); s.new=0 if s.easy else s.r.choice([0,.1,.3])
        ks=['lend','make','out','pool','ev','loc','fil']; s.w={k:s.r.choice([0,1,1,3]) for k in ks}; s.w['lend']+=1; s.w['make']+=1
        if s.easy:
            for k in s.r.sample(['out','pool','ev','loc','fil'],4): s.w[k]=0
    def c(s,*a): return s.r.choice(a)
    def sub(s,k,*a):
        # an easy program uses only a few of the statements of each kind, so that what they do together stays in reach of the proof
        if not s.easy: return s.c(*a)
        if k not in s.few:
            tag={'unit':r'target =|best =|g\.units|g\.pool|near','node':r'node =|cur =|held =|g\.nodes|g\.m\b|free|used|next','arr':r'path =|rows|grid|xs =|evs'}[s.focus]
            n=[i for i,x in enumerate(a) if re.search(tag,x)] or list(range(len(a)))
            s.few[k]=s.r.sample(n,min(len(n),s.r.randint(1,4)))
        return a[s.r.choice(s.few[k])]
    def p(s,x): return s.r.random()<x
    def name(s,k): s.n+=1; return k+str(s.n)
    def num(s,c): return s.c('i','i+1','i*3','7','2',*c['int'])
    def unit(s,c):
        if s.p(s.new): return s.c(f'mku({s.num(c)})',f'mku(i)')
        return s.c(*(c['unit']*3+[f'g.units[({s.num(c)})%len(g.units)]','g.units[0]']))
    def node(s,c,d=0):
        if s.p(s.new): return s.mnode(c)
        return s.c(*(c['node']*3+['g.cur',f'g.nodes[({s.num(c)})%len(g.nodes)]',s.c(*(c['unit']+['g.units[1]']))+'.node']))
    def arr(s,c):
        if s.p(s.new): return s.marr(c)
        return s.c(*(c['arr']*2+['g.rows[0]',s.unit0(c)+'.path','g.cur.xs',s.unit0(c)+'.grid[0]']))
    def unit0(s,c): return s.c(*(c['unit']+['g.units[2]']))
    def marr(s,c): return s.c(f'[{s.num(c)}, i]',f'[{s.num(c)}]',f'copy({s.unit0(c)}.path)',f'map([1, 2], x => x+i)')
    def mnode(s,c): return s.c(f'mkn({s.num(c)})',f'Node {{ v: i, xs: {s.marr(c)}, name: "z"+str(i), next: none, f: x => x*2 }}',f'Node {{ v: i, xs: [i], name: "l", next: {s.node0(c)}, f: x => x+i }}')
    def node0(s,c): return s.c('none',*(c['node']+['g.cur']))
    def lend(s,c,o):
        u=s.unit0(c)
        o(s.sub('lend',f'{u}.target = {s.unit(c)}',f'{u}.held = {s.node(c)}',f'{u}.node = {s.node(c)}',f'g.best = {s.unit(c)}',f'g.cur = {s.node(c)}',f'{u}.path = {s.arr(c)}',f'g.nodes[i%len(g.nodes)] = {s.node(c)}',
              f'g.m[i%3] = {s.node(c)}',f'if len({u}.near)<4 {{ push({u}.near, {s.unit(c)}) }}',f'{u}.near = filter(g.units, v => v.id%2==i%2)',f'{u}.grid[1] = {s.arr(c)}',f'g.rows[i%len(g.rows)] = {s.arr(c)}',f'{u}.target = {s.unit0(c)}.target',f'g.free = g.used',f'g.cur.next = {s.node(c)}',f'if len(g.nodes)<6 {{ insert(g.nodes, 0, {s.node(c)}) }}'))
    def make(s,c,o):
        u=s.unit0(c)
        o(s.sub('make',f'{u}.path = {s.marr(c)}',f'{u}.node = {s.mnode(c)}',f'g.cur = {s.mnode(c)}',f'g.units[i%len(g.units)] = mku({s.num(c)})',f'{u}.grid = [{s.marr(c)}, {s.marr(c)}]',f'{u}.target = none',f'{u}.near = []',f'g.rows[0] = {s.marr(c)}',f'g.nodes[0] = {s.mnode(c)}',f'g.m[i%3] = {s.mnode(c)}',f'{u}.node.xs = {s.marr(c)}',f'g.free = {s.mnode(c)}',f'g.used = none',f'{u}.held = {s.mnode(c)}',f'{u}.node.name = "q"+str(i)',f'{u}.node.f = x => x+i',f'g.cur.f = x => x-1',f'push({u}.path, i)\nif len({u}.path)>5 {{ {u}.path = [] }}'))
    def out(s,c,o):
        u=s.unit0(c)
        o(s.sub('out','if len(g.units)>4 { remove(g.units, 0) }','if len(g.units)<6 { push(g.units, mku(i)) }','if len(g.nodes)>2 { pop(g.nodes) }',f'if len(g.nodes)<6 {{ push(g.nodes, {s.mnode(c)}) }}','if len(g.nodes)>2 { g.nodes[0] = pop(g.nodes) }','g.units = filter(g.units, v => v.id%5!=3)\nwhile len(g.units)<4 { push(g.units, mku(i)) }',
              'if has(g.m, 1) { remove(g.m, 1) }',f'if len({u}.near)>0 {{ pop({u}.near) }}','g.nodes = g.nodes[1..]\npush(g.nodes, mkn(i))\npush(g.nodes, mkn(2))','if len(g.rows)>2 { remove(g.rows, 1) }',f'if len(g.rows)<5 {{ push(g.rows, {s.marr(c)}) }}'))
    def pool(s,c,o):
        v,w=s.name('p'),s.name('p')
        o(s.sub('pool',f'if len(g.units)>4 {{ push(g.pool, pop(g.units)) }}','if len(g.pool)>0 { push(g.units, pop(g.pool)) }',f'if len(g.units)>4 {{\n\tlet {v} = pop(g.units)\n\t{v}.path = [i]\n\tif i%2==0 {{ push(g.pool, {v}) }}\n}}',f'if len(g.pool)>1 {{\n\tlet {v} = remove(g.pool, 0)\n\tg.best = {v}\n\tif i%3!=0 {{ push(g.units, {v}) }}\n}}',
              f'if let {v} = g.free {{\n\tg.free = {v}.next\n\t{v}.next = g.used\n\tg.used = {v}\n}}',f'if let {v} = g.used {{\n\tg.used = {v}.next\n\t{v}.next = none\n\tg.free = {v}\n}}','if len(g.pool)>4 { pop(g.pool) }',f'if len(g.nodes)>2 {{ g.m[2] = pop(g.nodes) }}',
              f'if len(g.nodes)>2 {{ g.cur = remove(g.nodes, 0) }}'))
    def ev(s,c,o):
        l=s.c('g.evs',s.unit0(c)+'.evs'); v=s.name('e')
        o(s.sub('ev',f'if len({l})<5 {{ push({l}, Ev {{ who: {s.unit(c)}, node: {s.node(c)}, at: {s.c(s.marr,s.arr)(c)}, n: i }}) }}',f'{l} = []',f'for {v} in {l} {{ {v}.who.target = {s.unit(c)} }}',f'for {v} in {l} {{\n\tg.cur = {v}.node\n\tshow(g, {v}.at)\n}}',f'if len({l})>0 {{ pop({l}) }}',f'while len({l})>0 {{\n\tlet {v} = pop({l})\n\t{v}.who.path = {v}.at\n}}',
              f'let {v} = Ev {{ who: {s.unit(c)}, node: {s.mnode(c)}, at: [i], n: 2 }}\nif len({l})<5 {{ push({l}, {v}) }}'))
    def fil(s,c,o):
        # an array filtered back into its place, made longer again; now and then one that has another name or place
        u=s.unit0(c); k=s.focus if s.easy else s.c('unit','node','arr'); v,h=s.name('x'),s.name('x')
        a,new,test={'unit':(s.c('g.units','g.units','g.pool',u+'.near'),'mku(i)',f'{v}.id'),'node':('g.nodes',s.c('mkn(i)',s.mnode(c)),f'{v}.v'),'arr':(s.c('g.rows',u+'.grid'),s.marr(c),f'len({v})+i')}[k]
        t={'unit':'Unit','node':'Node','arr':'[int]'}[k]; show={'unit':'showu(g, %s)','node':'shown(g, %s)','arr':'show(g, %s)'}[k]
        fill=f'while len({a})<{s.c(3,4,5)} {{ push({a}, {new}) }}'
        f=s.c(f'{a} = filter({a}, {v} => ({test})%{s.c(2,3,5)}!={s.c(0,1)})',f'{a} = filter({a}, {v} => ({test})%3!=i%3)',f'if len({a})>2 {{ {a} = {a}[1..] }}',f'if len({a})>2 {{ {a} = {a}[..len({a})-1] }}',f'if len({a})>1 {{ {a}[i%(len({a})-1)] = pop({a}) }}')
        if k!='node' and s.r.random()<.4 and a in ('g.units','g.rows'):
            m={'unit':'rfu','arr':'rfr'}[k]; f=s.c(f'{a}[0] = {m}(g, i)',f'push({a}, {m}(g, i))\npop({a})',f'{a}[i%2] = {m}(g, i)',f'{a}[0] = i%2==0 ? {m}(g, i) : {new}')
        x=s.r.random(); b=f+'\n'+fill
        if x<.1: o(f'let {h} = {a}\n{b}\nfor {v} in {h} {{ {show%v} }}')
        elif x<.17: o(f'for {h} in {a} {{\n\t{b.replace(chr(10),chr(10)+chr(9))}\n\t{show%h}\n}}')
        elif x<.25: o(f'let {h}: [{t}] = filter({a}, {v} => true)\n{b}\nfor {v} in {h} {{ {show%v} }}')
        elif x<.35: o(f'for {h} in 0..3 {{\n\t{b.replace(chr(10),chr(10)+chr(9))}\n}}')
        elif x<.4 and k=='unit': o(f'{u}.near = g.units\n{b}')
        else: o(b)
    def loc(s,c,o):
        k=s.c('unit','node','arr'); v=s.name('h'); kw=s.c('let','let','var')
        x={'unit':s.unit,'node':s.node,'arr':s.arr}[k](c)
        if s.p(.25): x=f'i%2==0 ? {x} : {({"unit":s.unit,"node":s.node,"arr":s.arr})[k](c)}'
        o(f'{kw} {v} = {x}')
        if kw=='var' and s.p(.7): o(f'if i%3==1 {{ {v} = {dict(unit=s.unit,node=s.node,arr=s.arr)[k](c)} }}')
        c[k].append(v)
        if s.p(.4): o({'unit':f'add(g, len({v}.path))','node':f'shown(g, {v})','arr':f'show(g, {v})'}[k])
    def call(s,c,o):
        lo=c['me']+1
        if c['me']<90 and lo>=s.nf: return s.lend(c,o)
        f=s.r.randrange(0 if c['me']>=90 else lo,s.nf)
        new=s.new
        if s.p(s.fresh): s.new=.6
        o(f'f{f}(g, i'+''.join(', '+dict(unit=s.unit,node=s.node,arr=s.arr)[k](c) for k in s.sig[f])+')'); s.new=new
    def stmt(s,c,o,d):
        x=s.r.random()
        if x<(.5 if s.easy and c['me']==99 else .2): return s.call(c,o)
        if x<.42 and d<3:
            c2={k:(list(v) if isinstance(v,list) else v) for k,v in c.items()}; v=s.name('u')
            h=s.c('u','u','n','for','if','iflet')
            if h=='u': o(f'for {v} in g.units {{'); c2['unit'].append(v)
            elif h=='n': o(f'for {v} in g.nodes {{'); c2['node'].append(v)
            elif h=='for': o(f'for {v} in 0..{s.r.randint(2,4)} {{'); c2['int'].append(v)
            elif h=='if': o(f'if ({s.num(c)})%{s.r.randint(2,3)}==0 {{')
            else:
                x,k=s.c((s.unit0(c)+'.target','unit'),('g.best','unit'),('g.free','node'),(s.unit0(c)+'.held','node')); o(f'if let {v} = {x} {{'); c2[k].append(v)
            s.body(c2,lambda l:[o('\t'+q) for q in l.split('\n')],d+1,s.r.randint(1,3)); o('}'); return
        k=s.r.choices(list(s.w),list(s.w.values()))[0]; getattr(s,k)(c,o)
    def body(s,c,o,d,n):
        for _ in range(n): s.stmt(c,o,d)
        if s.p(.2): o('let w'+str(s.r.randint(10**6,10**7))+' = "g"+str(i)+"arbage"')
    def prog(s,frames):
        L=[HEAD]
        s.sig=[[s.focus if s.easy else s.c('unit','node','arr') for _ in range(s.r.randint(0,2))] for _ in range(s.nf)]
        def out(b): return lambda l:[b.append('\t'+q) for q in l.split('\n')]
        for f in range(s.nf):
            c=dict(me=f,int=[],unit=[],node=[],arr=[]); ps=''
            for k in s.sig[f]: v=s.name('a'); c[k].append(v); ps+=f', {v}: '+dict(unit='Unit',node='Node',arr='[int]')[k]
            b=[]; s.body(c,out(b),0,s.r.randint(1,5)); L+= [f'fn f{f}(g: Game, i: int{ps}) {{',*b,'}']
        b=[]; c=dict(me=99,int=[],unit=[],node=[],arr=[]); s.body(c,out(b),1,s.r.randint(1,5))
        L+=['fn main() {','\tlet g = Game { units: map(range(0, 5), i => mku(i)), pool: [mku(7), mku(8)], nodes: [mkn(1), mkn(2), mkn(3)], evs: [], best: none, cur: mkn(9), free: none, used: none, m: {}, rows: [[1], [2]], sum: 0 }',
            '\tfor k in 0..4 {','\t\tg.free = Node { v: k, xs: [k], name: "f", next: g.free, f: x => x }','\t}',f'\tfor i in 0..{frames} {{','\t\tif len(g.units)<4 { push(g.units, mku(i)) }','\t\tif len(g.nodes)<2 { push(g.nodes, mkn(i)) }','\t\tif len(g.rows)<1 { push(g.rows, [i]) }']+['\t'+x for x in b]+[f'\t\tif i%{s.r.choice([1,1,3,7])}==0 {{ all(g) }}','\t\tprint(g.sum)','\t}','\tall(g)','\tprint(g.sum)','}']
        t='\n'.join(L)+'\n'
        # function values: none (most), those that capture nothing, or all
        k=s.c(0,0,0,1,2)
        if k==1: t=re.sub(r'x => x\+i','x => x+3',t)
        if k==0:
            t=re.sub(r', f: x => x(?:[-+*]\w+)?','',t).replace(', f: fn(int) -> int','').replace('+n.f(3)%1000',''); t=re.sub(r'(\S+)\.f = x => .*',r'\1.v += 1',t)
        return t
lim=lambda:resource.setrlimit(resource.RLIMIT_AS,(3<<30,3<<30))
def run(a,l=True,**k):
    try: r=subprocess.run(a,capture_output=True,text=True,errors='replace',timeout=int(os.environ.get('T','20')),preexec_fn=lim if l else None,**k); return r.returncode,r.stdout,r.stderr
    except subprocess.TimeoutExpired: return -99,'',''
def one(seed):
    s=G(seed).prog(int(os.environ.get('FRAMES','60'))); d=tempfile.mkdtemp(); f=f'{d}/x.fdg'; open(f,'w').write(s)
    if os.environ.get('SHOW'): print(s)
    a=run([C,'run','--interpret',f]); res='ok'
    if a[0]==-99: res='slow'
    elif '"ok":false' in a[1]+a[2] and not a[1].split('\n')[0].isdigit() : res='refused '+(a[1]+a[2])[:300].replace('\n',' ')
    else:
        if MODE=='run': b=run([C,'run',f])
        elif MODE=='release': b=run([C,'build','--release',f,'-o',d+'/x']); b=run([d+'/x']) if b[0]==0 else b
        else:
            b=run([C,'build','--release',f,'-o',d+'/x','--emit-c',d+'/x.c'])
            if b[0]==0: b=run(['clang','-O0','-fsanitize=address','-fwrapv','-w',d+'/x.c','-o',d+'/x','-lm','-pthread','-ldl'],False)
            if b[0]==0: b=run([d+'/x'],False,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
        if b[0]==-99 or 'out of memory' in a[2]+b[2]: res='slow'
        elif a[:2]!=b[:2]: res=f'WRONG exit {a[0]} {b[0]} '+(b[1][-80:]+b[2][:200]).replace('\n',' ')
    if not (os.environ.get('KEEP') and res!='ok'): subprocess.run(['rm','-rf',d])
    else: res+=' '+d
    return seed,res
n={}; import time; END=time.time()+float(os.environ.get('SECS','1e9'))
def timed(x): return one(x) if time.time()<END else (x,'notrun')
with cf.ThreadPoolExecutor(int(os.environ.get('J','4'))) as ex:
    for s,r in ex.map(timed,range(A,B)):
        k=r.split()[0]; n[k]=n.get(k,0)+1
        if k in ('WRONG',) or k=='refused' and n[k]<4: print(s,r,flush=True)
print(n)
