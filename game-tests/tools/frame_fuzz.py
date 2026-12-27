#!/usr/bin/env python3
"""frame_fuzz.py COMPILER FROM TO [asan|release|run]: programs with a frame loop that calls functions which have loops and
replace data of their parameters; compares a built program with `run --interpret`. Prints each seed that differs."""
import resource,random,subprocess,sys,os,tempfile,concurrent.futures as cf
C,A,B=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); MODE=sys.argv[4] if len(sys.argv)>4 else 'run'
HEAD='''struct Node { v: int, xs: [int], name: str }
struct Unit { id: int, path: [int], node: Node, grid: [[int]], names: [str], big: [int] }
struct Game { units: [Unit], hist: [[int]], nodes: [Node], m: {int: [int]}, cur: Node, sum: int, cnt: {str: int}, tag: {str: str}, name: str }

fn add(g: Game, x: int) { g.sum = (g.sum*31+x)%1000003 }
fn show(g: Game, xs: [int]) { for x in xs { add(g, x) } add(g, len(xs)) }
fn shown(g: Game, n: Node) { add(g, n.v) show(g, n.xs) add(g, len(n.name)) if len(n.name)>0 && n.name[len(n.name)-1..len(n.name)]=="z" { add(g, 77) } }
'''.replace(') {',') {').replace(' } }',' } }')
class G:
    def __init__(s,seed):
        s.r=random.Random(seed); s.n=0; s.dirty=s.r.choice([0,0,0,.05,.15,.35]); s.nf=s.r.randint(1,4); s.old={k for k in ('arr','node','pick') if s.p(.5)}; s.where={f for f in (0,1,2,3,99) if s.p(.5)}; s.picks=s.dirty and s.p(.6); s.few_of={}; s.easy=s.p(float(os.environ.get('EASY','.4'))); s.moves={k for k in ('hist','nodes','units','grid') if s.p(.45)} if s.p(.6) else set()
    def bad(s,c,k): return k in s.old and c['me'] in s.where and s.p(s.dirty*2)
    def p(s,x): return s.r.random()<x
    def name(s,k): s.n+=1; return f'{k}{s.n}'
    def num(s,c): return s.r.choice(['i','i+1','i*3','7','2','i%5']+c['int'])
    def unit(s,c): return s.r.choice(c['unit']*3+[f'g.units[({s.num(c)})%len(g.units)]'])
    def oldarr(s,c): return s.r.choice([s.unit(c)+'.path','g.cur.xs',s.unit(c)+'.node.xs']+['g.hist[0]']*1+c['arr']*2)
    def oldnode(s,c): return s.r.choice(['g.cur','g.nodes[0]',s.unit(c)+'.node']+c['node']*2)
    def arr(s,c,d=0):
        if s.bad(c,'arr'): return s.oldarr(c)
        return s.r.choice([lambda:f'[{s.num(c)}, {s.num(c)}]',lambda:'[]' ,lambda:f'[{s.num(c)}, {s.num(c)}, 1, 2, 3]',lambda:f'mk(g, {s.num(c)})',lambda:f'mkc({s.num(c)})',
            lambda:f'range(0, ({s.num(c)})%6)',lambda:f'copy({s.oldarr(c)})',lambda:f'array(({s.num(c)})%7+1, {s.num(c)})',lambda:f'array({s.r.choice([600,1200,2000])}, {s.num(c)})' if s.p(.3) else f'[{s.num(c)}]',lambda:f'odd(g, {s.num(c)})' if s.dirty else f'mk(g, 3)'])()
    def text(s,c): return s.r.choice(['"n"+str(i)',f'"k"+str({s.num(c)})','"lit"',s.oldnode(c)+'.name'])
    def node(s,c):
        if s.bad(c,'node'): return s.oldnode(c)
        return s.r.choice([lambda:f'Node {{ v: {s.num(c)}, xs: {s.arr(c)}, name: {s.text(c)} }}',lambda:f'mkn({s.num(c)})'])()
    def newunit(s,c): return f'Unit {{ id: {s.num(c)}, path: {s.arr(c)}, node: {s.node(c)}, grid: [{s.arr(c)}, {s.arr(c)}], names: [{s.text(c)}], big: [] }}'
    def cond(s,c): return s.r.choice([f'({s.num(c)})%{s.r.randint(2,4)}==0',f'({s.num(c)})%3!=1','g.sum%2==0'])
    def change(s,c,o):
        # changes data through a local name: also after it was stored
        k=s.r.choice([k for k in ('arr','node','unit') if c[k]]); v=s.r.choice(c[k])
        if k=='arr': o(f'if len({v})<12 {{ push({v}, {s.num(c)}) }}')
        elif k=='node': o(s.r.choice([f'{v}.v = {s.num(c)}',f'{v}.xs = {s.arr(c)}',f'{v}.name = {s.text(c)}']))
        else: o(s.r.choice([f'{v}.id = {s.num(c)}',f'{v}.path = {s.arr(c)}',f'{v}.node = {s.node(c)}']))
    def store(s,c,o):
        if (c['arr'] or c['node'] or c['unit']) and s.p(.2): return s.change(c,o)
        u=s.unit(c)
        o(s.r.choice([lambda:f'{u}.path = {s.arr(c)}',lambda:f'{u}.node = {s.node(c)}',lambda:f'g.cur = {s.node(c)}',lambda:f'{u}.node.xs = {s.arr(c)}',lambda:f'g.nodes[({s.num(c)})%2] = {s.node(c)}',
          lambda:f'{u}.grid[({s.num(c)})%2] = {s.arr(c)}',lambda:f'{u}.names[0] = {s.text(c)}',lambda:f'g.m[({s.num(c)})%4] = {s.arr(c)}',lambda:f'g.hist[({s.num(c)})%2] = {s.arr(c)}',
          lambda:f'g.units[({s.num(c)})%len(g.units)] = {s.newunit(c)}',lambda:f'{u}.node.name = {s.text(c)}',lambda:f'{u}.grid = [{s.arr(c)}, {s.arr(c)}]',lambda:f'{u}.big = {s.arr(c)}',lambda:f'push({u}.path, {s.num(c)})',lambda:f'push({u}.big, {s.num(c)})',
          lambda:f'push(g.hist, {s.arr(c)})',lambda:'if len(g.hist)>4 { pop(g.hist) }',lambda:'if len(g.hist)>5 { remove(g.hist, 1) }',lambda:f'g.cnt["k"+str(({s.num(c)})%2)] += {s.num(c)}',lambda:f'g.tag["k{s.r.randint(0,1)}"] += "x"',lambda:f'g.tag["k"+str(({s.num(c)})%2)] = {s.text(c)}',lambda:f'g.name = {s.text(c)}',lambda:'g.name += "y"'])())
    def read(s,c,o):
        o(s.r.choice([lambda:f'show(g, {s.oldarr(c)})',lambda:f'shown(g, {s.oldnode(c)})',lambda:f'add(g, len({s.unit(c)}.names[0]))',lambda:f'show(g, {s.unit(c)}.grid[0])',lambda:f'show(g, {s.unit(c)}.big)',lambda:'if has(g.m, 1) { show(g, g.m[1]) }'])())
    def build(s,c,o,ind,depth):
        # a local that is filled and then stored, maybe on a condition, maybe used after
        k=s.r.choice(['arr','arr','node','unit','rows']); v=s.name('p'); kw=s.r.choice(['let','let','var'])
        if k=='arr':
            o(f'{kw} {v}: [int] = {s.r.choice(["[]","["+s.num(c)+"]",s.arr(c)])}')
            if s.p(.6): o(f'for k in 0..{s.r.randint(1,6)} {{ push({v}, i+k) }}')
            if s.p(.2): o(f'{v} = {s.arr(c)}' if kw=='var' else f'push({v}, 1)')
            tgt=lambda:s.r.choice([s.unit(c)+'.path','g.cur.xs',f'g.m[{s.r.randint(0,3)}]','g.hist[0]',s.unit(c)+'.grid[1]',s.unit(c)+'.big'])
        elif k=='node':
            o(f'{kw} {v} = {s.node(c)}'); 
            if s.p(.5): o(f'push({v}.xs, i)')
            if s.p(.4): o(f'{v}.xs = {s.arr(c)}')
            if s.p(.4): o(f'{v}.name += "z"')
            tgt=lambda:s.r.choice([s.unit(c)+'.node','g.cur','g.nodes[1]'])
        elif k=='rows':
            o(f'{kw} {v}: [[int]] = []'); o(f'for k in 0..2 {{ push({v}, {s.arr(c)}) }}')
            if s.p(.4): o(f'{v}[0] = {s.arr(c)}')
            tgt=lambda:s.unit(c)+'.grid'
        else:
            o(f'{kw} {v} = {s.newunit(c)}'); 
            if s.p(.5): o(f'{v}.node = {s.node(c)}')
            if s.p(.5): o(f'push({v}.path, 3)')
            tgt=lambda:f'g.units[({s.num(c)})%len(g.units)]'
        st=f'{tgt()} = {v}'
        for _ in range(s.r.choice([0,0,1,2])): s.stmt(c,o,ind,depth+2)
        x=s.r.random()
        if x<.4: o(f'if {s.cond(c)} {{ {st} }}')
        elif x<.5: o(f'if {s.cond(c)} {{ {st} }} else {{ {tgt()} = {v} }}')
        elif x<.55: o(f'for q in 0..2 {{ if q==1 {{ {st} }} }}')
        else: o(st)
        if s.p(.25+s.dirty) and k!='rows':
            c[k].append(v)
            if s.p(.5): s.change(c,o)
            if s.p(.5): s.read(c,o)
    def move(s,c,o):
        # items of an array that stay in the same array: compact, take the last one, filter, a second place
        k=s.r.choice(sorted(s.moves)); a={'hist':'g.hist','nodes':'g.nodes','units':'g.units','grid':s.unit(c)+'.grid'}[k]
        if k=='grid' and '(' in a: a='u.grid' if 'u' in c['unit'] else 'g.units[1].grid' 
        lo={'hist':3,'nodes':2,'units':4,'grid':2}[k]; new={'hist':s.arr,'grid':s.arr,'nodes':s.node,'units':s.newunit}[k]
        n,j,b=s.name('n'),s.name('j'),s.name('b')
        def compact():
            o(f'var {n} = 0'); o(f'for {j} in 0..len({a}) {{'); o(f'\tlet {b} = {a}[{j}]')
            o(f'\tif ({j}+{s.num(c)})%{s.r.randint(2,4)}!=0 {{'); o(f'\t\t{a}[{n}] = {b}'); o(f'\t\t{n} += 1'); o('\t}'); o('}'); o(f'while len({a})>{n} {{ pop({a}) }}')
        def last(): o(f'if len({a})>1 {{ {a}[({s.num(c)})%(len({a})-1)] = pop({a}) }}')
        def filt():
            o(f'var {n} = {s.num(c)}'); o(f'{a} = filter({a}, {b} => {({"hist":f"(len({b})+{n})","grid":f"(len({b})+{n})","nodes":f"({b}.v+{n})","units":f"({b}.id+{n})"})[k]}%3!=0)')
        def two(): o(f'{a}[({s.num(c)})%len({a})] = {a}[({s.num(c)})%len({a})]')
        def each(): o(f'for {b} in {a} {{ if g.sum%3==0 {{ {a}[({s.num(c)})%len({a})] = {b} }} }}')
        def fresh():
            t={'hist':'[int]','grid':'[int]','nodes':'Node','units':'Unit'}[k]
            o(f'let {n}: [{t}] = []'); o(f'for {b} in {a} {{ if len({n})%3!=2 {{ push({n}, {b}) }} }}'); o(f'{a} = {n}')
        def part(): o(f'{a} = {a}[1..len({a})]')
        s.r.choice([compact,compact,last,last,filt,filt,two,each,fresh,part])()
        o(f'while len({a})<{lo} {{ push({a}, {new(c)}) }}')
    def hold(s,c,o):
        k=s.r.choice(['arr','node','unit']); v=s.name('h')
        if s.picks and s.p(.5):
            k=s.r.choice(['node','unit']); o(f'let {v} = pick{k[0]}(g, {s.num(c)})'); c[k].append(v); return
        o(f'{s.r.choice(["let","var"])} {v} = {dict(arr=s.oldarr,node=s.oldnode,unit=s.unit)[k](c)}'); c[k].append(v)
    def pick(s,k,a):
        # each program uses only a few of the kinds
        if k not in s.few_of: s.few_of[k]=s.r.sample(range(len(a)),s.r.randint(1,4))
        return a[s.r.choice(s.few_of[k])]
    def few(s,c,o):
        # a function that does little: one or two types, so that a caller may let it free
        def loop():
            o(f'\tfor v in g.units {{'); o('\t\t'+s.pick('loop',['v.path = [v.id, i, 3]','v.path = mk(g, i)',f'if (v.id+i)%2==0 {{ v.path = [i] }}','v.node = mkn(i)','v.names[0] = "s"+str(i)','v.grid[1] = [i, v.id]','v.node.xs = [i]'])); o('\t}')
        def one(): o('\t'+s.pick('one',['g.cnt["k0"] += 1','g.tag["k0"] += "x"','g.name += "y"','g.name = "n"+str(i)','g.cur = mkn(i)','u.path = [i, 9]','g.m[1] = [i]','g.tag["k1"] = "t"+str(i)','if len(g.hist)>3 { pop(g.hist) }','push(g.hist, [i, 1])','g.hist[0] = [i, 5]','g.nodes[i%2].name = "q"+str(i)','if has(g.m, 2) { remove(g.m, 2) }','g.m[2] = [i, 4]','g.hist = filter(g.hist, h => len(h)>0)']))
        def call():
            if c['me']+1<s.nf: o(f'\tf{s.r.randrange(c["me"]+1,s.nf)}(g, u, i, 1)')
        for f in s.r.sample([loop,loop,one,one,call,call],s.r.choice([1,2,2,3,3,4])): f()
    def call(s,c,o):
        lo=c['me']+1
        if s.p(.08) and c['me']<90 and c['rec']: o(f'if d>0 {{ f{c["me"]}(g, {s.unit(c)}, i+1, d-1) }}'); return
        if lo>=s.nf and c['me']<90: return s.store(c,o)
        f=s.r.randrange(0 if c['me']>=90 else lo,s.nf); o(f'f{f}(g, {s.unit(c)}, {s.num(c)}, {s.r.choice(["1","2"])})')
    def stmt(s,c,o,ind,depth):
        x=s.r.random()
        if s.moves and s.p(.2): return s.move(c,o)
        if x<.27: s.store(c,o)
        elif x<.40: s.read(c,o)
        elif x<.55: s.build(c,o,ind,depth)
        elif x<.65: s.hold(c,o)
        elif x<.77: s.call(c,o)
        elif depth>=3: s.store(c,o)
        else:
            c2={k:(list(v) if isinstance(v,list) else v) for k,v in c.items()}
            if x<.9:
                v=s.name('u'); kind=s.r.choice(['each','each','for','while'])
                if kind=='each': o(f'for {v} in g.units {{'); c2['unit'].append(v)
                elif kind=='for': v=s.name('j'); o(f'for {v} in 0..{s.r.randint(2,6)} {{'); c2['int'].append(v)
                else: v=s.name('w'); o(f'var {v} = 0'); o(f'while {v}<{s.r.randint(2,5)} {{'); o(f'\t{v} += 1'); c2['int'].append(v)
                for _ in range(s.r.randint(1,3)): s.stmt(c2,lambda t:o('\t'+t),ind+1,depth+1)
                if s.p(.12): o(f'\tif {s.cond(c2)} {{ {s.r.choice(["break","continue"])} }}')
                o('}')
            else:
                o(f'if {s.cond(c)} {{')
                for _ in range(s.r.randint(1,3)): s.stmt(c2,lambda t:o('\t'+t),ind+1,depth+1)
                if s.p(.15) and c['me']<90: o('\treturn')
                o('}')
    def make(s):
        out=[HEAD]
        out.append('fn mk(g: Game, n: int) -> [int] {\n\tlet p: [int] = []\n\tfor k in 0..n%4+1 { push(p, k+n) }\n\tif n%3==0 { return [n] }\n\treturn p\n}\nfn mkc(n: int) -> [int] = [n, n+1]\nfn mkn(n: int) -> Node {\n\tlet a = Node { v: n, xs: [], name: "m"+str(n) }\n\tpush(a.xs, n)\n\treturn a\n}\nfn odd(g: Game, n: int) -> [int] {\n\tlet p: [int] = [n]\n\tif n%2==0 { return g.cur.xs }\n\treturn p\n}\n')
        if s.picks: out.append('fn picku(g: Game, n: int) -> Unit {\n\tif n%3==0 { return g.units[n%len(g.units)] }\n\treturn Unit { id: n, path: g.cur.xs, node: g.nodes[0], grid: [g.hist[0], [n]], names: ["p"], big: [] }\n}\nfn pickn(g: Game, n: int) -> Node {\n\tif n%3==0 { return g.nodes[1] }\n\treturn Node { v: n, xs: g.units[0].path, name: "q" }\n}\n')
        for f in range(s.nf):
            c={'int':[],'unit':['u'],'arr':[],'node':[],'me':f,'rec':True}
            L=[]
            if s.easy: s.few(c,L.append)
            else:
                for _ in range(s.r.randint(1,5)): s.stmt(c,lambda t:L.append('\t'+t),1,0)
            out.append(f'fn f{f}(g: Game, u: Unit, i: int, d: int) {{\n'+'\n'.join(L)+'\n}\n')
        L=[]; c={'int':[],'unit':[],'arr':[],'node':[],'me':99,'rec':False}
        for _ in range(s.r.randint(1,2 if s.easy else 4)):
            (s.call if s.easy or s.p(.6) else lambda c,o:s.stmt(c,o,2,1))(c,lambda t:L.append('\t\t'+t))
        if s.p(.25): s.hold(c,lambda t:L.insert(0,'\t\t'+t))
        keep=''
        if s.p(.5):
            for v,k,t in (('ka','arr','show'),('kn','node','shown')):
                if s.p(.6):
                    keep+=f'\tvar {v} = '+{'arr':'g.units[0].path','node':'g.cur'}[k]+'\n'
                    L.insert(s.r.randint(0,1)*len(L),f'\t\tif i%{s.r.randint(2,4)}==0 {{ {v} = {s.r.choice(["g.units[i%4].path","g.cur.xs","g.units[1].node.xs"] if k=="arr" else ["g.cur","g.units[i%4].node","g.nodes[0]"])} }}'); L.append(f'\t\t{t}(g, {v})')
        n0='Node { v: 1, xs: [1], name: "a" }'
        out.append('fn main() {\n\tlet g = Game { units: [], hist: [[1], [2], [3]], nodes: ['+n0+', '+n0+'], m: {}, cur: '+n0+', sum: 1, cnt: {"k0": 0, "k1": 0}, tag: {"k0": "a", "k1": "b"}, name: "g" }\n\tfor i in 0..4 { push(g.units, Unit { id: i, path: [i], node: '+n0+', grid: [[1], [i]], names: ["x"], big: [] }) }\n'+keep+'\tfor i in 0..40 {\n'+'\n'.join(L)+'\n\t\tif i%10==0 { print(g.sum) }\n\t\tfor u in g.units { show(g, u.path) shown(g, u.node) show(g, u.grid[0]) show(g, u.grid[1]) show(g, u.big) add(g, len(u.names[0])) if len(u.big)>9 { u.big = [] } if len(u.path)>9 { u.path = [] } }\n\t\tshown(g, g.cur) for h in g.hist { show(g, h) } for n in g.nodes { shown(g, n) } while len(g.hist)>8 { pop(g.hist) }\n\t\tadd(g, len(g.name)+len(g.tag["k0"])+len(g.tag["k1"])+g.cnt["k0"]%1000)\n\t\tif len(g.name)>40 { g.name = "" }\n\t\tif len(g.tag["k0"])>40 { g.tag["k0"] = "" }\n\t}\n\tprint(g.sum)\n}\n')
        t='\n'.join(out)
        for a,b in ((') add(',')\n\tadd('),(') show(',')\n\tshow('),(') shown(',')\n\tshown('),(' } add(',' }\n\tadd('),(' } if ',' }\n\tif '),(') if ',')\n\tif '),(') for ',')\n\tfor '),(' } for ',' }\n\tfor '),(' } while ',' }\n\twhile ')): t=t.replace(a,b)
        return t
def one(seed):
    with tempfile.TemporaryDirectory(dir=os.environ.get('W')) as d:
        f=d+'/x.fdg'; open(f,'w').write(G(seed).make())
        def run(c,t=60):
            try: r=subprocess.run(c,preexec_fn=None if MODE=='asan' and c[0]!=C else lambda:resource.setrlimit(resource.RLIMIT_AS,(3<<30,3<<30)),capture_output=True,text=True,timeout=t,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}); return r.returncode,r.stdout,r.stderr[:300]
            except subprocess.TimeoutExpired: return 99,'','timeout'
        a=run([C,'run','--interpret',f])
        if a[0]: return seed,'INVALID '+(a[1]+a[2])[:300]
        if MODE=='run': b=run([C,'run',f])
        else:
            b=run([C,'build','--release',f,'-o',d+'/x','--emit-c',d+'/x.c'])
            if b[0]: return seed,'NOBUILD '+(b[1]+b[2])[:300]
            if MODE=='asan':
                q=run(['clang','-O0','-fsanitize=address','-fwrapv','-w',d+'/x.c','-o',d+'/x','-lm','-pthread','-ldl'],110)
                if q[0]: return seed,'CLANG '+q[2]
            b=run([d+'/x'])
        return seed,None if b[:2]==a[:2] else f'DIFF rc {b[0]} {b[2][:200]!r}'
if __name__=='__main__':
    if MODE=='print': print(G(A).make()); sys.exit()
    bad=0
    with cf.ThreadPoolExecutor(int(os.environ.get('J','4'))) as ex:
        for s,m in ex.map(one,range(A,B)):
            if m: bad+=1; print(s,m,flush=True)
    print(f'{B-A} programs, {bad} bad')
