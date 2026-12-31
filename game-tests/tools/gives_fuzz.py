#!/usr/bin/env python3
"""gives_fuzz.py COMPILER FROM TO [run|release|asan]: functions that store an argument in some branch, give up early, read or change
it before or after; loops give them new values, older ones and variables that have other uses.
The output must be that of --interpret. SHOW=1 prints the program FROM, ROUNDS its rounds."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
HEAD = """struct U { id: int, name: str, tags: [int] }
enum E {
	Non
	Say(str)
	Path([int])
	Got(U)
	Two(U, [str])
	In(E?)
}
struct W { q: [E], r: [E], hist: [[E]], us: [U], old: [U], o: [U?], p: [U?], g: [[int]], h: [[int]], last: E, best: U?, row: [int], cur: U, n: int }
fn mu(i: int) -> U = U { id: i, name: $"unit {i}", tags: [i, i*3] }
fn me(i: int) -> E = match i%6 {
	0 => Non
	1 => Say($"say {i}")
	2 => Path([i, i+1])
	3 => Got(mu(i))
	4 => Two(mu(i), [$"a{i}", $"b{i}"])
	_ => In(Say($"in {i}"))
}
fn lo(i: int) -> U! {
	if i%4 == 0 { fail($"no {i}") }
	return mu(i)
}
fn op(i: int) -> U? {
	if i%3 == 0 { return none }
	return mu(i)
}
fn ch(i: int) -> U! {
	let u = lo(i)?
	return U { id: u.id+1, name: u.name+"!", tags: u.tags }
}
fn fd(w: W, i: int) -> U? {
	if i%3 == 0 { return none }
	return w.us[i%len(w.us)]
}
fn mx(w: W, i: int) -> U? {
	if i%3 == 0 { return w.cur }
	return mu(i)
}
fn tk(w: W, i: int) -> U? {
	if i%4 == 0 || len(w.us) < 3 { return none }
	return remove(w.us, i%len(w.us))
}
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
fn ho(u: U?) -> int {
	if let x = u { return hu(x) }
	return 5
}
fn he(e: E) -> int = match e {
	Non => 1
	Say(s) => hs(s)
	Path(a) => hr(a)
	Got(u) => hu(u)
	Two(u, l) => (hu(u)+hs(join(l, ",")))%1000003
	In(x) => hin(x)
}
fn hin(e: E?) -> int {
	if let x = e { return he(x)+3 }
	return 2
}
fn hq(q: [E]) -> int {
	var h = len(q)
	for e in q { h = (h*31+he(e))%1000003 }
	return h
}
fn hw(w: W) -> int {
	var h = (hq(w.q)*3+hq(w.r))%1000003
	for q in w.hist { h = (h*31+hq(q))%1000003 }
	for u in w.us { h = (h*31+hu(u))%1000003 }
	for u in w.old { h = (h*31+hu(u))%1000003 }
	for u in w.o { h = (h*31+ho(u))%1000003 }
	for u in w.p { h = (h*31+ho(u))%1000003 }
	for a in w.g { h = (h*31+hr(a))%1000003 }
	for a in w.h { h = (h*31+hr(a))%1000003 }
	return (h*31+he(w.last)+ho(w.best)*3+hr(w.row)+hu(w.cur))%1000003
}
"""
class P:
    def __init__(s, seed):
        s.r = random.Random(seed)
        s.n = 0
    def v(s):
        s.n += 1
        return f'x{s.n}'
    def read(s, x, t):
        return 'w.n = (w.n+' + {'U': f'hu({x})', '[int]': f'hr({x})', 'E': f'he({x})'}[t] + ')%1000003'
    def plain(s, x, t):
        return 'w.n = (w.n+' + {'U': s.r.choice([f'{x}.id', f'len({x}.name)', f'len({x}.tags)']), '[int]': f'len({x})', 'E': f'he({x})'}[t] + ')%1000003'
    def change(s, x, t):
        return {'U': s.r.choice([f'{x}.id += 1', f'push({x}.tags, i)', f'{x}.name = $"new {{i}}"', f'{x}.tags = [i]']), '[int]': f'push({x}, i)', 'E': s.read(x, t)}[t]
    def store(s, x, t):
        r = s.r
        if t == 'U': return r.choice([f'w.cur = {x}', f'push(w.us, {x})', f'push(w.us, {x})', f'w.best = {x}', f'push(w.o, {x})', f'w.last = Got({x})', f'push(w.q, Two({x}, [$"t{{i}}"]))', f'w.us[i%2] = {x}', f'w.us[{x}.id%2] = {x}', f'w.old = [{x}]', f'insert(w.us, 0, {x})', f'if len(w.o) > 2 {{ w.o[{x}.id%3] = {x} }}', f'w.row = {x}.tags', f'push(w.g, {x}.tags)'])
        if t == '[int]': return r.choice([f'w.row = {x}', f'push(w.g, {x})', f'push(w.g, {x})', f'w.cur.tags = {x}', f'w.last = Path({x})', f'push(w.us, U {{ id: len({x}), name: "t", tags: {x} }})', f'if len(w.g) > 1 {{ w.g[len({x})%2] = {x} }}'])
        return r.choice([f'w.last = {x}', f'push(w.q, {x})', f'push(w.r, {x})', f'if len(w.q) > 1 {{ w.q[0] = {x} }}', f'push(w.q, In({x}))'])
    def quit(s):
        return s.r.choice(['len(w.us) > 5', 'i%3 == 1', 'len(w.g) > 4', 'i%5 == 2', 'w.n%4 == 0', 'len(w.q) > 6'])
    def func(s, n, before):
        r = s.r
        t = r.choice(['U', 'U', 'U', '[int]', 'E'])
        ret = r.choice(['', '', 'bool', 'bool', 'int'])
        back = lambda: 'return' + {'': '', 'bool': r.choice([' true', ' false']), 'int': r.choice([' 1', ' len(w.us)'])}[ret]
        b = []
        if r.random() < .8: b.append(f'if {s.quit()} {{ {back()} }}')
        if r.random() < .4: b.append(r.choice([s.plain, s.plain, s.read, s.change])('x', t))
        if t == 'U' and r.random() < .35:
            b += ['for y in w.us {', '\tif y.id%7 == x.id%7 {', '\t\t' + r.choice(['y.id += x.id%5', 'y.name = x.name', 'w.n += 1', 'push(y.tags, x.id)']), '\t\t' + back(), '\t}', '}']
        q = r.random()
        if q < .25:
            b += ['for k in 0..len(w.o) {', f'\tif ho(w.o[k])%4 == k%4 {{', '\t\t' + (r.choice(['w.o[k] = x', 'w.us[k%2] = x']) if t == 'U' else s.store('x', t)), '\t\t' + r.choice([back(), back(), 'break', 'w.n += 1']), '\t}', '}']
            if r.random() < .4: b.append(s.store('x', t))
        elif q < .45: b += [f'if {s.quit()} {{', '\t' + s.store('x', t), '} else {', '\t' + s.store('x', t), '}']
        elif q < .6 and [f for f in before if f[1] == t]:
            g = r.choice([f for f in before if f[1] == t])
            b.append(f'{g[0]}(w, x, i)')
        else: b.append(s.store('x', t))
        if r.random() < .15: b.append(s.store('x', t))
        if r.random() < .3: b.append(r.choice([s.plain, s.read, s.change])('x', t))
        if r.random() < .2: b.append('w.cur = mu(i)')
        if ret: b.append(back())
        name = f'f{n}'
        return (name, t, ret), f'fn {name}(w: W, x: {t}, i: int)' + (f' -> {ret}' if ret else '') + ' {\n' + '\n'.join('\t'+l for l in b) + '\n}\n'
    def value(s, t):
        r = s.r
        new = {'U': ['mu(i)', 'mu(i+1)', 'mu(i*5)', 'U { id: i, name: $"n{i}", tags: [i] }', 'U { id: i, name: "lit", tags: [] }'], '[int]': ['[i, 2]', 'range(0, i%5)', 'map(range(0, i%6), k => k*i)', 'copy(w.row)', '[i]'], 'E': ['me(i)', 'me(i+2)', 'Say($"s{i}")', 'Got(mu(i))', 'Path([i])']}[t]
        old = {'U': ['w.cur', 'w.us[0]', 'U { id: i, name: "o", tags: w.row }'], '[int]': ['w.row', 'w.cur.tags', 'w.us[0].tags'], 'E': ['w.last', 'Got(w.cur)', 'Path(w.row)']}[t]
        return r.choice(new if r.random() < .8 else old)
    def call(s, f, I):
        r = s.r
        name, t, ret = f
        a, out = s.value(t), []
        x = None
        if r.random() < .45:
            x = s.v()
            out.append(f'let {x} = {a}')
            for _ in range(r.choice([0, 1, 1])): out.append(r.choice([s.change, s.read, s.plain])(x, t))
            a = x
        k = r.choice(['i', 'i', 'i+1', 'i*3'])
        c = f'{name}(w, {a}, {k})'
        if ret == 'bool': c = r.choice([c, f'if {c} {{ w.n += 1 }}', f'if !{c} {{ {r.choice(["w.us = [mu(i), mu(i+1)]", "w.g = []", s.plain(x, t) if x else "w.n += 2"])} }}', f'let {s.v()} = {c}'])
        elif ret == 'int': c = r.choice([c, f'w.n = (w.n+{c})%1000003', f'let {s.v()} = {c}'])
        q = r.random()
        if q < .15: c = f'if i%3 != 1 {{ {c} }}'
        elif q < .25: c = f'for j in 0..2 {{ {c} }}'
        out.append(c)
        if x and r.random() < .3: out.append(r.choice([s.change, s.read, s.store])(x, t))
        return [I+o for o in out]
    def prog(s, rounds):
        r, I = s.r, '\t\t'
        fns, text, body = [], '', []
        for n in range(r.randint(1, 3)):
            f, c = s.func(n, fns)
            fns.append(f); text += c
        for _ in range(r.randint(1, 3)): body += s.call(r.choice(fns), I)
        if r.random() < .3:
            text += 'fn act(w: W, i: int) {\n' + '\n'.join(s.call(r.choice(fns), '\t')) + '\n}\n'
            body.append(I+'act(w, i)')
        if r.random() < .3: body.insert(r.randint(0, len(body)) if not any('let' in b for b in body) else 0, I + r.choice(['w.cur = mu(i)', 'push(w.us, mu(i))', 'if len(w.us) > 2 { remove(w.us, 1) }', 'w.last = me(i)', 'push(w.old, w.us[0])']))
        body += [I+'if len(w.us) > 9 { w.us = w.us[5..] }', I+'if len(w.old) > 9 { w.old = [] }', I+'if len(w.o) > 9 { w.o = [] }', I+'if len(w.o) < 3 { push(w.o, mu(i)) }', I+'if len(w.q) > 9 { w.q = [] }', I+'if len(w.r) > 9 { w.r = [] }', I+'if len(w.g) > 9 { w.g = w.g[5..] }']
        return HEAD + text + 'fn main() {\n\tlet w = W { q: [], r: [], hist: [[], []], us: map(range(0, 5), k => mu(k)), old: [], o: [], p: [], g: [], h: [], last: Non, best: none, row: [], cur: mu(0), n: 0 }\n\tfor i in 0..' + str(rounds) + ' {\n\t\tlet e = map(range(0, 40), k => [i, k+i, k, k*i%77])\n\t\tw.n = (w.n+hw(w)+len(e))%1000003\n' + '\n'.join(body) + '\n\t\tlet g = map(range(0, 40), k => [k, i, k+i, k*i%77])\n\t\tprint(hw(w), w.n+g[3][2]+len(g))\n\t}\n}\n'


MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
N = int(os.environ.get('ROUNDS', '12'))
if os.environ.get('SHOW'):
    print(P(A).prog(N))
    sys.exit()


def run(c, d, t=20):
    e = dict(os.environ, ASAN_OPTIONS='detect_leaks=0', FLEDGE_THREADS='1')
    lim = None if MODE == 'asan' and c[0].endswith('/x') else lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
    try:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=e, preexec_fn=lim)
        return r.returncode, r.stdout[-3000:], r.stderr[-1500:]
    except subprocess.TimeoutExpired:
        return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(P(seed).prog(N))
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if w[0] == 'slow':
            return seed, 'slow'
        if '"errors"' in w[1]:
            return seed, 'refused ' + w[1][:300]
        if MODE == 'run':
            g = run([C, 'run', 'x.fdg'], d)
        else:
            b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 90)
            if b[0]:
                return seed, 'WRONG build ' + b[1][:200]
            if MODE == 'asan':
                b = run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'x', '-lm', '-pthread'], d, 90)
                if b[0]:
                    return seed, 'refused clang ' + b[2][:200]
            g = run([d + '/x'], d)
        if g[0] == 'slow':
            return seed, 'slow'
        if (g[0] == 0) != (w[0] == 0) or g[1] != w[1]:
            return seed, f'WRONG {w[0]} {g[0]} {g[2][:400]}'
        return seed, 'ok' if w[0] == 0 else 'stopped ' + w[1][-200:] + w[2][:200]


n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as x:
    for seed, r in x.map(one, range(A, B)):
        n[r.split()[0]] = n.get(r.split()[0], 0) + 1
        if r.startswith('WRONG') or r.split()[0] not in ('ok', 'slow') and n[r.split()[0]] < 4:
            print(seed, r, flush=True)
print(n)
