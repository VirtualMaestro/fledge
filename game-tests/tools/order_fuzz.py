#!/usr/bin/env python3
"""order_fuzz.py FLEDGE SEED COUNT: expressions and stores whose parts call functions that write into a log and change what the other parts
read: operators, calls, literals, items, ranges, compound stores, `? :`, `??`, `&&`, inline functions, errors in the middle. `run`, `run` with
FLEDGE_SPLICE=all, `build --release` and the tree interpreter must print what `run --interpret` prints. SHOW=1 prints a program."""
import os, random, re, subprocess, sys, tempfile, concurrent.futures as cf
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
HEAD = '''struct P {
	x: int
	f: f32
	s: str
	v: V
	xs: [int]
	m: {str: int}
	o: int?
	q: P?
}

value struct V {
	a: int
	b: f64
}

struct W {
	log: [str]
	n: int
	g: f64
	s: str
	p: P
	v: V
	ps: [P]
	xs: [int]
	fs: [f32]
	bs: [u8]
	vs: [V]
	m: {str: int}
	k: {int: V}
	c: vec3
	cs: [vec3]
	cm: {str: vec3}
}

fn make(i: int) -> P = P { x: i, f: 0.5, s: "s"+str(i), v: V { a: i, b: 1.5 }, xs: [i, i+1, i+2], m: {"a": i, "b": 2}, o: i%2==0 ? i : none, q: none }

fn li(w: W, k: int, x: int) -> int {
	push(w.log, "i"+str(k))
	w.n += 1
	return x
}

fn lf(w: W, k: int, x: f64) -> f64 {
	push(w.log, "f"+str(k))
	w.g += 0.5
	return x
}

fn ls(w: W, k: int, x: str) -> str {
	push(w.log, "s"+str(k))
	w.s += "."
	return x
}

fn lc(w: W, k: int, x: vec3) -> vec3 {
	push(w.log, "c"+str(k))
	w.c.y += 1.0
	w.cs[k%2].x += 2.0
	w.cm["a"].z += 0.5
	return x
}

fn cswap(w: W, k: int) -> f32 {
	push(w.log, "C"+str(k))
	w.c = vec3(f32(k%7), 1.0, 2.0)
	w.cs[k%2] = vec3(0.5, f32(k%5), 1.0)
	w.cm["a"] = vec3(0.25, 0.5, f32(k%3))
	w.k[1] = V { a: k, b: 0.125 }
	return 0.5
}

fn lb(w: W, k: int, x: bool) -> bool {
	push(w.log, "b"+str(k))
	w.xs[k%3] += 1
	return x
}

fn lp(w: W, k: int, x: P) -> P {
	push(w.log, "p"+str(k))
	w.p.x += 1
	return x
}

fn lv(w: W, k: int, x: V) -> V {
	push(w.log, "v"+str(k))
	w.v.a += 1
	w.vs[k%3].a += 1
	return x
}

fn la(w: W, k: int, x: [int]) -> [int] {
	push(w.log, "a"+str(k))
	push(x, k)
	return x
}

fn lo(w: W, k: int, x: int?) -> int? {
	push(w.log, "o"+str(k))
	w.p.o = k
	return x
}

fn swap(w: W, k: int) -> int {
	push(w.log, "w"+str(k))
	w.p = make(k)
	w.ps[k%3] = make(k+50)
	w.xs = [k, k+1, k+2]
	w.v = V { a: k, b: 0.25 }
	w.m["a"] = k
	return k%3
}

fn fall(w: W, k: int) -> int {
	push(w.log, "e"+str(k))
	if w.n%4==0 { return w.xs[99] }
	return 1
}

fn mix(a: int, b: f64, c: str, d: int) -> int = a+int(b)*2+len(c)*3+d*5

fn two(a: V, b: V) -> int = a.a*10+b.a

fn arr(a: [int], b: int) -> int = len(a)*10+b+a[0]

fn show(w: W) {
	print(join(w.log, " "))
	print(w.n, w.g, w.s, w.p.x, w.p.s, w.p.v.a, w.p.f, len(w.p.xs), w.v.a, w.v.b)
	print(join(map(w.xs, x => str(x)), ","), join(map(w.fs, x => str(x)), ","), join(map(w.bs, x => str(x)), ","), join(map(w.vs, x => str(x.a)+"/"+str(x.b)), ","))
	print(w.c.x, w.c.y, w.c.z, w.cs[0].x, w.cs[0].y, w.cs[1].x, w.cs[1].z, w.cm["a"].x, w.cm["a"].y, w.cm["a"].z)
	print(join(map(w.ps, x => str(x.x)+x.s+str(x.v.a)+":"+join(map(x.xs, y => str(y)), "+")), ","), w.m["a"], w.m["b"], w.k[1].a, w.k[1].b)
	w.log = []
}

'''
VEC = int(os.environ.get('VEC', '1'))
def prog(r):
    c = [0]
    def K(): c[0] += 1; return c[0]
    def e(t, d, vs=()):
        k = r.random(); L = [v for v, u in vs if u == t]
        if d <= 0:
            plain = {'i': ['w.n', 'w.p.x', 'w.v.a', 'w.xs[1]', 'w.p.xs[0]', 'w.m["a"]', 'len(w.log)', 'w.p.v.a', 'w.vs[1].a', 'w.ps[0].x', str(r.randrange(9)), 'w.k[1].a', 'len(w.s)', 'n'], 'f': ['w.g', 'w.v.b', 'w.p.v.b', '0.5', 'f64(w.p.f)'], 's': ['w.s', 'w.p.s', '"k"', 'w.ps[1].s'], 'b': ['w.n>3', 'w.xs[0]%2==0', 'true'], 'p': ['w.p', 'w.ps[2]', f'make({r.randrange(9)})'], 'v': ['w.v', 'w.p.v', 'w.vs[0]', 'w.k[1]', f'V {{ a: w.n, b: w.g }}'], 'a': ['w.xs', 'w.p.xs', '[w.n, 2, 3]'], 'c': ['w.c', 'w.cs[1]', 'w.cs[0]', 'vec3(0.5, 1.0, 2.0)', 'w.cm["a"]'], 'h': ['w.c.x', 'w.cs[1].y', 'w.p.f', '0.5', 'w.cm["a"].z'], 'o': ['w.p.o', 'none_()', 'w.ps[0].o']}[t]
            if t == 'h': return r.choice(plain) if k < .6 else f'cswap(w, {K()})'
            return r.choice(L+plain) if k < .5 else f'l{t}(w, {K()}, {r.choice(L+plain)})'
        s = lambda u: e(u, d-1, vs); q = r.randrange(9)
        if t == 'h': return r.choice([f'cswap(w, {K()})', f'{s("c")}.{r.choice("xyz")}', f'({s("h")}{r.choice("+-*")}{s("h")})', f'dot({s("c")}, {s("c")})' , f'f32({s("f")})'])
        if q == 0: return f'l{t}(w, {K()}, {s(t)})'
        if q == 1: return f'({s("b")} ? {s(t)} : {s(t)})'
        if t == 'i':
            if q == 2: return f'swap(w, {K()})'
            if q == 3: return f'mix({s("i")}, {s("f")}, {s("s")}, {s("i")})'
            if q == 4: return r.choice([f'two({s("v")}, {s("v")})', f'arr({s("a")}, {s("i")})', f'({s("o")}??{s("i")})', f'{s("p")}.x', f'{s("v")}.a', f'max({s("i")}, {s("i")})', f'len({s("s")})', f'[{s("i")}, {s("i")}, {s("i")}][{s("i")}%3]', f'int(sum(map({s("a")}, z => z+{s("i")})))', f'{{"q": {s("i")}, "r": {s("i")}}}["r"]', f'P {{ x: {s("i")}, f: 0.5, s: {s("s")}, v: {s("v")}, xs: {s("a")}, m: {{}}, o: {s("o")}, q: none }}.x', f'V {{ a: {s("i")}, b: {s("f")} }}.a', f'len({s("a")}[0..{s("i")}%2])', f'get(w.m, {s("s")}, {s("i")})'])
            if q == 5: return f'{s("a")}[abs({s("i")})%3]'
            if q == 6 and r.random() < .3: return f'fall(w, {K()})'
            return f'(({s("i")}{r.choice("+-*^&|")}{s("i")})%1000)'
        if t == 'f': return r.choice([f'({s("f")}{r.choice("+-*")}{s("f")})', f'f64({s("i")})', f'{s("v")}.b', f'min({s("f")}, {s("f")})'])
        if t == 's': return r.choice([f'({s("s")}+{s("s")})', f'str({s("i")})', f'$"{{{s("i")}}}-{{{s("i")}}}"' if True else '', f'{s("p")}.s', f'join([{s("s")}, {s("s")}], {s("s")})'])
        if t == 'b': return r.choice([f'({s("i")}{r.choice(["<", "==", ">="])}{s("i")})', f'({s("b")}&&{s("b")})', f'({s("b")}||{s("b")})', f'!({s("b")})', f'({s("s")}=={s("s")})', f'({s("f")}<{s("f")})'])
        if t == 'v': return r.choice([f'V {{ a: {s("i")}, b: {s("f")} }}', f'{s("p")}.v', f'[{s("v")}, {s("v")}][1]'])
        if t == 'c': return r.choice([f'({s("c")}{r.choice("+-*")}{s("c")})', f'({s("c")}*{s("h")})', f'vec3({s("h")}, {s("h")}, {s("h")})', f'vec3({s("c")}.xy, {s("h")})', f'max({s("c")}, {s("c")})'])
        if t == 'p': return f'w.ps[abs({s("i")})%3]'
        if t == 'a': return r.choice([f'[{s("i")}, {s("i")}, {s("i")}]', f'{s("p")}.xs', f'map([1, 2, 3], z => z*{s("i")})'])
        return r.choice([f'({s("b")} ? {s("i")} : none)', f'{s("p")}.o'])
    ix = lambda d=1: f'abs({e("i", d)})%3'
    def store():
        t, u, small = r.choice([('w.n', 'i', 0), ('w.p.x', 'i', 0), (f'w.xs[{ix()}]', 'i', 0), (f'w.ps[{ix()}].x', 'i', 0), (f'w.ps[{ix()}].xs[{ix()}]', 'i', 0), (f'w.vs[{ix()}].a', 'i', 0), (f'{e("p", 1)}.x', 'i', 0), ('w.v.a', 'i', 0), ('w.p.v.a', 'i', 0), (f'w.ps[{ix()}].v.a', 'i', 0), (f'w.m[{r.choice(["ls(w, "+str(K())+", chr(97))", chr(34)+"b"+chr(34)])}]', 'i', 0), (f'w.k[li(w, {K()}, 1)].a' if False else f'w.p.m["a"]', 'i', 0),
            ('w.g', 'f', 0), (f'w.vs[{ix()}].b', 'f', 0), ('w.s', 's', 0), (f'w.ps[{ix()}].s', 's', 0), (f'w.vs[{ix()}]', 'v', 0), ('w.v', 'v', 0), (f'w.k[li(w, {K()}, 1)]', 'v', 0), (f'w.ps[{ix()}]', 'p', 0), ('w.p', 'p', 0), ('w.xs', 'a', 0), (f'w.ps[{ix()}].xs', 'a', 0), (f'w.bs[{ix()}]', 'i', 1), (f'w.fs[{ix()}]', 'F', 0), (f'w.p.f', 'F', 0), (f'w.p.o', 'o', 0)]+[('w.c', 'c', 0), (f'w.cs[{ix()}%2]', 'c', 0), ('w.cm["a"]', 'c', 0), ('w.c.x', 'h', 0), (f'w.cs[{ix()}%2].y', 'h', 0), ('w.cm["a"].z', 'h', 0), ('w.k[1].a', 'i', 0), ('w.k[1].b', 'f', 0), ('w.c.xy', 'c2', 0), (f'w.cs[{ix()}%2].zx', 'c2', 0), (f'w.c[{ix()}]', 'h', 0)]*VEC)
        if u in ('c', 'h', 'c2'): return f'{t} {r.choice(["=", "=", "+=", "*=", "-="])} {e(u[0], r.randint(1, 2))}'+('.yz' if u == 'c2' else '')
        op = '=' if u in 'vpao' else '+=' if u == 's' and r.random() < .6 else '=' if u == 's' or r.random() < .4 else r.choice(['+=', '-=', '*=']) if u in 'fF' else r.choice(['+=', '-=', '*=', '^=', '|=', '&='])
        x = e('f' if u == 'F' else u, r.randint(1, 2)); x = f'f32({x})' if u == 'F' else x
        if small: op = '='; x = f'({x})&255'
        elif u == 'i': x = f'({x})%50'
        return f'{t} {op} {x}'
    out = []
    for i in range(r.randint(4, 9)):
        q = r.random()
        if q < .5: b = [store()]
        elif q < .7: t = r.choice('ifsb'); b = [f'print({e(t, 3)})']
        elif q < .78: b = [f'print({e("i", 2)}, {e("f", 1)}, {e("s", 1)}, {e("i", 2)})']
        elif q < .84: b = [f'if ({e("b", 2)}) {{ {store()} }} else {{ {store()} }}']
        elif q < .9: b = [f'for i in (({e("i", 1)})%3)..(({e("i", 1)})%5) {{', '\t'+store(), '}']
        elif q < .95: b = [f'for x in ({e("a", 1)}) {{', f'\tw.n += x', '\t'+store(), f'\tif len(w.log)>60 {{ break }}', '}']
        else: a = r.choice(['w.xs', 'w.p.xs', f'w.ps[{ix()}].xs']); b = [r.choice([f'push({a}, {e("i", 2)})', f'let r{i} = [{e("i", 1)}, {e("i", 1)}]\nprint(r{i}[0], r{i}[1])', f'let r{i} = {e("v", 2)}\nprint(r{i}.a)'])]
        out.append('\n'.join('\t'+l for z in b for l in z.split('\n')))
    fs = ''.join(f'fn step{i}(w: W, n: int) {{\n{b}\n\tshow(w)\n}}\n\n' for i, b in enumerate(out))
    main = '''fn none_() -> int? = none

fn main() {
	let w = W { log: [], n: 1, g: 0.25, s: "s", p: make(3), v: V { a: 4, b: 2.5 }, ps: [make(0), make(1), make(2)], xs: [5, 6, 7], fs: [0.5, 1.5, 2.5], bs: [1, 2, 3], vs: [V { a: 1, b: 0.5 }, V { a: 2, b: 1.5 }, V { a: 3, b: 2.5 }], m: {"a": 1, "b": 2}, k: {1: V { a: 9, b: 0.75 }}, c: vec3(1.0, 2.0, 3.0), cs: [vec3(0.5), vec3(1.5)], cm: {"a": vec3(2.5)} }
	for round in 0..2 {
'''+''.join(f'\t\tstep{i}(w, round)\n' for i in range(len(out)))+'\t}\n}\n'
    return HEAD+fs+main
def run(c, d, env={}):
    try: r = subprocess.run(c, cwd=d, capture_output=True, text=True, timeout=60, env={**os.environ, **env})
    except subprocess.TimeoutExpired: return 'slow', None, 0
    o = r.stdout+r.stderr; m = re.search(r'"code":"(FDG1\d+)","message":"([^"]*)".*?"at":"([^":]*)', o); return re.sub(r'\{"ok":false.*', '', o, flags=re.S), m and m.groups(), r.returncode
def one(k):
    src = prog(random.Random(k))
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg', 'w').write(src); w = run([fl, 'run', '--interpret', 'x.fdg'], d)
        if w[2] and not w[1]: return k, 'refused', subprocess.run([fl, 'check', 'x.fdg'], cwd=d, capture_output=True, text=True).stdout[:330]
        res = {'run': run([fl, 'run', 'x.fdg'], d), 'splice': run([fl, 'run', 'x.fdg'], d, {'FLEDGE_SPLICE': 'all'}), 'tree': run([fl, 'run', '--interpret', 'x.fdg'], d, {'FLEDGE_TREE': '1'})}
        b = subprocess.run([fl, 'build', '--release', 'x.fdg', '-o', 'x'], cwd=d, capture_output=True, text=True)
        res['release'] = run(['./x'], d) if b.returncode == 0 else (b.stdout[:300], None, 1)
        bad = []
        for m, g in res.items():
            if g[:2] != w[:2]:
                a, b = w[0].split('\n'), g[0].split('\n'); at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))); bad.append((m, w[1], g[1], at, a[at:at+1], b[at:at+1]))
    return k, 'bad' if bad else 'error' if w[1] else 'ok', bad
if __name__ == '__main__':
    if os.environ.get('SHOW'): print(prog(random.Random(seed))); sys.exit()
    st = {}
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as px:
        for k, s, b in px.map(one, range(seed, seed+n)):
            st[s] = st.get(s, 0)+1
            if s == 'bad' or s == 'refused' and st[s] < 6: print(k, s, b, flush=True)
    print(st)
