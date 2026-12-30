#!/usr/bin/env python3
"""large_growth.py COMPILER PEAK [part of a name]: the built-ins on arrays and texts so large that they run on several threads or take other ways:
the peak memory after 5 and after 20 rounds must be the same, with 4 threads and with one, in release, run and interpret. N=items (300000).
SAME=1 compares instead what the modes and 1, 3, 4 and 16 threads print after 7 rounds."""
import os, subprocess, sys, tempfile, concurrent.futures as cf
C, PEAK = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); part = sys.argv[3] if len(sys.argv) > 3 else ''; N = int(os.environ.get('N', '300000'))
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}
HEAD = '''struct Row { id: int, name: str, cells: [int], at: P }

value struct P { x, y: f64 }

enum Kind {
	None_
	Some_(int, str)
	Many([int])
}

struct Data { ints: [int], longs: [long], floats: [f64], words: [str], rows: [Row], places: [P], table: {int: str}, names: {str: int}, text: str, kinds: [Kind] }

fn cost(x: int) -> int {
	var h = x
	for i in 0..5 { h = (h*31+i)%1000003 }
	return h
}

fn name_of(i: int) -> str { return $"name {cost(i)}" }

'''
U = {
 'map text': 'n += len(map(d.ints, x => str(x))[r])', 'map array': 'n += len(map(d.ints, x => [x, r])[r])', 'map struct': 'n += map(d.ints, x => Row { id: x, name: "a", cells: [x], at: P { x: 1.0, y: 2.0 } })[r].id',
 'map enum': 'match map(d.ints, x => x%2==0 ? Kind.Some_(x, str(x)) : Kind.Many([x]))[r] {\n Some_(a, b) => n += len(b)\n Many(a) => n += len(a)\n None_ => {}\n}',
 'map option': 'if let x = map(d.ints, x => x%2==0 ? some_(x) : none)[r] { n += len(x) }', 'map tuple of texts': 'n += len(map(d.words, w => [w, upper(w)])[r][1])', 'map function': 'n += len(map(d.ints, x => name_of(x))[r])',
 'map map': 'n += len(map(d.ints, x => {x: r})[r])', 'map value': 'n += int(map(d.ints, x => P { x: f64(x), y: 1.0 })[r].x)%7', 'filter text': 'n += len(filter(d.words, w => len(upper(w))>7))%7', 'filter map': 'n += len(filter(map(d.words, w => w+"!"), w => len(w)%2==0))%7',
 'map filter': 'n += len(map(filter(d.words, w => len(w)%2==0), w => w+"!"))%7', 'any late': 'n += any(d.words, w => upper(w)=="NO") ? 1 : 2', 'any early': 'n += any(d.words, w => upper(w)==upper(d.words[200000%len(d.words)])) ? 1 : 2', 'all': 'n += all(d.words, w => len(w+"x")>2) ? 1 : 2',
 'count': 'n += count(d.words, w => ends_with(lower(w), "7"))%7', 'sum map': 'n += int(sum(map(d.words, w => len(replace(w, "a", "bb"))))%7)', 'sum floats': 'n += int(sum(map(d.floats, x => sqrt(x)*2.0)))%7', 'sum text floats': 'n += int(sum(map(d.words, w => f64(len(upper(w))))))%7',
 'sort ints': 'let a = copy(d.ints)\nsort(a)\nn += a[r]%7', 'sort texts': 'let a = copy(d.words)\nsort(a)\nn += len(a[r])', 'sort floats': 'let a = copy(d.floats)\nsort(a)\nn += int(a[r])%7', 'sort_by text': 'let a = copy(d.rows)\nsort_by(a, x => x.name)\nn += a[r].id%7',
 'sort_by made text': 'let a = copy(d.rows)\nsort_by(a, x => $"{x.id%100} {x.name}")\nn += a[r].id%7', 'sort_by number': 'let a = copy(d.rows)\nsort_by(a, x => -x.id)\nn += a[r].id%7', 'sort_by float': 'let a = copy(d.places)\nsort_by(a, x => x.x)\nn += int(a[r].x)%7',
 'sort_by function': 'let a = copy(d.ints)\nsort_by(a, x => name_of(x))\nn += a[r]%7', 'sort_by before': 'let a = copy(d.rows)\nsort_by(a, (x, y) => x.name<y.name)\nn += a[r].id%7', 'unique texts': 'n += len(unique(map(d.ints, x => str(x%1000))))', 'unique ints': 'n += len(unique(d.ints))%7',
 'join': 'n += len(join(d.words, ","))%7', 'join map': 'n += len(join(map(d.ints, x => str(x)), ","))%7', 'split': 'n += len(split(d.text, " "))%7', 'split map': 'n += int(sum(map(split(d.text, " "), w => len(w)))%7)', 'split loop': 'for w in split(d.text, " ") { n = (n+len(w))%1000 }',
 'replace': 'n += len(replace(d.text, "a", "bcd"))%7', 'upper': 'n += len(upper(d.text))%7', 'reverse slice': 'let a = d.ints[r..]\nreverse(a)\nn += a[0]%7', 'min max': 'n += (max(d.ints)-min(d.ints))%7', 'keys': 'n += len(keys(d.table))%7', 'copy map': 'n += len(copy(d.names))%7',
 'build map': 'let m: {int: str} = {}\nfor x in d.ints { m[x] = "v" }\nn += len(m)%7', 'build text map': 'let m: {str: int} = {}\nfor w in d.words { m[w+"z"] = r }\nn += len(m)%7', 'remove from map': 'let m = copy(d.table)\nfor k in keys(m) { remove(m, k) }\nn += len(m)', 'group': 'let m: {int: [int]} = {}\nfor x in d.ints {\n if !has(m, x%100) { m[x%100] = [] }\n push(m[x%100], x)\n}\nn += len(m[0])%7',
 'nested map': 'n += len(map(range(0, 300), i => map(range(0, 1000), k => i*k))[r])%7', 'grid of texts': 'n += len(map(range(0, 300), i => map(range(0, 1000), k => $"{i} {k}"))[r][5])', 'json write': 'n += len(json.write(d.rows))%7', 'json read': 'n += len(json.read([Row], d.text2)??[])%7',
 'kept rows': 's.rows = map(d.ints, x => Row { id: x, name: str(x), cells: [x], at: P { x: 1.0, y: 2.0 } })\nn += s.rows[r].id%7', 'kept texts': 's.words = map(d.ints, x => str(x+r))\nn += len(s.words[r])', 'kept filter': 's.words = filter(map(d.words, w => w+"!"), w => len(w)%2==0)\nn += len(s.words)%7',
 'kept grid': 's.grid = map(range(0, 300), i => map(range(0, 1000), k => i*k+r))\nn += s.grid[r][7]%7', 'kept unique': 's.words = unique(map(d.ints, x => str(x%5000)))\nn += len(s.words)%7', 'kept split': 's.words = split(d.text, " ")\nn += len(s.words)%7', 'kept text': 's.text = join(d.words, ";")\nn += len(s.text)%7',
 'parallel for': 'let out = array(1000, "")\nparallel for i in 0..1000 { out[i] = join(map(range(0, 100), k => str(k*i)), ",") }\nn += len(out[r])%7', 'parallel sum': 'var t: long = 0\nparallel for i in 0..1000 { t += len(name_of(i)+upper(d.words[i])) }\nn += int(t)%7',
 'map in parallel': 'let out: [[str]] = array(8, [])\nparallel for i in 0..8 { out[i] = map(d.ints[0..20000], x => str(x+i)) }\nn += len(out[r%8][5])', 'function rows': 'n += len(rows_of(r)[r].name)', 'function texts early': 'n += len(first_of(d.words, r))',
}
TAIL = '''
fn some_(x: int) -> str? { return $"some {x}" }

fn rows_of(r: int) -> [Row] {
	let a = map(range(0, 100000), i => Row { id: i, name: name_of(i), cells: [i, r], at: P { x: 0.0, y: 0.0 } })
	return filter(a, x => x.id%3!=1)
}

fn first_of(words: [str], r: int) -> str {
	let a = map(words, w => w+upper(w))
	for x in a {
		if len(x)>5 { return x }
	}
	return ""
}

struct Kept { rows: [Row], words: [str], grid: [[int]], text: str }
'''
def prog(b):
    b = '\n'.join('\t\t'+l.replace(' ', '\t', 1) if l.startswith(' ') else '\t\t'+l for l in b.split('\n'))
    json_ = 'json' in b
    return ('use json\n\n' if json_ else '')+HEAD.replace('text: str,', 'text: str, text2: str,', 1)+TAIL+f'''
fn main() {{
	let count_ = {N}
	let words = map(range(0, count_), i => $"word {{i*7001%count_}}")
	let rows = map(range(0, count_/10), i => Row {{ id: i, name: words[i], cells: [i, 2], at: P {{ x: 1.5, y: 2.0 }} }})
	let d = Data {{ ints: map(range(0, count_), i => i*7001%count_), longs: [], floats: map(range(0, count_), i => f64(i*7001%count_)*0.5), words: words, rows: rows, places: map(range(0, count_), i => P {{ x: f64(i*31%1009), y: 0.0 }}), table: {{}}, names: {{}}, text: join(words, " "), text2: {'json.write(rows)' if json_ else '""'}, kinds: [] }}
	for i in 0..count_/3 {{
		d.table[i] = words[i]
		d.names[words[i]] = i
	}}
	let s = Kept {{ rows: [], words: [], grid: [], text: "" }}
	var n = 0
	for r in 0..int(args()[0]) {{
{b}
	}}
	print(n)
}}
'''
def one(x):
    name, mode = x
    with tempfile.TemporaryDirectory() as t:
        f = t+'/p.fdg'; open(f, 'w').write(prog(U[name])); out = []
        if mode == 'release':
            r = subprocess.run([C, 'build', '--release', f, '-o', t+'/p'], capture_output=True, text=True, env=E); c = [t+'/p']
        else: r = subprocess.run([C, 'check', f], capture_output=True, text=True, env=E); c = [C, 'run']+([] if mode == 'run' else ['--interpret'])+[f]
        if r.returncode: return name, mode, 'refused', r.stdout[r.stdout.find('"message"'):][:200]
        for th in ('4', '1') if mode == 'release' else ('4',):
            v = []
            for k in ('5', '20'):
                try: q = subprocess.run([PEAK]+c+[k], capture_output=True, text=True, env={**E, 'FLEDGE_THREADS': th}, timeout=120).stdout.split()
                except subprocess.TimeoutExpired: q = []
                v.append(int(q[0]) if q and q[0].isdigit() else 0)
            if 0 in v: out.append(f'{th} threads: stopped {q}')
            elif v[1]-v[0] > 6000: out.append(f'{th} threads: {(v[1]-v[0])//15} KB a round ({v[0]//1024} -> {v[1]//1024} MB)')
        return name, mode, 'grows' if out else 'flat', '; '.join(out)
def same(name):
    with tempfile.TemporaryDirectory() as t:
        f = t+'/p.fdg'; open(f, 'w').write(prog(U[name])); out = {}
        r = subprocess.run([C, 'build', '--release', f, '-o', t+'/p'], capture_output=True, text=True, env=E)
        if r.returncode: return name, 'refused'
        for k, c, th in [(f'release {x}', [t+'/p'], x) for x in ('1', '3', '4', '16')]+[('run', [C, 'run', f], '4'), ('interpret', [C, 'run', '--interpret', f], '4')]:
            q = subprocess.run(c+['7'], capture_output=True, text=True, env={**E, 'FLEDGE_THREADS': th}, timeout=200); out[k] = (q.stdout+q.stderr)[-200:]
        return name, '' if len(set(out.values())) == 1 else str(out)
if __name__ == '__main__' and os.environ.get('SAME'):
    with cf.ThreadPoolExecutor(3) as px:
        b = [x for x in px.map(same, [u for u in U if part in u]) if x[1]]
    for x in b: print(*x)
    print(len(b), 'of', len(U), 'differ'); sys.exit()
if __name__ == '__main__':
    n = {}
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as px:
        for a, m, k, o in px.map(one, [(u, m) for m in os.environ.get('MODES', 'release,run,interpret').split(',') for u in U if part in u]):
            n[k] = n.get(k, 0)+1
            if k != 'flat': print(m, a+':', k, o, flush=True)
    print(n)
