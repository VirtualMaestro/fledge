#!/usr/bin/env python3
"""parallel_map_fuzz.py DIR FROM TO: random programs in which `map`, `filter`, `any`, `sort_by` make rows, texts and arrays, and loops store,
replace, share, delete and return them. For all_parallel.py."""
import random, sys, os
D, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(D, exist_ok=True)
HEAD = '''struct Row { id: int, name: str, cells: [int], next: Row? }

struct State { rows: [Row], best: Row?, names: [str], table: {int: [int]}, grid: [[int]], word: str, all: [[Row]] }

fn make(i: int) -> Row {
	return Row { id: i, name: $"row {i}", cells: [i, i+1, i*2], next: none }
}

fn plus(a: [int], x: int) -> [int] {
	let b = map(a, y => y)
	push(b, x)
	return b
}

fn sorted_(l: [Row], f: fn(Row) -> str) -> [Row] {
	let b = map(l, x => x)
	sort_by(b, x => f(x))
	return b
}

fn digest(s: State) -> long {
	var h: long = len(s.rows)
	for r in s.rows {
		h = (h*31+r.id+len(r.name)+sum(r.cells))%1000003
		if let n = r.next { h = (h*31+n.id+len(n.name)+sum(n.cells))%1000003 }
	}
	if let b = s.best { h = (h*31+b.id+len(b.name)+sum(b.cells))%1000003 }
	for n in s.names { h = (h*31+len(n)+int(n[len(n)-1]))%1000003 }
	for k in keys(s.table) { h = (h*31+k+sum(s.table[k]))%1000003 }
	for g in s.grid { h = (h*31+sum(g))%1000003 }
	for a in s.all { h = (h*31+len(a)+(len(a)>0 ? sum(a[0].cells)+len(a[0].name) : 0))%1000003 }
	return (h*31+len(s.word))%1000003
}
'''
def rows(r, v, dep=2):
    n = r.choice([1, 3, 8, 20, 70])
    c = [f'map(range(0, {n}), k => make(k+{v}))', f'map(range(0, {n}), k => Row {{ id: k, name: $"n{{k*{v}}}", cells: array(k%5, {v}), next: none }})',
         f'map(range(0, {n}), k => Row {{ id: k, name: "same", cells: map(range(0, 3), q => q+k), next: make({v}+k) }})',
         f'map(s.names, w => Row {{ id: len(w), name: upper(w), cells: [len(w)], next: none }})', f'map(s.rows, x => Row {{ id: x.id+1, name: x.name, cells: x.cells, next: none }})',
         f'map(s.grid, g => Row {{ id: len(g), name: $"g{{len(g)}}", cells: g, next: none }})', 's.rows']
    if dep: c += [f'filter({rows(r, v, dep-1)}, x => x.id%{r.randint(2, 4)}!=0)', f'sorted_({rows(r, v, dep-1)}, x => $"{{x.id%{r.randint(3, 9)}}}{{x.name}}")', f'pass({rows(r, v, dep-1)}, {v})', f'map({rows(r, v, dep-1)}, x => x.id%2==0 ? x : make(x.id))']
    return r.choice(c)
def texts(r, v):
    n = r.choice([1, 5, 30]); return r.choice([f'map(range(0, {n}), k => $"text {{k}} {{{v}}}")', f'map(s.rows, x => x.name+"!")', f'map(filter(s.rows, x => x.id%2==0), x => lower(x.name))', f'filter(map(range(0, {n}), k => $"{{k*{v}}}y"), w => len(w)>2)', 'map(s.names, w => slice(w, 0, min(len(w), 9))+"x")'])
def grid(r, v):
    n = r.choice([1, 4, 25]); return r.choice([f'map(range(0, {n}), k => [k, {v}, k*k])', f'map(range(0, {n}), k => map(range(0, k%7), q => q*{v}))', 'map(s.rows, x => x.cells)', f'map(s.grid, g => plus(g, {v}))', f'map(range(0, {n}), k => array({r.choice([3, 300, 3000])}, k))'])
def stmt(r, d, u):
    t = '\t'*d; v = r.choice(['i', 'i+1', str(r.randint(1, 9))]); k = r.randrange(24); q = f'{u[0]}'; u[0] += 1; o = []
    if k < 3: o = [f's.rows = {rows(r, v)}']
    elif k == 3: o = [f's.names = {texts(r, v)}', 'if len(s.names)>60 { s.names = ["q"] }']
    elif k == 4: o = [f's.grid = {grid(r, v)}', 'if len(s.grid)>60||any(s.grid, g => len(g)>4000) { s.grid = [] }']
    elif k == 5: o = [f'let l{q} = {rows(r, v)}', f'if len(l{q})>0 {{ s.best = l{q}[{r.choice(["0", f"len(l{q})-1", f"i%len(l{q})"])}] }}']
    elif k == 6: o = [f'let g{q} = {grid(r, v)}', f'for j in 0..len(g{q}) {{ s.table[j%{r.randint(1, 9)}] = g{q}[j] }}']
    elif k == 7: o = [f'for x in {rows(r, v)} {{', f'\tif x.id%{r.randint(2, 6)}==0 {{ push(s.rows, x) }}', '}', 'if len(s.rows)>100 { s.rows = [] }']
    elif k == 8: o = [f'let l{q} = {rows(r, v)}', f'for x in s.rows {{', f'\tif len(l{q})>0 {{ x.next = l{q}[x.id%len(l{q})] }}', '}']
    elif k == 9: o = [f'let l{q} = {texts(r, v)}', f'if len(l{q})>0 {{ s.word = l{q}[i%len(l{q})] }}']
    elif k == 10: o = [f'if any({texts(r, v)}, w => upper(w)=="{r.choice(["TEXT 1 1", "5Y", "NO"])}") {{ s.word += "f" }}', 'if len(s.word)>200 { s.word = "" }']
    elif k == 11: o = [f'push(s.all, {rows(r, v)})', f'if len(s.all)>{r.randint(1, 4)} {{ remove(s.all, 0) }}']
    elif k == 12: o = [f'h += sum(map({rows(r, v)}, x => len(x.name)+len(x.cells)))%1000']
    elif k == 13: o = [f'for x in s.rows {{ x.cells = map(x.cells, c => c+{r.randint(1, 3)}) }}']
    elif k == 14: o = [f'for x in s.rows {{ x.name = $"{{x.id}}:{{i}}" }}']
    elif k == 15: o = [f's = State {{ rows: {rows(r, v)}, best: s.best, names: s.names, table: {{}}, grid: {grid(r, v)}, word: "w", all: [] }}']
    elif k == 16: o = [f'let t{q} = fill(s, {v})', f'h += len(t{q})', f'if len(t{q})>2 {{ s.best = t{q}[1] }}']
    elif k == 17: o = [f'let a{q} = {rows(r, v)}', f'let b{q} = map(a{q}, x => Row {{ id: x.id, name: x.name+"b", cells: x.cells, next: x }})', f's.rows = b{q}']
    elif k == 18: o = [f'if let y = first({rows(r, v)}, {r.randint(0, 5)}) {{ s.best = y }}']
    elif k == 19 and d < 4: o = [f'for j{q} in 0..{r.randint(1, 3)} {{']+sum([[ '\t'+x for x in stmt(r, 0, u)] for _ in range(r.randint(1, 3))], [])+['}']
    elif k == 20 and d < 4: o = [f'if (i+{r.randint(0, 3)})%{r.randint(2, 4)}==0 {{']+sum([['\t'+x for x in stmt(r, 0, u)] for _ in range(r.randint(1, 3))], [])+['}']
    elif k == 21: o = [f'var m{q} = {rows(r, v)}', f'for j{q} in 0..3 {{ m{q} = map(m{q}, x => Row {{ id: x.id+j{q}, name: x.name, cells: plus(x.cells, 1), next: none }}) }}', f's.rows = m{q}']
    elif k == 22: o = [f'let c{q} = {grid(r, v)}', f'for g in c{q} {{ push(g, i) }}', f's.grid = filter(c{q}, g => len(g)<200)']
    else: o = [f'h += digest(State {{ rows: {rows(r, v)}, best: none, names: {texts(r, v)}, table: {{}}, grid: {grid(r, v)}, word: "", all: [] }})']
    return [t+x for x in o]
for seed in range(A, B):
    r = random.Random(seed); u = [0]; b = lambda n: '\n'.join(sum([stmt(r, 0, u) for _ in range(n)], []))
    ind = lambda t, k: '\n'.join('\t'*k+x for x in t.split('\n'))
    src = HEAD+f'''
fn pass(l: [Row], v: int) -> [Row] {{
	if v%{r.randint(2, 4)}==0 {{ return l }}
	return map(l, x => Row {{ id: x.id+v, name: x.name, cells: x.cells, next: x }})
}}

fn first(l: [Row], n: int) -> Row? {{
	for x in l {{
		if x.id>=n {{ return x }}
	}}
	return none
}}

fn fill(s: State, i: int) -> [Row] {{
	let out = {rows(r, 'i')}
	if len(out)>3 {{ s.best = out[len(out)-1] }}
	return out
}}

fn step(s0: State, i: int) -> State {{
	var s = s0
	var h: long = 0
{ind(b(r.randint(1, 3)), 1)}
	if h%7==1 {{ s.word = "h" }}
	return s
}}

fn main() {{
	var s = State {{ rows: map(range(0, 9), k => make(k)), best: none, names: ["a", "bc"], table: {{}}, grid: [[1, 2]], word: "w", all: [] }}
	var h: long = 0
	for i in 0..40 {{
{ind(b(r.randint(1, 5)), 2)}
		{'s = step(s, i)' if r.random() < .6 else 'h += len(step(s, i).rows)'}
		if len(s.rows)>200 {{ s.rows = [] }}
		h = (h*7+digest(s))%1000003
		print(h)
	}}
}}
'''
    open(f'{D}/p{seed}.fdg', 'w').write(src)
