#!/usr/bin/env python3
"""Random programs that hold keys, values and texts of a map, array, option or enum while loops and calls replace it.
A loop that frees must not free what is still held. The interpreter gives the right answer.
Usage: python3 keys_fuzz.py COMPILER FROM TO [run|release|asan]    (env: ROUNDS, J (jobs), SHOW=1 prints one)"""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile

HEAD = '''enum E {
	None
	Names({str: int}, str)
	List([str])
}
struct Box { m: {str: int}, tag: str }
struct Pin { name: str, n: int }
struct G {
	m: {str: int}
	w: {str: str}
	l: {str: [str]}
	d: {str: {str: int}}
	b: {str: Box}
	xs: [str]
	ms: [{str: int}]
	box: Box
	o: Box?
	t: str?
	e: E
	pins: [Pin]
	names: [str]
	last: str
	h: int
}
fn see(g: G, t: str) {
	g.h = (g.h*31+len(t))%1000003
	for c in t { g.h = (g.h*7+c)%1000003 }
}
fn word(i: int, k: int) -> str = "key of round "+str(i*100+k)+" "+str(k)
fn m1(i: int, n: int) -> {str: int} {
	let m: {str: int} = {}
	for k in 0..n { m[word(i, k)] = k+i }
	return m
}
fn w1(i: int, n: int) -> {str: str} {
	let m: {str: str} = {}
	for k in 0..n { m[word(i, k)] = "value "+str(i*77+k) }
	return m
}
fn xs1(i: int, n: int) -> [str] = map(range(0, n), k => word(i, k+50))
fn l1(i: int, n: int) -> {str: [str]} {
	let m: {str: [str]} = {}
	for k in 0..n { m[word(i, k)] = xs1(i+k, 2) }
	return m
}
fn d1(i: int, n: int) -> {str: {str: int}} {
	let m: {str: {str: int}} = {}
	for k in 0..n { m[word(i, k)] = m1(i+k, 2) }
	return m
}
fn b1(i: int, n: int) -> {str: Box} {
	let m: {str: Box} = {}
	for k in 0..n { m[word(i, k)] = box1(i+k) }
	return m
}
fn box1(i: int) -> Box = Box { m: m1(i, 2), tag: word(i, 9) }
fn e1(i: int) -> E = i%3==0 ? List(xs1(i, 2)) : Names(m1(i, 2), word(i, 8))
fn pins1(i: int, n: int) -> [Pin] = map(range(0, n), k => Pin { name: word(i, k+70), n: k })
'''


class P:
    def __init__(s, seed):
        s.r = random.Random(seed)
        s.k = 0
        s.nf = s.r.randint(0, 3)

    def c(s, *a):
        return s.r.choice(a)

    def v(s):
        s.k += 1
        return f'v{s.k}'

    def i(s):
        s.k += 1
        return f'i*16+{s.k % 16}'

    def map(s, c):
        """A place with a {str: int}, and how to make a new one there."""
        o = ['g.m', 'g.box.m', *[x for x, q in c['v'] if q == 'm']]
        return s.r.choice(o)

    def keyed(s, c):
        """An expression with an array of texts that comes from something."""
        n = s.i()
        return s.c(f'keys({s.map(c)})', f'keys({s.map(c)})', 'keys(g.w)', 'map(keys(g.w), x => g.w[x])', 'keys(g.l)', 'keys(g.d)', 'keys(g.b)', 'g.xs', 'g.names', f'keys(m1({n}, 3))',
                   f'keys({s.map(c)})[1..]', 'filter(keys(g.w), x => len(x)>3)', 'map(keys(g.m), x => x)', 'map(g.pins, p => p.name)', 'keys(g.ms[0])',
                   'keys(g.b[keys(g.b)[0]].m)', 'g.l[keys(g.l)[0]]', 'keys(g.d[keys(g.d)[0]])', *[x for x, q in c['v'] if q == 'a'])

    def text(s, c):
        """An expression with one text."""
        a = s.keyed(c)
        own = [x for x, q in c['v'] if q == 't']
        if own and s.r.random() < .4:
            return s.r.choice(own)
        return s.c('g.last', 'g.box.tag', 'g.w[keys(g.w)[0]]', 'g.pins[0].name', f'word({s.i()}, 1)', f'keys({s.map(c)})[0]', 'keys(g.w)[1]', 'g.xs[0]', '(g.t ?? "none")',
                   'g.b[keys(g.b)[0]].tag', 'keys(g.ms[0])[0]', 'g.l[keys(g.l)[0]][0]', 'keys(g.d[keys(g.d)[0]])[0]', f'join({a}, "+")', f'({a})[0]' if '[' in a else f'{a}[0]')

    def replace(s, c):
        n = s.i()
        return s.c(f'{s.map(c)} = m1({n}, {s.c(3, 4, 6)})', f'g.m = m1({n}, 4)', f'g.w = w1({n}, 3)', f'g.l = l1({n}, 2)', f'g.d = d1({n}, 2)', f'g.b = b1({n}, 2)', f'g.xs = xs1({n}, 3)',
                   f'g.ms = [m1({n}, 2), m1({n}+1, 2)]', f'g.ms[0] = m1({n}, 3)', f'g.box = box1({n})', f'g.o = box1({n})', f'g.t = word({n}, 5)', f'g.e = e1({n})', f'g.pins = pins1({n}, 3)',
                   f'g.b[keys(g.b)[0]] = box1({n})', f'g.d[keys(g.d)[0]] = m1({n}, 3)', f'g.l[keys(g.l)[0]] = xs1({n}, 3)', f'g.w[keys(g.w)[0]] = word({n}, 6)', 'g.o = none', f'g.pins[0].name = word({n}, 7)',
                   f'g.pins[1] = Pin {{ name: word({n}, 7), n: 1 }}', f'remove(g.w, keys(g.w)[0])\ng.w[word({n}, 3)] = word({n}, 4)', f'g.m[word({n}, 3)] = 5\nremove(g.m, keys(g.m)[0])', f'pop(g.xs)\npush(g.xs, word({n}, 2))')

    def store(s, c):
        t = s.text(c)
        return s.c(f'g.last = {t}', f'push(g.names, {t})\nif len(g.names)>6 {{ g.names = g.names[3..] }}', f'g.names = {s.keyed(c)}\nif len(g.names)==0 {{ push(g.names, "x") }}', f'g.t = {t}', f'g.w[{t}] = {s.text(c)}',
                   f'g.m[{t}] = 3', f'g.xs[0] = {t}', f'g.pins[0] = Pin {{ name: {t}, n: 2 }}', f'g.box = Box {{ m: {s.map(c)}, tag: {t} }}' if s.r.random() < .2 else f'g.box.tag = {t}',
                   f'g.e = Names(m1({s.i()}, 1), {t})', f'g.e = List({s.keyed(c)})')

    def stmt(s, c, d):
        x, v = s.r.random(), s.v()
        if x < .32 or d > 3:
            return s.replace(c)
        if x < .44:
            return s.store(c)
        if x < .5:
            return f'see(g, {s.text(c)})'
        if x < .62:
            return f'for {v} in {s.keyed(c)} {{\n{s.block(dict(c, v=c["v"]+[(v, "t")]), d+1)}\nsee(g, {v})\n' + s.c('', '', f'if len({v})%5==0 {{ break }}\n') + '}'
        if x < .7:
            return f'let {v} = {s.keyed(c)}\nif len({v})>0 {{\n{s.block(dict(c, v=c["v"]+[(v, "a")]), d+1)}\nfor x in {v} {{ see(g, x) }}\n}}'
        if x < .78:
            return f'if true {{\nlet {v} = {s.text(c)}\n{s.block(dict(c, v=c["v"]+[(v, "t")]), d+1)}\nsee(g, {v})\n}}'
        if x < .82:
            return f'if true {{\nvar {v} = m1({s.i()}, 3)\n{s.block(dict(c, v=c["v"]+[(v, "m")]), d+1)}\nfor x in keys({v}) {{ see(g, x) }}\n}}'
        if x < .86:
            return f'match g.e {{\n\tNone => see(g, "none")\n\tNames(m, t) => {{\n{s.block(dict(c, v=c["v"]+[("t", "t")]), d+1)}\nsee(g, t)\nfor x in keys(m) {{ see(g, x) }}\n}}\n\tList(l) => {{\n{s.block(c, d+1)}\nfor x in l {{ see(g, x) }}\n}}\n}}'
        if x < .9:
            return f'if let {v} = g.o {{\n{s.block(c, d+1)}\nsee(g, {v}.tag)\nfor x in keys({v}.m) {{ see(g, x) }}\n}}'
        if x < .92:
            return f'if let {v} = g.t {{\n{s.block(dict(c, v=c["v"]+[(v, "t")]), d+1)}\nsee(g, {v})\n}}'
        if x < .96:
            return f'for {v} in 0..{s.c(2, 3)} {{\n{s.block(c, d+1)}\n}}'
        if c['me']:
            k = s.r.randrange(c['me'])
            return f'see(g, f{k}(g, i, {s.text(c)}))'
        return s.replace(c)

    def block(s, c, d):
        return '\n'.join(s.stmt(c, d) for _ in range(s.r.randint(1, 2 if d else 4)))

    def prog(s, n):
        o = HEAD
        for f in range(s.nf):
            c = {'me': f, 'v': [('p', 't')]}
            o += f'fn f{f}(g: G, i: int, p: str) -> str {{\n{s.block(c, 1)}\nreturn {s.text(c)}\n}}\n'
        o += '''fn main() {
let g = G { m: m1(0, 4), w: w1(0, 3), l: l1(0, 2), d: d1(0, 2), b: b1(0, 2), xs: xs1(0, 3), ms: [m1(0, 2)], box: box1(0), o: none, t: none, e: None, pins: pins1(0, 3), names: ["a"], last: "b", h: 1 }
'''
        o += f'for i in 1..{n} {{\n{s.block({"me": s.nf, "v": []}, 0)}\n'
        o += f'if len(g.m)>12 || len(g.m)<2 {{ g.m = m1(i, 4) }}\nif len(g.w)>9 || len(g.w)<3 {{ g.w = w1(i, 4) }}\nif len(g.box.m)>9 {{ g.box.m = m1(i, 2) }}\nif len(g.xs)==0 {{ g.xs = xs1(i, 2) }}\nsee(g, g.last)\nfor x in g.names {{ see(g, x) }}\nfor x in keys(g.w) {{ see(g, x+g.w[x]) }}\nfor x in keys(g.m) {{ see(g, x) }}\nfor p in g.pins {{ see(g, p.name) }}\nif i%{max(1, n//8)}==0 {{ print(g.h) }}\n}}\nprint(g.h)\n}}\n'
        return o


C, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
N = int(os.environ.get('ROUNDS', '25'))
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
