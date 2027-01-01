#!/usr/bin/env python3
"""deep_fuzz.py COMPILER FROM TO [run|release|asan]"""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
HEAD = '''struct U {
	id: int
	name: str
	path: [int]
}
value struct V {
	n: int
	m: int
}
enum E {
	Non
	Say(str)
	Got(U)
	Path([int])
}
struct R {
	v: V
	u: U?
	t: str
}
struct W {
	us: [U]
	ts: [str]
	gs: [[int]]
	es: [E]
	rs: [R]
	os: [U?]
	xs: [int]
	mu: {int: U}
	ms: {str: str}
	mg: {str: [int]}
	mi: {str: int}
	mv: {str: V}
	grid: [int]
	title: str
	boss: U
	best: U?
	last: E
	n: int
}
fn unit(i: int) -> U = U { id: i, name: $"unit {i}", path: [i, i+1] }
fn hr(a: [int]) -> int {
	var h = len(a)
	for x in a { h = (h*31+x)%1000003 }
	return h
}
fn su(u: U) -> str = $"{u.name}/{u.id}/{hr(u.path)}"
fn so(u: U?) -> str {
	if let x = u { return su(x) }
	return "-"
}
fn se(e: E) -> str = match e {
	Non => "non"
	Say(s) => s
	Got(u) => su(u)
	Path(a) => str(hr(a))
}
fn mk(i: int) -> E = match i%4 {
	0 => Non
	1 => Say($"say {i}")
	2 => Got(unit(i))
	_ => Path([i, i+4])
}
fn sr(r: R) -> str = $"{r.v.n} {so(r.u)} {r.t}"
fn two(a: U, b: int, c: U) -> str = $"{su(a)} {b} {su(c)}"
fn ttt(a: str, b: int, c: str) -> str = $"{a} {b} {c}"
fn gg(a: [int], b: int, c: [int]) -> str = $"{hr(a)} {b} {hr(c)}"
fn ee(a: E, b: int) -> str = $"{se(a)} {b}"
'''
# kind: name, statements that remove (only), put, hold (decl, show), take-out functions
K = {
 'us': dict(rem=['if len(w.us)>2 { remove(w.us, 0) }', 'if len(w.us)>3 { pop(w.us) }', 'while len(w.us)>4 { remove(w.us, i%len(w.us)) }',
        'for k in 0..len(w.us) {\n\t\tif w.us[k].id%5==i%5&&len(w.us)>2 {\n\t\t\tremove(w.us, k)\n\t\t\tRET\n\t\t}\n\t}'],
    put=['push(w.us, unit(i))', 'w.us[0] = unit(i+7)', 'w.us[i%len(w.us)] = unit(i)', 'push(w.us, unit(i+1))\n\tpush(w.us, unit(i+2))', 'w.us = [unit(i), unit(i+1), unit(i+2)]', 'w.us[0].name = $"nn {i}"', 'w.us[0].path = [i, 3, i]', 'push(w.us[0].path, i)'],
    hold=[('w.us[0]', 'U'), ('w.us[len(w.us)-1]', 'U'), ('w.us[0].name', 'str'), ('w.us[len(w.us)-1].path', '[int]'), ('w.us', '[U]')],
    get=('U', 'if len(w.us)<3 { return ALT }\n\treturn GONE', ['remove(w.us, 0)', 'pop(w.us)', 'remove(w.us, i%len(w.us))']), each=[('w.us', 'su(x)')]),
 'gs': dict(rem=['if len(w.gs)>2 { remove(w.gs, 0) }', 'if len(w.gs)>3 { pop(w.gs) }', 'while len(w.gs)>4 { remove(w.gs, i%len(w.gs)) }'],
    put=['push(w.gs, [i, i*2, 5])', 'w.gs[0] = [i]', 'w.gs[0] = map(range(0, 3+i%4), k => k+i)', 'push(w.gs, array(BIG, i))', 'push(w.gs[0], i)', 'w.gs = [[i], [i, 2]]'],
    hold=[('w.gs[0]', '[int]'), ('w.gs[len(w.gs)-1]', '[int]'), ('w.gs', '[[int]]')],
    get=('[int]', 'if len(w.gs)<3 { return ALT }\n\treturn GONE', ['remove(w.gs, 0)', 'pop(w.gs)']), each=[('w.gs', 'hr(x)')]),
 'ts': dict(rem=['if len(w.ts)>2 { remove(w.ts, 0) }', 'if len(w.ts)>3 { pop(w.ts) }'],
    put=['push(w.ts, $"text {i}")', 'w.ts[0] = $"first {i}"', 'push(w.ts, LONG+str(i))', 'w.ts = [$"a{i}", $"b{i}"]', 'w.title = $"title {i},{i+1},q{i}"', 'w.title += $",{i}"'],
    hold=[('w.ts[0]', 'str'), ('w.ts[len(w.ts)-1]', 'str'), ('w.title', 'str'), ('w.ts', '[str]')],
    get=('str', 'if len(w.ts)<3 { return ALT }\n\treturn GONE', ['remove(w.ts, 0)', 'pop(w.ts)']), each=[('w.ts', 'x'), ('split(w.title, ",")', 'x'), ('w.title', 'x')]),
 'es': dict(rem=['if len(w.es)>2 { remove(w.es, 0) }', 'if len(w.es)>3 { pop(w.es) }'], put=['push(w.es, mk(i))', 'w.es[0] = mk(i+1)', 'w.last = mk(i)', 'push(w.es, Got(unit(i)))', 'w.last = Path([i, i])', 'w.last = Got(unit(i))'],
    hold=[('w.es[0]', 'E'), ('w.last', 'E'), ('w.es[len(w.es)-1]', 'E'), ('w.es', '[E]')], get=('E', 'if len(w.es)<3 { return ALT }\n\treturn GONE', ['remove(w.es, 0)', 'pop(w.es)']), each=[('w.es', 'se(x)')]),
 'rs': dict(rem=['if len(w.rs)>2 { remove(w.rs, 0) }', 'if len(w.rs)>3 { pop(w.rs) }'], put=['push(w.rs, R { v: V { n: i, m: 1 }, u: unit(i), t: $"r{i}" })', 'w.rs[0] = R { v: V { n: i, m: 2 }, u: none, t: "none" }', 'w.rs[0].u = unit(i+4)', 'w.rs[0].t = $"tt {i}"'],
    hold=[('w.rs[0]', 'R'), ('w.rs[len(w.rs)-1].u', 'U?'), ('w.rs[0].t', 'str'), ('w.rs[0].v', 'V')], get=('R', 'if len(w.rs)<3 { return ALT }\n\treturn GONE', ['remove(w.rs, 0)', 'pop(w.rs)']), each=[('w.rs', 'sr(x)')]),
 'os': dict(rem=['if len(w.os)>2 { remove(w.os, 0) }', 'if len(w.os)>3 { pop(w.os) }'], put=['push(w.os, unit(i))', 'push(w.os, none)', 'w.os[0] = unit(i)', 'w.best = unit(i+2)', 'w.best = none'],
    hold=[('w.os[0]', 'U?'), ('w.best', 'U?'), ('w.os[len(w.os)-1]', 'U?')], get=('U?', 'if len(w.os)<3 { return ALT }\n\treturn GONE', ['remove(w.os, 0)', 'pop(w.os)']), each=[('w.os', 'so(x)')]),
 'mu': dict(rem=['remove(w.mu, i%5)', 'remove(w.mu, (i+2)%7)', 'for k in keys(w.mu) { if k<i%6 { remove(w.mu, k) } }'], put=['w.mu[i%5] = unit(i)', 'w.mu[i%7] = unit(i*2)', 'w.mu = {}', 'w.mu[i] = unit(i)'],
    hold=[('get(w, lv%5)', 'U?'), ('keys(w.mu)', '[int]')], get=('U?', 'if !has(w.mu, i%5) { return ALT }\n\tlet back = w.mu[i%5]\n\tGONE\n\treturn back', ['remove(w.mu, i%5)']), each=[('keys(w.mu)', 'x')]),
 'ms': dict(rem=['remove(w.ms, $"k{i%5}")', 'for k in keys(w.ms) { if len(k)>i%4 { remove(w.ms, k) } }'], put=['w.ms[$"k{i%5}"] = $"v {i}"', 'w.ms[$"k{i%9}"] = "v"', 'w.ms = {}', 'w.ms[$"k{i%5}"] = $"v {i}"'],
    hold=[('join(keys(w.ms), "+")', 'str'), ('keys(w.ms)', '[str]'), ('gets(w, $"k{lv%5}")', 'str')], get=('str', 'if !has(w.ms, $"k{i%5}") { return ALT }\n\tlet back = w.ms[$"k{i%5}"]\n\tGONE\n\treturn back', ['remove(w.ms, $"k{i%5}")']), each=[('keys(w.ms)', 'x')]),
 'mg': dict(rem=['remove(w.mg, $"g{i%5}")'], put=['w.mg[$"g{i%5}"] = [i, i]', 'w.mg[$"g{i%7}"] = array(3+i%3, i)', 'w.mg = {}'],
    hold=[('keys(w.mg)', '[str]')], get=('[int]', 'if !has(w.mg, $"g{i%5}") { return ALT }\n\tlet back = w.mg[$"g{i%5}"]\n\tGONE\n\treturn back', ['remove(w.mg, $"g{i%5}")']), each=[('keys(w.mg)', 'x')]),
 'grid': dict(rem=['if len(w.xs)>5 { pop(w.xs) }'], put=['w.grid = [i, i+1]', 'w.grid = array(BIG, i)', 'push(w.xs, i)', 'push(w.grid, i)', 'w.xs = [i]', 'for q in 0..20 { push(w.xs, q) }', 'w.boss = unit(i)', 'w.boss.path = [i]'],
    hold=[('w.grid', '[int]'), ('w.xs', '[int]'), ('w.boss', 'U'), ('w.boss.path', '[int]')], get=('int', 'if len(w.xs)<3 { return ALT }\n\treturn GONE', ['pop(w.xs)']), each=[('w.xs', 'x'), ('w.grid', 'x')]),
}
FILL = ['if len(w.us)<3 { push(w.us, unit(i+50)) }', 'if len(w.gs)<2 { push(w.gs, [i]) }', 'if len(w.ts)<2 { push(w.ts, "t"+str(i)) }', 'if len(w.es)<2 { push(w.es, mk(i+1)) }', 'if len(w.rs)<2 { push(w.rs, R { v: V { n: i, m: 0 }, u: none, t: "z" }) }', 'if len(w.os)<2 { push(w.os, unit(i+9)) }',
  'if len(w.us)>12 { pop(w.us) }', 'if len(w.gs)>12 { pop(w.gs) }', 'if len(w.ts)>12 { pop(w.ts) }', 'if len(w.es)>12 { pop(w.es) }', 'if len(w.rs)>12 { pop(w.rs) }', 'if len(w.os)>12 { pop(w.os) }', 'if len(w.title)>200 { w.title = "s" }']
K['mi'] = dict(rem=['remove(w.mi, $"i{i-1}")', 'for k in keys(w.mi) { if len(w.mi)>2 { remove(w.mi, k) } }', 'remove(w.mv, $"v{i%3}")'], put=['w.mi[$"i{i}"] = i', 'w.mv[$"v{i%4}"] = V { n: i, m: 1 }', 'w.mi[$"i{i%6}"] = i'], hold=[('keys(w.mi)', '[str]'), ('keys(w.mv)', '[str]')], get=('int', 'if len(w.xs)<3 { return ALT }\n\treturn GONE', ['pop(w.xs)']), each=[('keys(w.mi)', 'x')])
K['us']['rem'] += ['if len(w.us)>2 {\n\t\tlet x = remove(w.us, 0)\n\t\tif i%2==0 { push(w.us, x) }\n\t}', 'if len(w.us)>2 { w.n += remove(w.us, 0).id }', 'if len(w.us)>2 {\n\t\tlet x = pop(w.us)\n\t\tif i%3==0 { w.boss = x }\n\t}']
OWN = {'us': [0, 6], 'gs': [1, 7], 'ts': [2, 8, 12], 'es': [3, 9], 'rs': [4, 10], 'os': [5, 11]}
SHOW = {'U': 'su({})', 'str': '{}', '[int]': 'hr({})', '[U]': 'join(map({}, q => su(q)), "|")', '[[int]]': 'join(map({}, q => str(hr(q))), "|")', '[str]': 'join({}, "|")', 'E': 'se({})', '[E]': 'join(map({}, q => se(q)), "|")', 'R': 'sr({})', 'U?': 'so({})', 'V': '{}.n', 'int': '{}'}
ALT = {'U': 'unit(i)', 'str': '$"alt {i}"', '[int]': '[i]', 'E': 'Non', 'R': 'R { v: V { n: 0, m: 0 }, u: none, t: "" }', 'U?': 'none', 'int': '7'}
SAME = {'U': ['w.us[0]', 'w.boss'], 'str': ['w.title'], '[int]': ['w.grid'], 'E': ['w.last'], 'R': [], 'U?': ['w.best'], 'int': []}
ALL = 'print(join(map(w.us, u => su(u)), ","), join(w.ts, ","), join(map(w.gs, g => str(hr(g))), ","), join(map(w.es, g => se(g)), ","), join(map(w.rs, g => sr(g)), ","), join(map(w.os, g => so(g)), ","), hr(w.xs), hr(w.grid), w.title, su(w.boss), so(w.best), se(w.last), w.n)\nprint(join(map(keys(w.mu), k => $"{k}:{su(w.mu[k])}"), ","), join(map(keys(w.ms), k => $"{k}:{w.ms[k]}"), ","), join(map(keys(w.mg), k => $"{k}:{hr(w.mg[k])}"), ","))'

def tab(s, n): return '\n'.join('\t'*n + l if l else l for l in s.split('\n'))

def prog(seed):
    r = random.Random(seed)
    big, long = r.choice(['5', '5', '40', '700', '20000']), r.choice(['"abc"', '"abc"', 'fill("xy", 60)', 'fill("xy", 3000)'])
    kinds = r.sample(list(K), r.choice([1, 2, 2])); own_fns = r.random() < .3
    fix = lambda s: s.replace('BIG', big).replace('LONG', long)
    put = lambda: fix(r.choice(K[r.choice(kinds)]['put']))
    fns, void, gets = [], [], []
    def rem(k, ret=''): return r.choice(K[k]['rem']).replace('RET', 'return'+(' '+ret if ret else '') if r.random() < .5 or 1 else 'break')
    for n in range(r.randint(1, 3)):
        k = r.choice(kinds)
        q = r.random()
        if q < .5:
            body = [rem(k)]
            q = r.random()
            if q < .25: body.insert(0, put())
            elif q < .35 and 'return' not in body[0]: body.append(put())
            if void and r.random() < .45: body.insert(0, f'{r.choice(void)}(w, i)')
            elif gets and r.random() < .3:
                g, t = r.choice(gets); body.insert(0, r.choice([f'{g}(w, i)', f'let g{n} = {g}(w, i)\n\tw.n += len(str({SHOW[t].format("g"+str(n))}))' if t not in ('int', 'V') else f'w.n += {g}(w, i)']))
            q = r.random()
            if q < .15: # a loop of its own, which may borrow the arena
                body = [f'for j in i..i+{r.choice([2, 5])} {{\n' + tab('\n'.join(x.replace('return', 'break') for x in body+[put()]).replace('i', 'i'), 1).replace('\n', '\n\t') + '\n\t}']
            fns.append(f'fn f{n}(w: W, i: int) {{\n\t' + '\n\t'.join(body) + '\n}\n'); void.append(f'f{n}')
        else:
            t, form, gone = K[k]['get']
            alt = r.choice([ALT[t], ALT[t]] + SAME[t]) if t in ALT else ALT[t]
            body = form.replace('ALT', alt).replace('GONE', r.choice(gone))
            if r.random() < .2: body = rem(k, ALT[t]) + '\n\t' + body
            if r.random() < .2: body = put() + '\n\t' + body
            if void and r.random() < .3: body = f'{r.choice(void)}(w, i)\n\t' + body
            fns.append(f'fn g{n}(w: W, i: int) -> {t} {{\n\t{body}\n}}\n'); gets.append((f'g{n}', t))
    # a function with the frames in it, whose result is a number
    def frame_body():
        b = []
        for _ in range(r.randint(1, 2) if own_fns else 0):
            if gets and (not void or r.random() < .4):
                g, t = r.choice(gets)
                x = f'y{r.randint(0, 10**6)}'
                b.append(r.choice([f'{g}(w, i)', f'let {x} = {g}(w, i)\nKILL\nw.n += len(str({SHOW[t].format(x)}))']))
            else: b.append(f'{r.choice(void)}(w, i)')
        b += [put() for _ in range(r.randint(1, 3))]
        if r.random() < .95: b.append(rem(r.choice(kinds)).replace('return', 'break').replace('\n\t', '\n'))
        r.shuffle(b)
        safe = [z for z in b if 'KILL' not in z] or ['w.n += 1']
        b = [x.replace('KILL', r.choice(safe) if r.random() < .5 else 'w.n += 1') if 'KILL' in x else x for x in b]
        b = [x.replace('KILL', 'w.n += 2') for x in b]
        b = [x.replace('\n\t', '\n') for x in b]
        b = [f'if i%{r.randint(2, 4)}==0 {{\n{tab(x, 1)}\n}}' if r.random() < .2 else x for x in b]
        q = r.random()
        if q < .1: b.insert(r.randint(0, len(b)), f'if i%{r.choice([5, 7])}==3 {{ continue }}')
        elif q < .2: b.insert(r.randint(0, len(b)), f'if i%{r.choice([8, 11])}==7 {{ break }}')
        if r.random() < .3: b.append('w.n += len(map(range(0, 9), k => [k, i]))')
        if r.random() < .12: b.insert(r.randint(0, len(b)), r.choice(fallible))
        for k in kinds: b += [FILL[j] for j in OWN.get(k, [])]
        if 'grid' in kinds: b.append('if len(w.xs)>90 { w.xs = [1, 2, 3, 4] }\nif len(w.grid)>30000 { w.grid = [4] }')
        return b
    fallible = [f'if let z = err(w, i) {{ w.n += z }} else e {{ w.n += len(e) }}']
    fns.append('fn err(w: W, i: int) -> int! {\n\t' + (f'{r.choice(void)}(w, i)' if void else 'w.n += 1') + '\n\tif i%4==1 { fail($"no {i}") }\n\treturn i\n}\n')
    n = r.choice([4, 9, 14])
    def loop(b, v='i'):
        c = r.random()
        if c < .15: b = [f'for j in 0..{r.choice([2, 3])} {{\n' + tab('\n'.join(b), 1) + '\n}'] # three levels
        if c < .85 or any('continue' in x for x in b): return f'for i in lv*{n}..lv*{n}+{n} {{\n' + tab('\n'.join(b), 1) + '\n}'
        return f'var i = lv*{n}\nwhile i<lv*{n}+{n} {{\n' + tab('\n'.join(b), 1) + '\n\ti += 1\n}'
    if r.random() < .2:
        b = frame_body()
        ret = r.choice(['return i', '', '', '']) 
        if ret: b.insert(r.randint(0, len(b)), f'if i%13==11 {{ {ret} }}')
        rec = f'\n\tif lv%3==1 {{ return waves(w, lv+1) }}' if r.random() < .15 else ''
        pre = ''
        if r.random() < .3:
            k = r.choice(kinds); h, t = r.choice(K[k]['hold']); pre = f'\tlet hh = {h}\n'; rec = f'\n\tprint({SHOW[t].format("hh")})' + rec
        fns.append('fn waves(w: W, lv: int) -> int {\n' + pre + tab(loop(b), 1) + rec + '\n\treturn lv\n}\n'); has = True
    else: has = False
    # the level
    pre, post, outer = [], [], []
    for k in range(r.choice([0, 1, 1, 2])):
        h, t = r.choice(K[r.choice(kinds)]['hold'])
        x = f'h{k}'
        show = SHOW[t].format(x)
        q = r.random()
        if q < .45: pre.append(f'let {x} = {h}'); post.append(f'print({show})')
        elif q < .6 and t not in ('V',): pre.append(f'var {x} = {h}'); post.append(f'print({show})'); outer.append(f'if i%6=={r.randint(0, 5)} {{ {x} = {h.replace("lv", "i")} }}')
        elif q < .7: pre.append(f'let {x}: fn() -> {t} = () => {h}\nlet v{x} = {x}()'); post.append(f'print({SHOW[t].format("v"+x)}, {SHOW[t].format(x+"()")})')
        elif q < .8: pre.append(f'let {x} = [{h}, {h}]'); post.append(f'print({SHOW[t].format(x+"[1]")})')
        elif q < .9: pre.append(f'let c{x} = {h}\nlet {x}: fn() -> int = () => len(str({SHOW[t].format("c"+x)}))'); post.append(f'print({x}())')
        else: pre.append(f'let {x} = {{1: {h}}}'); post.append(f'print({SHOW[t].format(x+"[1]")})')
        if t == '[int]' and q < .45 and r.random() < .3: pre[-1] += f'[0..1]'
    if gets and r.random() < .4:
        g, t = r.choice(gets)
        pre.append(f'let p0 = {g}(w, lv)'); post.append(f'print({SHOW[t].format("p0")})')
        if r.random() < .4 and t != 'V': pre[-1] = pre[-1].replace('let', 'var'); outer.append(f'if i%5==2 {{ p0 = {g}(w, i) }}')
    b = frame_body(); [b.insert(r.randint(0, len(b)), x) for x in outer]
    core = loop(b)
    q = r.random()
    if q < .3:
        a, x = r.choice(K[r.choice(kinds)]['each'])
        core = f'var c = 0\nfor x in {a} {{\n' + tab(core, 1) + f'\n\tprint({x})\n\tc += 1\n\tif c>{r.choice([1, 2, 3])} {{ break }}\n}}'
    elif q < .4 and gets:
        g, t = r.choice(gets)
        if t == 'U?': core = f'if let x = {g}(w, lv) {{\n' + tab(core, 1) + '\n\tprint(su(x))\n}'
        elif t == 'E': core = f'match {g}(w, lv) {{\n\tNon => print("non")\n\tSay(s) => {{\n' + tab(core, 2) + '\n\t\tprint(s)\n\t}\n\tGot(u) => {\n' + tab(core, 2) + '\n\t\tprint(su(u))\n\t}\n\tPath(a) => {\n' + tab(core, 2) + '\n\t\tprint(hr(a))\n\t}\n}'
        elif t in ('[int]',): core = f'for x in {g}(w, lv) {{\n' + tab(core, 1) + '\n\tprint(x)\n\tif x%2==0 { break }\n}'
    elif q < .5: core = r.choice([f'if let x = w.best {{\n' + tab(core, 1) + '\n\tprint(su(x))\n}', f'match w.last {{\n\tGot(u) => {{\n' + tab(core, 2) + '\n\t\tprint(su(u))\n\t}\n\tSay(s) => print(s)\n\t_ => {\n' + tab(core, 2) + '\n\t}\n}'])
    calls = []
    if has:
        for _ in range(r.choice([1, 1, 2])):
            g = [g for g in gets]
            a = lambda t: r.choice([f'{x}(w, lv)' for x, y in g if y == t] + [h for k in kinds for h, y in K[k]['hold'] if y == t] + [ALT[t].replace('i', 'lv') if t == '[int]' else ALT[t].replace('{i}', '{lv}').replace('(i)', '(lv)')])
            wv = f'waves(w, lv*{r.choice([1, 2])})'
            calls.append(r.choice([f'print(two({a("U")}, {wv}, {a("U")}))', f'print(ttt({a("str")}, {wv}, {a("str")}))', f'print(gg({a("[int]")}, {wv}, {a("[int]")}))', f'print(ee({a("E")}, {wv}))', wv,
                f'let l{len(calls)} = [{a("U")}, unit({wv}), {a("U")}]\nprint(su(l{len(calls)}[0]), su(l{len(calls)}[1]), su(l{len(calls)}[2]))', f'let l{len(calls)} = R {{ v: V {{ n: 1, m: 1 }}, u: {a("U")}, t: $"{{{a("str").replace(chr(34), chr(39)) if False else "w.title"}}} {{{wv}}}" }}\nprint(sr(l{len(calls)}))',
                f'let l{len(calls)} = {a("str")}+str({wv})+{a("str")}\nprint(l{len(calls)})', f'print(({a("U?").replace("none", "w.best")} ?? unit({wv})).name)', f'w.boss = U {{ id: 1, name: {a("str")}, path: [{wv}, hr({a("[int]")})] }}']))
    lines = pre + [core] + calls + post
    if r.random() < .3: lines = pre + calls + [core] + post
    if r.random() < .8: lines.insert(0, r.choice([put() for _ in range(3)]).replace('\n\t', '\n').replace('i', 'i') .join(['if true {\n\tlet i = lv\n\t', '\n}']))
    body = '\n'.join(lines + [ALL])
    new = '\tlet w = W { us: [unit(1), unit(2), unit(3)], ts: ["a"+str(0), "b"], gs: [[1], [2]], es: [mk(1), mk(2)], rs: [R { v: V { n: 0, m: 0 }, u: unit(3), t: "r" }], os: [unit(5), none], xs: [1, 2, 3], mu: {}, ms: {}, mg: {}, mi: {}, mv: {}, grid: [0, 1], title: "x,y", boss: unit(0), best: unit(8), last: mk(2), n: 0 }\n'
    q = .4+.6*r.random()
    if q < .4: main = '\tfor lv in 0..4 {\n' + tab(body, 2) + '\n\t}\n'
    elif q < .7:
        fns.append('fn play(w: W, lv: int) {\n' + tab(body, 1) + '\n}\n')
        main = r.choice(['\tfor lv in 0..4 { play(w, lv) }\n', '\tplay(w, 0)\n\tplay(w, 1)\n\tplay(w, 2)\n', '\tfor lv in 0..4 {\n\t\tlet z = w.us[0]\n\t\tplay(w, lv)\n\t\tprint(su(z))\n\t}\n'])
    else:
        fns.append('fn play(w: W, from: int) {\n\tfor lv in from..from+3 {\n' + tab(body, 2) + '\n\t}\n}\n')
        main = r.choice(['\tplay(w, 0)\n\tplay(w, 3)\n', '\tfor k in 0..3 { play(w, k*3) }\n', '\tfor k in 0..3 {\n\t\tlet z = w.us[0]\n\t\tplay(w, k*3)\n\t\tprint(su(z))\n\t}\n'])
    return HEAD + 'fn fill(t: str, n: int) -> str = join(array(n, t), "")\nfn get(w: W, k: int) -> U? {\n\tif has(w.mu, k) { return w.mu[k] }\n\treturn none\n}\nfn gets(w: W, k: str) -> str {\n\tif has(w.ms, k) { return w.ms[k] }\n\treturn "no"\n}\n' + ''.join(fns) + 'fn main() {\n' + new + main + '}\n'


def run(c, d, t=30):
    try:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=dict(os.environ, ASAN_OPTIONS='detect_leaks=0'))
        return r.returncode, r.stdout, r.stderr[-1500:]
    except subprocess.TimeoutExpired:
        return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(__file__))) as d:
        open(d + '/x.fdg', 'w').write(prog(seed))
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if '"errors"' in w[1]: return seed, 'refused ' + w[1][:300]
        if MODE == 'run': g = run([C, 'run', 'x.fdg'], d)
        else:
            b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 90)
            if b[0]: return seed, 'WRONG build ' + b[1][:200]
            if MODE == 'asan': run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'x', '-lm', '-pthread'], d, 90)
            g = run([d + '/x'], d)
        if g[:2] == w[:2]: return seed, 'ok' if w[0] == 0 else 'stops'
        o = run([os.path.dirname(C)+'/p214', 'run', 'x.fdg'], d)
        return seed, ('BOTH ' if o[:2] != w[:2] else 'WRONG ') + str(g[0]) + str(w[0]) + g[2][:300].replace('\n', ' ')


if os.environ.get('SHOW'):
    print(prog(A)); sys.exit()
n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '2'))) as x:
    for seed, r in x.map(one, range(A, B)):
        k = r.split()[0]
        n[k] = n.get(k, 0) + 1
        if k not in ('ok', 'stops') and n[k] < 6: print(seed, r, flush=True)
print(n)
