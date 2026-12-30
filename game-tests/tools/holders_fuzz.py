#!/usr/bin/env python3
"""Random programs whose loops hold keys, arrays and texts of a place while inner loops and calls put something new there.
A loop that frees must not free what is still held. The interpreter gives the right answer.
Usage: python3 holders_fuzz.py COMPILER FROM TO [run|release|asan]    (env: ROUNDS, J (jobs), SHOW=1 prints one)"""
import concurrent.futures as cf, os, random, re, resource, subprocess, sys, tempfile

HEAD = '''struct Box { m: {str: int}, tag: str, tags: [str] }
struct Node { name: str, m: {str: int}, next: Node? }
struct Hold { a: [str], t: str }
enum E {
	None
	Names({str: int}, str)
	List([str])
	One(Box)
}
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = (h*31+c)%1000003 }
	return h
}
fn ha(a: [str]) -> int {
	var h = len(a)
	for t in a { h = (h*31+hs(t))%1000003 }
	return h
}
fn wd(r: int, k: int) -> str = $"w{r}.{k}"
fn mi(r: int, n: int) -> {str: int} {
	let o: {str: int} = {}
	for k in 0..n { o[wd(r, k)] = k }
	return o
}
fn ms(r: int, n: int) -> {str: str} {
	let o: {str: str} = {}
	for k in 0..n { o[wd(r, k)] = wd(r, k+10) }
	return o
}
fn im(r: int, n: int) -> {int: str} {
	let o: {int: str} = {}
	for k in 0..n { o[k] = wd(r, k+20) }
	return o
}
fn sa(r: int, n: int) -> [str] = map(range(0, n), k => wd(r, k+30))
fn ml(r: int, n: int) -> {str: [str]} {
	let o: {str: [str]} = {}
	for k in 0..n { o[wd(r, k)] = sa(r+k, 2) }
	return o
}
fn mm(r: int, n: int) -> {str: {str: int}} {
	let o: {str: {str: int}} = {}
	for k in 0..n { o[wd(r, k)] = mi(r+k, 2) }
	return o
}
fn mb(r: int, n: int) -> {str: Box} {
	let o: {str: Box} = {}
	for k in 0..n { o[wd(r, k)] = bx(r+k) }
	return o
}
fn bx(r: int) -> Box = Box { m: mi(r, 2), tag: wd(r, 40), tags: sa(r, 2) }
fn nd(r: int, n: int) -> Node = Node { name: wd(r, 41), m: mi(r, 2), next: n>0 ? nd(r+n, n-1) : none }
fn ev(r: int) -> E = r%3==0 ? List(sa(r, 2)) : r%3==1 ? Names(mi(r, 2), wd(r, 42)) : One(bx(r))
fn ob(r: int) -> Box? = bx(r)
fn os(r: int) -> str? = wd(r, 43)
fn ida(a: [str]) -> [str] = a
fn idt(t: str) -> str = t
fn two(a: [str]) -> [str] = [a[0], a[len(a)-1]]
fn lasts(a: [str]) -> str { return a[len(a)-1] }
fn evs(e: E) -> [str] = match e {
	None => ["none"]
	Names(m, t) => keys(m)
	List(l) => l
	One(b) => b.tags
}
fn evt(e: E) -> str {
	match e {
		None => return "none"
		Names(m, t) => return t
		List(l) => return l[0]
		One(b) => return b.tag
	}
}
fn oba(o: Box?) -> [str] {
	if let b = o { return keys(b.m) }
	return ["no"]
}
fn hm(m: {str: int}) -> int = ha(keys(m))
fn hb(b: Box) -> int = (hs(b.tag)+hm(b.m)+ha(b.tags))%1000003
fn hn(n: Node) -> int {
	var h = (hs(n.name)+hm(n.m))%1000003
	if let x = n.next { h = (h*3+hn(x))%1000003 }
	return h
}
fn he(e: E) -> int = (ha(evs(e))+hs(evt(e)))%1000003
fn idb(b: Box) -> Box = b
fn wrap(b: Box) -> [Box] = [b]
fn tagged(b: Box, t: str) -> Box = Box { m: b.m, tag: t, tags: b.tags }
fn far(n: Node) -> str {
	if let x = n.next { return x.name }
	return n.name
}
'''
# type: how to make one in round R, texts arrays from X, texts from X, stores that change a part (N: a number of the round)
T = {
    '{str: int}': ('mi(R, 3)', ['keys(X)'], ['keys(X)[0]', 'lasts(keys(X))'], ['remove(X, keys(X)[0])\nX[wd(N, 1)] = 4', 'X[wd(N, 2)] = 1\nremove(X, keys(X)[0])']),
    '{str: str}': ('ms(R, 2)', ['keys(X)', 'map(keys(X), q => X[q])'], ['keys(X)[0]', 'X[keys(X)[1]]', 'get(X, "no", "none")'], ['X[keys(X)[0]] = wd(N, 3)', 'remove(X, keys(X)[0])\nX[wd(N, 1)] = wd(N, 4)']),
    '{int: str}': ('im(R, 3)', ['map(keys(X), q => X[q])'], ['X[0]', 'X[2]', 'get(X, 1, "none")'], ['X[0] = wd(N, 3)', 'remove(X, 1)\nX[1] = wd(N, 4)']),
    '{str: [str]}': ('ml(R, 2)', ['keys(X)', 'X[keys(X)[0]]'], ['keys(X)[1]', 'X[keys(X)[0]][1]'], ['X[keys(X)[0]] = sa(N, 2)', 'X[keys(X)[1]][0] = wd(N, 5)']),
    '{str: {str: int}}': ('mm(R, 2)', ['keys(X)', 'keys(X[keys(X)[0]])'], ['keys(X)[1]', 'keys(X[keys(X)[0]])[1]'], ['X[keys(X)[0]] = mi(N, 2)']),
    '{str: Box}': ('mb(R, 2)', ['keys(X)', 'keys(X[keys(X)[0]].m)', 'X[keys(X)[0]].tags'], ['keys(X)[1]', 'X[keys(X)[0]].tag'], ['X[keys(X)[0]] = bx(N)', 'X[keys(X)[1]].m = mi(N, 2)', 'X[keys(X)[1]].tag = wd(N, 6)']),
    '[str]': ('sa(R, 3)', ['X', 'X[1..]', 'X[..2]'], ['X[0]', 'X[len(X)-1]'], ['X[0] = wd(N, 7)', 'pop(X)\npush(X, wd(N, 8))', 'remove(X, 0)\ninsert(X, 0, wd(N, 9))', 'reverse(X)', 'sort(X)']),
    '[{str: int}]': ('[mi(R, 2), mi(R+1, 2)]', ['keys(X[0])', 'keys(X[1])'], ['keys(X[0])[1]'], ['X[0] = mi(N, 2)', 'pop(X)\npush(X, mi(N, 2))']),
    '[[str]]': ('[sa(R, 2), sa(R+1, 2)]', ['X[0]', 'X[1]'], ['X[0][1]'], ['X[0] = sa(N, 2)', 'X[1][0] = wd(N, 3)', 'pop(X)\npush(X, sa(N, 2))']),
    '[Box]': ('[bx(R), bx(R+1)]', ['keys(X[0].m)', 'X[1].tags', 'map(X, q => q.tag)'], ['X[0].tag', 'keys(X[1].m)[1]'], ['X[0] = bx(N)', 'X[0].m = mi(N, 2)', 'pop(X)\npush(X, bx(N))', 'X[1].tags = sa(N, 2)']),
    'Box': ('bx(R)', ['keys(X.m)', 'X.tags'], ['X.tag', 'keys(X.m)[1]', 'X.tags[0]'], ['X.m = mi(N, 2)', 'X.tag = wd(N, 3)', 'X.tags = sa(N, 2)', 'X.tags[0] = wd(N, 2)']),
    'Box?': ('ob(R)', ['oba(X)'], ['oba(X)[1]'], ['X = none\nX = bx(N)']),
    'str?': ('os(R)', ['[X ?? "none"]'], ['(X ?? "none")'], ['X = wd(N, 3)']),
    'E': ('ev(R)', ['evs(X)'], ['evt(X)'], ['X = Names(mi(N, 2), wd(N, 1))', 'X = List(sa(N, 2))', 'X = One(bx(N))']),
    'Node': ('nd(R, 2)', ['keys(X.m)'], ['X.name', 'far(X)'], ['X.m = mi(N, 2)', 'X.next = nd(N, 0)', 'X.name = wd(N, 1)', 'X = Node { name: wd(N, 2), m: mi(N, 2), next: X }\nif let y = X.next { y.next = none }']),
    'str': ('wd(R, 44)', ['[X]', 'split(X, ".")'], ['X', 'X[0..2]'], ['X = X+"."\nif len(X)>20 { X = wd(N, 1) }']),
}


# whole objects of X, with what is seen of them
O = {
    '{str: int}': [('X', 'hm')], '{str: {str: int}}': [('X[keys(X)[0]]', 'hm'), ('X[keys(X)[1]]', 'hm')], '{str: Box}': [('X[keys(X)[0]]', 'hb'), ('X[keys(X)[1]].m', 'hm')],
    '[str]': [('X', 'ha')], '{str: [str]}': [('X[keys(X)[0]]', 'ha')], '[{str: int}]': [('X[0]', 'hm'), ('X[1]', 'hm')], '[[str]]': [('X[0]', 'ha'), ('X[1]', 'ha')],
    '[Box]': [('X[0]', 'hb'), ('X[1]', 'hb'), ('X[0].m', 'hm'), ('X[1].tags', 'ha')], 'Box': [('X', 'hb'), ('X.m', 'hm'), ('X.tags', 'ha')], 'E': [('X', 'he')],
    'Node': [('X', 'hn'), ('X.m', 'hm')], 'Box?': [('(X ?? bx(3))', 'hb')],
}


class P:
    def __init__(s, seed):
        s.r = random.Random(seed)
        s.k = 0

    def c(s, *a):
        return s.r.choice(a)

    def v(s, p='v'):
        s.k += 1
        return f'{p}{s.k}'

    def derive(s, fs, arr):
        # what one can hold of a field: an array of texts, or a text
        n, t = s.r.choice(fs)
        x = s.r.choice(T[t][1 if arr else 2]).replace('X', n)
        if not arr and s.r.random() < .35:
            x = s.derive(fs, True)
            return s.c(f'({x})[0]', f'lasts({x})', f'join({x}, "-")')
        if s.r.random() < .4:
            if arr:
                return s.c(f'filter({x}, q => len(q)>1)', f'map({x}, q => q)', f'ida({x})', f'two({x})', f'unique({x})', f'copy({x})', f'({x})[0..1]', f'map({x}, q => q+"")')
            return s.c(f'idt({x})', f'({x})[0..2]', f'trim({x})', f'{x}+"!"', f'(i>2 ? {x} : "k")' if False else f'max2({x})' if False else f'idt(idt({x}))')
        return x

    def hold(s, fs):
        # statements that name something, and what is seen of it later
        v = s.v()
        x = s.r.random()
        own = [(n, t) for n, t in fs if t in O]
        if own and s.r.random() < .3:
            n, t = s.r.choice(own)
            e, see = s.r.choice(O[t])
            e = re.sub(r'\bX\b', n, e)
            y = s.r.random()
            if see == 'hb' and y < .4:
                return s.c((f'let {v} = idb({e})', f'hb({v})', ''), (f'let {v} = wrap({e})', f'hb({v}[0])', ''), (f'let {v} = tagged({e}, {s.derive(fs, False)})', f'hb({v})', ''))
            if y < .6:
                return f'let {v} = [{e}]', f'{see}({v}[0])', ''
            if y < .7:
                return f'let {v}o = {e}\nlet {v}: fn() -> int = () => {see}({v}o)', f'{v}()', ''
            return f'let {v} = {e}', f'{see}({v})', ''
        if x < .35:
            return f'let {v} = {s.derive(fs, True)}', f'ha({v})', ''
        if x < .6:
            return f'let {v} = {s.derive(fs, False)}', f'hs({v})', ''
        if x < .66:
            return f'let {v} = Hold {{ a: {s.derive(fs, True)}, t: {s.derive(fs, False)} }}', f'ha({v}.a)+hs({v}.t)', ''
        if x < .72:
            return f'let {v} = [{s.derive(fs, False)}, "x"]', f'ha({v})', ''
        if x < .77:
            return f'let {v}: {{str: int}} = {{}}\n{v}[{s.derive(fs, False)}] = 1', f'ha(keys({v}))', ''
        if x < .82:
            return f'let {v}: str? = {s.derive(fs, False)}', f'hs({v} ?? "")', ''
        if x < .87:
            return f'var {v}: [str] = []\n{v} = {s.derive(fs, True)}', f'ha({v})', ''
        if x < .92:
            return f'let {v}t = {s.derive(fs, False)}\nlet {v}: fn() -> str = () => {v}t', f'hs({v}())', ''
        if x < .96:
            return f'for {v} in {s.derive(fs, True)} {{', f'hs({v})', '}'
        n, t = s.r.choice(fs)
        if t == 'Box?':
            return f'if let {v} = {n} {{', f'hs({v}.tag)+ha(keys({v}.m))', '}'
        if t == 'str?':
            return f'if let {v} = {n} {{', f'hs({v})', '}'
        return f'let {v} = {s.derive(fs, True)}', f'ha({v})', ''

    def change(s, fs, r):
        n, t = s.r.choice(fs)
        if s.r.random() < .6:
            return f'{n} = {T[t][0].replace("R", r)}'
        if s.swaps and s.r.random() < .3:
            return s.r.choice(s.swaps) + f'(a, {r})'
        return re.sub(r'\bN\b', r, re.sub(r'\bX\b', n, s.r.choice(T[t][3])))

    def store(s, fs):
        # a text of one place in another one
        x = s.derive(fs, False)
        n, t = s.r.choice(fs)
        if t in ('str', 'str?'):
            return f'{n} = {x}'
        if t == '[str]':
            return s.c(f'{n}[0] = {x}', f'{n} = {s.derive(fs, True)}\nif len({n})<2 {{ {n} = sa(r, 3) }}')
        if t == 'Box':
            return s.c(f'{n}.tag = {x}', f'{n}.tags = [{x}, "z"]')
        if t == '{str: int}':
            return f'{n}[{x}] = 7'
        if t == '{str: str}':
            return f'{n}[keys({n})[0]] = {x}'
        if t == 'Node':
            return f'{n}.name = {x}'
        return s.change(fs, 'r')

    def inner(s, fs, sees):
        # a loop that changes and looks
        b = ['r += 1']
        for _ in range(s.r.randint(1, 2)):
            b.append(s.change(fs, 'r') if s.r.random() < .8 else s.store(fs))
        if s.r.random() < .2:
            h, e, z = s.hold(fs)
            b += [h, s.change(fs, 'r+500'), f'h = (h*7+{e})%1000003', z]
        see = f'h = (h*3+{s.r.choice(sees)})%1000003'
        b.insert(s.r.randint(1, len(b)), see) if len(b) < 4 else b.append(see)
        return f'for i in 0..{s.c(3, 5, 9)} {{\n' + '\n'.join(b) + '\n}'

    def fun(s, k):
        ts = s.r.sample(sorted(T), s.c(1, 1, 2, 2, 3))
        local = s.r.random() < .25
        fs = [(f'l{j}' if local else f'a.f{j}', t) for j, t in enumerate(ts)]
        o = ''
        s.swaps = []
        if not local:
            o += f'struct S{k} {{ ' + ', '.join(f'f{j}: {t}' for j, t in enumerate(ts)) + ' }\n'
            for j, t in enumerate(ts):
                if s.r.random() < .3:
                    o += f'fn sw{k}_{j}(a: S{k}, r: int) {{ a.f{j} = {T[t][0].replace("R", "r")} }}\n'
                    s.swaps.append(f'sw{k}_{j}')
        o += f'fn t{k}(n: int) -> int {{\nvar h = 1\nvar r = 0\n'
        if local:
            o += ''.join(f'var l{j}: {t} = {T[t][0].replace("R", "0")}\n' for j, t in enumerate(ts))
        else:
            o += f'let a = S{k} {{ ' + ', '.join(f'f{j}: {T[t][0].replace("R", "0")}' for j, t in enumerate(ts)) + ' }\n'
        o += 'for k in 0..n {\n'
        for _ in range(s.r.randint(1, 2)):
            if s.r.random() < .3:
                o += 'r += 1\n' + s.change(fs, 'r') + '\n'
            hs = [s.hold(fs) for _ in range(s.r.randint(1, 3))]
            o += ''.join(h[0] + '\n' for h in hs)
            sees = [h[1] for h in hs]
            for _ in range(s.c(1, 1, 2)):
                o += s.inner(fs, sees) + '\n'
            o += f'h = (h+{"+".join(sees)})%1000003\n' + ''.join(h[2] + '\n' for h in hs if h[2])
        for n, t in fs:
            if t.startswith('{str: ') or t.startswith('{int'):
                o += f'if len({n})>5 {{ {n} = {T[t][0].replace("R", "r")} }}\n'
        o += '}\nh = (h' + ''.join(f'+{"ha" if a else "hs"}({x.replace("X", n)})' for n, t in fs for a in (1, 0) for x in T[t][2 - a][:1]) + ')%1000003\nreturn h\n}\n'
        return o

    def prog(s, n):
        k = 6
        return HEAD + ''.join(s.fun(j) for j in range(k)) + 'fn main() {\n' + ''.join(f'print(t{j}({n}))\n' for j in range(k)) + '}\n'


C, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
N = int(os.environ.get('ROUNDS', '4'))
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
