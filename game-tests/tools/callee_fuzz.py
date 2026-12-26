#!/usr/bin/env python3
# programs of functions that make a value under a name, store it once and use it in random other ways: callee_fuzz.py SEED N > x.fdg
# C of `build --release` under ASan must print what `run --interpret` prints
import random,sys
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
P='''struct Leaf {
	n: int
	xs: [int]
	t: str
}

struct Node {
	n: int
	name: str
	a: [int]
	sub: Leaf
	kids: [Leaf]
}

struct All {
	cur: Node
	other: Node
	list: [Node]
	rows: [[int]]
	leaf: Leaf
	leaves: [Leaf]
	m: {str: Node}
	names: [str]
	fns: [fn() -> int]
	mk: fn(int) -> Node
	pick: fn(Node) -> Node
}

fn leaf(i: int) -> Leaf {
	return Leaf { n: i, xs: [i, i+1, i+2, i+3, i+4], t: "leaf"+str(i) }
}

fn node(i: int) -> Node {
	return Node { n: i, name: "node"+str(i), a: [i, i*2, i*3, 1, 2, 3], sub: leaf(i), kids: [leaf(i+1), leaf(i+2)] }
}

fn same(x: Node) -> Node {
	return x
}

fn hold(all: All, x: Node) -> int {
	all.other = x
	return 1
}

fn hold_leaf(all: All, x: Leaf) -> int {
	all.leaf = x
	return 0
}

fn hold_row(all: All, x: [int]) -> int {
	all.rows[0] = x
	return 2
}

fn total(x: Node) -> int {
	var s = x.n+len(x.name)+x.sub.n+len(x.sub.t)
	for v in x.a {
		s += v
	}
	for v in x.sub.xs {
		s += v
	}
	for k in x.kids {
		s += k.n+len(k.t)+k.xs[0]
	}
	return s%1000003
}

fn sum(all: All) -> int {
	var s = total(all.cur)+total(all.other)*3+all.leaf.n+all.leaf.xs[1]+len(all.leaf.t)
	for x in all.list {
		s += total(x)*5
	}
	for x in all.rows {
		for v in x {
			s += v
		}
	}
	for x in all.leaves {
		s += x.n+x.xs[2]+len(x.t)
	}
	for k in sorted(keys(all.m)) {
		s += total(all.m[k])*7
	}
	for t in all.names {
		s += len(t)
	}
	return s%1000003
}
'''
P=P.replace("sorted(keys(all.m))","keys(all.m)")
def body(k):
    L=[]; ns=[]; ls=[]; rs=[]; c=[0]
    def fresh(p): c[0]+=1; return f'{p}{c[0]}'
    def I(): return r.choice(['i','i+1','i%5','7'])
    def num(d=0):
        o=['i','3']
        if ns: v=r.choice(ns); o+=[f'{v}.n',f'len({v}.a)',f'{v}.a[i%2]',f'{v}.sub.xs[1]',f'len({v}.name)',f'{v}.kids[0].n',f'total({v})']
        if ns and d<1: v=r.choice(ns); o+=[f'{v}.a[hold(all, {v})]',f'{v}.kids[hold(all, {v})].n',f'{v}.kids[0].xs[hold_leaf(all, {v}.sub)]',f'{v}.a[hold_row(all, {v}.a)]']*1
        if ls: o+=[f'{r.choice(ls)}.n',f'{r.choice(ls)}.xs[0]']
        if rs: o+=[f'{r.choice(rs)}[0]',f'sum({r.choice(rs)})' if 0 else f'{r.choice(rs)}[1]']
        return r.choice(o)
    def Rw(new=0):
        o=['[i, i+1, i+2, i+3]',f'[{num(1)}, {num(1)}, i, 4]','leaf(i).xs']
        if not new:
            o+=rs*3+[f'{v}.a' for v in ns]+[f'{v}.xs' for v in ls]+['all.rows[i%3]','all.cur.a','all.other.a']
        return r.choice(o)
    def Lf(new=0):
        o=['leaf(i)',f'Leaf {{ n: i, xs: {Rw(new)}, t: "t"+str(i) }}']
        if not new: o+=ls*3+[f'{v}.sub' for v in ns]+[f'{v}.kids[0]' for v in ns]+['all.leaf','all.cur.sub','all.other.sub','all.leaves[i%2]']
        return r.choice(o)
    def Nd(new=0):
        o=['node(i)','node(i+3)','all.mk(i)',f'Node {{ n: i, name: "x"+str(i), a: {Rw(new)}, sub: {Lf(new)}, kids: [{Lf(new)}, leaf(i)] }}']
        if not new:
            o+=ns*4+['all.cur','all.other','all.list[i%3]','all.m["k"+str(i%3)]']+[f'same({v})' for v in ns]+[f'all.pick({v})' for v in ns]
        return r.choice(o)
    def use():
        k=r.randrange(15)
        if k<3: L.append(f'	s += {num()}')
        elif k==3: v=fresh('n'); L.append(f'	let {v} = {Nd()}'); ns.append(v)
        elif k==4: v=fresh('l'); L.append(f'	let {v} = {Lf()}'); ls.append(v)
        elif k==5: v=fresh('r'); L.append(f'	let {v} = {Rw()}'); rs.append(v)
        elif k==6 and ns: v=r.choice(ns); L.append(f'	push({v}.a, {num()})')
        elif k==7 and ns: v=r.choice(ns); L.append(r.choice([f'	{v}.sub = {Lf()}',f'	{v}.a = {Rw()}',f'	{v}.a[{r.choice(["i%3","0",f"hold(all, {v})"])}] = {num()}',f'	{v}.kids[i%2] = {Lf()}',f'	{v}.name = "y"+str(i)',f'	{v}.kids[0].xs = {Rw()}']))
        elif k==8 and ns: v=r.choice(ns); L.append(r.choice([f'	hold(all, {v})',f'	hold_leaf(all, {v}.sub)',f'	hold_row(all, {v}.a)']))
        elif k==9 and ns: v=r.choice(ns); L.append(f'	all.fns[i%2] = () => {v}.n+len({v}.a)')
        elif k==10 and ns:
            v=r.choice(ns); w=fresh('k'); L.append(f'	for {w} in {v}.kids {{\n		s += {w}.n\n		{r.choice([f"all.leaf = {w}",f"push({w}.xs, 1)","s += 1"])}\n	}}')
        elif k==11 and ns: v=r.choice(ns); L.append(f'	reverse({v}.a)' )
        else: store()
    def store(must=0):
        n=Nd(); 
        L.append(r.choice([f'	all.cur = {n}',f'	all.other = {n}',f'	all.list[i%3] = {n}',f'	all.m["k"+str(i%3)] = {n}',f'	all.leaf = {Lf()}',f'	all.rows[i%3] = {Rw()}',f'	all.leaves[i%2] = {Lf()}',f'	all.names[i%2] = "nm"+str({num(1)})',f'	all.cur.sub = {Lf()}',f'	all.cur.a = {Rw()}',f'	push(all.list, {n})\n	remove(all.list, 0)',
          f'	push(all.leaves, {Lf()})\n	s += pop(all.leaves).n']))
    kind=r.randrange(5)
    v='b'
    if kind<4:
        L.append(f'	let b = {Nd(r.random()<.9)}'); ns.append('b'); pl=r.choice(['all.cur','all.other','all.list[i%3]','all.list[0]'])
        st=[f'	{pl} = b',f'	{pl} = b',f'	push(all.list, b)\n	remove(all.list, 0)'][r.randrange(3)]
    else:
        t=r.randrange(2)
        if t: L.append(f'	let b = {Lf(1)}'); ls.append('b'); st=r.choice(['	all.leaf = b','	all.cur.sub = b','	all.leaves[i%2] = b'])
        else: L.append(f'	let b = {Rw(1)}'); rs.append('b'); st=r.choice(['	all.rows[i%3] = b','	all.cur.a = b','	all.leaf.xs = b'])
    for _ in range(r.randrange(3)): use()
    L.append(st)
    for _ in range(r.randrange(3)): use()
    return f'fn f{k}(all: All, i: int) -> int {{\n	var s = 0\n'+'\n'.join(L)+'\n	return s\n}\n'
print(P)
for k in range(N): print(body(k))
for k in range(N):
    two=r.randrange(N) if r.random()<.4 else None
    read=r.choice(['','		let old = all.cur\n','		let old = all.list[i%3]\n']); chk='		s += total(old)\n' if read else ''
    print(f'''fn run{k}() -> int {{
	let all = All {{ cur: node(1), other: node(2), list: [node(3), node(4), node(5)], rows: [[1, 2, 3, 4], [2, 3, 4, 5], [3, 4, 5, 6]], leaf: leaf(6), leaves: [leaf(7), leaf(8)], m: {{"k0": node(1), "k1": node(2), "k2": node(3)}}, names: ["a", "b"], fns: [() => 1, () => 2], mk: (i) => node(i+1), pick: (x) => x }}
	var s = 0
	for i in 1..40 {{
{read}		s += f{k}(all, i)
		let g0 = all.fns[0]
		let g1 = all.fns[1]
{f"		s += f{two}(all, i+1)" if two is not None else ""}
{chk}		s = (s*3+sum(all)+g0()+g1())%1000003
	}}
	return s
}}
''')
print('fn main() {'); [print(f'	print("{k} "+str(run{k}()))') for k in range(N)]; print('}')
