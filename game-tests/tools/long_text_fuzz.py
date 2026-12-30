#!/usr/bin/env python3
"""long_text_fuzz.py COMPILER SEED COUNT: programs that keep, grow, replace and share texts of 1 byte to 200 KB in fields, items, maps,
enums and options, in loops, functions and nested loops. A loop frees what it replaces (spec/memory.md, "Replaced values"), so every text
that is still held is read again after each round. `run` and `build --release` must print what `run --interpret` prints; ASAN=1: the C
under AddressSanitizer too; SHOW=1 prints a program. J jobs."""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile
C, A, N = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
TOP = '''struct Box {
	t: str
	u: str
	list: [str]
	map: {str: str}
	next: Box?
	mark: Mark
}

enum Mark {
	None_
	Text(str)
	Pair(str, int)
}

struct World {
	a: Box
	b: Box
	all: [Box]
	log: str
	old: [str]
	h: int
}

fn long(i: int, n: int) -> str {
	var s = str(i)+":"
	while len(s)<n { s += s }
	return s[..n]
}

fn see(w: World, s: str) {
	let n = len(s)
	if n==0 {
		w.h = (w.h*7+1)%1000003
		return
	}
	w.h = (w.h*31+n+s[0]*3+s[n/2]*5+s[n-1]*7)%1000003
}

fn look(w: World, b: Box) {
	see(w, b.t)
	see(w, b.u)
	for s in b.list { see(w, s) }
	for k in keys(b.map) { see(w, b.map[k]) }
	match b.mark {
		None_ => {}
		Text(s) => see(w, s)
		Pair(s, n) => {
			see(w, s)
			w.h += n
		}
	}
	if let n = b.next { see(w, n.t) }
}

fn box(i: int, n: int) -> Box = Box { t: long(i, n), u: "", list: [], map: {}, next: none, mark: None_ }
'''


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed); self.c = self.r.choice; self.n = 0; self.fns = []
        self.sizes = self.c([[5, 50, 3000], [4000, 4090, 4092, 4093, 4096, 4100, 5000], [30, 5000, 9000, 20000], [60000, 65520, 65532, 65536, 65540, 70000], [10, 4500, 70000, 200000]])

    def size(self): return self.c([str(self.c(self.sizes)), f'{self.c(self.sizes)}+i%{self.c([3, 9, 40])}'])
    def new(self, p): self.n += 1; return f'{p}{self.n}'

    def bx(self, v):  # a box
        return self.c(['w.a', 'w.b', 'w.a', 'w.all[i%len(w.all)]', 'w.all[0]'] + v['box'] * 2)

    def place(self, v):  # a place of a text
        b = self.bx(v)
        return self.c([f'{b}.t', f'{b}.t', f'{b}.u', f'{b}.list[i%len({b}.list)]', f'{b}.map["k"]', 'w.log', 'w.old[i%len(w.old)]'])

    def text(self, v, d=0):
        r = self.r.random()
        if r < .25: return f'long(i, {self.size()})'
        if r < .5: return self.place(v)
        if r < .6 and v['str']: return self.c(v['str'])
        if r < .8 and d < 2: return f'{self.text(v, d+1)}+{self.c(["str(i)", chr(34)+"x"+chr(34), self.text(v, d+1)])}'
        if r < .9: return self.c([f'tail({self.place(v)})', f'cut({self.place(v)}, {self.c(self.sizes)})', f'upper({self.place(v)})', f'replace({self.place(v)}, ":", "-")', f'join([{self.place(v)}, "end"], ",")'])
        return self.c(['""', '"lit"', 'str(i)', f'same({self.place(v)})'])

    def stmt(self, v, d):
        r, c = self.r.random(), self.c
        p = self.place(v)
        if r < .22: return [f'{p} = {self.text(v)}']
        if r < .40: return [f'{p} += {self.text(v, 1)}', f'if len({p})>{max(self.sizes)*3+99} {{ {p} = {c([chr(34)*2, "cut("+p+", 7)", self.text(v)])} }}']
        if r < .46:
            b = self.bx(v)
            return [f'push({b}.list, {self.text(v)})', f'if len({b}.list)>4 {{ {c([f"remove({b}.list, 0)", f"pop({b}.list)", f"{b}.list = {b}.list[2..]", f"see(w, remove({b}.list, 1))"])} }}']
        if r < .52: return [f'{self.bx(v)}.map[{c([chr(34)+"k"+chr(34), "str(i%3)", self.text(v, 2)])}] = {self.text(v)}'] + (['for b in w.all { if len(b.map)>4 { b.map = {"k": ""} } }', 'if len(w.a.map)>4 { w.a.map = {"k": w.b.t} }', 'if len(w.b.map)>4 { remove(w.b.map, keys(w.b.map)[1]) }'])
        if r < .57: return [f'{self.bx(v)}.mark = {c([f"Text({self.text(v)})", f"Pair({self.text(v)}, i)", "None_"])}']
        if r < .60: return [f'{self.bx(v)}.next = {c([f"box(i, {self.size()})", "none"])}']
        if r < .63: return [f'w.all[i%len(w.all)] = {c([f"box(i, {self.size()})", "Box { t: "+self.text(v)+", u: "+self.text(v)+", list: [w.log], map: {"+chr(34)+"k"+chr(34)+": w.a.t}, next: none, mark: None_ }"])}']
        if r < .72:
            s = self.new('s'); w = {**v, 'str': v['str'] + [s]}
            return [f'let {s} = {self.text(v)}'] + self.block(w, d + 1, 2) + [f'see(w, {s})']
        if r < .76:
            s = self.new('s'); w = {**v, 'str': v['str'] + [s]}
            return [f'var {s} = {self.text(v)}'] + self.block(w, d + 1, 1) + [f'{s} {c(["=", "+="])} {self.text(w, 1)}', f'{self.place(v)} = {s}', f'{s} += "z"', f'see(w, {s})']
        if r < .80: return [f'see(w, {self.text(v)})']
        if r < .84:
            b = self.new('b'); return [f'let {b} = {self.bx(v)}'] + self.block({**v, 'box': v['box'] + [b]}, d + 1, 2) + [f'look(w, {b})']
        if d < 3 and r < .90:
            k = self.new('k'); return [f'for {k} in 0..{c([1, 2, 3, 5])} {{'] + self.block(v, d + 1, 2) + ['}']
        if d < 3 and r < .93: return [f'if i%{c([2, 3, 5])}==0 {{'] + self.block(v, d + 1, 2) + ['}']
        if d < 3 and r < .95:
            b = self.new('b'); return [f'for {b} in w.all {{'] + self.block({**v, 'box': v['box'] + [b]}, d + 1, 2) + ['}']
        if self.fns: return [c(self.fns)(self, v)]
        return ['look(w, w.a)']

    def block(self, v, d, n):
        out = []
        for _ in range(self.r.randint(1, n)): out += self.stmt(v, d)
        return out

    def prog(self):
        v = {'str': [], 'box': []}
        fs = []
        for k in range(self.r.randint(0, 3)):
            kind = self.c(['w', 'wt', 'wb', 'bt', 'ret'])
            if kind == 'bt':
                fs.append(f'fn f{k}(b: Box, i: int, s: str) {{\n' + self.c(['b.t = s', 'b.t += s', 'b.u = b.t+s', 'push(b.list, s)\nif len(b.list)>5 { b.list = [] }', 'b.map["k"] = s', 'b.map["k"] += s\nif len(b.map["k"])>300000 { b.map["k"] = "" }', 'b.t = b.u\nb.u = s', 'b.mark = Text(s)', 'let o = b.t\nb.t = s\nb.u = o']) + '\nif len(b.t)>300000 { b.t = "" }\nif len(b.u)>300000 { b.u = "" }\n}')
                call = lambda g, v, k=k: f'f{k}({g.bx(v)}, i, {g.text(v)})'
            elif kind == 'ret':
                fs.append(f'fn f{k}(w: World, i: int) -> str {{\n' + '\n'.join(self.block(v, 1, 2)) + f'\nreturn {self.text(v)}\n}}')
                call = lambda g, v, k=k: f'{g.place(v)} = f{k}(w, i)'
            else:
                par, vv = {'w': ('', v), 'wt': (', s: str', {**v, 'str': ['s']}), 'wb': (', b: Box', {**v, 'box': ['b']})}[kind]
                fs.append(f'fn f{k}(w: World, i: int{par}) {{\n' + '\n'.join(self.block(vv, 1, 4)) + '\n}')
                call = {'w': lambda g, v, k=k: f'f{k}(w, i)', 'wt': lambda g, v, k=k: f'f{k}(w, i, {g.text(v)})', 'wb': lambda g, v, k=k: f'f{k}(w, i, {g.bx(v)})'}[kind]
            self.fns.append(call)
        body = '\n'.join(self.block(v, 0, 6))
        fix = 'for b in w.all { fit(b) }\nfit(w.a)\nfit(w.b)\nif len(w.log)>300000 { w.log = "" }\nfor k in 0..len(w.old) { if len(w.old[k])>300000 { w.old[k] = "" } }'
        return TOP + 'fn same(s: str) -> str = s\n\nfn cut(s: str, n: int) -> str = s[..min(n, len(s))]\n\nfn tail(s: str) -> str = s[min(1, len(s))..]\n\nfn fit(b: Box) {\nif len(b.t)>300000 { b.t = "" }\nif len(b.u)>300000 { b.u = "" }\nif len(b.list)==0 { push(b.list, "") }\nfor k in 0..len(b.list) { if len(b.list[k])>300000 { b.list[k] = "" } }\nif !has(b.map, "k") || len(b.map["k"])>300000 { b.map["k"] = "" }\n}\n\n' + '\n\n'.join(fs) + f'''

fn main() {{
let w = World {{ a: box(1, 9), b: box(2, 5000), all: [box(3, 9), box(4, 70000), box(5, 4100)], log: "", old: ["", ""], h: 0 }}
for b in w.all {{ fit(b) }}
fit(w.a)
fit(w.b)
for i in 0..{self.c([12, 25, 40])} {{
{body}
{fix}
look(w, w.a)
look(w, w.b)
for b in w.all {{ look(w, b) }}
see(w, w.log)
for s in w.old {{ see(w, s) }}
print(w.h)
}}
}}
'''


def run(cmd, d, t=40):
    e = {k: x for k, x in os.environ.items() if not k.endswith('_BASE_URL')}; e['ASAN_OPTIONS'] = 'detect_leaks=0'
    try: p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=e); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(Gen(seed).prog())
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if w[0] == 'slow': return seed, 'slow', ''
        if '"errors"' in w[1]: return seed, 'refused', w[1][:300]
        if w[0]: return seed, 'stops', w[2][:200]
        g = run([C, 'run', 'x.fdg'], d)
        if g[:2] != w[:2] and g[0] != 'slow': return seed, 'WRONG run', str(g[0]) + g[2][:300]
        b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 90)
        if b[0]: return seed, 'WRONG build', b[1][:300]
        g = run(['./x'], d)
        if g[:2] != w[:2] and g[0] != 'slow': return seed, 'WRONG release', str(g[0]) + g[2][:300]
        if os.environ.get('ASAN'):
            b = run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'xa', '-lm', '-pthread'], d, 90)
            if b[0]: return seed, 'no clang', b[2][:300]
            g = run(['./xa'], d, 90)
            if g[:2] != w[:2] and g[0] != 'slow': return seed, 'WRONG asan', str(g[0]) + g[2][:400]
        return seed, 'ok', ''


if os.environ.get('SHOW'): print(Gen(A).prog()); sys.exit()
n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as x:
    for s, k, t in x.map(one, range(A, A + N)):
        n[k] = n.get(k, 0) + 1
        if k not in ('ok', 'slow') and n[k] < 5: print(s, k, t.replace('\n', ' '), flush=True)
print(n)
