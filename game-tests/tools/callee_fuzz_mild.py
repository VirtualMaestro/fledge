#!/usr/bin/env python3
# like callee_fuzz.py, but mild: plain stores of new values and only a few odd uses, so that values are really freed: callee_fuzz_mild.py SEED N > x.fdg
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
	opts: [Node?]
	kv: {str: str}
	mr: {str: [int]}
	big: {str: i128}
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
	for o in all.opts {
		if let x = o {
			s += total(x)
		}
	}
	for k in keys(all.kv) {
		s += len(k)+len(all.kv[k])
	}
	for k in keys(all.mr) {
		s += all.mr[k][0]+len(k)
	}
	for t in all.names {
		s += len(t)
	}
	return s%1000003
}
'''
P=P.replace("sorted(keys(all.m))","keys(all.m)")

def fn(k):
    N=lambda: r.choice(['node(i)','node(i+3)','all.mk(i)','Node { n: i, name: "x"+str(i), a: [i, 2, 3], sub: leaf(i), kids: [leaf(i), leaf(i+1)] }'])
    Lf=lambda: r.choice(['leaf(i)','Leaf { n: i, xs: [i, i+1, i+2], t: "t"+str(i) }']); R=lambda: r.choice(['[i, i+1, i+2, i+3]','[i, 5, 6, 7]'])
    K=lambda: r.choice(['"k"+str(i%3)','"k1"'])
    key=lambda: f'"k"+str(i%7)'
    new=[lambda:f'all.cur = {N()}',lambda:f'all.other = {N()}',lambda:f'all.list[i%3] = {N()}',lambda:f'all.m[{K()}] = {N()}',lambda:f'all.leaf = {Lf()}',lambda:f'all.rows[i%3] = {R()}',lambda:f'all.leaves[i%2] = {Lf()}',
      lambda:f'all.cur.sub = {Lf()}',lambda:f'all.cur.a = {R()}',lambda:f'all.other.kids[i%2] = {Lf()}',lambda:f'all.kv[{key()}] = "v"+str(i)',lambda:f'all.mr[{key()}] = {R()}',lambda:f'all.names[i%2] = "nm"+str(i)',lambda:f'all.opts[i%2] = {N()}',
      lambda:f'let b{len(L)} = {N()}\n	all.cur = b{len(L)}',lambda:f'let b{len(L)} = {R()}\n	all.rows[0] = b{len(L)}',lambda:f'let b{len(L)} = {N()}\n	b{len(L)}.a[0] = 9\n	push(b{len(L)}.a, 4)\n	push(all.list, b{len(L)})\n	remove(all.list, 0)']
    odd=['all.other = all.cur','all.cur = all.other','all.list[0] = all.cur','all.leaf = all.cur.sub','all.cur.sub = all.leaf','all.rows[1] = all.cur.a','all.cur.a = all.rows[2]','push(all.list, all.cur)\n	remove(all.list, 0)','all.other.sub = all.cur.sub','all.names[0] = all.cur.name','all.cur.name = all.names[1]','all.kv["a"] = all.cur.name',
      'push(all.list, node(i))\n	s += pop(all.list).n','push(all.list, node(i))\n	let p = pop(all.list)\n	all.other = p','push(all.list, node(i))\n	all.cur = pop(all.list)','push(all.list, node(i))\n	let p = remove(all.list, 0)\n	s += total(p)','push(all.list, node(i))\n	remove(all.list, 0)','push(all.list, all.cur)\n	let p = remove(all.list, 1)\n	s += total(p)',
      f'all.m["z"] = node(i)\n	remove(all.m, "z")',f'all.m["z"] = all.cur\n	remove(all.m, "z")',f'all.kv[{key()}] = "q"+str(i)\n	remove(all.kv, "k"+str(i%7))',f'all.mr["z"] = all.rows[0]\n	remove(all.mr, "z")',f'all.mr[{key()}] = [i, 2]\n	remove(all.mr, "k"+str(i%7))',
      'put(all, i)','s += hold(all, all.cur)','hold_leaf(all, all.cur.sub)','hold_row(all, all.cur.a)','for k in 0..3 {\n		all.rows[k] = [i, k, 3]\n		s += all.rows[k][0]\n	}','for k in 0..3 {\n		all.list[k] = node(i+k)\n	}',
      'let c = all.cur\n	all.cur = node(i+9)\n	s += total(c)','let c = all.rows[0]\n	all.rows[0] = [i, i]\n	s += c[0]\n	all.rows[1] = c','let c = all.cur.sub\n	all.cur = node(i+2)\n	all.leaf = c','let c = all.other\n	all.other = node(i+8)\n	all.fns[0] = () => c.n+len(c.a)','all.fns[1] = () => all.cur.n',
      'all.big["k"+str(i%3)] = i128(i)','all.kv["a"] += "z"\n	if len(all.kv["a"])>50 {\n		all.kv["a"] = "n"+str(i)\n	}','all.opts[0] = all.cur','all.other = same(all.cur)','all.other = all.pick(all.cur)','if let o = all.opts[1] {\n		all.other = o\n	}','for x in all.list {\n		if x.n%2==0 {\n			all.cur = x\n		}\n	}','reverse(all.list)','all.list = [all.cur, node(i), all.list[0]]','all.cur = Node { n: i, name: "w", a: all.cur.a, sub: all.other.sub, kids: [all.leaf, all.leaves[0]] }']
    L=[]
    for _ in range(r.choice([1,1,2,3])): L.append(r.choice(new)())
    for _ in range(r.choice([0,1,1,2])): L.insert(r.randrange(len(L)+1),r.choice(odd))
    import re
    out=[]
    for q,x in enumerate(L):
        for v in ('c','p','b0','b1','b2'): x=re.sub(rf'(?<![\w.]){v}(?!\w)',f'{v}_{q}',x)
        out.append('	'+x)
    return f'fn f{k}(all: All, i: int) -> int {{\n	var s = 0\n'+'\n'.join(out)+'\n	return s\n}\n'
print(P); print('fn put(all: All, i: int) {\n	all.cur = node(i)\n	all.rows[i%3] = [i, 1, 2, 3]\n}\n')
for k in range(N): print(fn(k))
Q=[('',''),('',''),('let old = all.cur','s += total(old)'),('let old = all.list[i%3]','s += total(old)'),('let old = all.cur.sub','s += old.n+old.xs[0]'),('let old = all.rows[i%3]','s += old[0]'),('','kept = all.cur'),('','kept = all.list[0]'),('','hist[i%2] = all.cur'),('','hist[0] = all.other'),('','rows[i%2] = all.cur.a'),('all.other = all.cur',''),('','if i%4==0 {\n			kept = all.other\n		}'),('','s += total(all.cur)')]
for k in range(N):
    two=r.randrange(N) if r.random()<.3 else None; a,b=r.choice(Q)
    print(f"""fn run{k}() -> int {{
	let all = All {{ cur: node(1), other: node(2), list: [node(3), node(4), node(5)], rows: [[1, 2, 3, 4], [2, 3, 4, 5], [3, 4, 5, 6]], leaf: leaf(6), leaves: [leaf(7), leaf(8)], m: {{"k0": node(1), "k1": node(2), "k2": node(3)}}, names: ["a", "b"], fns: [() => 1, () => 2], mk: (i) => node(i+1), pick: (x) => x, opts: [none, none], kv: {{"a": "b"}}, mr: {{"a": [1, 2]}}, big: {{"a": i128(1)}} }}
	var s = 0
	var kept = all.cur
	let hist = [node(1), node(2)]
	let rows = [[1], [2]]
	for i in 1..40 {{
		{a}
		s += f{k}(all, i)
		{f"s += f{two}(all, i+1)" if two is not None else ""}
		{b}
		{"let g0 = all.fns[0]\n		let g1 = all.fns[1]\n		s += g0()+g1()" if r.random()<.3 else ""}
		s = (s*3+sum(all))%1000003
	}}
	return (s+total(kept)+total(hist[0])+total(hist[1])+rows[0][0]+rows[1][0])%1000003
}}
""")
print('fn main() {'); [print(f'	print("{k} "+str(run{k}()))') for k in range(N)]; print('}')
