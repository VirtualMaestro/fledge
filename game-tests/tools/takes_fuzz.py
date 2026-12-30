#!/usr/bin/env python3
"""takes_fuzz.py COMPILER FROM TO [run|release|asan]: values made in a round (`let m = make(i)`), from which something is
taken out (`pop(m)`, `remove(m, k)`), then stored into older data; also in functions that a loop calls and in makers.
The output must be that of --interpret. SHOW=1 prints the program FROM, ROUNDS its rounds."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
HEAD = """struct Box { m: {str: int}, tag: str, tags: [str], xs: [int], kids: [Kid] }
struct Kid { name: str, xs: [int] }
struct G { a: [int], b: [str], c: {str: int}, d: {int: str}, e: {u64: int}, f: [Kid], h: {str: Kid}, k: Box, t: str, o: Box?, r: [[str]], w: {str: [str]}, hist: [str] }
fn hs(s: str) -> int { var h = len(s)
	for i in 0..len(s) { h = (h*31+s[i])%1000003 }
	return h }
fn ha(a: [int]) -> int { var h = len(a)
	for x in a { h = (h*31+x)%1000003 }
	return h }
fn hb(a: [str]) -> int { var h = len(a)
	for x in a { h = (h*31+hs(x))%1000003 }
	return h }
fn hc(m: {str: int}) -> int { var h = len(m)
	for k in keys(m) { h = (h*31+hs(k)+m[k])%1000003 }
	return h }
fn hd(m: {int: str}) -> int { var h = len(m)
	for k in keys(m) { h = (h*31+k+hs(m[k]))%1000003 }
	return h }
fn he(m: {u64: int}) -> int { var h = len(m)
	for k in keys(m) { h = (h*31+int(k)+m[k])%1000003 }
	return h }
fn hk(k: Kid) -> int = (hs(k.name)+ha(k.xs))%1000003
fn hf(a: [Kid]) -> int { var h = len(a)
	for x in a { h = (h*31+hk(x))%1000003 }
	return h }
fn hh(m: {str: Kid}) -> int { var h = len(m)
	for k in keys(m) { h = (h*31+hs(k)+hk(m[k]))%1000003 }
	return h }
fn hx(b: Box) -> int = (hc(b.m)+hs(b.tag)*3+hb(b.tags)*5+ha(b.xs)*7+hf(b.kids)*11)%1000003
fn ho(o: Box?) -> int { if let b = o { return hx(b) }
	return 1 }
fn hr(a: [[str]]) -> int { var h = len(a)
	for x in a { h = (h*31+hb(x))%1000003 }
	return h }
fn hw(m: {str: [str]}) -> int { var h = len(m)
	for k in keys(m) { h = (h*31+hs(k)+hb(m[k]))%1000003 }
	return h }
fn all(g: G) -> int = (ha(g.a)+hb(g.b)*3+hc(g.c)*5+hd(g.d)*7+he(g.e)*11+hf(g.f)*13+hh(g.h)*17+hx(g.k)*19+hs(g.t)*23+ho(g.o)*29+hr(g.r)*31+hw(g.w)*37+hb(g.hist)*41)%1000003
fn ma(r: int) -> [int] = map(range(0, r%9+3), k => k*r)
fn mb(r: int) -> [str] = map(range(0, r%7+3), k => $"b{r}.{k}")
fn mc(r: int) -> {str: int} { let o: {str: int} = {}
	for k in 0..r%8+3 { o[$"k{k}"+str(r%3)] = k+r }
	return o }
fn md(r: int) -> {int: str} { let o: {int: str} = {}
	for k in 0..r%8+3 { o[k] = $"d{r}.{k}" }
	return o }
fn me(r: int) -> {u64: int} { let o: {u64: int} = {}
	for k in 0..r%8+3 { o[u64(k)] = k*r }
	return o }
fn mk(r: int) -> Kid = Kid { name: $"kid {r}", xs: ma(r) }
fn mf(r: int) -> [Kid] = map(range(0, r%4+2), k => mk(k+r))
fn mh(r: int) -> {str: Kid} { let o: {str: Kid} = {}
	for k in 0..r%6+3 { o[$"k{k}"] = mk(k+r) }
	return o }
fn mx(r: int) -> Box = Box { m: mc(r), tag: $"tag {r}", tags: mb(r+1), xs: ma(r+2), kids: mf(r) }
fn mr(r: int) -> [[str]] = map(range(0, r%4+2), k => mb(k+r))
fn mw(r: int) -> {str: [str]} { let o: {str: [str]} = {}
	for k in 0..r%6+3 { o[$"k{k}"] = mb(k+r) }
	return o }
fn start() -> G = G { a: ma(1), b: mb(1), c: mc(1), d: md(1), e: me(1), f: mf(1), h: mh(1), k: mx(1), t: "", o: none, r: mr(1), w: mw(1), hist: [] }
"""
# type: maker, hash, field of G
T = {'[int]': ('ma', 'ha', 'a'), '[str]': ('mb', 'hb', 'b'), '{str: int}': ('mc', 'hc', 'c'), '{int: str}': ('md', 'hd', 'd'), '{u64: int}': ('me', 'he', 'e'),
     '[Kid]': ('mf', 'hf', 'f'), '{str: Kid}': ('mh', 'hh', 'h'), 'Box': ('mx', 'hx', 'k'), '[[str]]': ('mr', 'hr', 'r'), '{str: [str]}': ('mw', 'hw', 'w')}
ITEM = {'[int]': 'R', '[str]': '$"i{R}"', '{str: int}': 'R', '{int: str}': '$"v{R}"', '{u64: int}': 'R', '[Kid]': 'mk(R)', '{str: Kid}': 'mk(R)', '[[str]]': 'mb(R)', '{str: [str]}': 'mb(R)'}
HI = {'int': 'X', 'str': 'hs(X)', 'Kid': 'hk(X)', '[str]': 'hb(X)'}


class P:
    def __init__(s, seed):
        s.r = random.Random(seed); s.n = 0; s.makers = []

    def v(s):
        s.n += 1
        return f'v{s.n}'

    def key(s, t):
        k = s.r.randrange(9)
        return {'{s': s.r.choice([f'"k{k}"', f'$"k{{R%5}}"', f'"k{k}"+str(R%3)']), '{i': str(k), '{u': f'u64({k})'}[t[:2]].replace('R', s.R())

    def R(s):
        return s.r.choice(['i', 'i+1', f'i*{s.r.randrange(2, 5)}', str(s.r.randrange(9))])

    def make(s, t):
        c = [f'{T[t][0]}({s.R()})'] * 4 + [f'copy(g.{T[t][2]})' if t in ('[int]', '[str]', '{str: int}', '{int: str}', '{u64: int}') else f'{T[t][0]}(i)']
        c += [f'{m}(g, {s.R()})' for m, u in s.makers if u == t] * 2
        if t == '[str]': c += ['["a", $"n{i}", str(i)]', 'split(g.k.tag+",x,"+str(i), ",")', 'keys(g.c)']
        if t == '[int]': c += ['[i, 1, 2]', 'array(5, i)']
        return s.r.choice(c)

    def item(s, t):
        return ITEM[t].replace('R', s.R())

    def parts(s, v, t):
        """a place in the value v and its type"""
        if t == 'Box':
            f, u = s.r.choice([('m', '{str: int}'), ('tags', '[str]'), ('xs', '[int]'), ('kids', '[Kid]')])
            return f'{v}.{f}', u
        return v, t

    def op(s, v, t, held):
        """a change of v"""
        p, u = s.parts(v, t)
        arr = u[0] == '['
        it = {'[int]': 'int', '[str]': 'str', '{str: int}': 'int', '{int: str}': 'str', '{u64: int}': 'int', '[Kid]': 'Kid', '{str: Kid}': 'Kid', '[[str]]': '[str]', '{str: [str]}': '[str]'}[u]
        x = s.r.random()
        if x < .62:
            if arr:
                w, c = s.r.choice([(f'pop({p})', f'len({p}) > 0'), (f'remove({p}, {s.r.randrange(2)})', f'len({p}) > 1'), (f'pop({p})', f'len({p}) > 0')])
            else:
                k = s.key(u)
                w, c = f'remove({p}, {k})', f'has({p}, {k})'
                return f'if {c} {{ {w} }}'
            y = s.r.random()
            if y < .4: return f'if {c} {{ {w} }}'
            if y < .5: return f'while len({p}) > {s.r.randrange(1, 4)} {{ pop({p}) }}'
            if y < .7: return f'if {c} {{ h = (h+{HI[it].replace("X", w)})%1000003 }}'
            z = s.v()
            use = f'h = (h+{HI[it].replace("X", z)})%1000003'
            if it == 'str':
                use = s.r.choice([use, f'g.t = {z}', f'push(g.hist, {z})', f'g.c[{z}] = i', f'g.d[1] = {z}', f'{v}k = {z}' if v in held else use, f'push(g.b, {z})\n{use}'])
            elif it == 'Kid':
                use = s.r.choice([use, f'push(g.f, {z})', f'g.h["k1"] = {z}', f'push({p}, {z})'])
            elif it == '[str]':
                use = s.r.choice([use, f'g.b = {z}', f'push(g.r, {z})', f'pop({z})\npush({p}, {z})'])
            else:
                use = s.r.choice([use, f'g.a[0] = {z}' if s.r.random() < .3 else use])
            return f'if {c} {{\nlet {z} = {w}\n{use}\n}}'
        if arr:
            return s.r.choice([f'push({p}, {s.item(u)})', f'insert({p}, 0, {s.item(u)})', f'if len({p}) > 1 {{ {p}[1] = {s.item(u)} }}', f'reverse({p})' if s.r.random() < .5 else f'push({p}, {s.item(u)})'])
        return f'{p}[{s.key(u)}] = {s.item(u)}'

    def body(s, deep=0):
        out, names = [], []
        for _ in range(s.r.randrange(1, 4)):
            t = s.r.choice(list(T))
            v = s.v()
            e = s.make(t)
            out.append(f'let {v} = {e}')
            held = set()
            if s.r.random() < .35:
                held.add(v)
                out.append(f'var {v}k = ""')
            for _ in range(s.r.randrange(1, 5)):
                o = s.op(v, t, held)
                x = s.r.random()
                if x < .15: o = f'if i%{s.r.randrange(2, 4)} == 0 {{\n{o}\n}}'
                elif x < .3: o = f'for j in 0..{s.r.randrange(2, 4)} {{\n{o}\n}}'
                out.append(o)
            F = T[t][2]
            st = [f'g.{F} = {v}'] * 5
            if t == 'Box': st += [f'g.o = {v}'] * 2
            if t == '[str]': st += [f'g.k.tags = {v}', f'push(g.r, {v})', f'g.w["k1"] = {v}', f'g.r[0] = {v}']
            if t == '[int]': st += [f'g.k.xs = {v}', f'if len(g.f) > 0 {{ g.f[0].xs = {v} }}']
            if t == '{str: int}': st += [f'g.k.m = {v}']
            if t == '[Kid]': st += [f'g.k.kids = {v}']
            w = s.r.choice(st)
            if s.r.random() < .15: w = f'if i%2 == 0 {{ {w} }}'
            out.append(w)
            if held: out.append(f'h = (h+hs({v}k))%1000003')
            if s.r.random() < .3: out.append(f'h = (h+{T[t][1]}({v}))%1000003')
            if s.r.random() < .3: out.append(s.op(v, t, set()))
            if s.r.random() < .4: out.append(s.r.choice(['h = (h+all(g))%1000003', 'g.t = ""', f'g.{F} = {T[t][0]}(i)', 'if len(g.hist) > 5 { remove(g.hist, 0) }', 'while len(g.r) > 4 { remove(g.r, 0) }', 'while len(g.f) > 5 { pop(g.f) }']))
        return '\n'.join(out)

    def prog(s, n):
        o = HEAD
        for j in range(s.r.randrange(0, 3)):
            t = s.r.choice(list(T))
            ops = '\n'.join(s.op('m', t, set()) for _ in range(s.r.randrange(1, 4)))
            o += f'fn w{j}(g: G, i: int) -> {t} {{\nvar h = 0\nlet m = {s.make(t)}\n{ops}\ng.a = [h]\nreturn m\n}}\n'
            s.makers.append((f'w{j}', t))
        steps = s.r.randrange(0, 3)
        for j in range(steps):
            o += f'fn s{j}(g: G, i: int) -> int {{\nvar h = 0\n{s.body()}\nreturn h\n}}\n'
        for j in range(3):
            b = s.body()
            for q in range(steps):
                if s.r.random() < .6: b += f'\nh = (h+s{q}(g, i))%1000003'
            o += f'fn t{j}(n: int) -> int {{\nlet g = start()\nvar h = 0\nfor i in 0..n {{\n{b}\nh = (h*7+all(g))%1000003\n}}\nreturn (h+all(g))%1000003\n}}\n'
        return o + 'fn main() {\n' + ''.join(f'print(t{j}({n}))\n' for j in range(3)) + '}\n'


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
