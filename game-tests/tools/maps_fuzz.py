#!/usr/bin/env python3
"""maps_fuzz.py COMPILER FROM TO [run|trace|release|asan]: maps and arrays that grow and are replaced in a loop and in its
functions, while the program deletes others, so that growth takes the blocks that were given back. The output must be that of --interpret. SHOW=1 prints FROM, ROUNDS its rounds."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
HEAD = '''struct U { id: int, name: str }
struct W { a: {int: int}, b: {int: int}, s: {str: str}, t: {str: str}, u: {int: U}, g: {int: [int]}, xs: [int], ys: [int], us: [U], ts: [str], h: int }
fn mu(i: int) -> U = U { id: i, name: $"u{i}" }
fn world() -> W = W { a: {}, b: {}, s: {}, t: {}, u: {}, g: {}, xs: [1], ys: [], us: [], ts: [], h: 0 }
fn mix(h: int, x: int) -> int = (h*31+x%1000003)%1000003
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = mix(h, c) }
	return h
}
fn hw(w: W) -> int {
	var h = w.h
	for k in keys(w.a) { h = mix(mix(h, k), w.a[k]) }
	for k in keys(w.b) { h = mix(mix(h, k), w.b[k]+3) }
	for k in keys(w.s) { h = mix(mix(h, hs(k)), hs(w.s[k])) }
	for k in keys(w.t) { h = mix(mix(h, hs(k)), hs(w.t[k])+5) }
	for k in keys(w.u) { h = mix(mix(h, k), hs(w.u[k].name)+w.u[k].id) }
	for k in keys(w.g) { h = mix(mix(h, k), len(w.g[k])+w.g[k][0]) }
	for x in w.xs { h = mix(h, x) }
	for x in w.ys { h = mix(h, x+7) }
	for u in w.us { h = mix(h, u.id+hs(u.name)) }
	for t in w.ts { h = mix(h, hs(t)) }
	return h
}
fn fa(m: {int: int}, k: int) { m[k] = k*3 }
fn fs(m: {str: str}, k: int) { m[$"k{k}"] = $"v{k}" }
fn fu(m: {int: U}, k: int) { m[k] = mu(k) }
fn fx(a: [int], n: int) { for k in 0..n { push(a, k+n) } }
fn clean(w: W) {
	w.a = {}
	w.s = {}
}
'''


class P:
    def __init__(s, seed): s.r = random.Random(seed); s.n = 0
    def pick(s, a): return s.r.choice(a)
    def num(s): return s.pick(['2', '4', '5', '9', '17', '40', 'i%7', 'i%20'])
    def one(s, i, own):
        """a statement that puts one thing with the number i"""
        m = s.pick(own.get('int', []) + ['w.a', 'w.b'])
        t = s.pick(own.get('str', []) + ['w.s', 'w.t'])
        x = s.pick(own.get('arr', []) + ['w.xs', 'w.ys'])
        return s.pick([f'{m}[{i}] = {i}*3', f'{m}[{i}] = {i}*3', f'fa({m}, {i})', f'fa({m}, {i})', f'{t}[$"k{{{i}}}"] = $"v{{{i}}}"', f'fs({t}, {i})', f'w.u[{i}] = mu({i})', f'fu(w.u, {i})', f'w.g[{i}] = [{i}, 2]', f'push({x}, {i})', f'push(w.us, mu({i}))', f'push(w.ts, $"t{{{i}}}")', f'if has({m}, {i}+1) {{ remove({m}, {i}+1) }}', f'if !has(w.g, {i}) {{ w.g[{i}] = [{i}] }}\npush(w.g[{i}], 5)'])
    def prog(s, rounds):
        out, own, r = [], {}, s.r
        s.kill = r.random() < .5
        places = {'w.a': 'int', 'w.b': 'int', 'w.s': 'str', 'w.t': 'str', 'w.u': 'u', 'w.g': 'g', 'w.xs': 'arr', 'w.ys': 'arr', 'w.us': 'us', 'w.ts': 'ts'}
        for _ in range(s.pick([4, 6, 8, 11])):
            q = r.random()
            if q < .3:
                p = s.pick(list(places)); k = places[p]; n = s.pick([0, 0, 1, 2, 3, 4, 5, 9])
                item = {'int': '{0}: i+{0}', 'str': '"k{0}": $"n{{i+{0}}}"', 'u': '{0}: mu(i+{0})', 'g': '{0}: [i, {0}]', 'arr': 'i+{0}', 'us': 'mu(i+{0})', 'ts': '$"t{{i+{0}}}"'}[k]
                if s.kill and r.random() < .6: out.append(f'delete {p}') # nothing else leads to it: no program with these gives one a second place
                items = ', '.join(item.format(j) for j in range(n))
                out.append(f'{p} = ' + ('{' + items + '}' if k in ('int', 'str', 'u', 'g') else f'[{items}]'))
            elif q < .38: out.append('clean(w)')
            elif q < .5:
                s.n += 1; x = f'z{s.n}'; k = s.pick(['int', 'str', 'arr'])
                out.append(f'let {x}: ' + {'int': '{int: int} = {}', 'str': '{str: str} = {}', 'arr': '[int] = []'}[k])
                own.setdefault(k, []).append(x)
                if r.random() < .5: own.setdefault('dead', []).append((x, k))
            elif q < .55 and own.get('dead'):
                x, k = own['dead'].pop(); own[k].remove(x); out.append(f'delete {x}')
            elif q < .62 and not s.kill:
                k = s.pick(['int', 'str', 'arr'])
                if own.get(k):
                    x = own[k][-1]; own['dead'] = [d for d in own.get('dead', []) if d[0] != x]
                    out.append(s.pick({'int': ['w.a', 'w.b'], 'str': ['w.s', 'w.t'], 'arr': ['w.xs', 'w.ys', 'w.g[3]']}[k]) + f' = {x}')
            elif q < .66: out.append(f'fx({s.pick(["w.xs", "w.ys"])}, {s.num()})')
            else:
                i = f'k{len(out)}'
                out += [f'for {i} in 0..{s.num()} {{'] + ['\t'+l for _ in range(s.pick([1, 1, 2, 3])) for l in s.one(i, own).split('\n')] + ['}']
        for x, k in own.get('dead', []): out.append(f'delete {x}')
        body = '\n'.join(out)
        ind = lambda t, k: '\n'.join('\t'*k+l for l in t.split('\n'))
        # `w.h = len(x)` keeps what a round made in use until its end
        for k in ('int', 'str', 'arr'):
            for x in own.get(k, []):
                if f'delete {x}' not in body: body += f'\nw.h = mix(w.h, len({x}))'
        f, call, q = '', ind(body, 2), r.random()
        if q < .5:
            rec = q < .3
            f = f'fn step(w: W, i: int{", d: int" if rec else ""}) {{\n' + ('\tif d > 0 {\n\t\tstep(w, i, d-1)\n\t\treturn\n\t}\n' if rec else '') + ind(body, 1) + '\n}\n'
            call = f'\t\tstep(w, i{", 1" if rec else ""})'
        need = ''.join(f'\t\tif len({p}) > {n} {{ {p} = {"{}" if places[p] in ("int", "str", "u", "g") else "[]"} }}\n' for p, n in [(p, 30) for p in places] if p in body or 'clean' in body or p in ('w.xs', 'w.ys'))
        dead = '\tlet t = [1]\n\tdelete t\n' if r.random() < .75 else ''
        return HEAD + f + f'fn main() {{\n{dead}\tlet w = world()\n\tfor i in 0..{rounds} {{\n{need}{call}\n\t\tprint(hw(w))\n\t}}\n}}\n'


N, STORY = int(os.environ.get('ROUNDS', '16')), float(os.environ.get('STORY', '.8'))
if os.environ.get('SHOW'):
    print(P(A).prog(N)); sys.exit()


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
        open(d + '/x.fdg', 'w').write(P(seed).prog(N))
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
