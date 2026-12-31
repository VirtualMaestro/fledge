#!/usr/bin/env python3
"""queues_fuzz.py COMPILER FROM TO [run|trace|release|asan]: queues of events, options, structs and rows that loops fill and cut:
slices, `filter` and `copy` in the same or another place, `pop`, `remove`, items that have a name or a second place.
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
# places of arrays, one place of an item, by type of the item
T = {'E': (['w.q', 'w.r', 'w.hist[0]', 'w.hist[1]'], 'w.last'), 'U': (['w.us', 'w.old'], 'w.cur'), 'U?': (['w.o', 'w.p'], 'w.best'), '[int]': (['w.g', 'w.h'], 'w.row')}
class P:
    def __init__(s, seed):
        s.r = random.Random(seed)
        s.n = 0
        s.fns = []
        s.share = s.r.random() < .75  # items get second places
        s.types = s.r.sample(list(T), s.r.choice([1, 1, 2]))

    def v(s):
        s.n += 1
        return f'v{s.n}'

    def new(s, t):
        k = s.r.choice(['i', 'i+1', 'i*5'])
        return {'E': s.r.choice([f'me({k})', f'Say($"s{{{k}}}")', f'Got(mu({k}))', f'Path([{k}])', 'Non']), 'U': s.r.choice([f'mu({k})', f'U {{ id: {k}, name: $"n{{{k}}}", tags: [{k}] }}']), 'U?': s.r.choice([f'mu({k})', f'mu({k})', 'none']), '[int]': f'[{k}, 2]'}[t]

    def cond(s, t, x):
        return {'E': f'he({x})%{s.r.randint(2, 5)} > 0', 'U': f'{x}.id%{s.r.randint(2, 5)} > 0', 'U?': f'ho({x})%{s.r.randint(2, 5)} > 0', '[int]': f'{x}[0]%{s.r.randint(2, 5)} > 0'}[t]

    def cut(s, t, a):
        r = s.r
        return r.choice([f'{a}[1..]', f'{a}[1..]', f'{a}[..len({a})-1]', f'{a}[1..len({a})]', f'filter({a}, x => {s.cond(t, "x")})', f'filter({a}, x => {s.cond(t, "x")})', f'copy({a})', f'filter({a}[1..], x => {s.cond(t, "x")})'])

    def use(s, t, x):
        return 'w.n = (w.n+' + {'E': f'he({x})', 'U': f'hu({x})', 'U?': f'ho({x})', '[int]': f'hr({x})'}[t] + ')%1000003'

    def key(s, t, x):
        return {'E': f'he({x})', 'U': r'hu(%s)' % x, 'U?': f'ho({x})', '[int]': f'hr({x})'}[t] + f'%{s.r.randint(3, 17)}'

    def gather(s, t, arr, c, ind):
        """`let c` = an array of items that were there, and changes of it"""
        r = s.r
        a = r.choice(arr)
        fs = [f for f in s.fns if f[1] == t]
        m = r.choice([f'(len({a}) > 1 ? {s.cut(t, a)} : {a}[..])' if r.random() < .15 else f'{a}[..]', f'filter({a}, x => {s.cond(t, "x")})', f'{a}[len({a})/2..]', f'copy({a})', f'map({a}, x => x)', f'map(range(0, len({a})), k => {a}[k])', f'map(filter({a}, x => {s.cond(t, "x")}), x => x)'] + [f'{f[0]}(w, i)' for f in fs]*2)
        if t == 'U' and r.random() < .1: m = 'map(range(0, 2), k => w.cur)'
        if t == 'E' and r.random() < .1: m = 'map(w.hist, q => len(q) > 0 ? q[0] : Non)'
        out = [f'{ind}let {c} = {m}']
        for _ in range(r.choice([0, 1, 1, 2])):
            out.append(ind + r.choice([f'sort_by({c}, x => {s.key(t, "x")})', f'sort_by({c}, x => {s.key(t, "x")})', f'reverse({c})', f'push({c}, {T[t][1]})' if t != 'U?' or 1 else '', f'if len({c}) > 1 {{ {r.choice(["pop", "pop"])}({c}) }}', f'push({c}, {s.new(t)})', f'if len({c}) < 7 {{ push({c}, {s.new(t)}) }}', f'if len({c}) > 1 {{ {c}[0] = {r.choice(arr)[:0] or T[t][1]} }}' if r.random() < .5 else f'reverse({c})']))
        return out

    def copies(s, t, arr, one, ind):
        r = s.r
        c = s.v()
        out = s.gather(t, arr, c, ind)
        for _ in range(r.choice([1, 1, 1, 2])):
            a, b = r.choice(arr), r.choice(arr)
            new = s.new(t)
            out += r.choice([[f'{b} = {c}'], [f'{b} = {c}'], [f'if len({c}) > 2 {{ {b} = {c}[..2] }}'], [f'if len({c}) > 0 {{ {one} = {c}[0] }}'], [f'if len({c}) > 0 {{ {one} = {c}[0] }}'], [f'if len({c}) > 0 {{ push({b}, {c}[len({c})-1]) }}'],
                [f'{b} = map({c}, x => x)'], [f'{b} = map(range(0, len({c})), k => {c}[k])'], [f'if len({a}) > 0 {{ {a}[0] = {new} }}', f'if len({c}) > 0 {{ {s.use(t, c+"[0]")} }}'], [f'for x in {c} {{ {one} = x }}'], [f'for x in {c} {{ {s.use(t, "x")} }}'],
                [f'if len({a}) > 1 {{ pop({a}) }}', f'for x in {c} {{ {s.use(t, "x")} }}']])
            if out[-1][:1] != ind[:1]: out = [o if o[:1] == '\t' else ind + o for o in out]
            # the copy lives on after the store
            if r.random() < .35: out += [ind + r.choice([f'push({c}, {T[t][1]})', f'push({c}, {new})', f'sort_by({c}, x => {s.key(t, "x")})', f'reverse({c})', f'if len({c}) > 1 {{ pop({c}) }}', f'if len({c}) > 0 {{ {c}[0] = {new} }}', f'if len({b}) < 9 {{ push({b}, {new}) }}']), f'{ind}w.n = (w.n+len({c})*7+len({b}))%1000003']
        # some stores stand in a branch
        return [f'{o[:len(ind)]}if i%{r.randint(2, 4)} == 0 {{ {o[len(ind):]} }}' if '= '+c in o and o.startswith(ind+'w.') and r.random() < .7 else o for o in out]

    def func(s):
        """a function that gives a sorted, cut or mapped copy"""
        r = s.r
        t = r.choice(s.types)
        c = s.v()
        body = s.gather(t, T[t][0], c, '\t')
        end = r.choice([f'return {c}', f'return {c}', f'if len({c}) < 2 {{ return {c} }}\n\treturn {c}[..2]', f'return map({c}, x => x)', f'return {r.choice(T[t][0])}' if r.random() < .3 else f'return {c}'])
        name = f'g{s.n}'
        text = f'fn {name}(w: W, i: int) -> [{t}] {{\n' + '\n'.join(body) + '\n\t' + end + '\n}\n'
        s.fns.append((name, t))
        return text

    def stmt(s, ind):
        r = s.r
        t = r.choice(s.types)
        arr, one = T[t]
        if s.share and r.random() < .4: return s.copies(t, arr, one, ind)
        a, x = r.choice(arr), r.random()
        full = f'len({a}) > {r.randint(2, 4)}'
        if x < .3: return [f'{ind}push({a}, {s.new(t)})']
        if x < .36: return [f'{ind}insert({a}, 0, {s.new(t)})']
        if x < .6: return [f'{ind}if {full} {{ {a} = {s.cut(t, a)} }}']
        if x < .66: return [f'{ind}if {full} {{ {r.choice([f"pop({a})", f"remove({a}, 0)"])} }}']
        if x < .72: return [f'{ind}if {full} {{ {a}[1] = {s.new(t)} }}']
        if x < .77: return [f'{ind}{one} = {s.new(t)}']
        if x < .84:
            v = s.v()
            return [f'{ind}if {full} {{', f'{ind}	let {v} = {a}[{r.choice(["0", "1", f"len({a})-1"])}]', f'{ind}	{a} = {s.cut(t, a)}', f'{ind}	{s.use(t, v)}', ind + '}']
        if x < .88:
            v = s.v()
            return [f'{ind}for {v} in {a} {{', f'{ind}	if {full} {{ {a} = {s.cut(t, a)} }}', f'{ind}	{s.use(t, v)}', ind + '}']
        if not s.share: return [f'{ind}push({a}, {s.new(t)})']
        b = r.choice(arr)
        return r.choice([[f'{ind}if {full} {{ {b} = {s.cut(t, a)} }}'], [f'{ind}if {full} {{ {one} = {a}[1] }}'], [f'{ind}if {full} {{ push({b}, {a}[0]) }}'], [f'{ind}if {full} {{ {one} = pop({a}) }}'],
                         [f'{ind}if {full} {{ push({b}, remove({a}, 0)) }}'], [f'{ind}{b} = {a}'], [f'{ind}push({a}, {one})'], [f'{ind}if {full} {{', f'{ind}	let c = {s.cut(t, a)}', f'{ind}	push(c, {s.new(t)})', f'{ind}	{b} = c', ind + '}']])

    def prog(s, rounds):
        r = s.r
        I = '\t\t'
        body, fn = [], ''
        if s.share:
            for _ in range(r.randint(0, 2)): fn += s.func()
        for _ in range(r.randint(2, 5)): body += s.stmt(I)
        if r.random() < .4:
            loop = r.random() < .4
            inner = sum((s.stmt('\t\t' if loop else '\t') for _ in range(r.randint(1, 3))), [])
            # a `return` in a loop keeps the body out of the loop that calls it
            if loop: inner = ['\tfor j in 0..3 {'] + ([f'\t\tif (i+j)%7 == 6 {{ return }}'] if r.random() < .7 else []) + inner + ['\t}']
            fn += 'fn act(w: W, i: int) {\n' + '\n'.join(inner) + '\n}\n'
            body.insert(r.choice([0, len(body)]), I + r.choice(['act(w, i)', 'for k in 0..3 { act(w, i+k) }']))
        if r.random() < .2: body = [I + 'for k in 0..3 {'] + body + [I + '}']
        # the arrays stay short
        for t in s.types:
            for a in T[t][0]: body.append(f'{I}if len({a}) > 9 {{ {a} = {r.choice([f"{a}[5..]", "[]"])} }}')
        return HEAD + fn + 'fn main() {\n\tlet w = W { q: [], r: [], hist: [[], []], us: [], old: [], o: [], p: [], g: [], h: [], last: Non, best: none, row: [], cur: mu(0), n: 0 }\n\tfor i in 0..' + str(rounds) + ' {\n\t\tlet e = map(range(0, 40), k => [i, k+i, k, k*i%77])\n\t\tw.n = (w.n+hw(w)+len(e))%1000003\n' + '\n'.join(body) + '\n\t\tlet g = map(range(0, 40), k => [k, i, k+i, k*i%77])\n\t\tprint(hw(w), w.n+g[3][2]+len(g))\n\t}\n}\n'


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
        if MODE in ('run', 'trace'):
            g = run([C, 'run'] + (['--trace'] if MODE == 'trace' else []) + ['x.fdg'], d)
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
