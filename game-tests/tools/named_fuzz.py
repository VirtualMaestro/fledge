#!/usr/bin/env python3
"""named_fuzz.py COMPILER OLD SEED N [asan]: values with several names (let b = [..], let r = Rec { b: b, n: len(b) }, a store of r),
also with changes through an older name after the store. The output of COMPILER in every mode must be that of OLD's interpreter."""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
if __name__ == "__main__": F, O, seed, N = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); ASAN = "asan" in sys.argv
HEAD = '''struct Cell {
	a: int
	name: str
	xs: [int]
}

struct Rec {
	n: int
	tag: str
	xs: [int]
	cell: Cell
	names: [str]
}

enum Slot {
	Empty
	One(Rec)
	Two([Rec], int)
}

struct World {
	k: int
	cur: Rec
	cell: Cell
	recs: [Rec]
	cells: [Cell]
	rows: [[int]]
	slot: Slot
	by: {str: Rec}
}

fn new_rec(n: int) -> Rec {
	return Rec { n: n, tag: "e", xs: [], cell: Cell { a: n, name: "c", xs: [n] }, names: [] }
}

fn show_cell(c: Cell) -> str {
	return str(c.a)+c.name+join(map(c.xs, x => str(x)), ".")
}

fn show(r: Rec) -> str {
	return "("+str(r.n)+r.tag+join(map(r.xs, x => str(x)), ".")+"|"+show_cell(r.cell)+"|"+join(r.names, ".")+")"
}

fn last(w: World) -> str {
	if has(w.by, "a") {
		return show(w.by["a"])
	}
	return ""
}

fn show_all(w: World) -> str {
	let s = match w.slot {
		Empty => "-"
		One(r) => show(r)
		Two(a, n) => join(map(a, r => show(r)), ",")+str(n)
	}
	return show(w.cur)+show_cell(w.cell)+join(map(w.recs, r => show(r)), ";")+join(map(w.cells, c => show_cell(c)), ";")+join(map(w.rows, a => join(map(a, x => str(x)), " ")), "/")+s+last(w)
}
'''
class G:
    def __init__(s, r): s.r = r; s.big = r.random() < .3; s.c = 0; s.out = []
    def nm(s, p): s.c += 1; return f'{p}{s.c}'
    def num(s, V):
        o = ['i', 'w.k', str(s.r.randint(0, 9)), 'len(w.recs)', 'len(w.cur.xs)']
        for n, t, _ in V:
            o += {'xs': [f'len({n})', f'{n}[0]', f'int(sum({n}))', f'{n}[i%len({n})]'], 'names': [f'len({n})', f'len({n}[0])'], 'cell': [f'{n}.a', f'len({n}.xs)', f'{n}.xs[0]', f'len({n}.name)'], 'rec': [f'{n}.n', f'len({n}.xs)', f'{n}.cell.a', f'len({n}.cell.xs)', f'len({n}.names)']}[t]*3
        return s.r.choice(o)
    def text(s, V):
        o = ['str(i)', '"t"', '"u"+str(i)', 'w.cur.tag', 'w.cell.name']
        for n, t, _ in V: o += {'xs': [f'str({n}[0])'], 'names': [f'{n}[0]', f'join({n}, "+")'], 'cell': [f'{n}.name'], 'rec': [f'{n}.tag', f'{n}.cell.name']}[t]*3
        return s.r.choice(o)
    def val(s, t, V, d=0):
        r = s.r; same = [n for n, u, _ in V if u == t]
        if same and r.random() < .6: return r.choice(same)
        part = [n+'.'+{'xs': 'xs', 'cell': 'cell', 'names': 'names'}[t] for n, u, _ in V if u == 'rec' and t != 'rec']+([n+'.xs' for n, u, _ in V if u == 'cell'] if t == 'xs' else [])
        if part and r.random() < .12: return r.choice(part)
        if r.random() < .06: return {'xs': 'w.cur.xs', 'names': 'w.cur.names', 'cell': 'w.cell', 'rec': 'w.cur'}[t]
        if t == 'xs': return r.choice(['array(4, i)', f'array({r.randint(1, 5)}, {s.num(V)})', f'[{s.num(V)}, {s.num(V)}]', f'[{s.num(V)}]', 'array(3, i)', f'range(i, i+{r.randint(1, 40)})', 'copy([1, i])'])
        if t == 'names': return r.choice([f'[{s.text(V)}]', f'[{s.text(V)}, {s.text(V)}]', 'split("a,b"+str(i), ",")'])
        if t == 'cell': return f'Cell {{ a: {s.num(V)}, name: {s.text(V)}, xs: {s.val("xs", V, d+1)} }}'
        if d == 0 and r.random() < .1: return 'new_rec(i)'
        return f'Rec {{ n: {s.num(V)}, tag: {s.text(V)}, xs: {s.val("xs", V, d+1)}, cell: {s.val("cell", V, d+1)}, names: {s.val("names", V, d+1)} }}'
    def store(s, V):
        r = s.r; k = r.randrange(12); v = lambda t: s.val(t, V)
        return ['push(w.recs, %s)' % v('rec') if k < 3 else 'w.cur = %s' % v('rec') if k < 5 else 'w.cell = %s' % v('cell') if k == 5 else 'push(w.cells, %s)' % v('cell') if k == 6 else 'push(w.rows, %s)' % v('xs') if k == 7 else 'w.slot = One(%s)' % v('rec') if k == 8 else 'w.slot = Two([%s], %s)' % (v('rec'), s.num(V)) if k == 9 else 'w.by["a"] = %s' % v('rec') if k == 10 else 'w.cur.xs = %s' % v('xs')][0]
    def change(s, V):
        r = s.r; V = [x for x in V]
        if not V: return None
        n, t, m = r.choice(V); p = {'xs': n, 'cell': n+'.xs', 'rec': n+r.choice(['.xs', '.cell.xs'])}.get(t)
        if t == 'names': return f'push({n}, {s.text([])})'
        return r.choice([f'push({p}, {s.num(V)})', f'{p}[0] = {s.num(V)}'] + ([f'{n}.a = {s.num(V)}', f'{n}.name = {s.text([])}'] if t == 'cell' else [f'{n}.tag = {s.text([])}', f'{n}.xs = [i]'] if t == 'rec' else []))
    def block(s, ind, V, n, ret):
        r = s.r; V = list(V); T = '\t'*ind; o = []
        for _ in range(n):
            x = r.random()
            if x < .45:
                t = r.choice(['xs', 'xs', 'names', 'cell', 'cell', 'rec', 'rec']); v = s.val(t, V); nm = s.nm('v')
                var = r.random() < .3 and t in ('xs',); o.append(f'{T}{"var" if var else "let"} {nm} = {v}'); V.append((nm, t, var))
                if var and r.random() < .6: o += [f'{T}for q in 0..{r.randint(1, 30)} {{', f'{T}\tpush({nm}, q+i)', f'{T}}}']
            elif x < .72:
                q = r.random() < .3; o.append(f'{T}if (i+{r.randint(0, 1)})%2==0 {{\n{T}\t{s.store(V)}\n{T}}}' if q else T+s.store(V))
                c = s.change(V) if r.random() < .35 else None
                if c: o.append(T+c)
            elif x < .82:
                c = s.change(V)
                if c: o.append(T+c)
            elif x < .95 and ind < 4:
                o.append(f'{T}if ({s.num(V)}+i)%{r.randint(2, 3)}==0 {{'); o += s.block(ind+1, V, r.randint(1, 3), ret)
                if r.random() < .4: o.append(f'{T}}} else {{'); o += s.block(ind+1, V, r.randint(1, 2), ret)
                o.append(f'{T}}}')
            elif ret and ind > 1: o.append(f'{T}return {s.val(ret, V)}'); break
        return o or [f'{T}w.k += 1']
    def prog(s):
        r = s.r; fs = []; o = [HEAD]
        for j in range(r.randint(0, 3)):
            ret = r.choice([None, 'rec', 'rec', 'cell', 'xs']); ty = {'rec': ' -> Rec', 'cell': ' -> Cell', 'xs': ' -> [int]', None: ''}[ret]
            b = s.block(1, [], r.randint(2, 6) if s.big else r.randint(1, 3), ret)
            if ret:
                names = [(x.split()[1], None) for x in b if x.startswith('\tlet ') or x.startswith('\tvar ')]
                V = []
                for x in b:
                    if x.startswith(('\tlet ', '\tvar ')):
                        v = x.split(' = ', 1)[1]; t = 'cell' if v.startswith('Cell') else 'rec' if v.startswith(('Rec', 'new_rec')) else None
                        if t: V.append((x.split()[1], t, False))
                b.append(f'\treturn {s.val(ret, V)}')
            o.append(f'fn f{j}(w: World, i: int){ty} {{\n'+'\n'.join(b)+'\n}\n'); fs.append((f'f{j}', ret))
        m = s.block(2, [], r.randint(3, 8) if s.big else r.randint(1, 4), None)
        for f, ret in fs:
            c = f'{f}(w, i)'; at = r.randint(0, len(m)); at = next((q for q in range(at, len(m)+1) if q == len(m) or (m[q].startswith('\t\t') and not m[q].startswith(('\t\t\t', '\t\t}')))), len(m))
            m.insert(at, '\t\t'+{None: c, 'rec': r.choice([f'push(w.recs, {c})', f'w.cur = {c}', f'let g{f} = {c}\n\t\tpush(w.recs, g{f})']), 'cell': r.choice([f'push(w.cells, {c})', f'w.cell = {c}']), 'xs': r.choice([f'push(w.rows, {c})', f'w.cur.xs = {c}'])}[ret])
        o.append('fn main() {\n\tlet w = World { k: 1, cur: new_rec(0), cell: Cell { a: 0, name: "z", xs: [1] }, recs: [], cells: [], rows: [], slot: Empty, by: {} }\n\tvar h = 0\n\tfor i in 0..60 {\n'+'\n'.join(m)+'\n\t\tif len(w.recs)>5 {\n\t\t\tw.recs = []\n\t\t}\n\t\tif len(w.cells)>4 {\n\t\t\tw.cells = w.cells[2..]\n\t\t}\n\t\tif len(w.rows)>6 {\n\t\t\tw.rows = []\n\t\t}\n\t\tif len(w.cur.xs)>200 {\n\t\t\tw.cur.xs = [1]\n\t\t}\n\t\tlet s = show_all(w)\n\t\th = (h*31+len(s))%1000003\n\t\tif i%7==0 {\n\t\t\tprint(s)\n\t\t}\n\t}\n\tprint(h)\n}\n')
        return '\n'.join(o)
def sh(a, d, t=40):
    try: p = subprocess.run(a, cwd=d, capture_output=True, timeout=t, env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'}); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return 99, b'', b''
def one(j):
    s = G(random.Random(seed*1000003+j)).prog()
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg', 'w').write(s); c, want, e = sh([O, 'run', '--interpret', 'x.fdg'], d)
        if c == 99: return j, 'slow', ''
        if c not in (0, 1) or b'"code"' in want+e and c: return j, 'refused', (want+e)[:300].decode()
        for m in (['run'], ['run', '--interpret']):
            c2, o, e = sh([F]+m+['x.fdg'], d)
            if (c2, o) != (c, want): return j, 'WRONG '+' '.join(m), f'{c} {c2} {e[-200:]}'
        if ASAN:
            for g in (O, F):
                if sh([g, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x%d.c' % (g == F)], d, 90)[0]: return j, 'WRONG build', ''
            if open(d+'/x0.c').read() == open(d+'/x1.c').read(): return j, 'same C', ''
            if sh('clang -O0 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -fwrapv -w x1.c -o a -lm -pthread -ldl'.split(), d, 90)[0]: return j, 'WRONG clang', ''
            c3, o, e = sh(['./a'], d)
            if (c3, o) != (c, want): return j, 'WRONG asan', f'{c3} {e[-300:]}'
    return j, 'ok' if c == 0 else 'ok, stops', ''
if __name__ == '__main__':
    cnt = {}; seen = {}
    with ThreadPoolExecutor(3) as ex:
        for j, k, t in ex.map(one, range(N)):
            cnt[k] = cnt.get(k, 0)+1
            if t and cnt[k] <= 3: print(j, k, t, flush=True)
    print(cnt)
