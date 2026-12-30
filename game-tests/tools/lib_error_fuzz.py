#!/usr/bin/env python3
"""lib_error_fuzz.py COMPILER FROM TO: libraries whose exported function stops with a runtime error at the k-th of many places (loops that
free, maps, texts, arrays, closures, streams, parallel code, tasks, locks, files, calls back into the host and from there into the
library). A C host calls it with every k again and again. The memory must stay flat, and a call without an error must give what it
gave first. ASAN=1: a debug library under AddressSanitizer. FILES=1: also loops over
fs.lines, which stay open after an error in a library call (known). SHOW=1 prints the library."""
import concurrent.futures as cf, os, random, re, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}; E['ASAN_OPTIONS'] = 'detect_leaks=0'
TOP = '''use fs

struct Node {
	id: int
	name: str
	xs: [int]
	kids: [Node]
	next: Node?
}

struct W {
	n: int
	at: int
	big: int
	t: str
	xs: [int]
	ss: [str]
	m: {str: [int]}
	mm: {int: str}
	nodes: [Node]
	top: Node?
	h: long
}

struct Count {
	w: W
	i: int
	end: int
}

fn next(c: Count) -> str? {
	if c.i>=c.end { return none }
	c.i += 1
	trap(c.w)
	return "item "+str(c.i)
}

extern fn host_back(k: int) -> int

fn trap(w: W) {
	w.n += 1
	if w.n==w.at { print_nothing([0][w.at]) }
}

fn print_nothing(i: int) {}

fn trapped(w: W, x: int) -> int {
	trap(w)
	return x
}

fn text(w: W, i: int) -> str {
	trap(w)
	var s = "text "+str(i)
	while len(s)<w.big { s += s }
	return s
}

fn nums(w: W, i: int) -> [int] {
	trap(w)
	return array(w.big, i)
}

fn node(w: W, i: int) -> Node = Node { id: i, name: text(w, i), xs: nums(w, i), kids: [], next: none }

fn see(w: W, x: long) { w.h = (w.h*31+x)%1000003 }

fn plain(xs: [int], i: int, at: int) -> int {
	let t = str(i)+"abc"
	return xs[i==at ? len(xs) : i]+len(t)
}
'''


class Gen:
    def __init__(self, seed): self.r = random.Random(seed); self.c = self.r.choice; self.n = 0; self.fns = []
    def new(self, p): self.n += 1; return f'{p}{self.n}'
    def text(self, i): return self.c([f'text(w, {i})', f'text(w, {i})+w.t', f'w.ss[{i}%len(w.ss)]', f'"a"+str({i})', f'upper(text(w, {i}))', f'join(w.ss, ",")', f'w.t[len(w.t)/2..]'])
    def nums(self, i): return self.c([f'nums(w, {i})', f'map(w.xs, x => x+{i})', f'map(range(0, 9), x => trapped(w, x))', f'filter(nums(w, {i}), x => x>0)', f'copy(w.xs)'])

    def stmt(self, d, i):
        r, c = self.r.random(), self.c
        if r < .14: return [f'w.t = {self.text(i)}']
        if r < .20: return [f'w.t += {self.text(i)}', 'if len(w.t)>100000 { w.t = "" }']
        if r < .26: return [f'w.ss[{i}%len(w.ss)] = {self.text(i)}']
        if r < .34: return [f'w.xs = {self.nums(i)}']
        if r < .40: return [f'w.m["k"+str({i}%3)] = {self.nums(i)}', f'see(w, len(w.m["k"+str({i}%3)]))']
        if r < .44: return [f'w.mm[{i}%5] = {self.text(i)}', 'if len(w.mm)>3 { remove(w.mm, keys(w.mm)[0]) }']
        if r < .50: return [f'push(w.nodes, node(w, {i}))', 'if len(w.nodes)>3 { remove(w.nodes, 0) }']
        if r < .54: return [f'w.top = Node {{ id: {i}, name: {self.text(i)}, xs: [], kids: [], next: w.top }}', 'if let a = w.top { if let b = a.next { b.next = none } }']
        if r < .58:
            k = self.new('q'); return [f'for {k} in Count {{ w: w, i: 0, end: 3 }} {{'.replace('Count {', 'counts(w').replace(' w: w, i: 0, end: 3 }', ')')] + [f'see(w, len({k}))'] + self.block(d + 1, i, 2) + ['}']
        if r < .62: return [f'par(w, {i})']
        if r < .66: return [f'tasks(w, {i})']
        if r < .69:
            k = self.new('mu'); return [f'let {k} = mutex(w.xs)', f'lock {k} as xs {{', 'see(w, len(xs)+trapped(w, 1))', '}']
        if r < .72: return [f'see(w, host_back({i}%4))', 'trap(w)']
        if r < .75: return ['files(w)' if os.environ.get('FILES') else 'trap(w)']
        if r < .78: return [f'sort_by(w.xs, x => trapped(w, -x))', 'see(w, len(w.xs))']
        if d < 3 and r < .92:
            k = self.new('i'); return [f'for {k} in 0..{c([2, 3, 4])} {{'] + self.block(d + 1, k, 3) + ['}']
        if self.fns and r < .97: return [f'{c(self.fns)}(w, {i})']
        return ['trap(w)']

    def block(self, d, i, n):
        out = []
        for _ in range(self.r.randint(1, n)): out += self.stmt(d, i)
        return out

    def prog(self):
        fs = ''
        for k in range(self.r.randint(0, 3)):
            b = '\n'.join(self.block(1, 'i', 4)); fs += f'\nfn f{k}(w: W, i: int) {{\n{b}\n}}\n'; self.fns.append(f'f{k}')
        body = '\n'.join(self.block(0, 'i', 5))
        return TOP + '''
fn counts(w: W) -> Count = Count { w: w, i: 0, end: 3 }

fn par(w: W, i: int) {
	let xs = array(3000, 1)
	let at = w.n+1==w.at ? 1500 : -1
	w.n += 1
	let src = copy(xs)
	parallel for k in 0..len(xs) { xs[k] = plain(src, k, at) }
	see(w, xs[7]+i)
}

fn job(xs: [int], at: int) -> [int] {
	let out: [int] = []
	for k in 0..len(xs) { push(out, plain(xs, k, at)) }
	return out
}

fn tasks(w: W, i: int) {
	w.n += 1
	let xs = array(50, i)
	let a = spawn job(copy(xs), w.n==w.at ? 25 : -1)
	let b = spawn job(copy(xs), -1)
	see(w, len(wait(a))+len(wait(b)))
}

fn files(w: W) {
	if let f = fs.lines("lines.txt") {
		for s in f {
			trap(w)
			see(w, len(s))
		}
	}
}
''' + fs + f'''
@export
fn step(at, big: int) -> long {{
let w = W {{ n: 0, at: at, big: big, t: "", xs: [1], ss: ["", "b"], m: {{}}, mm: {{}}, nodes: [], top: none, h: 7 }}
for i in 0..3 {{
{body}
}}
return w.h*10000+w.n
}}

@export
fn back(k: int) -> int {{
	let xs: [str] = []
	for i in 0..3 {{ push(xs, "back "+str(i)) }}
	return len(xs[k])
}}
'''


HOST = r'''#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "x.h"
#include <malloc.h>
#include <unistd.h>
int host_back(int k);
int host_back(int k) { int r = back(k); return r; }
static long rss(void) { long a = 0, b = 0; FILE *f = fopen("/proc/self/statm", "r"); if (f) { if (fscanf(f, "%ld %ld", &a, &b) != 2) b = 0; fclose(f); } return b * (sysconf(_SC_PAGESIZE) / 1024); }
int main(int argc, char **argv) {
    int rounds = atoi(argv[1]), big = atoi(argv[2]);
    long long first = step(0, big), n = first % 10000, bad = 0;
    long early = 0;
    if (!first) { puts("the call without an error failed"); return 3; }
    if (n > 60) n = 60;
    for (int r = 0; r < rounds; r++) {
        if (r == rounds / 4) { malloc_trim(0); early = rss(); }
        for (int k = 1; k <= n; k++) step(k + (r % 3) * (r % 5), big);
        if (step(0, big) != first) bad++;
    }
    malloc_trim(0);
    printf("%lld wrong, %ld KB more, %lld places\n", bad, rss() - early, n);
    x_thread_end();
    return 0;
}
'''


def sh(cmd, d, t=120):
    try: p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=E, stdin=subprocess.DEVNULL); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return 'slow', '', ''


def one(seed):
    asan = bool(os.environ.get('ASAN'))
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(Gen(seed).prog()); open(d + '/h.c', 'w').write(HOST); open(d + '/lines.txt', 'w').write('a\nbb\nccc\n')
        b = sh([C, 'build', *(['--asan'] if asan else ['--release']), '--lib', 'static', 'x.fdg'], d)
        if b[0]: return seed, 'refused', b[1][:500]
        b = sh(['clang', '-O1', '-w', *(['-fsanitize=address'] if asan else []), 'h.c', 'libx.a', '-lm', '-lpthread', '-ldl', '-o', 'h'], d)
        if b[0]: return seed, 'no cc', b[2][:500]
        out = ''
        for big in ((20, 6000) if not asan else (3000,)):
            g = sh(['./h', '4' if asan else '200' if big > 100 else '400', str(big)], d, 200)
            m = re.search(r'(\d+) wrong, (-?\d+) KB more, (\d+)', g[1])
            err = '\n'.join(l for l in g[2].split('\n') if '"code":"FDG1001"' not in l)
            if g[0] == 'slow': return seed, 'slow', ''
            if g[0] or not m: return seed, 'CRASH', f'{g[0]} {g[1][-200:]} {err[:600]}'
            if int(m[1]): return seed, 'WRONG', g[1]
            if not asan and int(m[2]) > 3000: out += f'big {big}: {m[0]}; '
        return seed, 'GROWS' if out else 'ok', out


if os.environ.get('SHOW'): print(Gen(A).prog()); sys.exit()
n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as x:
    for s, k, t in x.map(one, range(A, B)):
        n[k] = n.get(k, 0) + 1
        if k not in ('ok', 'slow') and n[k] < 6: print(s, k, t.replace('\n', ' '), flush=True)
print(n)
