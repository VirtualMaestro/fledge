#!/usr/bin/env python3
"""removers_fuzz.py COMPILER FROM TO [run|release|asan]: functions that take items out of arrays and maps with `remove` and `pop`,
and may name, store or give back the item before; loops call them next to stores of the same types.
The output must be that of --interpret. SHOW=1 prints the program FROM, ROUNDS its rounds. NEST=1: the loop stands in a loop over levels, some of
them in a function, and values from before it are used after it."""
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
struct W { q: [E], r: [E], hist: [[E]], us: [U], old: [U], o: [U?], p: [U?], g: [[int]], h: [[int]], last: E, best: U?, row: [int], cur: U, m: {int: U}, ms: {str: [int]}, mt: {str: str}, n: int }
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
	for k in keys(w.m) { let u = w.m[k]
		 h = (h+k*31+hu(u)*17)%1000003 }
	for k in keys(w.ms) { let a = w.ms[k]
		 h = (h+hs(k)*31+hr(a)*13)%1000003 }
	for k in keys(w.mt) { let t = w.mt[k]
		 h = (h+hs(k)*31+hs(t)*11)%1000003 }
	return (h*31+he(w.last)+ho(w.best)*3+hr(w.row)+hu(w.cur))%1000003
}
"""
class P:
    def __init__(s, seed):
        s.r = random.Random(seed)
        s.seed = seed
        s.n = 0
    def v(s):
        s.n += 1
        return f'x{s.n}'
    # a removal from one place: (condition, place, index, type)
    def spot(s):
        r = s.r
        k = r.choice(['i%len({})', '0', 'len({})-1'])
        p, t, least = r.choice([('w.us', 'U', 2), ('w.us', 'U', 2), ('w.us', 'U', 2), ('w.old', 'U', 0), ('w.o', 'U?', 0), ('w.q', 'E', 0), ('w.g', '[int]', 0), ('w.g', '[int]', 0), ('w.m', 'mU', 0), ('w.m', 'mU', 0), ('w.ms', 'ma', 0), ('w.mt', 'mt', 0)])
        if t[0] == 'm' and t != 'mu':
            return p, r.choice(['i%5', '(i+3)%7']) if t == 'mU' else r.choice(['$"k{i%5}"', '$"k{(i+2)%6}"']), t, None
        return p, k.format(p), t, f'len({p}) > {least}'
    def use(s, x, t):
        r = s.r
        if t in ('U', 'mU'): return r.choice([f'w.cur = {x}', f'w.best = {x}', f'push(w.old, {x})', f'push(w.us, {x})', f'w.m[i%5] = {x}', f'{x}.id += 1', f'push({x}.tags, i)', f'w.n = (w.n+hu({x}))%1000003', f'w.row = {x}.tags', f'push(w.g, {x}.tags)', f'w.last = Got({x})', f'w.cur.name = {x}.name', f'push(w.o, {x})'])
        if t in ('[int]', 'ma'): return r.choice([f'w.row = {x}', f'push(w.h, {x})', f'push({x}, i)', f'w.n = (w.n+hr({x}))%1000003', f'w.ms[$"k{{i%5}}"] = {x}', f'w.last = Path({x})', f'w.cur.tags = {x}'])
        if t == 'E': return r.choice([f'w.last = {x}', f'push(w.r, {x})', f'w.n = (w.n+he({x}))%1000003'])
        if t == 'mt': return r.choice([f'w.cur.name = {x}', f'w.n = (w.n+hs({x}))%1000003'])
        return r.choice([f'w.best = {x}', f'push(w.p, {x})', f'w.n = (w.n+ho({x}))%1000003'])
    def rem(s, ind, calls=()):
        r, out = s.r, []
        p, k, t, c = s.spot()
        x, y = s.v(), s.v()
        m = t[0] == 'm'
        cond = c or f'has({p}, {k})'
        get = f'{p}[{k}]'
        gone = f'remove({p}, {k})' if m or r.random() < .75 else f'pop({p})'
        q = r.random()
        if q < .45: out = [gone]
        elif q < .6: out = [f'let {x} = {get}', gone, s.use(x, t)]
        elif q < .72: out = [f'let {x} = {get}', s.use(x, t), gone]
        elif q < .8: out = [s.use(get, t) if t != 'mt' else 'w.n += 1', gone]
        elif q < .9 and not m: out = [f'let {x} = {gone}', s.use(x, t)]
        else: out = [gone, r.choice(['w.cur = mu(i)', 'push(w.us, mu(i+1))', 'w.m[i%5] = mu(i)', 'push(w.g, [i, 2])', 'w.last = me(i)'])]
        out = [f'if {cond} {{'] + ['\t'+o for o in out] + ['}']
        if r.random() < .2 and t in ('U', '[int]'):
            f = f'{p}[j].id%4 == i%4' if t == 'U' else f'len({p}[j]) == i%4'
            out = [f'for j in 0..len({p}) {{', f'\tif {f} && len({p}) > 2 {{', f'\t\tremove({p}, j)', '\t\t' + r.choice(['break', 'break', 'return@']), '\t}', '}']
        return [ind+o for o in out]
    def store(s, ind):
        r = s.r
        return ind + r.choice(['push(w.us, mu(i))', 'push(w.us, mu(i))', 'w.cur = mu(i)', 'push(w.g, [i, i+1])', 'push(w.g, map(range(0, i%4), k => k*i))', 'w.m[i%5] = mu(i)', 'w.m[i%7] = mu(i+1)', 'w.ms[$"k{i%5}"] = [i, 3]', 'w.mt[$"k{i%6}"] = $"text {i}"', 'push(w.q, me(i))', 'push(w.o, mu(i))', 'push(w.old, mu(i))', 'w.last = me(i)', 'w.best = mu(i)', (lambda z: f'let {z} = mu(i)\n{ind}push(w.us, {z})\n{ind}{z}.id += 2')(s.v()), 'if len(w.us) > 1 { w.cur = w.us[i%len(w.us)] }', 'if len(w.us) > 1 { w.us[0] = mu(i) }', 'if len(w.us) > 1 { push(w.old, w.us[0]) }'])
    def prog(s, rounds):
        r, I = s.r, '\t\t'
        fns, names = [], []
        for n in range(r.randint(1, 4)):
            ret = r.choice(['', '', '', '-> bool ', '-> int ', '-> U ', '-> U? ', '-> [int] '])
            val = {'': '', '-> bool ': 'i%2 == 0', '-> int ': 'len(w.us)', '-> U ': 'w.us[0]', '-> U? ': 'none', '-> [int] ': '[i]'}[ret]
            b = []
            back = None
            if ret == '-> U ' and r.random() < .7:
                b.append('\tlet back = w.us[0]'); back = 'back'
                if r.random() < .6: b.append('\tif len(w.us) > 2 { remove(w.us, 0) }')
            # the last thing that it does is to give back what it takes out
            taken = None
            if r.random() < .6:
                x = s.v()
                q = r.choice(['w.us', 'w.us', 'w.old'])
                out = r.choice([f'remove({q}, 0)', f'pop({q})', f'remove({q}, i%len({q}))'])
                if ret == '-> U ': taken = r.choice([f'if len(w.us) < 3 {{ return mu(i) }}\n\treturn {out.replace("w.old", "w.us")}', f'if len({q}) < 3 {{ return w.cur }}\n\treturn {out}', f'if len({q}) < 3 {{ return mu(i) }}\n\tlet {x} = {out}\n\t{s.use(x, "U")}\n\treturn {x}'])
                elif ret == '-> U? ': taken = r.choice([f'if len({q}) < 3 {{ return none }}\n\treturn {out}', f'if len(w.o) < 2 {{ return none }}\n\treturn pop(w.o)', f'for j in 0..len({q}) {{ if {q}[j].id%3 == i%3 && len({q}) > 2 {{ return remove({q}, j) }} }}\n\treturn none', f'if len({q}) < 3 {{ return w.best }}\n\tlet {x} = {out}\n\t{x}.name = $"was {{i}}"\n\treturn {x}'])
                elif ret == '-> [int] ': taken = r.choice(['if len(w.g) < 2 { return [i] }\n\treturn pop(w.g)', 'if len(w.g) < 2 { return w.row }\n\treturn remove(w.g, 0)'])
            if ret == '-> U? ' and r.random() < .7:
                b.append('\tif len(w.us) > 2 {\n\t\tlet back = w.us[0]\n\t\tremove(w.us, 0)\n\t\treturn back\n\t}')
            if ret == '-> [int] ' and r.random() < .7:
                b.append('\tif len(w.g) > 2 {\n\t\tlet back = w.g[i%len(w.g)]\n\t\tpop(w.g)\n\t\treturn back\n\t}')
            for _ in range(r.randint(1, 2)): b += s.rem('\t')
            if r.random() < .35: b.append(s.store('\t'))
            if names and r.random() < .4:
                g, gr = r.choice(names)
                b.append(f'\t{g}(w, i+1)')
            r.shuffle(b) if False else None
            text = '\n'.join(b).replace('return@', f'return {val}'.rstrip())
            if taken: text = (text+'\n' if r.random() < .5 else '') + '\t' + taken
            elif ret: text += f'\n\treturn {back or val}'
            fns.append(f'fn f{n}(w: W, i: int) {ret}{{\n{text}\n}}\n')
            names.append((f'f{n}', ret))
        body = [s.store(I) for _ in range(r.randint(1, 3))]
        for _ in range(r.randint(1, 3)):
            g, ret = r.choice(names)
            x = s.v()
            c = f'{g}(w, i{r.choice(["", "", "+1", "*3"])})'
            if ret == '-> bool ': c = r.choice([c, f'if {c} {{ w.n += 1 }}', f'if {c} {{ w.cur = mu(i) }}'])
            elif ret == '-> int ': c = r.choice([c, f'w.n = (w.n+{c})%1000003'])
            elif ret == '-> U ': c = r.choice([c, f'let {x} = {c}\n{I}{s.use(x, "U")}', f'w.cur = {c}', f'push(w.old, {c})', f'w.n = (w.n+hu({c}))%1000003'])
            elif ret == '-> U? ': c = r.choice([c, f'if let {x} = {c} {{ {s.use(x, "U")} }}', f'w.best = {c}', f'let {x} = {c} ?? mu(i)\n{I}{s.use(x, "U")}'])
            elif ret == '-> [int] ': c = r.choice([c, f'let {x} = {c}\n{I}{s.use(x, "[int]")}', f'w.row = {c}', f'push(w.h, {c})'])
            elif r.random() < .15: c = f'for k in 0..2 {{ {g}(w, i+k) }}'
            q = r.random()
            if q < .15: c = f'if i%3 == 0 {{\n{I}\t{c}\n{I}}}'
            elif q < .3:
                h = s.v()
                c = f'if len(w.us) > 1 {{\n{I}let {h} = w.us[{r.choice(["0", "i%len(w.us)", "len(w.us)-1"])}]\n{I}{c}\n{I}{s.use(h, "U")}\n{I}}}'
            body.append(I+c)
        r.shuffle(body)
        if r.random() < .3: body.append(s.store(I))
        body += [I+'if len(w.us) > 9 { w.us = w.us[5..] }', I+'if len(w.us) < 2 { w.us = [mu(i), mu(i+1), mu(i+2)] }', I+'if len(w.old) > 9 { w.old = [] }', I+'if len(w.o) > 9 { w.o = [] }', I+'if len(w.p) > 9 { w.p = [] }', I+'if len(w.q) > 9 { w.q = [] }', I+'if len(w.r) > 9 { w.r = [] }', I+'if len(w.g) > 9 { w.g = w.g[5..] }', I+'if len(w.h) > 9 { w.h = [] }']
        return HEAD + ''.join(fns) + 'fn main() {\n\tlet w = W { q: [], r: [], hist: [[], []], us: map(range(0, 5), k => mu(k)), old: [], o: [], p: [], g: [], h: [], last: Non, best: none, row: [], cur: mu(0), m: {}, ms: {}, mt: {}, n: 0 }\n\tfor i in 0..' + str(rounds) + ' {\n\t\tlet e = map(range(0, 40), k => [i, k+i, k, k*i%77])\n\t\tw.n = (w.n+hw(w)+len(e))%1000003\n' + '\n'.join(body) + '\n\t\tlet g = map(range(0, 40), k => [k, i, k+i, k*i%77])\n\t\tprint(hw(w), w.n+g[3][2]+len(g))\n\t}\n}\n'


def nested(text, seed):
    """for i in 0..N { body } -> for lv in 0..3 { let h = ..; for i in lv*N..lv*N+N { body }; use of h }"""
    r = random.Random(seed * 7 + 1)
    head, body = text.split('\tfor i in 0..', 1)
    n, body = body.split(' {\n', 1)
    body, tail = body.split('\n\t}\n', 1)
    lines = ['\t' + l for l in body.split('\n')]
    hold = [('let {h} = w.us[0]', 'w.n = (w.n+hu({h}))%1000003'), ('let {h} = w.us[len(w.us)-1]', 'w.n = (w.n+hu({h}))%1000003'), ('let {h} = w.cur', 'w.n = (w.n+hu({h}))%1000003'), ('let {h} = w.row', 'w.n = (w.n+hr({h}))%1000003'),
        ('let {h} = w.cur.name', 'w.n = (w.n+hs({h}))%1000003'), ('let {h} = w.last', 'w.n = (w.n+he({h}))%1000003'), ('let {h} = w.g', 'w.n = (w.n+len({h}))%1000003'),
        ('let {h} = w.us', 'for y in {h} { w.n = (w.n+hu(y))%1000003 }'), ('let {h} = w.best', 'w.n = (w.n+ho({h}))%1000003'), ('var {h} = w.us[0]', '{h} = w.us[len(w.us)-1]\n\t\tw.n = (w.n+hu({h}))%1000003'),
        ('let {h} = keys(w.mt)', 'w.n = (w.n+hs(join({h}, "")))%1000003'), ('let {h} = (w.us[0], w.row)', 'w.n = (w.n+hu({h}.0)+hr({h}.1))%1000003')]
    hold = hold[:-1]
    pre, post = [], []
    for k in range(r.choice([0, 0, 1, 1, 2])):
        a, b = r.choice(hold)
        pre.append('\t\t' + a.replace('{h}', f'h{k}')); post.append('\t\t' + b.replace('{h}', f'h{k}'))
    if r.random() < .3: pre.append('\t\t' + r.choice(['w.cur = mu(lv)', 'w.row = [lv, 1]', 'push(w.us, mu(lv))', 'w.g = [[lv]]', 'w.last = me(lv)']))
    loop = [f'\t\tfor i in lv*{n}..lv*{n}+{n} {{'] + lines + ['\t\t}']
    q = r.random()
    if q < .2: loop = ['\t\tfor e in ' + r.choice(['w.us', 'w.hist[0]', 'w.g']) + ' {', '\t\t\tif len(w.us) > 40 { break }'] + ['\t' + l for l in loop] + ['\t\t\tw.n = (w.n+1)%1000003', '\t\t\tif w.n%3 == 0 { break }', '\t\t}']
    inside = pre + loop + post
    fn = ''
    if r.random() < .45:
        fn = 'fn play(w: W, lv: int) {\n' + '\n'.join(l[1:] for l in inside) + '\n}\n'
        inside = ['\t\tplay(w, lv)'] + (['\t\tw.row = [lv]'] if r.random() < .4 else [])
        if r.random() < .3: return head.replace('fn main() {', fn + 'fn main() {') + '\n'.join(l[1:].replace('lv)', f'{k})').replace('[lv]', f'[{k}]') for k in range(3) for l in inside) + '\n' + tail
    return head.replace('fn main() {', fn + 'fn main() {') + '\tfor lv in 0..3 {\n' + '\n'.join(inside) + '\n\t}\n' + tail


if os.environ.get('NEST'):
    plain = P.prog
    P.prog = lambda s, rounds: nested(plain(s, rounds), s.seed)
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
