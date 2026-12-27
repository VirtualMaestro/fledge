#!/usr/bin/env python3
# race_fuzz.py SEED [seq]: random parallel code. With `seq` the same program without `parallel` and `spawn`. A program that
# the compiler takes must give what the one without gives (spec/concurrency.md), and ThreadSanitizer must find nothing.
import random,sys
seq=len(sys.argv)>2; r=random.Random(int(sys.argv[1])); c=r.choice
risk=0; one=[1]; N=c([64,300,900])
o=[]; cnt=[0]
def p(s,i=1): o.append('\t'*i+s)
def v(k): cnt[0]+=1; return f'{k}{cnt[0]}'
HEAD='''struct Team { score: int, all: [int], name: str }

struct Ent { x: int, n: int, name: str, xs: [int], team: Team, next: Ent? }

struct Box { es: [Ent], out: [int], rows: [[int]], m: {int: [int]}, one: Ent }

enum Kind {
	Nothing
	Some1(Ent)
	List([int])
}

let table: [int] = [3, 1, 4, 1, 5, 9, 2, 6]

fn team(i: int) -> Team = Team { score: i, all: [i, i+1], name: "t"+str(i) }

fn ent(i: int) -> Ent = Ent { x: i, n: i%7, name: "e"+str(i), xs: [i, i%3], team: team(i%5), next: none }

fn work(i: int) -> int {
	var s = i
	for k in 0..40 { s = (s*31+k)%10007 }
	return s
}

fn same(a: [int]) -> [int] = a

fn first(a: Ent, b: Ent) -> Ent = a

fn choose(a: [int], b: [int], i: int) -> [int] = i%2==0 ? a : b

fn step(e: Ent, i: int) { e.x += i+e.team.score }

fn rename(e: Ent, i: int) { e.name = "r"+str(i) }

fn renew(e: Ent, i: int) { e.xs = [i, i, e.x%5] }

fn link(e: Ent, a: [int]) { e.xs = a }

fn bump(a: [int], i: int) { a[0] += i }

fn add(a: [int], i: int) { push(a, i) }

fn fill(row: [int]) {
	for j in 0..len(row) { row[j] = row[j]*2+j }
}

fn tot(a: [int]) -> int {
	var s = 0
	for x in a { s = (s*3+x)%1000003 }
	return s
}

fn clone(e: Ent) -> Ent = Ent { x: e.x, n: e.n, name: e.name, xs: copy(e.xs), team: Team { score: e.team.score, all: copy(e.team.all), name: e.team.name }, next: none }

fn sum_e(e: Ent) -> int = (e.x%1000003*7+e.n+len(e.name)*3+tot(e.xs)+e.team.score%1000003+tot(e.team.all))%1000003

fn grown(a: [int], i: int) -> [int] {
	let b = copy(a)
	push(b, i)
	return b
}

fn eat(c: chan[[int]]) -> int {
	var s = 0
	for x in c {
		s = (s*3+tot(x))%1000003
		push(x, 1)
		x[0] += 1
	}
	return s
}

fn tot2(a: [[int]]) -> int {
	var s = 0
	for x in a { s = (s*3+tot(x))%1000003 }
	return s
}

fn build(d: int, i: int) -> Ent {
	let e = ent(i)
	if d>0 { e.next = build(d-1, i+1) }
	return e
}

fn change(e: Ent, a: [int], i: int) -> int {
	e.x += i
	push(a, i)
	a[0] = e.x%100
	return sum_e(e)+tot(a)
}

fn total(b: Box) -> int {
	var s = tot(b.out)+sum_e(b.one)
	for e in b.es { s = (s*3+sum_e(e))%1000003 }
	for x in b.rows { s = (s*3+tot(x))%1000003 }
	for k in keys(b.m) { s = (s*3+tot(b.m[k])+k)%1000003 }
	return s
}
'''
class B:
    """the body of a parallel loop: I is the index, E the item (or None)"""
    def __init__(b,I,E): b.I=I; b.E=E; b.arrs=[]; b.ents=[]; b.ints=[]
    def arr(b):  # arrays to read
        return c(['b.out','same(b.out)','b.rows[0]','b.one.xs','b.one.team.all','table','ys','zs']+(b.arrs*4)+([b.E+'.team.all'] if b.E else []))
    def num(b,d=0):
        o=[b.I]*3+[f'work({b.I})',f'{b.arr()}[0]',f'len({b.arr()})',f'tot({b.arr()})','b.one.n','big']+b.ints*2+[f'{x}.n' for x in b.ents]
        if b.E: o+=[f'{b.E}.x%1000',f'{b.E}.n',f'{b.E}.team.score']
        if d<2: o+=[f'({b.num(d+1)}+{b.num(d+1)})%10007',f'({b.num(d+1)}%2==0 ? {b.num(d+1)} : {b.num(d+1)})']
        return c(o)
    def newarr(b): return c([f'[{b.num(1)}, 2]',f'copy({b.arr()})',f'map({b.arr()}, q => q%7+1)',f'range(0, {b.I}%4+1)',f'grown({b.arr()}, {b.I})'])
    def bad(b,i): # maybe a race: the compiler has to tell
        a=c(['b.out','b.rows[0]','b.one.xs','b.one.team.all','ys','zs']+b.arrs*3+([b.E+'.xs',b.E+'.team.all'] if b.E else []))
        x=v('z'); I=b.I; E=b.E or 'b.one'
        q=[f'{a}[0] = {b.num()}',f'push({a}, 1)',f'bump({a}, 1)',f'let {x} = {a}\n'+'\t'*i+f'{x}[0] += 1',f'let {x} = same({a})\n'+'\t'*i+f'push({x}, 1)',
           f'let {x} = [{a}]\n'+'\t'*i+f'{x}[0][0] += 1',f'b.one.x += 1',f'let {x} = first({E}, b.one)\n'+'\t'*i+f'{x}.x += 1',f'let {x} = choose({b.newarr()}, {a}, {I})\n'+'\t'*i+f'{x}[0] = 1',
           f'let {x} = Ent {{ x: 1, n: 1, name: "", xs: {a}, team: b.one.team, next: none }}\n'+'\t'*i+c([f'push({x}.xs, 1)',f'{x}.team.score += 1',f'{x}.xs[0] = 2',f'{x}.x = 2',f'{x}.xs = [1]']),
           f'if let {x} = {E}.next {{ {x}.x += 1 }}',f'b.es[{I}].x += 1',f'b.es[({I}+1)%n].x += 1',f's0 += b.es[({I}+1)%n].x',f'{E}.next = b.es[0]',f'b.rows[{I}%4][0] = 1',f'b.rows[{I}%len(b.rows)] = [1]',f'b.m[{I}] = [1]',f'b.m[0][0] = {I}',
           f'let {x}: fn() = () => push({a}, 1)\n'+'\t'*i+f'{x}()',f'let {x} = map([1, 2], q => bump2({a}, q))\n'+'\t'*i+f's0 += {x}[0]',f'{E}.team = team(1)',f'{E}.team.score += 1',f'{E}.team.name = "x"',
           f'let {x} = {c(["Some1(b.one)",f"Some1({E})",f"List({a})"])}\n'+'\t'*i+f'match {x} {{\n'+'\t'*i+'\tNothing => {}\n'+'\t'*i+f'\tSome1({x}e) => {{ {x}e.x += 1 }}\n'+'\t'*i+f'\tList({x}l) => {{ push({x}l, 1) }}\n'+'\t'*i+'}',
           f'sort({a})',f'let {x} = b\n'+'\t'*i+f'{x}.out[{I}%8] = 1',f'out[({I}+1)%n] = 1',f'let {x} = out\n'+'\t'*i+f'{x}[0] = 1',f'out[{I}] = 1\n'+'\t'*i+f's0 += out[({I}+3)%n]',f'swap(b, {I})',f'for {x} in b.es {{ {x}.n = 1 }}',f'for {x} in {a} {{ s0 += {x} }}',
           f'let {x} = filter(b.es, q => q.n>5)\n'+'\t'*i+f'if len({x})>0 {{ {x}[0].x += 1 }}',f'let {x} = slice(b.es, 0, 1)\n'+'\t'*i+f'{x}[0].n += 1',f'let {x} = copy(b.rows)\n'+'\t'*i+f'{x}[0][0] += 1\n'+'\t'*i+f's0 += {x}[0][0]',f'let {x} = map(b.es, q => q.xs)\n'+'\t'*i+f'push({x}[0], 1)',f'let {x} = get(b.m, 0, [1])\n'+'\t'*i+f'push({x}, 1)']
        return c(q)
    def stmt(b,i,deep=0):
        k=r.random(); I=b.I; E=b.E
        if k<.17: p(f's0 += {b.num()}',i)
        elif k<.26: x=v('w'); p(f'let {x} = {b.newarr()}',i); b.arrs.append(x); p(c([f'push({x}, {b.num()})',f'if len({x})>0 {{ {x}[0] = {b.num()} }}',f'add({x}, 3)',f's0 += tot({x})']),i)
        elif k<.34: x=v('u'); p(f'let {x} = ent({b.num()}%50)',i); p(c([f'{x}.x += {I}',f'step({x}, {I})',f'renew({x}, 1)',f'push({x}.xs, 1)',f'{x}.team.score += 1']),i); b.ents.append(x); b.arrs.append(x+'.xs')
        elif k<.4: x=v('i'); p(f'let {x} = {b.num()}',i); b.ints.append(x)
        elif k<.6 and E: p(c([f'{E}.x += {b.num()}',f'{E}.x = {b.num()}',f'step({E}, {I})',f'rename({E}, {I})',f'renew({E}, {I})',f'{E}.xs = {b.newarr()}',f'{E}.name = "q"+str({b.num()})',f'{E}.n = {I}%9',f'link({E}, {b.newarr()})',f'{E}.next = build(2, {I})',f'{E}.team = b.one.team',f'{E}.xs = {b.arr()}']),i)
        elif k<.75: p(f'out[{I}] = {b.num()}' if not b.E or I!='j' else f's0 += {b.num()}',i)
        elif k<.8: p(f'rs[{I}] = {b.newarr()}' if I=='i' else 's0 += 1',i)
        elif k<.9 and deep<2: 
            s=(list(b.arrs),list(b.ents),list(b.ints)); p(f'if {b.num()}%{c([2,3])}==0 {{',i); b.stmt(i+1,deep+1); b.arrs,b.ents,b.ints=s; p('}',i)
        elif deep<2: 
            x=v('k'); s=(list(b.arrs),list(b.ents),list(b.ints)); p(f'for {x} in 0..3 {{',i); b.ints.append(x); b.stmt(i+1,deep+1); b.arrs,b.ents,b.ints=s; p('}',i)
        else: p('s0 += 2',i)
P='' if seq else 'parallel '
def section():
    k=r.random()
    if k<.25:
        x=v('m'); a=c(['ys','b.out','b.rows','b.one.xs','b.m']); e={'b.rows':'q[0]','b.m':'q[0]'}.get(a,'q'); T={'b.rows':'[[int]]','b.m':'{int: [int]}'}.get(a,'[int]')
        g=c([f'push({e}, 1)',f'{e}[0] += 1',f'let u = {e}\n\t\t\tu[0] += 2',f'let u = same({e})\n\t\t\tpush(u, 3)',f'bump({e}, 1)'])
        esc=c(['','',f's0 += tot({e})*0',f'zs2[0] = {e}' if r.random()<.3 else ''])
        cp={'b.rows':'map(b.rows, z => copy(z))','b.m':'{0: copy(b.m[0])}'}.get(a,f'copy({a})')
        p(f'let {x} = {cp}' if seq else f'let {x} = mutex({a})'); p('let zs2 = [[1]]')
        p(f'{P}for i in 0..n {{'); 
        if seq: p(f'let q = {x}',2); p('if true {',2)
        else: p(f'lock {x} as q {{',2)
        p(g,3)
        if esc: p(esc,3)
        p('}',2); p('s0 += work(i)',2); p('}')
        p('if true {' if seq else f'lock {x} as q {{')
        if seq: p(f'let q = {x}',2)
        p(f's0 += tot({e})',2); p(c(['ys = '+e,'b.one.xs = '+e,'zs2[0] = '+e]) if not seq else 's0 += 0',2) if False else None
        p('}'); p(c(['push(ys, 1)','b.out[0] += 1','b.one.xs[0] += 1']))
        return
    if k<.45:
        x=v('c'); a=c(['ys','b.rows[0]','b.one.xs','b.out']); y=v('t')
        if seq: p(f'let {x} = map(range(0, 20), i => copy({a}))'); p(f'let {y} = tot2({x})')
        else: p(f'let {x}: chan[[int]] = channel(30)'); p(f'for i in 0..20 {{ send({x}, {a}) }}'); p(f'close({x})'); p(f'let {y} = spawn eat({x})')
        p(c([f'push({a}, 1)',f'{a}[0] += 1'])); p(f's0 += {y if seq else f"wait({y})"}'); return
    if k<.55:
        f=v('f'); a=c(['ys','b.one.xs','b.rows[0]','zs']); y=v('t'); u=v('u')
        p(f'let {f}: fn(int) -> int = i => tot({a})+i'); g=c([f'push({a}, 1)',f'{a}[0] += 1','b.one.xs = [5]','ys = [6]'])
        p(f'let {y} = {f}(1)' if seq else f'let {y} = spawn {f}(1)'); p(g); p(f's0 += {y if seq else f"wait({y})"}'); return
    k=r.random()*1.02
    if k<.9:
        p('let out = array(n, 0)'); p('let rs = map(range(0, n), q => [q])')
        f=r.randrange(3)
        if f==0: p(f'{P}for i in 0..n {{'); b=B('i',None)
        elif f==1: p(f'{P}for e in b.es {{'); b=B('e.n','e')
        else: p(f'{P}for i in 0..len(b.es) {{'); b=B('i',c(['b.es[i]','e'])); 
        if f==2 and b.E=='e': p('let e = b.es[i]',2)
        for _ in range(r.randint(0,2)): b.stmt(2)
        w=r.randrange(5)
        if w<3: p(b.bad(2),2)
        elif w==3: p(f'if {b.I}%{c([1,2])}==0 {{',2); p(b.bad(3),3); p('}',2)
        else: x=v('k'); p(f'for {x} in 0..2 {{',2); b.ints.append(x); p(b.bad(3),3); b.ints.pop(); p('}',2)
        if r.random()<.4: b.stmt(2)
        p('}')
        p('for x in rs { s0 += tot(x) }'); p('s0 += tot(out)')
        if r.random()<.3: p('b.rows = rs')
        if r.random()<.3: p('b.out = out')
    elif k<.93: p(f'{P}for i in 0..len(b.rows) {{'); p('fill(b.rows[i])',2); p('}')
    elif k<.97:
        ns=[v('h') for _ in range(r.choice([2,3]))]
        if not seq: p('parallel {')
        i=1 if seq else 2
        for x in ns:
            b=B('3',None); e=c([f'tot({b.arr()})',f'sum_e(build(3, {b.num()}))',f'change(ent(5), {b.newarr()}, 2)',f'work({b.num()})']+([f'change(b.one, {b.newarr()}, 2)',f'change(ent(3), {b.arr()}, 2)'] if r.random()<.4 else [])); p(f'let {x} = {e}',i)
        if not seq: p('}')
        p('s0 += '+'+'.join(ns))
    else:
        t=v('t'); a=c(['b.out','ys','b.one.xs','b.one.team.all']); g=c([f'change(b.one, {a}, 3)',f'tot({a})','sum_e(b.one)',f'total(b)'])
        if seq:
            import re
            m=re.match(r'(\w+)\((.*)\)$',g); q=[x.strip() for x in m[2].split(',')]; q2=[]
            # one deep copy of all arguments
            if m[1]=='change' : p(f'let {t} = change(clone(b.one), copy({a}), 3)')
            else: p(f'let {t} = {g}')
        else: p(f'let {t} = spawn {g}')
        p(c(['b.one.x += 5','push(ys, 3)','b.out[0] += 1','push(b.one.team.all, 2)','b.one.xs = [1, 2]'])); p(f's0 += {t if seq else f"wait({t})"}')
for _ in range(1):
    if r.random()<.6: p(c(['b.es[1].xs = b.es[0].xs','b.rows[1] = b.rows[0]','b.es[2].team = b.one.team','ys = b.out','zs = b.rows[2]','b.es[3].next = b.es[4]','b.one = b.es[5]','b.m[1] = ys','b.out = zs','b.es[6] = b.es[7]','b.es[1].xs = ys','b.one.xs = b.out']))
    p('if true {'); n0=len(o); section(); o[n0:]=['\t'+x.replace('\n','\n\t') for x in o[n0:]]; p('}')
print(HEAD); print('struct Pair { e: Ent, a: [int] }\n\nfn bump2(a: [int], i: int) -> int {\n\ta[0] += i\n\treturn i\n}\n\nfn swap(b: Box, i: int) {\n\tlet t = b.rows[0]\n\tb.rows[0] = b.rows[1]\n\tb.rows[1] = t\n}\n')
print('fn go(b: Box, n: int) -> long {\n\tvar s0: long = 0\n\tvar ys = [1, 2, 3]\n\tvar zs = [4, 5, 6]\n\tlet big = n*3'); print('\n'.join(o)); print('\treturn s0+long(tot(ys)+tot(zs))\n}\n')
print(f'fn main() {{\n	let n = {N}\n	let b = Box {{ es: map(range(0, n), q => ent(q)), out: range(0, n), rows: map(range(0, n), q => [q, 1, 2]), m: {{0: [1, 2]}}, one: ent(77) }}\n	for k in 0..3 {{\n		print(go(b, n))\n		print(total(b))\n	}}\n}}')
