#!/usr/bin/env python3
# random programs over linked data: loops, functions that store, patterns, closures, maps, options: data_fuzz.py SEED N > x.fdg
# C of `build --release` under ASan must print what `run --interpret` prints
import random,sys
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); c=r.choice
P='''struct Leaf {
	n: int
	xs: [int]
	t: str
}

struct Node {
	n: int
	name: str
	leaf: Leaf
}

enum Slot {
	Empty
	One(Node)
	Two(Node, Leaf)
}

struct Box {
	item: Node
	list: [Node]
	slot: Slot
	opt: Node?
	k: int
}

struct All {
	cur: Node
	a: [Node]
	lists: [[Node]]
	boxes: [Box]
	box: Box
	m: {str: Node}
	mb: {int: Box}
	leaves: [Leaf]
	names: [str]
	slots: [Slot]
	mk: fn(Node) -> Box
}

fn leaf(i: int) -> Leaf = Leaf { n: i, xs: [i, i+1, i+2], t: "leaf"+str(i) }

fn node(i: int) -> Node = Node { n: i, name: "node"+str(i), leaf: leaf(i) }

fn box(i: int) -> Box = Box { item: node(i), list: [node(i+1), node(i+2)], slot: One(node(i+3)), opt: none, k: i }

fn wrap(x: Node, i: int) -> Box = Box { item: x, list: [x], slot: Empty, opt: x, k: i }

fn same(x: Node) -> Node = x

fn sametext(s: str) -> str = s

fn tl(x: Leaf) -> int {
	var s = x.n+len(x.t)*7
	for v in x.xs { s = (s*3+v)%1000003 }
	return s
}

fn tn(x: Node) -> int {
	var s = x.n+tl(x.leaf)
	for h in split(x.name, "e") { s = (s*3+len(h))%1000003 }
	return s
}

fn ta(a: [Node]) -> int {
	var s = len(a)
	for x in a { s = (s*3+tn(x))%1000003 }
	return s
}

fn ts(x: Slot) -> int {
	match x {
		Empty => { return 1 }
		One(a) => { return tn(a)+2 }
		Two(a, b) => { return (tn(a)*3+tl(b))%1000003 }
	}
}

fn tb(b: Box) -> int {
	var s = tn(b.item)+ta(b.list)*5+ts(b.slot)+b.k
	if let x = b.opt { s += tn(x)*3 }
	return s%1000003
}

fn tall(w: All) -> int {
	var s = tn(w.cur)+ta(w.a)*3+tb(w.box)
	for x in w.lists { s = (s*3+ta(x))%1000003 }
	for x in w.boxes { s = (s*3+tb(x))%1000003 }
	for x in w.leaves { s = (s*3+tl(x))%1000003 }
	for x in w.slots { s = (s*3+ts(x))%1000003 }
	for x in w.names { s = (s*3+len(x))%1000003 }
	for k in keys(w.m) { s = (s*3+tn(w.m[k])+len(k))%1000003 }
	for k in keys(w.mb) { s = (s*3+tb(w.mb[k])+k)%1000003 }
	return s
}
'''
T={'N':'Node','F':'Leaf','A':'[Node]','B':'Box','S':'str','E':'Slot'}
funs=[] # (name, param type or None, result type or None)
W=['w.cur','w.a','w.lists','w.boxes','w.box','w.m','w.mb','w.leaves','w.names','w.slots']
import re
def root(x): return re.match(r'w\.\w+',x)[0]
class Gen:
    def ok(g,l): return [x for x in l if root(x) in g.w]
    def __init__(g,vars,depth=0):
        g.v=[dict(x) for x in [vars]]; g.n=0; g.mild=r.random()<.7; g.ali=c([0,0,.06,.15]) if g.mild else .6; g.gone=set(); g.calls=r.random()<.45; g.out=[]; g.ind=1; g.deep=0; g.w=set(r.sample(W,c([2,3,3,4]))); g.types=c(['NNN','NNNB','NNNA','NNNABBFSE','NBSE','NNFS']); g.kinds=set(r.sample(range(7),c([1,2,3,7])))
    def names(g,t): return [k for s in g.v for k,(x,_) in s.items() if x==t and not (g.mild and k in g.gone and r.random()<.93)]
    def use(g,t):
        v=g.names(t)
        if not v: return None
        x=c(v); g.gone.add(x); return x
    def new(g): g.n+=1; return f'v{g.n}'
    def e(g,t,d=0):
        r_=r.random()
        if r_<.33:
            x=g.use(t)
            if x: return x
        if r.random()<g.ali:
            o={'N':['w.cur','w.a[0]','w.box.item','w.lists[0][0]','w.m["k1"]','w.boxes[0].item','w.a[i%len(w.a)]','w.mb[1].item'],'F':['w.cur.leaf','w.leaves[0]','w.a[0].leaf','w.box.item.leaf'],'A':['w.a','w.lists[0]','w.box.list','w.boxes[0].list'],'B':['w.box','w.boxes[0]','w.mb[1]','w.boxes[i%len(w.boxes)]'],'S':['w.cur.name','w.names[0]','w.a[0].name','w.leaves[0].t'],'E':['w.box.slot','w.slots[0]','w.boxes[0].slot']}[t]
            o=g.ok(o)
            o+=[f'{x}{f}' for a,f,q in [('N','.leaf','F'),('N','.name','S'),('B','.item','N'),('B','.list','A'),('A','[0]','N'),('B','.slot','E'),('F','.t','S'),('B','.item.leaf','F'),('B','.list[0]','N')] if q==t for x in g.names(a)]
            if o: return c(o)
        fs=[f for f in funs if f[2]==t]
        if fs and g.calls and d<2 and r.random()<.35:
            f=c(fs); return f'{f[0]}(w, i{", "+g.e(f[1],d+1) if f[1] else ""})'
        if t=='S': return c(['"t"+str(i)','str(i)','"lit"',f'{g.e("S",d+1)}+"x"' if d<2 else '"y"',f'sametext({g.e("S",d+1)})' if d<2 else '"z"'])
        if d>2: return {'N':'node(i)','F':'leaf(i)','A':'[node(i), node(i+1)]','B':'box(i)','E':'Empty'}[t]
        if t=='N': return c(['node(i)',f'node(i+{r.randint(1,9)})',f'Node {{ n: i, name: {g.e("S",d+1)}, leaf: {g.e("F",d+1)} }}']*2+[f'same({g.e("N",d+1)})',f'(i%{c([2,3])}==0 ? {g.e("N",d+1)} : {g.e("N",d+1)})',f'({g.e("B",d+1)}.opt??{g.e("N",d+1)})'])
        if t=='F': return c(['leaf(i)',f'leaf(i+{r.randint(1,9)})',f'Leaf {{ n: i, xs: [i, 1, 2], t: {g.e("S",d+1)} }}'])
        if t=='A': return c([f'[{g.e("N",d+1)}, {g.e("N",d+1)}]']*4+[f'filter({g.e("A",d+1)}, q => q.n!=0-1)',f'map({g.e("A",d+1)}, q => Node {{ n: q.n, name: q.name, leaf: leaf(q.n) }})',f'copy({g.e("A",d+1)})',f'{g.e("A",d+1)}[0..]'])
        if t=='B': return c([f'Box {{ item: {g.e("N",d+1)}, list: {g.e("A",d+1)}, slot: {g.e("E",d+1)}, opt: {c(["none",g.e("N",d+1)])}, k: i }}']*3+['box(i)','box(i+4)',f'wrap({g.e("N",d+1)}, i)',f'w.mk({g.e("N",d+1)})'])
        if t=='E': return c(['Empty',f'One({g.e("N",d+1)})',f'Two({g.e("N",d+1)}, {g.e("F",d+1)})'])
    def p(g,s): g.out.append('\t'*g.ind+s)
    def place(g,t):
        o={'N':['w.cur','w.a[0]','w.box.item','w.m["k"+str(i%3)]','w.boxes[0].item','w.lists[0][0]','w.box.opt','w.boxes[0].list[0]'],'F':['w.cur.leaf','w.leaves[0]','w.box.item.leaf','w.a[0].leaf'],'A':['w.a','w.lists[0]','w.box.list'],'B':['w.box','w.boxes[0]','w.mb[i%3]'],'S':['w.cur.name','w.names[0]','w.a[0].name','w.cur.leaf.t'],'E':['w.box.slot','w.slots[0]','w.boxes[0].slot']}[t]
        loc=[f'{x}{f}' for a,f,q in [('N','.leaf','F'),('N','.name','S'),('B','.item','N'),('B','.list','A'),('A','[0]','N'),('B','.slot','E'),('F','.t','S'),('B','.item.leaf','F'),('B','.list[0]','N'),('B','.opt','N')] if q==t for s in g.v for x,(ty,_) in s.items() if ty==a]
        o=g.ok(o)
        return c(loc) if loc and (not o or r.random()<.5) else c(o) if o else None
    def arr(g):
        l=[x for s in g.v for x,(t,_) in s.items() if t=='A']+[x+'.list' for s in g.v for x,(t,_) in s.items() if t=='B']
        return c(l) if l and r.random()<.5 else c(g.ok(['w.a','w.a','w.lists[0]','w.box.list','w.boxes[0].list']) or ['w.a'])
    def block(g,k,vars={}):
        g.v.append(dict(vars)); g.ind+=1; g.deep+=1
        n=len(g.out)
        for _ in range(k): g.stmt()
        if len(g.out)==n: g.p('s += 1')
        g.ind-=1; g.deep-=1; g.v.pop()
    def let(g,t,e,mut=None):
        x=g.new(); mut=r.random()<.3 if mut is None else mut; g.p(f'{"var" if mut else "let"} {x} = {e}'); g.v[-1][x]=(t,mut); return x
    def stmt(g):
        k=r.random(); lim=g.deep>=2
        if k<.3: t=c(g.types); g.let(t,g.e(t)); return
        if k<.42:
            a=g.arr(); g.p(f'if len({a})<9 {{ push({a}, {g.e("N")}) }}'); return
        if k<.52:
            # take out: there are always two or more left
            a=g.arr(); g.p(f'push({a}, {g.e("N")})'); how=c([f'pop({a})',f'remove({a}, 0)'])
            q=r.random()
            if q<.4: g.let('N',how)
            elif q<.6: g.p(f'{g.place("N") or "w.cur"} = {how}')
            elif q<.8: g.p(f's += tn({how})')
            elif q<.9: g.p(f'{how}' if how.startswith('rem') else f's += {how}.n')
            else: g.let('B',f'wrap({how}, i)')
            return
        if k<.7:
            t=c(g.types); q=g.place(t)
            if q: g.p(f'{q} = {g.e(t)}')
            return
        if k<.74:
            v=[(x,t) for s in g.v for x,(t,m) in s.items() if m]
            if v: x,t=c(v); g.p(f'{x} = {g.e(t)}'); return
        if k<.79 and g.calls:
            f=[f for f in funs if not f[2]]
            if f: f=c(f); g.p(f'{f[0]}(w, i{", "+g.e(f[1]) if f[1] else ""})'); return
        if k<.82:
            a,t=c([('w.lists','A'),('w.boxes','B'),('w.leaves','F'),('w.names','S'),('w.slots','E')]); g.p(f'push({a}, {g.e(t)})'); g.p(f'if len({a})>6 {{ remove({a}, 0) }}'); return
        if lim: g.p(f's += {c(["tn","tl","tb","ts"])}'.replace('tn',f'tn({g.e("N")})').replace('tl',f'tl({g.e("F")})').replace('tb',f'tb({g.e("B")})').replace('ts',f'ts({g.e("E")})')); return
        kk=c([0,1,2,3,4,5]);
        if kk not in g.kinds: t=c(g.types); q=g.place(t); q and g.p(f'{q} = {g.e(t)}'); return
        k=[.85,.88,.91,.95,.97,.99][kk]
        if k<.86:
            g.p(f'if i%{c([2,3,5])}=={c([0,1])} {{'); g.block(r.randint(1,2))
            if r.random()<.4: g.p('} else {'); g.block(r.randint(1,2))
            g.p('}'); return
        if k<.89:
            x=g.new(); g.p(f'if let {x} = {c(["w.box.opt","w.boxes[0].opt","("+g.e("B")+").opt"])} {{'); g.block(r.randint(1,2),{x:('N',False)}); g.p('}'); return
        if k<.92:
            x,y,z=g.new(),g.new(),g.new(); g.p(f'match {c(["w.box.slot","w.slots[0]","("+g.e("E")+")"])} {{'); g.ind+=1
            g.p('Empty => {'); g.block(1); g.p('}'); g.p(f'One({x}) => {{'); g.block(r.randint(1,2),{x:('N',False)}); g.p('}'); g.p(f'Two({y}, {z}) => {{'); g.block(r.randint(1,2),{y:('N',False),z:('F',False)}); g.p('}'); g.ind-=1; g.p('}'); return
        if k<.96:
            x=g.new(); a,t=c([('w.boxes','B'),('w.a','N'),('w.lists','A'),('('+g.e('A')+')','N'),('filter(w.a, q => q.n>2)','N'),('w.a[0..2]','N'),('w.leaves','F')]); g.p(f'for {x} in {a} {{'); g.block(r.randint(1,2),{x:(t,False)}); g.p('}'); return
        if k<.98:
            j=g.new(); g.p(f'for {j} in 0..{r.randint(2,4)} {{'); g.block(r.randint(1,3)); g.p('}'); return
        x=g.new(); g.p(f'let {x} = {g.e("A")}'); g.v[-1][x]=('A',False); y=g.new(); g.p(f'while len({x})>2 {{'); g.ind+=1; g.p(f'let {y} = pop({x})'); g.ind-=1; g.block(1,{y:('N',False)}); g.p('}')
print(P)
F=max(3,N//4)
for k in range(F):
    pt=c([None,'N','N','B','A','F','S']); rt=c([None,None,'N','N','B','A','E'])
    g=Gen({'x':(pt,False)} if pt else {}); g.p('var s = 0')
    for _ in range(r.choice([1,1,2,3])): g.stmt()
    if rt: g.p('if s<0 { print(s) }'); g.p(f'return {g.e(rt)}')
    else: g.p('w.box.k = s%7')
    print(f'fn f{k}(w: All, i: int{", x: "+T[pt] if pt else ""}){" -> "+T[rt] if rt else ""} {{\n'+'\n'.join(g.out)+'\n}\n'); funs.append((f'f{k}',pt,rt))
for k in range(N):
    g=Gen({}); g.ind=2
    for _ in range(r.choice([2,3,3,4,4,5,6,8])): g.stmt()
    if not g.out: g.p('s += 1')
    print(f'''fn run{k}() -> int {{
	let w = All {{ cur: node(1), a: [node(2), node(3), node(4)], lists: [[node(5), node(6)]], boxes: [box(7), box(8)], box: box(9), m: {{"k1": node(10)}}, mb: {{1: box(11)}}, leaves: [leaf(12)], names: ["a", "b"], slots: [One(node(13))], mk: q => Box {{ item: q, list: [q, q], slot: One(q), opt: none, k: 3 }} }}
	var s = 0
	for i in 1..{c([25,40])} {{
'''+'\n'.join(g.out)+f'''
		s = (s*3+{c(['tall(w)','tall(w)','tn(w.cur)','i'])})%1000003
	}}
	return (s+tall(w))%1000003
}}
''')
print('fn main() {'); [print(f'	print("{k} "+str(run{k}()))') for k in range(N)]; print('}')
