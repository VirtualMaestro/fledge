#!/usr/bin/env python3
# stream_fuzz.py COMPILER SEED COUNT [arrays]: random programs with any, all, sum, map, filter and count of a stream in the middle of
# other expressions, whose functions store, take and make things. All modes must print the same; ASan with ASAN=1.
import random, subprocess, sys, os, tempfile
ARRAYS = 'arrays' in sys.argv  # also arrays as sources
C, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
HEAD = '''struct Count {
	at: int
	to: int
}

fn next(c: Count) -> int? {
	if c.at>=c.to { return none }
	c.at += 1
	return c.at
}

fn upto(n: int) -> Count = Count { at: 0, to: n }

value struct P {
	x: int
	y: int
}

struct Foe {
	hp: int
	row: [int]
	next: Foe?
}

struct Hub {
	rows: [[int]]
	last: [int]
	text: str
	names: {str: str}
	map: {int: [int]}
	ps: [P]
	foes: [Foe]
	target: Foe?
	tell: [fn([int]) -> int]
	see: [fn(str) -> int]
	xs: [int]
	n: int
}

fn hub() -> Hub {
	return Hub { rows: [], last: [1, 2, 3], text: "start", names: {}, map: {}, ps: [P { x: 1, y: 2 }, P { x: 3, y: 4 }], foes: [], target: none, tell: [], see: [], xs: range(0, 8), n: 1 }
}

fn row(h: Hub, a: [int]) -> int {
	push(h.rows, a)
	if len(h.rows)>40 { h.rows = slice(h.rows, 20, len(h.rows)) }
	return len(h.rows)
}

fn last(h: Hub, a: [int]) -> int {
	h.last = a
	return a[0]%7
}

fn say(h: Hub, s: str) -> int {
	h.text = s
	h.names[$"k{len(s)%5}"] = s
	return len(s)
}

fn put(h: Hub, k: int, a: [int]) -> int {
	h.map[k%9] = a
	return len(h.map)
}

fn meet(h: Hub, hp: int) -> int {
	let f = Foe { hp: hp, row: [hp, hp+1], next: h.target }
	if hp%3==0 { h.target = f } else { push(h.foes, f) }
	if len(h.foes)>12 { h.foes = filter(h.foes, x => x.hp%2==0) }
	if len(h.foes)>12 { h.foes = [] }
	if hp%13==0 { h.target = none }
	return len(h.foes)
}

fn aim(h: Hub, k: int) -> int {
	if len(h.foes)>0 { h.target = h.foes[k%len(h.foes)] }
	return k%3
}

fn drop(h: Hub, k: int) -> int {
	if len(h.rows)>3 { return pop(h.rows)[0]%5+k }
	return k
}

fn move(h: Hub, k: int) -> int {
	h.n += k
	h.ps[k%2] = P { x: k, y: h.n%100 }
	h.xs[k%8] = k
	return k%4
}

fn hear(h: Hub, f: fn([int]) -> int) -> int {
	if len(h.tell)<3 { push(h.tell, f) } else { h.tell[len(h.rows)%3] = f }
	return len(h.tell)
}

fn listen(h: Hub, f: fn(str) -> int) -> int {
	if len(h.see)<3 { push(h.see, f) }
	return len(h.see)
}

fn tell(h: Hub, a: [int]) -> int {
	var s = 0
	for f in h.tell { s += f(a)%11 }
	return s
}

fn see(h: Hub, t: str) -> int {
	var s = 0
	for f in h.see { s += f(t)%11 }
	return s
}

fn quiet(a: [int]) -> int = a[0]%9+len(a)

fn plain(s: str) -> int = len(s)%9

fn walk(t: Foe?, k: int) -> int {
	if let f = t {
		if k>20 {
			f.next = none
			return f.hp
		}
		return (f.hp+f.row[0]+walk(f.next, k+1)*3)%1000003
	}
	return 0
}

fn check(h: Hub) -> int {
	var s = h.n%1000+len(h.text)+h.last[0]
	for r in h.rows { s = (s*3+r[0]+len(r))%1000003 }
	for k in keys(h.names) { s = (s*5+len(h.names[k])+len(k))%1000003 }
	for k in keys(h.map) { s = (s*7+h.map[k][0]+k)%1000003 }
	for p in h.ps { s = (s*3+p.x+p.y)%1000003 }
	for f in h.foes { s = (s*3+f.hp+f.row[1])%1000003 }
	s += walk(h.target, 0)
	for x in h.xs { s = (s*3+x)%1000003 }
	return s
}
'''
R = random
def small(vs, d=0):  # an int without effects
    c = R.randrange(6)
    if c == 0 or d > 1: return str(R.randrange(1, 9))
    if c == 1: return '(' + small(vs, d+1) + R.choice('+*') + small(vs, d+1) + ')'
    if c == 2: return f'h.xs[({small(vs, d+1)})%8]'
    if c == 3: return f'h.ps[({small(vs, d+1)})%2].{R.choice("xy")}'
    return R.choice(vs)
def arr(vs, d):
    c = R.randrange(5)
    if c == 0 and d < 2: return f'map({src(vs, d)}, {bind(vs)} => {num(NEW, d+1)})' + '' if False else f'[{small(vs)}, {num(vs, d+1)}]'
    if c == 1 and d < 2: return stream_arr(vs, d)
    return f'[{small(vs)}, {small(vs)}, {small(vs)}]'
NAMES = [0]
def var():
    NAMES[0] += 1
    return f'v{NAMES[0]}'
def src(vs, d):
    if ARRAYS and R.randrange(2): return R.choice([f'range(0, ({small(vs)})%4+1)', f'slice(h.xs, 0, ({small(vs)})%4+1)', f'filter(range(0, 6), {(v := var())} => {v}%({small(vs)}%3+1)==0)', 'h.xs'])
    return f'upto(({small(vs)})%4+1)'
def stream_arr(vs, d):
    v = var()
    return f'map({src(vs, d)}, {v} => {num(vs+[v], d+1)})'
def text(vs): return '$"' + R.choice(['a', 'long text that needs memory of its own ']) + ' {' + small(vs) + '}"'
def act(vs, d):  # an int with an effect
    c = R.randrange(13)
    v, w = var(), var()
    return [lambda: f'row(h, {arr(vs, d+1)})', lambda: f'last(h, {arr(vs, d+1)})', lambda: f'say(h, {text(vs)})', lambda: f'put(h, {small(vs)}, {arr(vs, d+1)})',
            lambda: f'meet(h, {small(vs)})', lambda: f'aim(h, {small(vs)})', lambda: f'drop(h, {small(vs)})', lambda: f'move(h, {small(vs)})',
            lambda: f'hear(h, {v} => row(h, {v})+{small([x for x in vs if x != "s"])})' if R.randrange(3) == 0 else f'hear(h, {v} => quiet({v}))',
            lambda: f'listen(h, {v} => say(h, {v}))' if R.randrange(3) == 0 else f'listen(h, {v} => plain({v}))',
            lambda: f'tell(h, {arr(vs, d+1)})', lambda: f'see(h, {text(vs)})', lambda: f'last(h, h.rows[len(h.rows)-1])' if False else f'move(h, {small(vs)})'][c]()
def cond(vs, d):
    c = R.randrange(5)
    v = var()
    if c < 3 and d < 4: return f'{R.choice(["any", "all"])}({src(vs, d)}, {v} => {num(vs+[v], d+1)}%{R.randrange(2, 5)}=={R.randrange(2)})'
    return f'{num(vs, d+1)}%3=={R.randrange(3)}'
def num(vs, d):
    c = R.randrange(10)
    v = var()
    if d > 3: return small(vs)
    if c < 2: return f'int(sum({src(vs, d)}, {v} => {num(vs+[v], d+1)}))'
    if c == 2: return f'len({stream_arr(vs, d)})'
    if c == 3: return f'count({src(vs, d)}, {v} => {cond(vs+[v], d+1)})'
    if c == 4: return f'len(filter({src(vs, d)}, {v} => {cond(vs+[v], d+1)}))'
    if c == 5: return f'({cond(vs, d+1)} ? {num(vs, d+1)} : {num(vs, d+1)})'
    if c == 6: return f'({num(vs, d+1)}+{num(vs, d+1)})'
    return act(vs, d)
def stmt(vs, t, d=0):
    c = R.randrange(9); I = '\t'*t
    if c == 0: return f'{I}if {cond(vs, 0)} {{ s += {num(vs, 1)} }}\n'
    if c == 1: v = var(); return f'{I}for {v} in 0..{num(vs, 0)}%5 {{ s += {num(vs+[v], 1)} }}\n'
    if c == 2: v = var(); return f'{I}for {v} in {stream_arr(vs, 0)} {{ s = (s+{v}+{num(vs, 2)})%1000003 }}\n'
    if c == 3: return f'{I}if {cond(vs, 0)} && {cond(vs, 0)} {{ s += 1 }} else if {cond(vs, 0)} {{ s += 2 }}\n'
    if c == 4: return f'{I}h.xs[{num(vs, 1)}%8] = {num(vs, 1)}%1000\n'
    if c == 5: return f'{I}h.ps[1].x += {num(vs, 1)}%100\n'
    if c == 6: return f'{I}h.n += {num(vs, 0)}\n'
    if c == 7: return f'{I}last(h, {stream_arr(vs, 0)})\n'
    return f'{I}s = (s+{num(vs, 0)})%1000003\n'
def prog():
    NAMES[0] = 0
    o = HEAD
    k = R.randrange(1, 3)
    for i in range(k):
        o += f'\nfn step{i}(h: Hub, i: int) -> int {{\n\tvar s = 0\n\tlet w = [i, i+1]\n' + ''.join(stmt(['i', 'w[1]'], 1) for _ in range(R.randrange(2, 5))) + '\treturn (s+w[0])%1000003\n}\n'
    o += '\nfn main() {\n\tlet h = hub()\n\tvar s = 0\n\tfor i in 0..1500 {\n' + ''.join(f'\t\ts = (s+step{i}(h, i))%1000003\n' for i in range(k)) + stmt(['i'], 2) + '\t\tif i%100==0 { print(s, check(h)) }\n\t\th.n = h.n%1000\n\t}\n\tprint(s, check(h), h.text)\n}\n'
    return o
def run(cmd, env=None):
    try: r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env={**os.environ, **(env or {})})
    except subprocess.TimeoutExpired: return 'time'
    return (r.stdout+r.stderr)[-3000:]
os.makedirs('sf', exist_ok=True)
stat = {}
for k in range(seed, seed+n):
    R.seed(k); f = f'sf/s{k}.fdg'; open(f, 'w').write(prog())
    c = run([C, 'check', f])
    if '"ok":true' not in c:
        stat['refused'] = stat.get('refused', 0)+1
        if stat['refused'] < 3: print(k, "refused", c[:900])
        continue
    a = [run([C, 'run', '--interpret', f]), run([C, 'run', f])]
    x = f'sf/s{k}.x'; b = run([C, 'build', '--release', f, '-o', x])
    a.append(run([x]) if '"ok":true' in b else b)
    if os.environ.get('ASAN'):
        run([C, 'build', '--release', '--emit-c', f'sf/s{k}.c', f, '-o', x])
        r = run(['clang', '-O1', '-w', '-fsanitize=address,undefined', '-o', f'sf/s{k}.a', f'sf/s{k}.c', '-lm', '-lpthread', '-ldl'])
        a.append(run([f'sf/s{k}.a'], {'ASAN_OPTIONS': 'detect_leaks=0'}) if os.path.exists(f'sf/s{k}.a') else r)
        for e in ('.a', '.c'):
            if os.path.exists(f'sf/s{k}{e}'): os.remove(f'sf/s{k}{e}')
    if os.path.exists(x): os.remove(x)
    key = 'same' if len(set(a)) == 1 else 'BAD'
    if key == 'same' and 'runtime_error' in a[0]: key = 'error'
    if 'time' in a: key = 'time'
    stat[key] = stat.get(key, 0)+1
    if key == 'BAD': print(k, 'BAD', [z[-120:] for z in a])
    else: os.remove(f)
print(stat)
