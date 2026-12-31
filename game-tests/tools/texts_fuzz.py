#!/usr/bin/env python3
"""texts_fuzz.py COMPILER FROM TO [run|trace|release|asan]: loops with 2 to 5 statements that make, hold, change and store texts, in the loop itself, in a function that may stand in the loop, or in one that may not (it calls itself).
So few statements that most of these loops free. The output must be that of --interpret. SHOW=1 prints FROM, ROUNDS its rounds."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
HEAD = '''struct U { id: int, name: str, tags: [str] }
enum E {
	Non
	Say(str)
	All([str])
}
struct W { t: str, ts: [str], m: {str: int}, n: {int: str}, mt: {str: str}, us: [U], cur: U, e: E, o: str?, x: [[str]], nums: [int], sum: int }
fn mu(i: int) -> U = U { id: i, name: $"unit {i}", tags: [$"a{i}", "b"] }
fn world() -> W = W { t: "start", ts: ["one", "two", "three"], m: {}, n: {}, mt: {}, us: [mu(1), mu(2)], cur: mu(3), e: Non, o: none, x: [["q"], ["r"]], nums: [1, 2], sum: 0 }
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = (h*31+c)%1000003 }
	return h
}
fn hts(a: [str]) -> int {
	var h = len(a)
	for t in a { h = (h*31+hs(t))%1000003 }
	return h
}
fn hu(u: U) -> int = (u.id*31+hs(u.name)*7+hts(u.tags))%1000003
fn he(e: E) -> int = match e {
	Non => 1
	Say(s) => hs(s)
	All(a) => hts(a)
}
fn hw(w: W) -> int {
	var h = (hs(w.t)*3+hts(w.ts)*5+hu(w.cur)*7+he(w.e)*11+hs(w.o ?? "none")*13)%1000003
	for u in w.us { h = (h*31+hu(u))%1000003 }
	for k in keys(w.m) { h = (h*31+hs(k)+w.m[k])%1000003 }
	for k in keys(w.n) { h = (h*31+k+hs(w.n[k]))%1000003 }
	for k in keys(w.mt) { h = (h*31+hs(k)+hs(w.mt[k]))%1000003 }
	for a in w.x { h = (h*31+hts(a))%1000003 }
	return h
}
fn same(t: str) -> str = t
fn longer(t: str, i: int) -> str {
	var r = t
	if i%2 == 0 { r += $"-{i}" }
	return r
}
fn pick(w: W, i: int) -> str {
	if i%3 == 0 { return w.t }
	return w.ts[i%len(w.ts)]
}
fn build(i: int) -> str {
	var r = ""
	for k in 0..i%4 { r += $"{k}," }
	return r
}
'''


class P:
    def __init__(s, seed):
        s.r = random.Random(seed); s.n = 0; s.txt = []; s.var = []; s.ar = []; s.ro = []
    def v(s):
        s.n += 1; return f'x{s.n}'
    def pick(s, a): return s.r.choice(a)
    def old(s):
        if s.txt and s.r.random() < .7: return s.txt[-1] if s.r.random() < .6 else s.pick(s.txt)
        return s.pick(['w.t', 'w.t', 'w.ts[0]', 'w.ts[i%len(w.ts)]', 'w.cur.name', 'w.us[0].name', 'w.cur.tags[0]', 'get(w.n, i%3, "no")', 'pick(w, i)', '(w.o ?? "nil")'])
    def text(s):
        a = s.old()
        return s.pick([a, a, a, f'$"t{{i}}"', f'$"{{{a}}}{{i}}"' if '"' not in a else 'str(i)', f'{a}+"+"', f'{a}[..1]', f'{a}[len({a})/2..]', f'same({a})', f'longer({a}, i)', 'build(i)', f'upper({a})', f'replace({a}, "1", "22")', f'trim({a})', 'join(w.ts, ",")', 'str(i*12345)', '"const"', '""', f'(i%2 == 0 ? {a} : {s.old()})', f'split({a}, "t")[0]', 'pop(w.ts)', 'remove(w.ts, 0)', f'(w.o ?? {a})', f'max({a}, {s.old()})' if False else a])
    def line(s, depth):
        r = s.r; q = r.random()
        if q < .16:
            e = s.text(); x = s.v(); s.txt.append(x); return [f'let {x} = {e}']
        if q < .24:
            e = s.text(); x = s.v(); s.txt.append(x); s.var.append(x); return [f'var {x} = {e}']
        if q < .5 and s.var:
            x = s.var[-1] if r.random() < .7 else s.pick(s.var)
            return [s.pick([f'{x} = {s.text()}', f'{x} = {s.text()}', f'{x} += {s.text()}', f'{x} += "."', f'{x} += str(i)', f'{x} = {x}+"y"', f'if len({x}) > 40 {{ {x} = "" }}'])]
        if q < .56:
            x = s.v(); e = s.pick([f'[{s.text()}, {s.text()}]', 'copy(w.ts)', 'w.ts', f'split({s.text()}, "t")', 'map(w.ts, t => t+"m")', 'w.cur.tags', '["l"]']); s.ar.append(x); return [f'let {x} = {e}']
        if q < .82:
            t = s.text(); a = s.pick(s.ar) if s.ar and r.random() < .5 else s.pick(['w.ts', 'w.cur.tags', 'w.x[0]'])
            return [s.pick([f'w.t = {t}', f'w.t = {t}', f'w.t += {t}', f'push({a}, {t})', f'push({a}, {t})', f'if len({a}) > 0 {{ {a}[0] = {t} }}', f'if len({a}) > 0 {{ {a}[0] += {t} }}', f'w.m[{t}] = i', f'w.n[i%3] = {t}', f'w.mt["k"] = {t}', f'w.mt[{t}] = {s.text()}', f'w.cur.name = {t}', f'w.cur.name += {t}', f'w.cur = U {{ id: i, name: {t}, tags: [{s.text()}] }}', f'push(w.us, U {{ id: i, name: {t}, tags: w.cur.tags }})', f'w.e = Say({t})', f'w.e = All([{t}])', f'w.o = {t}', f'w.sum = (w.sum+hs({t}))%1000003', f'w.x[0] = [{t}]', f'w.x[1] = {a}'])]
        if q < .86 and s.ro: return [f'{s.pick(s.ro)} = ' + s.pick(['[i, 7]', 'range(0, i%5)', 'copy(w.nums)', '[i]'])]
        if q < .88 or depth > 1:
            return [s.pick(['match w.e {\n\tSay(t) => { w.t = t }\n\tAll(a) => { w.ts[0] = a[0] }\n\t_ => {}\n}', 'if let t = w.o { w.t = t }', 'w.m = {}', 'w.ts[0] = w.ts[len(w.ts)-1]', 'w.o = none', 'w.cur = w.us[0]', 'remove(w.n, i%3)', 'w.e = Non', 'w.ts = [w.t, "z"]', 'sort(w.ts)', 'reverse(w.ts)'])]
        kt, kv, ka = list(s.txt), list(s.var), list(s.ar)
        h = s.pick(['for k in 0..3 {', 'for k in 0..3 {', 'for k in 0..12 {', 'for k in 0..30 {', 'if i%2 == 0 {', 'if i%3 > 0 {', 'EACH', 'SPLIT', 'while i%4 == 1 {'])
        if h == 'EACH': y = s.v(); h = f'for {y} in copy(w.ts) {{'; s.txt.append(y)
        if h == 'SPLIT': y = s.v(); h = f'for {y} in split({s.old()}, "t") {{'; s.txt.append(y)
        b = ['\t'+l for _ in range(s.pick([1, 2, 2, 3])) for x in s.line(depth+1) for l in x.split('\n')]
        # only a variable and an array: what such a loop frees may leave out the texts
        if s.var and s.ro and r.random() < .5:
            x = s.pick(s.var[-2:])
            b = ['\t'+s.pick([f'{s.ro[0]} = [i, 7]', f'{s.ro[0]} = [i, 7]', 'w.nums = [i]', f'{x} = {x}', f'{x} += "."', f'{x} += "."', f'{x} = {x}+"y"', f'{x} = same({x})', f'{x} = longer({x}, i)', f'{x} += str(i)', f'if len({x}) > 40 {{ {x} = "" }}']) for _ in range(s.pick([2, 3, 4]))]
        if r.random() < .3: b += ['\tlet '+s.v()+' = map(range(0, 20), k => $"junk {k} {i}")']
        if h[0] == 'w': b.append('\tbreak')
        s.txt, s.var, s.ar = kt, kv, ka
        return [h]+b+['}']+(s.held() if r.random() < .6 else [])
    # the round holds a text of a variable, inner loops change it, and then the held one is read
    def story(s, top):
        r = s.r; v = s.v(); q = s.v(); out = []
        first = s.pick(['"vv"', '"v"', '""', 'w.t', 'build(3)'])
        if r.random() < .8: top.append(f'var {v} = {first}')
        else: out.append(f'var {v} = {first}')
        top.append(f'var {q}: [int] = []') if r.random() < .8 else out.append(f'var {q}: [int] = []')
        s.ro = [q]; s.var = [v]; s.txt = [v]
        def hold():
            x = s.v(); k = r.random()
            if k < .5: s.txt.append(x); return f'let {x} = ' + s.pick([v, v, f'same({v})', f'longer({v}, i)', f'{v}[..]' if False else v])
            if k < .8: s.ar.append(x); return f'let {x} = ' + s.pick([f'[{v}, "x"]', f'[{v}]'])
            return s.pick([f'w.t = {v}', f'w.ts[0] = {v}', f'push(w.ts, {v})', f'w.o = {v}', f'w.m[{v}] = i'])
        def small(n):
            c = [f'{q} = [i, 7]', f'{q} = [i, 7]', f'{v} = {v}', f'{v} = {v}', f'{v} += "."', f'{v} += "."', f'{v} = {v}+"."', f'{v} = {v}+"y"', f'{v} = same({v})', f'{v} = longer({v}, i)', f'{v} += str(i)', f'{v} = "new"', f'{v} = $"n{{i}}"', f'{v} = {s.pick(s.txt)}', 'w.nums = [i]', f'let {s.v()} = {v}+"t"', f'if len({v}) > 30 {{ {v} = "" }}', f'w.t = {v}']
            return ['\t'+s.pick(c) for _ in range(n)]
        if r.random() < .8: out.append(hold())
        for _ in range(s.pick([1, 1, 2])):
            y = s.v()
            h = s.pick(['for k in 0..3 {', 'for k in 0..12 {', 'for k in 0..40 {', f'for {y} in {v} {{', f'for {y} in {s.pick(s.txt)} {{', 'if i%2 == 0 {'])
            b = small(s.pick([2, 3, 3, 4]))
            if r.random() < .25: b = ['\tfor j in 0..3 {'] + ['\t'+l for l in small(2)] + ['\t}'] + b
            if ' in x' in h: b.append(f'\tif len({v}) > 90 {{ break }}')
            out += [h]+b+['}']
            if r.random() < .5: out += s.held()
            if r.random() < .3: out.append(hold())
        return out+s.held()
    def held(s):
        return [f'w.sum = (w.sum*3+hs({x}))%1000003' for x in dict.fromkeys(s.txt[-4:])] + [f'w.sum = (w.sum*3+hts({x}))%1000003' for x in s.ar[-2:]]
    def prog(s, rounds):
        r = s.r; out = []; top = []
        if r.random() < .5:
            for _ in range(s.pick([1, 1, 2])):
                x = s.v(); s.txt.append(x); s.var.append(x); top.append(f'var {x} = {s.pick([chr(34)*2, "w.t", "w.ts[0]", chr(34)+"first"+chr(34)])}')
        if r.random() < .5: x = s.v(); s.ro = [x, 'w.nums']; top.append(f'var {x}: [int] = []')
        if r.random() < STORY: top = []; s.txt, s.var, s.ar, s.ro = [], [], [], []; out = s.story(top)
        else:
            for _ in range(s.pick([2, 3, 4, 5, 6])): out += s.line(0)
            if r.random() < .6: out += s.held()
        body = '\n'.join(out)
        for x in s.var: body += f'\nw.sum = (w.sum+hs({x}))%1000003' if f'var {x} ' in '\n'.join(l for l in out if l[0] != '\t') or any(f'var {x} ' in t for t in top) else ''
        ind = lambda t, k: '\n'.join('\t'*k+l for l in t.split('\n'))
        q = r.random(); f = ''
        if q < .45 and not top: call = ind(body, 2)
        elif q < .45 or top and q < .7: call = ind(body, 2)
        else:
            rec = r.random() < .5; body = '\n'.join(top+[body]); top = []
            f = f'fn step(w: W, i: int{", d: int" if rec else ""}) {{\n' + ('\tif d > 0 {\n\t\tstep(w, i, d-1)\n\t\treturn\n\t}\n' if rec else '') + ind(body, 1) + '\n}\n'
            call = f'\t\tstep(w, i{", 1" if rec else ""})'
        need = '\t\tif len(w.ts) < 3 || len(w.ts) > 8 { w.ts = [$"n{i}", "two", w.t] }\n\t\tif len(w.t) > 60 { w.t = w.t[50..] }\n\t\tif len(w.cur.name) > 60 { w.cur.name = "cut" }\n\t\tif len(w.cur.tags) == 0 || len(w.cur.tags) > 6 || len(w.cur.tags[0]) > 60 { w.cur.tags = [w.t] }\n\t\tif len(w.us) > 5 { w.us = w.us[3..] }\n\t\tif len(w.m) > 6 { w.m = {} }\n\t\tif len(w.mt) > 6 { w.mt = {} }\n\t\tfor k in 0..len(w.ts) { if len(w.ts[k]) > 60 { w.ts[k] = w.ts[k][55..] } }\n\t\tif len(w.x[0]) > 6 || len(w.x[0]) == 0 { w.x[0] = ["x"] }\n\t\tif len(w.x[0][0]) > 60 { w.x[0] = ["y"] }\n'
        for x in [t.split()[1] for t in top if ':' not in t]: need += f'\t\tif len({x}) > 60 {{ {x} = "" }}\n'
        # a store in the frame would hide what the loops do: only what the program needs
        code = body+call
        if r.random() < .7:
            of = {'len(w.ts)': 'w.ts', 'len(w.t)': 'w.t ', 'len(w.cur.name)': 'w.cur.name +=', 'len(w.cur.tags)': 'w.cur.tags', 'len(w.us)': 'push(w.us', 'len(w.m)': 'w.m[', 'len(w.mt)': 'w.mt[', 'len(w.x[0])': 'w.x', 'len(w.x[0][0])': 'w.x'}
            need = '\n'.join(l for l in need.split('\n') if not any(f'if {k} ' in l and v not in code for k, v in of.items()) and ('if len(x' not in l or r.random() < .5))
            need += '\n' if need and need[-1] != '\n' else ''
        lean = r.random() < .5
        frame = '\t\tw.sum = (w.sum+hw(w))%1000003\n' if lean and r.random() < .5 else '\t\tw.sum += i\n' if lean else '\t\tlet junk = map(range(0, 40), k => $"{k} {i}")\n\t\tw.sum = (w.sum+hw(w)+len(junk[3]))%1000003\n'
        if lean and 'w.' not in code.replace('w.sum', '').replace('w.nums', ''): need = ''
        return HEAD + f + 'fn main() {\n\tlet w = world()\n' + ''.join('\t'+t+'\n' for t in top) + f'\tfor i in 0..{rounds} {{\n{frame}{need}{call}\n\t\tlet more = map(range(0, 30), k => $"more {{k}} {{i}}")\n\t\tw.sum = (w.sum+len(more[2]))%1000003\n\t\tprint(hw(w), w.sum)\n\t}}\n}}\n'


def deletes(src, seed):
    """DEL=1: the program also deletes arrays, maps and items, so growth takes the blocks that were given back."""
    r = random.Random(seed*7+1)
    src = src.replace('\tlet w = world()\n', '\tlet w = world()\n\tlet gone = [1]\n\tdelete gone\n', 1)
    kinds = ['let z = map(range(0, @), k => k+i)\n\t\tdelete z', 'let z: {int: int} = {}\n\t\tfor k in 0..@ { z[k+i] = k }\n\t\tdelete z', 'let z = [mu(i), mu(i+1)]\n\t\tdelete z', 'let z: {str: str} = {}\n\t\tfor k in 0..@ { z[$"{k}"] = "v" }\n\t\tdelete z', 'let z = mu(i)\n\t\tdelete z']
    at = [i for i in range(len(src)) if src.startswith('\n\t\tlet more = ', i) or src.startswith('\n\t\tw.n = (w.n+hw(w)', i) or src.startswith('\n\t\tw.sum = (w.sum+hw(w)', i)]
    for n, i in enumerate(reversed(at)):
        if r.random() < .7: src = src[:i] + '\n\t\t' + r.choice(kinds).replace('@', r.choice(['2', '5', '9', '40'])).replace('let z', f'let z{n}').replace('z[', f'z{n}[').replace('delete z', f'delete z{n}') + src[i:]
    return src


N, STORY = int(os.environ.get('ROUNDS', '16')), float(os.environ.get('STORY', '.8'))
if os.environ.get('SHOW'):
    print(deletes(P(A).prog(N), A) if os.environ.get('DEL') else P(A).prog(N)); sys.exit()


def run(c, d, t=8):
    e = dict(os.environ, ASAN_OPTIONS='detect_leaks=0', FLEDGE_THREADS='1')
    lim = None if MODE == 'asan' and c[0].endswith('/x') else lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
    try:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=e, preexec_fn=lim)
        return r.returncode, r.stdout[-3000:], r.stderr[-1500:]
    except subprocess.TimeoutExpired:
        return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(deletes(P(seed).prog(N), seed) if os.environ.get('DEL') else P(seed).prog(N))
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if w[0] == 'slow': return seed, 'slow'
        if '"errors"' in w[1]: return seed, 'refused ' + w[1][:400]
        if MODE in ('run', 'trace'): g = run([C, 'run'] + ['--trace'] * (MODE == 'trace') + ['x.fdg'], d)
        else:
            b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 90)
            if b[0]: return seed, 'WRONG build ' + b[1][:200]
            if MODE == 'asan':
                b = run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'x', '-lm', '-pthread'], d, 90)
                if b[0]: return seed, 'refused clang ' + b[2][:200]
            g = run([d + '/x'], d)
        if g[0] == 'slow': return seed, 'slow'
        if (g[0] == 0) != (w[0] == 0) or g[1] != w[1]: return seed, f'WRONG {w[0]} {g[0]} {g[2][:300]}'
        return seed, 'ok' if w[0] == 0 else 'stopped ' + (w[1][-300:] + w[2][:200]).strip().split('\n')[-1]


n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as x:
    for seed, r in x.map(one, range(A, B)):
        k = r.split()[0]; n[k] = n.get(k, 0) + 1
        if k == 'WRONG' or k != 'ok' and n[k] < 6: print(seed, r, flush=True)
print(n)
