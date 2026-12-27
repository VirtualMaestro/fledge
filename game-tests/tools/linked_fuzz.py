#!/usr/bin/env python3
# linked_fuzz.py SEED [N]: a small program over lists and trees in which each node mostly has one owner, so that src/linear.rs
# frees what is replaced (FLEDGE_LINEAR=2 tells). The proof is one for the whole program, so programs are small.
import random,sys
r=random.Random(int(sys.argv[1])); c=r.choice
bad=c([0,0,0,.1])
F=[]
class G:
    def __init__(g,par): g.o=[]; g.i=1; g.n=0; g.t=[x for x,t in par if t=='T']; g.free=[]; g.deep=0; g.loop=False
    def p(g,s): g.o.append('\t'*g.i+s)
    def new(g): g.n+=1; return f'v{g.n}'
    def num(g,d=0):
        o=['i','3','i+1','w.sel','w.tree.k','w.all[w.sel].k','len(w.all)']
        if d<2: o+=[f'(i%{c([2,3])}==0 ? {g.num(d+1)} : {g.num(d+1)})']*2+[f'add({g.read()}, {g.num(d+1)})',f'(maybe(i)??{g.num(d+1)})',f'{g.num(d+1)}+{g.num(d+1)}',f'last({g.read()}.next, {g.num(d+1)})']
        fs=[f for f in F if f[1]=='int']
        if fs and d<2: o+=[g.call(c(fs),d+1)]*3
        return c(o)
    def call(g,f,d=0):
        return f'{f[0]}(w, i'+''.join(', '+(g.read() if t=='T' else g.give(d+1)) for t in f[2])+')'
    def read(g): return c(['w.tree','w.two','w.all[0]','w.all[w.sel]','w.slot.tree','w.m[1]']+g.t*3)
    def give(g,d=0):
        if r.random()<bad: return 'get(w.m, 1, tree(i))'
        if r.random()<bad: return g.read()
        o=['tree(i)','pair(i)','pair(i+3)']*2
        if d<2: o+=[f'Tree {{ k: {g.num(d+1)}, name: "x"+str(i), next: {c(["none",g.give(d+1)])}, kids: [{c(["",g.give(d+1)])}] }}',f'Tree {{ next: {g.give(d+1)}, name: "y", k: {g.num(d+1)}, kids: [] }}',f'cons({g.num(d+1)}, {g.give(d+1)})',f'(i%2==0 ? {g.give(d+1)} : {g.give(d+1)})']
        fs=[f for f in F if f[1]=='Tree']
        if fs and d<2: o+=[g.call(c(fs),d+1)]*4
        return c(o)
    def place(g): return c(['w.tree','w.tree','w.two','w.all[0]','w.all[w.sel]','w.all[1]','w.slot.tree','w.m[1]','w.m[i%3]','w.tree.next','w.two.next','w.all[w.sel].next']+[x+'.next' for x in g.t]+['w.rows[w.sel][0]'])
    def block(g,k):
        g.i+=1; g.deep+=1; t=list(g.t); n=len(g.o)
        for _ in range(k): g.stmt()
        if len(g.o)==n: g.p('s += 1')
        g.t=t; g.i-=1; g.deep-=1
    def stmt(g):
        if r.random()<.3 and g.deep<2:
            j=c([0,1,2,3,3,4,4,5,5,6,6,7,7,8,8,9,10,10,11]); x=g.new(); y=g.new(); t=list(g.t)
            if j==0: g.p(f'w.cell = {c(["One("+g.give()+")","Two("+g.give()+", "+g.num()+")","Empty"])}')
            elif j==1:
                g.p('match w.cell {'); g.i+=1; g.p('Empty => { s += 1 }')
                for h in (f'One({x})',f'Two({x}, {y})'):
                    g.p(h+' => {'); g.t=t+[x]; g.p(f'\ts += {x}.k'); g.block(1); g.p('}')
                g.i-=1; g.p('}')
            elif j==2: g.p(f'w.opt = {c(["none",g.give(),"w.tree.next"])}')
            elif j==3: g.p(f'if let {x} = w.opt {{'); g.t=t+[x]; g.block(c([1,2])); g.p(c(['\tw.opt = none','\ts += 1',f'\tw.tree = {x}\n'+'\t'*g.i+'\tw.opt = none'])); g.p('}')
            elif j==4: g.p(f'push({g.read()}.kids, {g.give()})')
            elif j==5: q=g.read(); g.p(f'if len({q}.kids)>0 {{ {g.place()} = pop({q}.kids) }}')
            elif j==6: g.p(f'for {x} in {g.read()}.kids {{'); g.t=t+[x]; g.p(f'\ts += {x}.k'); g.block(1); g.p('\tif s>900 { break }'); g.p('}')
            elif j==7: g.p(f'if let {x} = risky(w, {g.num()}) {{'); g.t=t+[x]; g.p(c([f'\t{g.place()} = {x}',f'\ts += {x}.k'])); g.p('}')
            elif j==8: g.p(f'var {x} = 0'); g.p(f'while {x}<3 {{'); g.p(f'\t{x} += 1'); g.block(c([1,2])); g.p('}')
            elif j==9: g.p(f'w.all = filter(w.all, t => t.k%{c([2,3])}!=1)'); g.p(f'push(w.all, {g.give()})'); g.p(f'push(w.all, {g.give()})')
            elif j==10: g.p(f'let {x} = {g.read()}.next'); g.p(f'{g.place()} = {g.give()}'); g.p(f's += last({x}, i)')
            else: g.p('sort_by(w.all, t => t.k)'); g.p(f'insert(w.all, 0, {g.give()})'); g.p('if len(w.all)>6 { remove(w.all, 6) }')
            g.t=t; return
        k=r.random()
        if k<.3: g.p(f'{g.place()} = {g.give()}')
        elif k<.45: g.p(f'{g.read()}.k {c(["=","=","+="])} {g.num()}')
        elif k<.5: g.p(f'{g.read()}.name = "n"+str({g.num()})')
        elif k<.6: g.p(f's += {g.num()}')
        elif k<.65: x=g.new(); g.p(f'let {x} = {c([g.read(),g.give()])}'); g.t.append(x); g.p(f's += {x}.k')
        elif k<.7: g.p(f'push(w.all, {g.give()})'); g.p(c(['s += pop(w.all).k','if len(w.all)>4 { remove(w.all, 0) }',f'{g.place()} = remove(w.all, 0)','remove(w.all, 1)','if len(w.all)>4 { w.all = [tree(i), pair(i)] }']))
        elif k<.74: g.p(f'w.slot = Slot {{ tree: {g.give()}, k: {g.num()} }}')
        elif k<.77: x=g.new(); g.p(f'let {x} = w.tree'); g.p('w.tree = w.two'); g.p(f'w.two = {c([x,g.give()])}')
        elif k<.8 and [f for f in F if not f[1]]: g.p(g.call(c([f for f in F if not f[1]])))
        elif k<.83: g.p(f'w.sel = 1-w.sel')
        elif g.deep>1: g.p(f's += {g.num()}')
        elif k<.88:
            x=g.new(); g.p(f'if let {x} = {g.read()}.next {{'); t=list(g.t); g.t.append(x); g.block(r.randint(1,2)); g.t=t; g.p('}')
        elif k<.93:
            g.p(f'if i%{c([2,3])}==0 {{'); g.block(r.randint(1,2))
            if r.random()<.4: g.p('} else {'); g.block(1)
            g.p('}')
        elif k<.96:
            x=g.new(); g.p(f'for {x} in w.all {{'); t=list(g.t); g.t.append(x); g.p(f'\ts += {x}.k'); g.block(1); g.t=t; g.p(f'\tif len(w.all)>5 {{ break }}'); g.p('}')
        else:
            x=g.new(); g.p(f'var {x} = {g.read()}'); y=g.new(); g.p(f'for {y} in 0..3 {{'); g.p(f'\tif let z = {x}.next {{ {x} = z }}'); g.t.append(x); g.block(1); g.p('}')
print('''struct Tree {
	k: int
	name: str
	next: Tree?
	kids: [Tree]
}

enum Cell {
	Empty
	One(Tree)
	Two(Tree, int)
}

struct Slot {
	tree: Tree
	k: int
}

struct World {
	tree: Tree
	two: Tree
	all: [Tree]
	rows: [[Tree]]
	slot: Slot
	m: {int: Tree}
	cell: Cell
	opt: Tree?
	sel: int
}

fn tree(i: int) -> Tree = Tree { k: i, name: "t"+str(i), next: none, kids: [] }

fn pair(i: int) -> Tree = Tree { k: i, name: "p"+str(i), next: tree(i+1), kids: [tree(i+2)] }

fn cons(i: int, t: Tree) -> Tree = Tree { k: i, name: "c", next: t, kids: [] }

fn add(t: Tree, i: int) -> int = (t.k+i+len(t.name))%1000003

fn last(t: Tree?, i: int) -> int {
	if let x = t { return add(x, i) }
	return i
}

fn maybe(i: int) -> int? = i%3!=1 ? i : none

fn sum(t: Tree) -> int {
	var s = 0
	var at = t
	for i in 0..9 {
		s = (s*3+at.k%1000+len(at.name))%1000003
		s += len(at.kids)
		if len(at.kids)>0 { s = (s*5+at.kids[len(at.kids)-1].k)%1000003 }
		if let x = at.next { at = x } else { break }
	}
	return s
}

fn total(w: World) -> int {
	var s = sum(w.tree)+sum(w.two)*3+sum(w.slot.tree)+w.slot.k%1000+w.sel
	for x in w.all { s = (s*3+sum(x))%1000003 }
	for x in w.rows { s = (s*3+sum(x[0]))%1000003 }
	for k in keys(w.m) { s = (s*3+sum(w.m[k])+k)%1000003 }
	match w.cell {
		Empty => { s += 1 }
		One(x) => { s = (s*3+sum(x))%1000003 }
		Two(x, n) => { s = (s*3+sum(x)+n)%1000003 }
	}
	if let x = w.opt { s = (s*3+sum(x))%1000003 }
	return s
}

fn risky(w: World, i: int) -> Tree! {
	if i%5==4 { fail("five") }
	w.two = tree(i)
	return pair(i)
}
''')
W='World { tree: pair(1), two: pair(3), all: [pair(5), pair(7), tree(9)], rows: [[tree(1)], [pair(2)]], slot: Slot { tree: pair(4), k: 0 }, m: {1: pair(6)}, cell: One(tree(8)), opt: none, sel: 0 }'
for k in range(c([1,2,2,3])):
    par=[('x','T') for _ in range(c([0,0,1]))]; owns=[]; ret=c(['int','int','Tree','Tree',None]); g=G(par); g.p('var s = 0')
    for _ in range(c([1,1,2,3])): g.stmt()
    if ret=='int': g.p(f'return (s+{g.num()})%1000003')
    elif ret: g.p('w.slot.k = s%1000'); g.p(f'return {g.give()}')
    else: g.p('w.slot.k = s%1000')
    print(f'fn f{k}(w: World, i: int{", x: Tree" if par else ""}){" -> "+ret if ret else ""} {{\n'+'\n'.join(g.o)+'\n}\n'); F.append((f'f{k}',ret,['T' for _ in par]))
g=G([])
for _ in range(c([1,2,3,4])): g.stmt()
o='\n'.join(g.o)
print(f'fn once(w: World, i: int) -> int {{\n	var s = 0\n{o}\n	return s%1000003\n}}\n')
print(f'fn main() {{\n	let a = {W}\n	print(once(a, 2))\n	print(total(a))\n	print(once(a, 3))\n	print(total(a))\n	let w = {W}\n	var s = 0\n	for i in 1..60 {{')
print('\n'.join('\t'+x for x in g.o)); print('		s = (s%1000003*3+total(w))%1000003\n	}\n	print(s)\n}')
