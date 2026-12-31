#!/usr/bin/env python3
"""short_fuzz.py COMPILER FROM TO [run|trace|release|asan]: loops with 2 to 5 statements over units, arrays, maps, options, enums
and buffers, in the loop itself, in a function that may stand in the loop, or in one that may not (it calls itself).
So few statements that most of these loops free. The output must be that of --interpret. SHOW=1 prints FROM, ROUNDS its rounds."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
HEAD = '''struct U { id: int, name: str, tags: [int] }
enum E {
	Non
	Got(U)
	Path([int])
	Say(str)
	In(E?)
}
struct Buf { front: [U], back: [U] }
struct Node { u: U, next: Node? }
struct W { us: [U], old: [U], cur: U, best: U?, buf: Buf, spare: Buf, bufs: [Buf], rows: [[U]], m: {int: U}, ms: {str: U}, ma: {int: [U]}, e: E, es: [E], g: [[int]], row: [int], t: str, ts: [str], top: Node?, n: int }
fn mu(i: int) -> U = U { id: i, name: $"unit {i}", tags: [i, i*3] }
fn two(i: int) -> [U] = [mu(i), mu(i+1)]
fn buf(i: int) -> Buf = Buf { front: two(i), back: two(i+2) }
fn world() -> W = W { us: two(1), old: two(3), cur: mu(5), best: none, buf: buf(6), spare: buf(10), bufs: [buf(14), buf(18)], rows: [two(22), two(24)], m: {}, ms: {}, ma: {}, e: Non, es: [Non], g: [[1, 2], [3]], row: [4], t: "text", ts: ["a", "b"], top: none, n: 0 }
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = (h*31+c)%1000003 }
	return h
}
fn hr(a: [int]) -> int {
	var h = len(a)
	for x in a { h = (h*31+x)%1000003 }
	return h
}
fn hu(u: U) -> int = (u.id*31+hs(u.name)*7+hr(u.tags))%1000003
fn hus(a: [U]) -> int {
	var h = len(a)
	for u in a { h = (h*31+hu(u))%1000003 }
	return h
}
fn he(e: E) -> int = match e {
	Non => 1
	Got(u) => hu(u)
	Path(a) => hr(a)
	Say(s) => hs(s)
	In(x) => ho(x)
}
fn ho(e: E?) -> int {
	if let x = e { return he(x)+3 }
	return 2
}
fn hb(b: Buf) -> int = (hus(b.front)*3+hus(b.back))%1000003
fn hw(w: W) -> int {
	var h = (hus(w.us)*3+hus(w.old)*5+hu(w.cur)*7+hb(w.buf)*11+hb(w.spare)*13+he(w.e)*17+hr(w.row)*19+hs(w.t)*23)%1000003
	if let u = w.best { h = (h*31+hu(u))%1000003 }
	for b in w.bufs { h = (h*31+hb(b))%1000003 }
	for r in w.rows { h = (h*31+hus(r))%1000003 }
	for k in keys(w.m) { h = (h*31+k+hu(w.m[k]))%1000003 }
	for k in keys(w.ms) { h = (h*31+hs(k)+hu(w.ms[k]))%1000003 }
	for k in keys(w.ma) { h = (h*31+k+hus(w.ma[k]))%1000003 }
	for e in w.es { h = (h*31+he(e))%1000003 }
	for r in w.g { h = (h*31+hr(r))%1000003 }
	for t in w.ts { h = (h*31+hs(t))%1000003 }
	var n = w.top
	while true {
		if let x = n {
			h = (h*31+hu(x.u))%1000003
			n = x.next
		} else { break }
	}
	return h
}
fn first(w: W) -> U = w.us[0]
fn newest(w: W, i: int) -> U {
	if i%3 == 0 { return w.cur }
	return w.us[len(w.us)-1]
}
fn some(w: W, i: int) -> U? {
	if i%3 == 0 { return none }
	return w.old[i%len(w.old)]
}
fn add(w: W, i: int) -> U {
	let u = mu(i)
	push(w.us, u)
	return u
}
fn flip(w: W) -> int {
	let f = w.buf.front
	w.buf.front = w.spare.front
	w.spare.front = f
	return 0
}
fn fill(b: Buf, a: [U]) { b.front = a }
'''


class P:
    def __init__(s, seed):
        s.r = random.Random(seed); s.n = 0; s.vars = {}
        # few places, so that the statements meet
        s.pool = s.r.sample(['w.us', 'w.old', 'w.buf.front', 'w.buf.back', 'w.spare.front', 'w.bufs[0].front', 'w.bufs[1].back', 'w.rows[0]', 'w.rows[1]'], s.r.choice([1, 2, 2, 3]))
    def v(s):
        s.n += 1; return f'x{s.n}'
    def pick(s, a): return s.r.choice(a)
    def ix(s, a): return s.pick(['0', '0', f'i%len({a})', f'len({a})-1'])
    # places of arrays of units
    def arr(s):
        c = list(s.pool)
        b = s.vars.get('Buf', [])[-1:]
        c += [f'{x}.front' for x in b]*3 + [f'{x}.back' for x in b]
        return s.pick(c)
    def arrays(s):
        r = s.r.random()
        if r < .45: return s.arr()
        if r < .6 and s.vars.get('[U]'): return s.pick(s.vars['[U]'])
        a = s.arr()
        return s.pick(['two(i)', '[mu(i), mu(i+1), mu(i+2)]', f'copy({a})', f'filter({a}, u => u.id%2 == 0)', f'{a}[..1]', f'[{s.unit()}, mu(i)]', f'{a}+{s.arr()}' if False else 'two(i+3)', f'i%2 == 0 ? {a} : {s.arr()}'])
    def unit(s, deep=0):
        r = s.r.random()
        if r < .5 and s.vars.get('U'): return s.vars['U'][-1] if s.r.random() < .7 else s.pick(s.vars['U'])
        a = s.arr()
        c = ['mu(i)', 'mu(i+1)', 'w.cur', f'{a}[{s.ix(a)}]', f'{a}[{s.ix(a)}]', f'pop({a})', f'remove({a}, 0)', 'first(w)', 'newest(w, i)', 'add(w, i)', 'some(w, i) ?? mu(3)', 'w.best ?? w.cur', 'get(w.m, i%3, w.cur)', 'get(w.ms, "a", w.cur)', f'U {{ id: i, name: w.cur.name, tags: w.row }}', 'w.buf.front[flip(w)]']
        if deep == 0: c.append(f'i%2 == 0 ? {s.unit(1)} : {s.unit(1)}')
        return s.pick(c)
    def lets(s, t, e):
        x = s.v(); s.vars.setdefault(t, []).append(x)
        return f'{"var" if s.r.random() < .1 else "let"} {x}{": U?" if t == "U?" else ""} = {e}'
    def stmt(s, depth=0):
        r = s.r.random()
        if r < .22: e = s.unit(); return [s.lets('U', e)]
        if r < .3: e = s.arrays(); return [s.lets('[U]', e)] if '[' in e or '(' in e or '.' in e else [f'w.n += len({e})']
        if r < .37: e = s.pick([f'Buf {{ front: {s.arrays()}, back: {s.arrays()} }}', 'w.buf', 'w.spare', 'w.bufs[0]', 'buf(i)', 'i%2 == 0 ? w.buf : buf(i)']); return [s.lets('Buf', e)]
        if r < .62:
            a, u = s.arr(), s.unit()
            return [s.pick([f'{a}[{s.ix(a)}] = {u}', f'{a}[{s.ix(a)}] = {u}', f'push({a}, {u})', f'push({a}, {u})', f'w.cur = {u}', f'w.best = {u}', f'w.m[i%3] = {u}', f'w.ms["a"] = {u}', f'w.ms[$"k{{i%3}}"] = {u}', f'w.e = Got({u})', f'push(w.es, Got({u}))', f'w.top = Node {{ u: {u}, next: none }}', f'insert({a}, 0, {u})'])]
        if r < .8:
            a, b = s.arr(), s.arrays()
            return [s.pick([f'{a} = {b}', f'{a} = {b}', f'{a} = {b}', f'w.ma[i%2] = {b}', f'push(w.rows, {b})', 'w.buf = w.spare', 'w.buf = buf(i)', 'w.bufs[0] = w.bufs[1]', f'w.bufs[0] = Buf {{ front: {b}, back: {s.arrays()} }}', 'reverse(w.bufs)', f'fill(w.buf, {b})', f'pop({a})', f'remove({a}, 0)', f'sort_by({a}, u => -u.id)', 'flip(w)', f'let {s.v()} = w.buf\nw.buf = w.spare\nw.spare = x{s.n}', 'w.best = none', 'w.m = {}', 'remove(w.m, i%3)', 'w.e = Non', 'w.top = none', f'{a} = {a}[1..]'])]
        if r < .92:
            u = s.unit() if not s.vars.get('U') or s.r.random() < .3 else s.pick(s.vars['U'])
            x = u if u[0] == 'x' or u == 'w.cur' else 'w.cur'
            return [s.pick([f'{x}.name = $"now {{i}}"', f'{x}.name = {s.pick(["w.t", "w.cur.name", "w.ts[0]"])}', f'{x}.tags = [i, 5]', f'{x}.tags = {s.pick(["w.row", "w.g[0]", "w.cur.tags"])}', f'push({x}.tags, i)', f'{x}.id += 1', f'w.row = {x}.tags', f'push(w.g, {x}.tags)', f'w.t = {x}.name', f'w.ts[0] = {x}.name', f'w.e = Path({x}.tags)', f'w.e = Say({x}.name)', 'w.e = In(w.e)', 'w.es[0] = w.e', 'if let u = w.best { w.cur = u }', 'match w.e {\n\tGot(u) => { w.cur = u }\n\tPath(a) => { w.row = a }\n\tSay(t) => { w.t = t }\n\t_ => {}\n}', 'if let t = w.top { w.top = t.next }', 'w.top = Node { u: w.cur, next: w.top }'])]
        if depth: return s.stmt(depth)
        keep = {k: list(v) for k, v in s.vars.items()}
        b = [x for _ in range(s.r.randint(1, 2)) for x in s.stmt(1)]
        s.vars = keep
        b = ['\t'+l for x in b for l in x.split('\n')]
        a = s.arr()
        h = s.pick([f'if i%{s.pick(["2", "3"])} == 0 {{', 'for k in 0..2 {', f'for y in {a} {{', 'while i%5 == 4 {'])
        if h[0] == 'w': b.append('\tbreak')
        if h[:5] == 'for y': b = [l.replace('mu(i)', 'y') if s.r.random() < .5 else l for l in b] + ['\tif len(w.us) > 20 { break }']
        return [h] + b + ['}']
    # a story of one item and two arrays: read it, change the arrays, store it, change it
    def story(s):
        r, out = s.r, []
        P, Q = s.pool[0], (s.pool+['w.old'])[1]
        if Q == P: Q = 'w.us' if P == 'w.old' else 'w.old'
        k = r.random()
        if k < .35:
            b = s.v(); s.vars['Buf'] = [b]
            out.append(f'let {b} = ' + s.pick([f'Buf {{ front: two(i), back: {Q} }}', f'Buf {{ front: two(i), back: {Q} }}', f'Buf {{ front: {Q}, back: two(i) }}', 'i%2 == 0 ? w.buf : buf(i)', 'buf(i)', 'w.buf', 'w.bufs[i%2]']))
            P = f'{b}.front'
            if r.random() < .4: Q = f'{b}.back'
        elif k < .5:
            b = s.v(); out.append(f'let {b} = ' + s.pick([P, f'i%2 == 0 ? {P} : {Q}', f'copy({P})', 'two(i)', f'[{Q}[0], mu(i)]', f'filter({P}, u => u.id%2 == 0)'])); P = b
        elif k < .6:
            b = s.v(); out.append(f'let {b} = ' + s.pick(['[two(i), two(i+1)]', f'[two(i), {Q}]', 'w.rows', f'[{Q}]'])); P = f'{b}[0]'
        lone = P[0] == 'x' and P[-1] not in 'tk]'
        x = None
        def use(): return x if x and r.random() < .85 else s.pick([f'{P}[{s.ix(P)}]', f'{Q}[{s.ix(Q)}]', 'mu(i)', 'w.cur'])
        def read():
            nonlocal x
            e = s.pick([f'{P}[{s.ix(P)}]']*4 + [f'{Q}[{s.ix(Q)}]', f'pop({P})', f'remove({P}, 0)', f'pop({Q})', 'mu(i)', 'newest(w, i)', 'add(w, i)', 'some(w, i) ?? mu(3)', 'w.cur', f'i%2 == 0 ? {P}[0] : mu(i)'])
            x = s.v(); s.vars.setdefault('U', []).append(x)
            return f'{"var" if r.random() < .08 else "let"} {x} = {e}'
        def change():
            t = s.v()
            c = [f'{P} = {Q}']*(0 if lone else 4) + ([] if lone else [f'{P} = copy({Q})', f'{P} = two(i+5)', f'{P} = {P}[1..]', f'{P} = filter({P}, u => u.id%2 == 0)', f'let {t} = {P}\n{P} = {Q}\n{Q} = {t}'])
            c += [f'{Q} = {P}', f'{Q} = {P}', f'{Q} = two(i+7)', f'pop({P})', f'pop({Q})', f'remove({P}, 0)', f'reverse({P})', f'sort_by({P}, u => -u.id)', 'flip(w)', 'reverse(w.bufs)', 'w.buf = buf(i)', f'fill(w.buf, {P})', f'{P}[0] = {P}[len({P})-1]\npop({P})']
            if '.' in P and P[0] == 'x': c += [f'fill({P.split(".")[0]}, {Q})']*3
            return s.pick(c)
        def store():
            u = use()
            return s.pick([f'{P}[{s.ix(P)}] = {u}']*4 + [f'{Q}[{s.ix(Q)}] = {u}']*2 + [f'push({P}, {u})', f'push({Q}, {u})', f'w.cur = {u}', f'w.best = {u}', f'w.m[i%3] = {u}', f'w.ms[$"k{{i%3}}"] = {u}', f'w.e = Got({u})', f'w.top = Node {{ u: {u}, next: none }}', f'insert({P}, 0, {u})', f'{P}[0] = {P}[len({P})-1]', f'{P}[0] = {Q}[0]'])
        def touch():
            u = use() if x else 'w.cur'
            if u == 'mu(i)': u = 'w.cur'
            return s.pick([f'{u}.name = $"now {{i}}"', f'{u}.tags = [i, 5]', f'{u}.tags = {s.pick(["w.row", "w.g[0]", "w.cur.tags"])}', f'push({u}.tags, i)', f'w.row = {u}.tags', f'w.t = {u}.name', f'w.cur.tags = {u}.tags', f'w.cur.name = {u}.name', 'w.best = none', 'w.m = {}', 'w.e = Non'])
        if r.random() < .8: out.append(read())
        for _ in range(s.pick([1, 2, 2, 3, 4])):
            q = r.random()
            l = read() if q < .15 else change() if q < .45 else store() if q < .8 else touch()
            if q >= .15 and r.random() < .15: l = s.pick(['if i%3 > 0 {', 'for k in 0..2 {', 'if i%2 == 0 {']) + '\n' + '\n'.join('\t'+a for a in l.split('\n')) + '\n}'
            out.append(l)
        return out
    def prog(s, rounds):
        n = s.pick([2, 3, 3, 4, 5])
        start = []
        if s.r.random() < .3: start = [s.lets('Buf', s.pick([f'Buf {{ front: two(i), back: {s.pool[0]} }}', 'buf(i)', 'i%2 == 0 ? w.buf : buf(i)', f'Buf {{ front: {s.pool[0]}, back: two(i) }}']))]
        body = s.story() if s.r.random() < STORY else start+[x for _ in range(n) for x in s.stmt()]
        # the items that the round still holds
        if s.r.random() < .5: body += [f'w.n = (w.n*3+hu({x}))%1000003' for x in s.vars.get('U', []) if any(l.startswith(f'let {x} ') for l in body)]
        body = '\n'.join(body)
        where = s.r.random()
        big = s.r.random() < .1
        head = HEAD.replace('tags: [i, i*3] }', 'tags: map(range(0, 1100), k => k%7+i) }') if big else HEAD
        ind = lambda t, k: '\n'.join('\t'*k+l for l in t.split('\n'))
        f, call = '', ind(body, 2)
        if where < .6:
            back = ''
            ret, use = '', 'step(w, i@)'
            if s.r.random() < .35 and s.vars.get('U') and any(('let '+x+' ') in '\n'.join(l for l in body.split('\n') if l[:1] != '\t') for x in s.vars['U']):
                x = [x for x in s.vars['U'] if ('\nlet '+x+' ') in '\n'+body]
                if x: ret, back, use = '-> U ', f'\n\treturn {s.pick(x)}', s.pick(['w.cur = step(w, i@)', 'let z = step(w, i@)\n\t\tw.n = (w.n+hu(z))%1000003', 'step(w, i@).id += 1', 'push(w.old, step(w, i@))', 'let z = step(w, i@)\n\t\tz.name = $"z{i}"'])
            rec = where < .35
            if rec:
                again = 'return step(w, i, d-1)' if ret else 'step(w, i, d-1)\n\t\treturn'
                f = f'fn step(w: W, i: int, d: int) {ret}{{\n\tif d > 0 {{\n\t\t{again}\n\t}}\n{ind(body, 1)}{back}\n}}\n'
            else: f = f'fn step(w: W, i: int) {ret}{{\n{ind(body, 1)}{back}\n}}\n'
            call = '\t\t'+use.replace('@', ', 1' if rec else '')
        # arrays stay short, and never empty where an item is read
        need = ''.join(f'\t\tif len({a}) == 0 {{ {a} = two(i+40) }}\n\t\tif len({a}) > 6 {{ {a} = {a}[4..] }}\n' for a in ['w.us', 'w.old', 'w.buf.front', 'w.buf.back', 'w.spare.front', 'w.bufs[0].front', 'w.bufs[1].back', 'w.rows[0]', 'w.rows[1]'] if a in body or a in ('w.us', 'w.old') and 'w)' in body or a == 'w.us' and ('w, i' in body) or a == 'w.old' and ('some(' in body or 'w.old' in call))
        if 'push(w.rows' in body: need += '\t\tif len(w.rows) > 5 { w.rows = w.rows[..2] }\n'
        if 'push(w.es' in body: need += '\t\tif len(w.es) > 5 { w.es = [Non] }\n'
        if 'push(w.g' in body: need += '\t\tif len(w.g) > 5 { w.g = [[i], [i, 2]] }\n'
        if 'next: w.top' in body: need += '\t\tif i%7 == 0 { w.top = none }\n'
        if 'In(w.e)' in body: need += '\t\tif i%5 == 0 { w.e = Non }\n'
        return head + f + f'fn main() {{\n\tlet w = world()\n\tfor i in 0..{rounds} {{\n\t\tlet junk = map(range(0, 40), k => [i, k+i, k])\n\t\tw.n = (w.n+hw(w)+junk[3][1])%1000003\n{need}{call}\n\t\tlet more = map(range(0, 30), k => mu(k+i))\n\t\tw.n = (w.n+more[2].id)%1000003\n\t\tprint(hw(w), w.n)\n\t}}\n}}\n'


def deletes(src, seed):
    """DEL=1: the program also deletes arrays, maps and items, so growth takes the blocks that were given back."""
    r = random.Random(seed*7+1)
    src = src.replace('\tlet w = world()\n', '\tlet w = world()\n\tlet gone = [1]\n\tdelete gone\n', 1)
    kinds = ['let z = map(range(0, @), k => k+i)\n\t\tdelete z', 'let z: {int: int} = {}\n\t\tfor k in 0..@ { z[k+i] = k }\n\t\tdelete z', 'let z = [mu(i), mu(i+1)]\n\t\tdelete z', 'let z: {str: str} = {}\n\t\tfor k in 0..@ { z[$"{k}"] = "v" }\n\t\tdelete z', 'let z = mu(i)\n\t\tdelete z']
    at = [i for i in range(len(src)) if src.startswith('\n\t\tlet more = ', i) or src.startswith('\n\t\tw.n = (w.n+hw(w)', i) or src.startswith('\n\t\tw.sum = (w.sum+hw(w)', i)]
    for n, i in enumerate(reversed(at)):
        if r.random() < .7: src = src[:i] + '\n\t\t' + r.choice(kinds).replace('@', r.choice(['2', '5', '9', '40'])).replace('let z', f'let z{n}').replace('z[', f'z{n}[').replace('delete z', f'delete z{n}') + src[i:]
    return src


N, STORY = int(os.environ.get('ROUNDS', '16')), float(os.environ.get('STORY', '.8'))
if os.environ.get('SHOW'):
    print(deletes(P(A).prog(N), A) if os.environ.get('DEL') else P(A).prog(N)); sys.exit()


def run(c, d, t=30):
    e = dict(os.environ, ASAN_OPTIONS='detect_leaks=0', FLEDGE_THREADS='1')
    lim = None if MODE == 'asan' and c[0].endswith('/x') else lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
    try:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=e, preexec_fn=lim)
        return r.returncode, r.stdout[-3000:], r.stderr[-1500:]
    except subprocess.TimeoutExpired:
        return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(deletes(P(seed).prog(N), seed) if os.environ.get('DEL') else P(seed).prog(N))
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if w[0] == 'slow': return seed, 'slow'
        if '"errors"' in w[1]: return seed, 'refused ' + w[1][:400]
        if MODE in ('run', 'trace'): g = run([C, 'run'] + ['--trace'] * (MODE == 'trace') + ['x.fdg'], d)
        else:
            b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 90)
            if b[0]: return seed, 'WRONG build ' + b[1][:200]
            if MODE == 'asan':
                b = run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'x', '-lm', '-pthread'], d, 90)
                if b[0]: return seed, 'refused clang ' + b[2][:200]
            g = run([d + '/x'], d)
        if g[0] == 'slow': return seed, 'slow'
        if (g[0] == 0) != (w[0] == 0) or g[1] != w[1]: return seed, f'WRONG {w[0]} {g[0]} {g[2][:300]}'
        return seed, 'ok' if w[0] == 0 else 'stopped ' + (w[1][-300:] + w[2][:200]).strip().split('\n')[-1]


n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as x:
    for seed, r in x.map(one, range(A, B)):
        k = r.split()[0]; n[k] = n.get(k, 0) + 1
        if k == 'WRONG' or k != 'ok' and n[k] < 6: print(seed, r, flush=True)
print(n)
