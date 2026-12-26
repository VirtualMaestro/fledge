#!/usr/bin/env python3
# random bodies of loops that take values out of older data, put them into values under a name and store those: loop_fuzz.py SEED N > x.fdg
# C of `build --release` under ASan must print what `run --interpret` prints
import random,re,sys
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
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

struct Box {
	item: Node
	list: [Node]
	k: int
}

struct All {
	cur: Node
	a: [Node]
	b: [Node]
	lists: [[Node]]
	boxes: [Box]
	box: Box
	m: {str: Node}
	leaves: [Leaf]
	opts: [Node?]
}

fn leaf(i: int) -> Leaf {
	return Leaf { n: i, xs: [i, i+1, i+2], t: "leaf"+str(i) }
}

fn node(i: int) -> Node {
	return Node { n: i, name: "node"+str(i), leaf: leaf(i) }
}

fn hold(all: All, x: Node) -> int {
	all.cur = x
	return x.n
}

fn total(x: Node) -> int = x.n+len(x.name)+x.leaf.n+x.leaf.xs[1]+len(x.leaf.t)

fn tleaf(x: Leaf) -> int = x.n+x.xs[2]+len(x.t)

fn sums(a: [Node]) -> int {
	var s = len(a)
	for x in a {
		s = (s*3+total(x))%1000003
	}
	return s
}

fn tbox(b: Box) -> int = (total(b.item)+sums(b.list)*5+b.k)%1000003

fn tall(all: All) -> int {
	var s = total(all.cur)+sums(all.a)*3+sums(all.b)*5+tbox(all.box)
	for x in all.lists {
		s = (s*3+sums(x))%1000003
	}
	for x in all.boxes {
		s = (s*3+tbox(x))%1000003
	}
	for x in all.leaves {
		s = (s*3+tleaf(x))%1000003
	}
	for k in keys(all.m) {
		s = (s*3+total(all.m[k])+len(k))%1000003
	}
	for o in all.opts {
		if let x = o {
			s = (s*3+total(x))%1000003
		}
	}
	return s
}
'''
def body():
    v={'N':[],'L':[],'B':[],'F':[]}; out=[]; n=0; ind='\t\t'
    c=r.choice; mild=r.random()<.75; ali=r.choice([0,0,.05]) if mild else 1
    # in a mild body a name is stored once at most
    def use(t): return v[t]*3 if not mild else [f'{t}#{x}' for x in v[t] if x not in gone]*3
    def pick(x):
        # the first use of each marked name takes it; a second one becomes a new value
        def f(m):
            if m[2] in gone: return {'N':'node(i+9)','F':'leaf(i+9)','L':'[node(i+9)]','B':'Box { item: node(i+9), list: [node(i+8)], k: 2 }'}[m[1]]
            gone.add(m[2]); return m[2]
        return re.sub(r'([NFLB])#(\w+)',f,x)
    gone=set()
    def N(d=0):
        o=['node(i)','Node { n: i, name: "x"+str(i), leaf: '+('leaf(i)' if d else F(1))+' }']
        o+=use('N')
        if r.random()<.3*ali: o+=['all.cur','all.a[0]','all.b[0]','all.box.item','all.lists[0][0]','all.m["k1"]']
        if r.random()<.45: o+=2*['pop(all.a)','remove(all.a, 0)','pop(all.b)','remove(all.b, 0)']
        if v['L'] and r.random()<.2*ali: o+=[f'{c(v["L"])}[0]']
        return c(o)
    def F(d=0): return c(['leaf(i)','Leaf { n: i, xs: [i, 1, 2], t: "t"+str(i) }']+use('F')+([] if d or r.random()>ali else ['all.cur.leaf','all.a[0].leaf','all.leaves[0]']))
    def L():
        o=[f'[{N()}]',f'[{N()}, {N()}]']+use('L')
        if r.random()<.2*ali: o+=['all.lists[0]','all.box.list','all.b']
        return c(o)
    def B(): return c([f'Box {{ item: {N()}, list: {L()}, k: i }}']*2+use('B')+(['all.boxes[0]','all.box'] if r.random()<.2*ali else []))
    def stmt(top=True):
        nonlocal n
        k=r.random()
        if top and k<(.6 if mild else .45):
            n+=1; t=c('NNLLBF'); nm=f'{t.lower()}{n}'
            if t=='L' and r.random()<.4: e,ty='[]',': [Node]'
            else: e,ty=pick({'N':N,'L':L,'B':B,'F':F}[t]()),''
            if e.startswith(('pop','remove')): out.append(ind+c(['push(all.a, node(i+1))','push(all.b, node(i+2))','push(all.a, node(i+3))\n'+ind+('push(all.b, node(i+4))' if mild else 'push(all.b, all.cur)')]))
            out.append(f'{ind}{c(["let","let","var"])} {nm}{ty} = {e}'); 
            if e=='[]': out.append(f'{ind}push({nm}, {pick(N())})')
            v[t].append(nm); return
        o=[lambda:f'all.cur = {N()}',lambda:f'push(all.a, {N()})',lambda:f'push(all.b, {N()})',lambda:f'all.a[0] = {N()}',lambda:f'push(all.lists, {L()})',lambda:f'push(all.boxes, {B()})',lambda:f'all.box = {B()}',
           lambda:f'all.m["k"+str(i%3)] = {N()}',lambda:f'push(all.leaves, {F()})',lambda:f'all.opts[i%2] = {N()}',lambda:f'all.cur.leaf = {F()}',lambda:f'all.box.item = {N()}',lambda:f'all.box.list = {L()}',lambda:f'all.lists[0] = {L()}',lambda:f's += hold(all, {N()})',lambda:f's += total({N()})']
        if v['L']: o+=[lambda:f'push({c(v["L"])}, {N()})']*4+[lambda:f'{c(v["L"])}[0] = {N()}']*2
        if v['B']: o+=[lambda:f'{c(v["B"])}.item = {N()}']*3+[lambda:f'push({c(v["B"])}.list, {N()})']*2+[lambda:f'{c(v["B"])}.list = {L()}']*2
        if v['N']: o+=[lambda:f'{c(v["N"])}.leaf = {F()}']*2+[lambda:f'{c(v["N"])}.n = i+7']
        x=pick(c(o)())
        if r.random()<.15: x=f'if i%3==0 {{\n{ind}\t{x}\n{ind}}}'
        out.append(ind+x)
    for _ in range(r.choice([2,2,3,3,4,4,5,7])): stmt()
    if r.random()<.8:
        for t in 'NLB':
            if [x for x in v[t] if not mild or x not in gone] and r.random()<.7: x=c([x for x in v[t] if not mild or x not in gone]); gone.add(x); out.append(ind+{'N':f'push(all.a, {x})','L':f'push(all.lists, {x})','B':f'push(all.boxes, {x})'}[t])
    return '\n'.join(out)
print(P)
for k in range(N):
    print(f'''fn run{k}() -> int {{
	let all = All {{ cur: node(1), a: [], b: [], lists: [[node(4)]], boxes: [], box: Box {{ item: node(6), list: [node(7)], k: 1 }}, m: {{"k1": node(8)}}, leaves: [leaf(9)], opts: [none, none] }}
	var s = 0
	for i in 0..8 {{
		push(all.a, node(i+20))
		push(all.b, node(i+30))
		push(all.boxes, Box {{ item: node(i), list: [node(i)], k: i }})
	}}
	for i in 1..40 {{
		if len(all.a)<8 {{ push(all.a, node(i+50)) }}
		if len(all.a)<8 {{ push(all.a, node(i+51)) }}
		if len(all.a)<8 {{ push(all.a, node(i+52)) }}
		if len(all.a)<8 {{ push(all.a, node(i+53)) }}
		if len(all.a)<8 {{ push(all.a, node(i+54)) }}
		if len(all.a)<8 {{ push(all.a, node(i+55)) }}
		if len(all.a)<8 {{ push(all.a, node(i+56)) }}
		if len(all.b)<8 {{ push(all.b, node(i+50)) }}
		if len(all.b)<8 {{ push(all.b, node(i+51)) }}
		if len(all.b)<8 {{ push(all.b, node(i+52)) }}
		if len(all.b)<8 {{ push(all.b, node(i+53)) }}
		if len(all.b)<8 {{ push(all.b, node(i+54)) }}
		if len(all.b)<8 {{ push(all.b, node(i+55)) }}
		if len(all.b)<8 {{ push(all.b, node(i+56)) }}
{body()}
		{c if (c:=r.choice(['','','if len(all.lists)>6 { remove(all.lists, 0) }','if len(all.boxes)>6 { remove(all.boxes, 0) }'])) else ''}
		{'s = (s*3+tall(all))%1000003' if r.random()<.6 else 's = (s*3+i)%1000003'}
	}}
	return (s+tall(all))%1000003
}}
''')
print('fn main() {'); [print(f'	print("{k} "+str(run{k}()))') for k in range(N)]; print('}')
