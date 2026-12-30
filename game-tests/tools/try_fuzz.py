#!/usr/bin/env python3
"""try_fuzz.py COMPILER FROM TO: programs where a call that can fail stands in every kind of place (a stream of a `for`, bounds, arguments, fields, keys,
a `match`, a lock, a chain), inside loops, streams and locks, and fails at the k-th call for every k. All modes must agree, nothing may
crash, and every stream that a loop made must be stopped once. ASAN=1 adds a build with AddressSanitizer. SHOW=1 prints the program."""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}; E['ASAN_OPTIONS'] = 'detect_leaks=0'
TOP = '''struct Log { t: str, n: int, at: int, open: int, h: long }

struct P { a: int, s: str, xs: [int] }

struct Pair { a: int, s: str }

struct Q { w: Log, i: int, end: int, on: bool }

struct Text { w: Log, i: int, s: str }

fn next(q: Q) -> int? {
	if q.i>=q.end { return none }
	q.i += 1
	return q.i
}

fn stop(q: Q) {
	if !q.on { print("STOPPED TWICE") }
	q.on = false
	q.w.open -= 1
	q.w.t += "."
}

fn text_next(q: Text) -> str? {
	if q.i>=len(q.s) { return none }
	q.i += 1
	return q.s[..q.i]
}

fn text_stop(q: Text) {
	q.w.open -= 1
	q.w.t += ":"
}

fn hit(w: Log) -> bool {
	w.n += 1
	return w.n==w.at
}

fn num(w: Log, x: int) -> int! {
	if hit(w) { fail("num "+str(x)) }
	return x
}

fn txt(w: Log, x: int) -> str! {
	if hit(w) { fail("txt "+str(x)) }
	return "t"+str(x)
}

fn arr(w: Log, n: int) -> [int]! {
	if hit(w) { fail("arr "+str(n)) }
	return array(n, n)
}

fn new(w: Log, x: int) -> P! {
	if hit(w) { fail("new "+str(x)) }
	return P { a: x, s: "p"+str(x), xs: [x, x+1] }
}

fn count(w: Log, n: int) -> Q! {
	if hit(w) { fail("count "+str(n)) }
	w.open += 1
	return Q { w: w, i: 0, end: n, on: true }
}

fn texts(w: Log, s: str) -> Text! {
	if hit(w) { fail("texts "+s) }
	w.open += 1
	return Text { w: w, i: 0, s: s }
}

fn may(w: Log, x: int) -> int? = hit(w) ? none : x

fn first(w: Log, x: int) -> int? {
	let a = may(w, x)?
	return a+(may(w, x+1)?)
}

fn pair(w: Log, x: int) -> Pair! {
	return Pair { a: num(w, x)?, s: txt(w, x)? }
}

fn see(w: Log, x: int) { w.h = (w.h*31+x)%1000003 }

fn add(a, b: int) -> int = (a*7+b)%1009
'''


class Gen:
    def __init__(self, seed): self.r = random.Random(seed); self.c = self.r.choice; self.n = 0; self.fns = []
    def new(self, p): self.n += 1; return f'{p}{self.n}'

    def num(self, v, d=0):
        c, n = self.c, lambda: self.num(v, d + 1)
        o = [lambda: f'num(w, {c(v)})?', lambda: f'num(w, {self.r.randint(0, 9)})?', lambda: str(self.r.randint(0, 9)), lambda: c(v)]
        if d < 2: o += [lambda: f'add({n()}, {n()})', lambda: f'num(w, {n()})?', lambda: f'len({self.txt(v, d + 1)})', lambda: f'(arr(w, 3)?)[{n()}%3]', lambda: f'new(w, {n()})?.a', lambda: f'new(w, {c(v)})?.xs[1]',
            lambda: f'(num(w, {c(v)}) ?? {n()})', lambda: f'(may(w, {c(v)}) ?? {n()})', lambda: f'(w.n%2==0 ? {n()} : {n()})', lambda: f'int(sum(arr(w, 4)?))', lambda: f'(P {{ a: {n()}, s: {self.txt(v, d + 1)}, xs: [{n()}] }}).a',
            lambda: f'len([{n()}, {n()}])', lambda: f'int(sum(map(arr(w, 3)?, x => x+{c(v)})))', lambda: f'len({{{self.txt(v, d + 1)}: {n()}}})', lambda: f'({n()}+{n()})%1009', lambda: f'int(sum(map(count(w, {n()}%4)?, x => x)))', lambda: f'len(map(count(w, {n()}%4)?, x => x+{c(v)}))', lambda: f'int(sum(map(filter(count(w, 5)?, x => x%2=={c(v)}%2), x => x*2)))',
            lambda: f'(any(count(w, 4)?, x => x=={c(v)}%5) ? {n()} : 1)', lambda: f'len($"<{{num(w, {c(v)})?}} {{{c(v)}}}>")', lambda: f'len(copy(arr(w, 2)?)[{n()}%2..])', lambda: f'(first(w, {n()}) ?? 5)', lambda: f'max({n()}, {n()})', lambda: f'pair(w, {c(v)})?.a', lambda: f'int(({n()}>3&&{n()}>2) ? 1 : 0)'] + [lambda f=f: f'{f}(w, {c(v)})?' for f in self.fns]
        return c(o)()
    def txt(self, v, d=0):
        c = self.c; o = [lambda: f'txt(w, {c(v)})?', lambda: f'str({self.num(v, d + 1)})', lambda: '"x"']
        if d < 2: o += [lambda: f'({self.txt(v, d + 1)}+{self.txt(v, d + 1)})', lambda: f'new(w, {c(v)})?.s', lambda: f'$"a{{{c(v)}}}"', lambda: f'(txt(w, {c(v)}) ?? {self.txt(v, d + 1)})', lambda: f'upper({self.txt(v, d + 1)})']
        return c(o)()

    def body(self, v, d, n, loop): return [x for _ in range(self.r.randint(1, n)) for x in self.stmt(list(v), d, loop)]
    def stmt(self, v, d, loop):
        r, c = self.r.random(), self.c
        if d < 4:
            if r < .22:
                k = self.new('q'); return [f'for {k} in count(w, {self.num(v)}%4)? {{'] + self.body(v + [k], d + 1, 3, True) + ['}']
            if r < .28:
                k = self.new('s'); return [f'for {k} in texts(w, {self.txt(v)})? {{', f'see(w, len({k}))'] + self.body(v, d + 1, 2, True) + ['}']
            if r < .36:
                k = self.new('i'); return [f'for {k} in {self.num(v)}%2..{self.num(v)}%4 {{'] + self.body(v + [k], d + 1, 3, True) + ['}']
            if r < .42:
                k = self.new('e'); return [f'for {k} in arr(w, 2)? {{'] + self.body(v + [k], d + 1, 3, True) + ['}']
            if r < .48:
                k = self.new('l'); return [f'lock m as {k} {{', f'{k}.a = {self.num(v)}'] + self.body([x for x in v] + [f'{k}.a'], 4, 2, loop) + ['}']
            if r < .56: return [f'if {self.num(v)}>{self.num(v)} {{'] + self.body(v, d + 1, 2, loop) + ['} else {'] + self.body(v, d + 1, 2, loop) + ['}']
            if r < .61:
                k = self.new('g'); return [f'if let {k} = num(w, {c(v)}) {{'] + self.body(v + [k], d + 1, 2, loop) + ['} else e {', 'see(w, len(e))', '}']
            if r < .66: return [f'match {self.num(v)}%3 {{', '0 => {'] + self.body(v, d + 1, 2, loop) + ['}', '1 => {'] + self.body(v, d + 1, 1, loop) + ['}', '_ => {}', '}']
        if r < .72 and loop: return [f'if {self.num(v)}%5==0 {{ {c(["break", "continue", "return 1", "return " + self.num(v), "fail(" + self.txt(v) + ")"])} }}']
        if r < .76: return [f'if {self.num(v)}%7==0 {{ {c(["return 2", "return " + self.num(v), "fail(" + self.txt(v) + ")"])} }}']
        if r < .82: return [f'w.t += {self.txt(v)}', 'if len(w.t)>200 { w.t = w.t[100..] }']
        if r < .85: return [f'zs[{self.num(v)}%len(zs)] {c(["=", "+=", "-="])} {self.num(v)}%100', 'see(w, zs[0]+zs[2])']
        if r < .87: return [f'ms[{self.txt(v)}] = {self.num(v)}', 'see(w, len(ms))']
        if r < .88: return [f'ms["k"] += {self.num(v)}%100', 'see(w, ms["k"])']
        if r < .90: return [f'push(zs, {self.num(v)}%100)', f'insert(zs, {self.num(v)}%2, {self.num(v)}%100)', 'if len(zs)>9 { zs = zs[3..] }', 'see(w, len(zs))']
        if r < .915:
            k = self.new('d'); return [f'let {k} = pair(w, {self.num(v)})?', f'see(w, {k}.a+len({k}.s))']
        if r < .93 and d < 4:
            k = self.new('n'); return [f'var {k} = {self.num(v)}%3', f'while {k}>0&&{self.num(v)}>=0 {{', f'{k} -= 1'] + self.body(v, d + 1, 2, True) + ['}']
        if r < .945:
            k = self.new('y'); return [f'let {k} = new(w, {self.num(v)})?', f'{k}.xs[{self.num(v)}%2] += {self.num(v)}%50', f'{k}.s += {self.txt(v)}', f'see(w, {k}.xs[0]+len({k}.s))']
        k = self.new('v')
        return [f'let {k} = {self.num(v)}', f'see(w, {k})']

    def prog(self):
        fs = ''
        for i in range(self.r.randint(1, 3)):
            b = '\n'.join(self.body(['x', 'w.n'], 0, 4, False)); fs += f'\nfn f{i}(w: Log, x: int) -> int! {{\nlet m = mutex(P {{ a: 1, s: "", xs: [] }})\nvar zs = [1, 2, 3]\nlet ms: {{str: int}} = {{"k": 1}}\n{b}\nreturn {self.num(["x"])}\n}}\n'; self.fns.append(f'f{i}')
        return TOP + fs + f'''
fn main() {{
	for at in 0..60 {{
		let w = Log {{ t: "", n: 0, at: at, open: 0, h: 1 }}
		match f{len(self.fns) - 1}(w, at%5) {{
			ok(x) => print(at, "ok", x, w.n, w.h, w.t)
			err(e) => print(at, "err", e, w.n, w.h, w.t)
		}}
		if w.open!=0 {{ print("LEFT OPEN", w.open) }}
	}}
}}
'''


def sh(cmd, d, env=E):
    try: p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors='replace', timeout=90, env=env, stdin=subprocess.DEVNULL); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(Gen(seed).prog())
        a = sh([C, 'run', 'x.fdg'], d)
        if a[0] == 'slow': return seed, 'slow', ''
        if '"FDG0' in a[1]: return seed, 'refused', a[1][:400]
        if 'STOPPED TWICE' in a[1] or 'LEFT OPEN' in a[1]: return seed, 'OPEN', [x for x in a[1].split('\n') if x.isupper()][:2]
        if a[0]: return seed, 'STOPS', (a[1][-200:] + a[2][-300:])
        for name, cmd, env in (('bytecode', [C, 'run', '--interpret', 'x.fdg'], E), ('tree', [C, 'run', '--interpret', 'x.fdg'], {**E, 'FLEDGE_TREE': '1'}), ('release', 0, E), ('asan', 1, E)):
            if name == 'asan' and not os.environ.get('ASAN'): continue
            if cmd == 0:
                b = sh([C, 'build', '--release', 'x.fdg', '-o', 'r'], d); cmd = ['./r']
                if b[0]: return seed, 'no build', b[1][:300]
            if cmd == 1:
                sh([C, 'build', '--release', 'x.fdg', '--emit-c', 'x.c', '-o', 'r2'], d); b = sh(['clang', '-O1', '-w', '-fwrapv', '-fsanitize=address', 'x.c', '-o', 'z', '-lm', '-lpthread', '-ldl'], d); cmd = ['./z']
            b = sh(cmd, d, env)
            if b[0] == 'slow': continue
            if b[:2] != a[:2]:
                x, y = a[1].split('\n'), b[1].split('\n'); i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                return seed, 'DIFFERS ' + name, f'{x[i:i + 1]} {y[i:i + 1]} {b[2][:400]}'
        return seed, 'ok', ''


if os.environ.get('SHOW'): print(Gen(A).prog()); sys.exit()
n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as x:
    for s, k, t in x.map(one, range(A, B)):
        n[k] = n.get(k, 0) + 1
        if k not in ('ok', 'slow') and n[k] < 5: print(s, k, str(t).replace('\n', ' '), flush=True)
print(n)
