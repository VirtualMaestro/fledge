#!/usr/bin/env python3
"""patterns_fuzz.py COMPILER FROM TO [run|release|asan]: `if let x = make(i)`, `match` and `??` on values that a call made, was
given or found; loops change x, name it again, and store it in one place or more.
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
    def change(s, x):
        return s.r.choice([f'{x}.id += 1', f'push({x}.tags, i)', f'{x}.name = $"new {{i}}"', f'{x}.tags = [i]', f'w.n = (w.n+hu({x}))%1000003', f'{x}.name += "."'])
    def store(s, x):
        r = s.r
        k = r.choice(['0', 'i%3', '1'])
        return r.choice([f'w.cur = {x}', f'push(w.us, {x})', f'w.best = {x}', f'push(w.o, {x})', f'w.last = Got({x})', f'push(w.q, Two({x}, [$"t{{i}}"]))', f'w.us[{k}] = {x}', f'w.old = [{x}]', f'w.old = [{x}, mu(i)]', f'if i%2 == 0 {{ w.cur = {x} }}', f'if i%2 == 0 {{ w.cur = {x} }} else {{ w.us[0] = {x} }}', f'w.row = {x}.tags', f'push(w.g, {x}.tags)', f'keep(w, {x}, i)'])
    def body(s, x, ind):
        r, out = s.r, []
        for _ in range(r.choice([0, 1, 1, 2])): out.append(s.change(x))
        if r.random() < .15:
            y = s.v(); out.append(f'let {y} = {x}'); x = r.choice([x, y])
        out.append(s.store(x))
        if r.random() < .25: out.append(s.change(x))
        if r.random() < .15: out.append(s.store(x))
        if r.random() < .12: out = ['for k in 0..2 {'] + ['\t'+o for o in out] + ['}']
        return [ind+o for o in out]
    def stmt(s, ind):
        r, x = s.r, s.v()
        f = r.choice(['lo(i)', 'op(i)', 'ch(i)', 'op(i+1)', 'lo(i*3)', 'fd(w, i)', 'mx(w, i)', 'tk(w, i)'])
        k = r.random()
        if k < .55:
            out = [f'{ind}if let {x} = {f} {{'] + s.body(x, ind+'\t')
            if r.random() < .3: out += [ind+'} else {', ind+'\t'+r.choice(['w.best = none', 'w.cur = mu(i)', 'w.n += 1'])]
            return out + [ind+'}']
        if k < .7:
            bang = f[:2] in ('lo', 'ch')
            none = f'{ind}\terr(e) => {{ w.cur.name = e }}' if bang else f'{ind}\tnone => {{ w.n += 1 }}'
            return [f'{ind}match {f} {{', f'{ind}\t{"ok" if bang else "some"}({x}) => {{'] + s.body(x, ind+'\t\t') + [f'{ind}\t}}', none, ind+'}']
        if k < .88:
            y = s.v()
            out = [f'{ind}match me(i*{r.randint(1, 3)}+{r.randint(0, 5)}) {{', f'{ind}\tGot({x}) => {{'] + s.body(x, ind+'\t\t') + [ind+'\t}']
            out += [f'{ind}\tTwo({x}, {y}) => {{'] + s.body(x, ind+'\t\t') + [f'{ind}\t\t{r.choice([f"w.cur.name = join({y}, {chr(34)}-{chr(34)})", f"push(w.q, Two(mu(i), {y}))", f"w.q = [Two({x}, {y})]"])}', ind+'\t}']
            out += [f'{ind}\tPath(p) => {{ {r.choice(["w.row = p", "push(w.g, p)", "push(p, i)"])} }}', f'{ind}\t_ => {{ w.n += 1 }}', ind+'}']
            return out
        return [f'{ind}let {x} = {f} ?? {r.choice(["mu(i+9)", "w.cur"])}'] + s.body(x, ind)
    def prog(s, rounds):
        r, I = s.r, '\t\t'
        keep = 'fn keep(w: W, u: U, i: int) {\n\t' + r.choice(['w.cur = u', 'if i%2 == 0 { w.cur = u } else { push(w.us, u) }', 'if i%3 == 0 { return }\n\tw.us[0] = u', 'w.best = u']) + '\n}\n'
        body = []
        for _ in range(r.randint(1, 3)): body += s.stmt(I)
        fn = ''
        if r.random() < .3:
            fn = 'fn act(w: W, i: int) {\n' + '\n'.join(s.stmt('\t')) + '\n}\n'
            body.append(I+'act(w, i)')
        body += [I+'if len(w.us) > 9 { w.us = w.us[5..] }', I+'if len(w.o) > 9 { w.o = [] }', I+'if len(w.q) > 9 { w.q = [] }', I+'if len(w.g) > 9 { w.g = w.g[5..] }']
        return HEAD + keep + fn + 'fn main() {\n\tlet w = W { q: [], r: [], hist: [[], []], us: map(range(0, 5), k => mu(k)), old: [], o: [], p: [], g: [], h: [], last: Non, best: none, row: [], cur: mu(0), n: 0 }\n\tfor i in 0..' + str(rounds) + ' {\n\t\tlet e = map(range(0, 40), k => [i, k+i, k, k*i%77])\n\t\tw.n = (w.n+hw(w)+len(e))%1000003\n' + '\n'.join(body) + '\n\t\tlet g = map(range(0, 40), k => [k, i, k+i, k*i%77])\n\t\tprint(hw(w), w.n+g[3][2]+len(g))\n\t}\n}\n'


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
