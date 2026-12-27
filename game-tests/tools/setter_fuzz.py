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
	tree: Tree
	cell: Cell[Node]
	has: [Has]
	k0: int
}

fn leaf(i: int) -> Leaf = Leaf { n: i, xs: [i, i+1, i+2], t: "leaf"+str(i) }

fn node(i: int) -> Node = Node { n: i, name: "node"+str(i), leaf: leaf(i) }

fn box(i: int) -> Box = Box { item: node(i), list: [node(i+1), node(i+2)], slot: One(node(i+3)), opt: none, k: i }

fn wrap(x: Node, i: int) -> Box = Box { item: x, list: [x], slot: Empty, opt: x, k: i }

fn same(x: Node) -> Node = x

struct Tree {
	val: Node
	kids: [Tree]
	next: Tree?
}

struct Src {
	at: int
	end: int
}

struct Cell[T] {
	v: T
	old: [T]
}

interface Has {
	fn give(s: Self, x: Node) -> Node
	fn keep(s: Self, x: Node)
}

impl Has for Box {
	fn give(s: Box, x: Node) -> Node {
		return s.k%2==0 ? s.item : x
	}
	fn keep(s: Box, x: Node) {
		s.item = x
	}
}

impl Has for Tree {
	fn give(s: Tree, x: Node) -> Node {
		return s.val
	}
	fn keep(s: Tree, x: Node) {
		s.kids = [Tree { val: x, kids: [], next: none }]
	}
}

var last = Node { n: 0, name: "g", leaf: Leaf { n: 0, xs: [0], t: "g" } }
var seen: [Node] = []

fn next(s: Src) -> int? {
	if s.at>=s.end { return none }
	s.at += 1
	return s.at
}

fn src(n: int) -> Src = Src { at: 0, end: n }

fn tree(x: Node) -> Tree = Tree { val: x, kids: [], next: none }

fn chain(x: Node, t: Tree) -> Tree = Tree { val: x, kids: [t], next: none }

fn put[T](c: Cell[T], x: T) {
	c.old = [c.v]
	c.v = x
}

fn swap[T](c: Cell[T], x: T) -> T {
	let was = c.v
	c.v = x
	return was
}

fn note(x: Node) -> Node {
	last = x
	return x
}

fn tt(t: Tree, d: int) -> int {
	var s = tn(t.val)+d
	if d>6 { return s }
	for k in t.kids { s = (s*3+tt(k, d+1))%1000003 }
	if let x = t.next { s = (s*5+tt(x, d+1))%1000003 }
	return s
}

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
	var s = tn(w.cur)+ta(w.a)*3+tb(w.box)+tt(w.tree, 0)+tn(w.cell.v)+ta(w.cell.old)+tn(last)+ta(seen)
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
T={'T':'Tree','N':'Node','F':'Leaf','A':'[Node]','B':'Box','S':'str','E':'Slot'}
funs=[] # (name, param type or None, result type or None)
W=['w.cur','w.a','w.lists','w.boxes','w.box','w.m','w.mb','w.leaves','w.names','w.slots','w.tree','w.cell','w.has','last','seen']
import re
def root(x): return re.match(r'(w\.)?\w+',x)[0]
X={'N':['w.tree.val','w.cell.v','w.cell.old[0]','last','seen[0]'],'F':['last.leaf','w.cell.v.leaf'],'A':['seen','w.cell.old'],'B':[],'S':['last.name','w.tree.val.name'],'E':[],'T':['w.tree','w.tree']}
class Gen:
    def ok(g,l,t=None): return [x for x in l+(X[t] if t else []) if root(x) in g.w]
    def __init__(g,vars,depth=0):
        g.v=[dict(x) for x in [vars]]; g.n=0; g.mild=r.random()<.7; g.ali=c([0,0,.06,.15]) if g.mild else .6; g.gone=set(); g.calls=r.random()<.45; g.out=[]; g.ind=1; g.deep=0; g.w=set(r.sample(W,c([2,3,3,4]))); g.types=c(['NNN','NNNB','NNNA','NNNABBFSET','NBSE','NNFS','NNT','NTTA']); g.kinds=set(r.sample(range(7),c([1,2,3,7])))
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
            o={'N':['w.cur','w.a[0]','w.box.item','w.lists[0][0]','w.m["k1"]','w.boxes[0].item','w.a[i%len(w.a)]','w.mb[1].item'],'F':['w.cur.leaf','w.leaves[0]','w.a[0].leaf','w.box.item.leaf'],'A':['w.a','w.lists[0]','w.box.list','w.boxes[0].list'],'B':['w.box','w.boxes[0]','w.mb[1]','w.boxes[i%len(w.boxes)]'],'S':['w.cur.name','w.names[0]','w.a[0].name','w.leaves[0].t'],'E':['w.box.slot','w.slots[0]','w.boxes[0].slot'],'T':[]}[t]
            o=g.ok(o,t)
            o+=[f'{x}{f}' for a,f,q in [('N','.leaf','F'),('N','.name','S'),('B','.item','N'),('B','.list','A'),('A','[0]','N'),('B','.slot','E'),('F','.t','S'),('B','.item.leaf','F'),('B','.list[0]','N'),('T','.val','N')] if q==t for x in g.names(a)]
            if o: return c(o)
        fs=[f for f in funs if f[2]==t]
        if fs and g.calls and d<2 and r.random()<.35:
            f=c(fs); return f'{f[0]}(w, i{", "+g.e(f[1],d+1) if f[1] else ""})'
        if t=='S': return c(['"t"+str(i)','str(i)','"lit"',f'{g.e("S",d+1)}+"x"' if d<2 else '"y"',f'sametext({g.e("S",d+1)})' if d<2 else '"z"'])
        if d>2: return {'N':'node(i)','F':'leaf(i)','A':'[node(i), node(i+1)]','B':'box(i)','E':'Empty','T':'tree(node(i))'}[t]
        if t=='T': return c([f'tree({g.e("N",d+1)})',f'chain({g.e("N",d+1)}, {g.e("T",d+1) if r.random()<.2 else "tree(node(i))"})',f'Tree {{ val: {g.e("N",d+1)}, kids: [], next: none }}'])
        if t=='N' and r.random()<.2:
            return c([f'note({g.e("N",d+1)})',f'swap(w.cell, {g.e("N",d+1)})',f'w.has[{c([0,1])}].give({g.e("N",d+1)})' if 0 else f'give(w.has[{c([0,1])}], {g.e("N",d+1)})'])
        if t=='N': return c(['node(i)',f'node(i+{r.randint(1,9)})',f'Node {{ n: i, name: {g.e("S",d+1)}, leaf: {g.e("F",d+1)} }}']*2+[f'same({g.e("N",d+1)})',f'(i%{c([2,3])}==0 ? {g.e("N",d+1)} : {g.e("N",d+1)})',f'({g.e("B",d+1)}.opt??{g.e("N",d+1)})'])
        if t=='F': return c(['leaf(i)',f'leaf(i+{r.randint(1,9)})',f'Leaf {{ n: i, xs: [i, 1, 2], t: {g.e("S",d+1)} }}'])
        if t=='A' and r.random()<.2: return c([f'map(src(2), z => {g.e("N",d+1)})'])
        if t=='A': return c([f'[{g.e("N",d+1)}, {g.e("N",d+1)}]']*4+[f'filter({g.e("A",d+1)}, q => q.n!=0-1)',f'map({g.e("A",d+1)}, q => Node {{ n: q.n, name: q.name, leaf: leaf(q.n) }})',f'copy({g.e("A",d+1)})',f'{g.e("A",d+1)}[0..]'])
        if t=='B': return c([f'Box {{ item: {g.e("N",d+1)}, list: {g.e("A",d+1)}, slot: {g.e("E",d+1)}, opt: {c(["none",g.e("N",d+1)])}, k: i }}']*3+['box(i)','box(i+4)',f'wrap({g.e("N",d+1)}, i)',f'w.mk({g.e("N",d+1)})'])
        if t=='E': return c(['Empty',f'One({g.e("N",d+1)})',f'Two({g.e("N",d+1)}, {g.e("F",d+1)})'])
    def p(g,s): g.out.append('\t'*g.ind+s)
    def place(g,t):
        o={'N':['w.cur','w.a[0]','w.box.item','w.m["k"+str(i%3)]','w.boxes[0].item','w.lists[0][0]','w.box.opt','w.boxes[0].list[0]'],'F':['w.cur.leaf','w.leaves[0]','w.box.item.leaf','w.a[0].leaf'],'A':['w.a','w.lists[0]','w.box.list'],'B':['w.box','w.boxes[0]','w.mb[i%3]'],'S':['w.cur.name','w.names[0]','w.a[0].name','w.cur.leaf.t'],'E':['w.box.slot','w.slots[0]','w.boxes[0].slot'],'T':[]}[t]
        loc=[f'{x}{f}' for a,f,q in [('N','.leaf','F'),('N','.name','S'),('B','.item','N'),('B','.list','A'),('A','[0]','N'),('B','.slot','E'),('F','.t','S'),('B','.item.leaf','F'),('B','.list[0]','N'),('B','.opt','N'),('T','.val','N'),('T','.next','T')] if q==t for s in g.v for x,(ty,_) in s.items() if ty==a]
        o=g.ok(o,t)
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
        if r.random()<.35:
            i=c(['0','0','i%len(w.a)','1','i*i%2','noted(w, i%2)'])
            o=[('w.a',f'p_a0(w, {g.e("N")})'),('w.a',f'p_ai(w, {i}, {g.e("N")})'),('w.a',f'p_ak(w, {g.e("N")})'),('w.a',f'p_ax(w, i%2, {c([0,1])}, {g.e("N")})'),('w.box',f'p_bl(w, {g.e("N")}, {c(["0","1","i%2"])})'),('w.cell',f'p_old(w, {g.e("N")})'),('w.leaves',f'p_leaf(w, 0, {g.e("F")})'),('w.names',f'p_name(w, i%2, {g.e("S")})'),('w.slots',f'p_slot(w, 0, {g.e("E")})'),('w.boxes',f'p_box(w, i%2, {g.e("B")})'),('w.lists',f'p_list(w, 0, {g.e("A")})'),('w.a',f'q_a(w.a, i%2, {g.e("N")})')]
            o+=[('w.cur',f'p_cur(w, {g.e("N")})'),('w.box',f'p_boxi(w, {g.e("N")})'),('w.box',f'p_boxl(w, {g.e("A")})'),('w.m',f'p_m(w, "k"+str(i%3), {g.e("N")})'),('w.mb',f'p_mb(w, i%3, {g.e("B")})'),('w.m',f'q_m(w.m, "k1", {g.e("N")})'),('w.box',f'q_it(w.box, {g.e("N")})'),('w.cur',f'q_nm(w.cur, {g.e("S")})'),('w.a',f'q_nm(w.a[0], {g.e("S")})'),('last',f'q_nm(last, {g.e("S")})'),('seen',f'q_a0(seen, {g.e("N")})'),('w.boxes',f'q_bx(w.boxes[0], 0, {g.e("N")})')]
            o=[x for a,x in o if a in g.w]
            for a in g.names('A'): o+=[f'q_a({a}, 0, {g.e("N")})',f'q_a0({a}, {g.e("N")})']*3
            for a in g.names('B'): o+=[f'q_bx({a}, 0, {g.e("N")})']*3
            if o: g.p(c(o)); return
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
        if k<.80:
            q=c([f'sort_by({g.arr()}, q => 0-q.n)',f'put(w.cell, {g.e("N")})',f'keep(w.has[{c([0,1])}], {g.e("N")})','if len(keys(w.m))>1 { remove(w.m, keys(w.m)[0]) }',f'w.m["q"+str(i%4)] = {g.e("N")}',f's += len(map(src(2), z => {g.e("N")}))',f's += count(src(3), z => tn({g.e("N")})>z)']); g.p(q); return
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
print('''fn p_a0(w: All, x: Node) { w.a[0] = x }
fn p_ai(w: All, k: int, x: Node) { w.a[k] = x }
fn p_ak(w: All, x: Node) { w.a[w.k0] = x }
fn p_ax(w: All, k: int, d: int, x: Node) { w.a[d*1+k] = x }
fn p_bl(w: All, x: Node, k: int) { w.box.list[k] = x }
fn p_old(w: All, x: Node) { w.cell.old[0] = x }
fn p_leaf(w: All, k: int, x: Leaf) { w.leaves[k] = x }
fn p_name(w: All, k: int, x: str) { w.names[k] = x }
fn p_slot(w: All, k: int, x: Slot) { w.slots[k] = x }
fn p_box(w: All, k: int, x: Box) { w.boxes[k] = x }
fn p_list(w: All, k: int, x: [Node]) { w.lists[k] = x }
fn noted(w: All, k: int) -> int {
	w.k0 = k
	return k
}
fn p_cur(w: All, x: Node) { w.cur = x }
fn p_boxi(w: All, x: Node) { w.box.item = x }
fn p_boxl(w: All, x: [Node]) { w.box.list = x }
fn p_m(w: All, k: str, x: Node) { w.m[k] = x }
fn p_mb(w: All, k: int, x: Box) { w.mb[k] = x }
fn q_m(m: {str: Node}, k: str, x: Node) { m[k] = x }
fn q_it(b: Box, x: Node) { b.item = x }
fn q_nm(b: Node, x: str) { b.name = x }
fn q_a(a: [Node], k: int, x: Node) { a[k] = x }
fn q_a0(a: [Node], x: Node) { a[0] = x }
fn q_all(a: [[Node]], k: int, x: [Node]) { a[k] = x }
fn q_bx(b: Box, k: int, x: Node) { b.list[k] = x }
''')
F=max(3,N//4)
for k in range(F):
    pt=c([None,'N','N','B','A','F','S']); rt=c([None,None,'N','N','B','A','E'])
    g=Gen({'x':(pt,False)} if pt else {}); g.p('var s = 0')
    for _ in range(r.choice([1,1,2,3])): g.stmt()
    if rt: g.p('if s<0 { print(s) }'); g.p(f'return {g.e(rt)}')
    else: g.p('w.box.k = s%7')
    print(f'fn f{k}(w: All, i: int{", x: "+T[pt] if pt else ""}){" -> "+T[rt] if rt else ""} {{\n'+'\n'.join(g.out)+'\n}\n'); funs.append((f'f{k}',pt,rt))
LIT='''All { cur: node(1), a: [node(2), node(3), node(4)], lists: [[node(5), node(6)]], boxes: [box(7), box(8)], box: box(9), m: {"k1": node(10)}, mb: {1: box(11)}, leaves: [leaf(12)], names: ["a", "b"], slots: [One(node(13))], mk: q => Box { item: q, list: [q, q], slot: One(q), opt: none, k: 3 }, tree: tree(node(14)), cell: Cell { v: node(15), old: [node(16)] }, has: [box(17), tree(node(18))], k0: 0 }'''
print('fn mkw() -> All = '+LIT+'\n')
for k in range(N):
    WORLD=c([LIT,'mkw()'])
    g=Gen({}); g.ind=2
    for _ in range(r.choice([2,3,3,4,4,5,6,8])): g.stmt()
    if not g.out: g.p('s += 1')
    print(f'''fn run{k}() -> int {{
	let w = {WORLD}
	last = node(19)
	seen = [node(20)]
	var s = 0
	for i in 1..{c([25,40])} {{
'''+'\n'.join(g.out)+f'''
		s = (s*3+{c(['tall(w)','tall(w)','tn(w.cur)','i'])})%1000003
	}}
	return (s+tall(w))%1000003
}}
''')
print('fn main() {'); [print(f'	print("{k} "+str(run{k}()))') for k in range(N)]; print('}')
