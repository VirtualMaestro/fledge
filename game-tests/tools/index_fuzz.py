#!/usr/bin/env python3
# index_fuzz.py SEED: loops with indexes v+c over arrays, rows and fields that change under another name in the loop.
# A program may stop with a runtime error: all modes must print the same before it, and the same error.
import random,sys
r=random.Random(int(sys.argv[1])); c=r.choice
risk=c([.02,.1,.3])
class G:
    def __init__(g): g.o=[]; g.i=1; g.n=0; g.idx=[]; g.rows=[]; g.deep=0; g.w=0
    def p(g,s): g.o.append('\t'*g.i+s)
    def new(g,k='v'): g.n+=1; return f'{k}{g.n}'
    def arr(g): return c(['a','a','b.xs','d.xs','m[0]','m[1]','m[k]','b.g[0]','glob','b.mid.xs','q.xs']+g.rows*3)
    def ix(g):
        if not g.idx: return c(['0','k','n-1'])
        v=c(g.idx)
        return c([v,v,v,f'{v}+1',f'{v}-1',f'{v}+k',f'n-1-{v}',f'k+{v}',f'{v}+k-1',f'{v}*2',f'({v}+1)%n','0','k',f'int(long({v})+l)'])
    def num(g,d=0):
        o=[f'{g.arr()}[{g.ix()}]']*5+['n','k','7']+g.idx
        if d<2: o+=[f'{g.num(d+1)}+{g.num(d+1)}',f'{g.num(d+1)}-{g.num(d+1)}',f'({g.num(d+1)}>3 ? {g.num(d+1)} : {g.num(d+1)})',f'min({g.num(d+1)}, 99)',f'len({g.arr()})',f'pure({g.arr()}, {g.num(d+1)})']
        if d<2 and r.random()<risk: o+=[f'{c(["cut","grow","swap","fresh"])}(b, m, {g.num(d+1)})']*6
        return c(o)
    def cond(g):
        a=g.arr(); x=g.ix(); return c([f'{x}<len({a})',f'{x}>=0&&{x}<len({a})',f'{g.num()}>{g.num()}',f'{x}<len({a})&&{a}[{x}]%2==0',f'{x}>0'])
    def block(g,k):
        g.i+=1; g.deep+=1; h=(list(g.idx),list(g.rows)); n=len(g.o)
        for _ in range(k): g.stmt()
        if len(g.o)==n: g.p('s += 1')
        g.idx,g.rows=h; g.i-=1; g.deep-=1
    def stmt(g):
        if r.random()<risk*.6:
            a=g.arr(); f=c(['b.xs','d.xs','m[0]','m[1]','m[k]','b.g[0]','glob','b.mid.xs'])
            g.p(c([f'push({a}, {g.num(1)})',f'if len({a})>2 {{ pop({a}) }}',f'{f} = {g.arr()}',f'{f} = [1, 2, 3]',f'{f} = range(0, n+2)','m[0], m[1] = m[1], m[0]' if 0 else f'swap(b, m, 1)','m = [range(0, n), [4, 5, 6]]','b = Box { xs: m[0], g: m, mid: d }','d = Mid { xs: range(1, n) }','b.mid = d','q = V { xs: m[1], z: 1 }','a = b.xs',f'sort({a})',f'if len({a})>0 {{ remove({a}, 0) }}',f'insert({a}, 0, 5)','k += 1','n -= 1','sort_by(m, t => -len(t))','push(m, [1])','if len(m)>2 { pop(m) }','k = 0'])); return
        k=r.random()
        if k<.33: g.p(f's = (s*3+{g.num()})%1000003')
        elif k<.55: g.p(f'{g.arr()}[{g.ix()}] {c(["=","=","+="])} ({g.num()})%1000')
        elif k<.62: g.p(f't += {g.num()}%100'); g.p('if t>100000 { t = 0 }')
        elif g.deep>2: g.p(f's += {g.num(1)}%50')
        elif k<.68: x=g.new('r'); g.p(f'let {x} = {g.arr()}'); g.rows.append(x)
        elif k<.76:
            g.p(f'if {g.cond()} {{'); g.block(1)
            if r.random()<.3: g.p('} else {'); g.block(1)
            g.p('}')
        elif k<.79 and g.deep: g.p(f'if {g.cond()} {{ {c(["continue","break"])} }}')
        elif k<.92 or g.w:
            v=g.new(); e=c(['n','n','n-1',f'len({g.arr()})',f'len({g.arr()})',f'len({g.arr()})-1','n-k','4']); g.p(f'for {v} in {c(["0","0","0","1","k"])}..{e} {{'); g.idx.append(v); g.block(r.randint(1,3)); g.idx.pop(); g.p('}')
        elif k<.96:
            v=g.new(); st=c(['1','2','k+1']); g.p(f'var {v} = {c(["0","1","k"])}'); g.p(f'while {v}<{c(["n",f"len({g.arr()})","n-1"])} {{'); g.idx.append(v); g.w+=1
            if r.random()<.4: g.p(f'\t{c(["a","b.xs","r0"]) if 0 else "a"}[{v}] = {v}%7')
            else: g.i+=1; g.p(f's = (s*3+{g.num()})%1000003'); g.i-=1
            g.p(f'\t{v} += {st}'); g.idx.pop(); g.w-=1; g.p('}')
        else:
            v=g.new('r'); g.p(f'for {v} in m {{'); g.rows.append(v); g.block(r.randint(1,2)); g.rows.pop(); g.p('}')
print('''struct Mid { xs: [int] }

struct V { xs: [int], z: int }

struct Box { xs: [int], g: [[int]], mid: Mid }

var glob: [int] = [1, 2, 3, 4, 5, 6, 7, 8, 9]

fn pure(xs: [int], x: int) -> int = len(xs)>0 ? xs[0]+x%10 : x

fn cut(b: Box, m: [[int]], x: int) -> int {
	if len(b.xs)>2 { pop(b.xs) }
	return x%10
}

fn grow(b: Box, m: [[int]], x: int) -> int {
	push(m[0], x%10)
	return x%10
}

fn swap(b: Box, m: [[int]], x: int) -> int {
	let t = m[0]
	m[0] = m[1]
	m[1] = t
	return x%10
}

fn fresh(b: Box, m: [[int]], x: int) -> int {
	b.xs = [x%10, 1, 2]
	glob = [3, 4, 5]
	return x%10
}

fn go(a0: [int], b0: Box, m0: [[int]], n0: int, k0: int) -> int {
	var a = a0
	var b = b0
	var m = m0
	var n = n0
	var k = k0
	var d = b.mid
	var q = V { xs: b.xs, z: 0 }
	let l = long(k)
	var s = 0
	var t = 0''')
g=G()
for _ in range(r.randint(2,4)): g.stmt()
if not any('for ' in x or 'while ' in x for x in g.o):
    g.p('for v0 in 0..n {'); g.idx=['v0']; g.block(3); g.p('}')
# a loop that never ends by growing is cut by the limit of the pushes
print('\n'.join(g.o))
print('''	print($"{s} {t} {len(a)} {len(b.xs)} {len(m)}")
	return (s+t)%1000003
}

fn main() {''')
for n,k in ((8,0),(9,1),(3,0),(c([12,20]),c([0,1,2]))):
    big=c([n,n+2,n+5])
    print(f'	print(go(range(0, {big}), Box {{ xs: range(3, {big}+3), g: [range(0, {big})], mid: Mid {{ xs: range(5, {big}+7) }} }}, [range(0, {big}), range(9, {big}+9)], {n}, {k}))')
print('}')
