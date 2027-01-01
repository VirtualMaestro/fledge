#!/usr/bin/env python3
"""Random loops that make data, give it to functions of the program and store it into older data: the functions read it,
fill it, name its parts, or keep it (which must turn the freeing off). Every mode of NEW must print what OLD prints.
Usage: borrow_fuzz.py OLD NEW FROM TO [release]"""
import os, random, subprocess, sys, tempfile
H = '''struct P {
	x: int
	s: str
	tags: [str]
}

struct W {
	a: [int]
	t: [str]
	p: [P]
	g: [[int]]
	m: {str: int}
	mt: {int: str}
	mp: {str: P}
	one: P
	hist: [P]
	rows: [[int]]
	names: [str]
	n: int
}
'''
EMPTY = 'W { a: [], t: [], p: [], g: [], m: {}, mt: {}, mp: {}, one: P { x: 0, s: "", tags: [] }, hist: [], rows: [], names: [], n: 0 }'
TY = {'a': '[int]', 't': '[str]', 'p': '[P]', 'g': '[[int]]', 'm': '{str: int}', 'mt': '{int: str}', 'mp': '{str: P}', 'one': 'P'}
def text(r, v): return r.choice([f'"t"+str({v})', f'str({v}*7)', '"lit"', f'"k"+str({v}%3)', f'long_text("ab", ({v})%40)+"z"', f'long_text("abcdefgh", 700)+str({v})' if r.random() < .15 else f'str({v})'])
def newp(r, v): return f'P {{ x: {v}, s: {text(r, v)}, tags: {r.choice(["[]", "[" + text(r, v) + "]", "[" + text(r, v) + ", " + chr(34) + "q" + chr(34) + "]"])} }}'
def item(r, k, v): return {'a': f'{v}*2', 't': text(r, v), 'p': newp(r, v), 'g': f'[{v}, {v}+1]'}[k]
def make(r, k, v):
    if k in 'atpg' and len(k) == 1: return r.choice(['[]', '[' + item(r, k, v) + ']', '[' + item(r, k, v) + ', ' + item(r, k, v) + ']'] + ([f'array({v}%5+1, {v})'] if k == 'a' else []) + ([f'split("a b c "+str({v}), " ")'] if k == 't' else []))
    if k == 'one': return newp(r, v)
    return '{}'
class Fn:
    def __init__(s, r, i, fns):
        s.r, s.n, s.k = r, f'f{i}', r.choice(list(TY))
        s.w = r.random() < .3                # also gets the world
        s.ret = r.random() < .5
        L = []
        for _ in range(r.randrange(1, 4)): L += s.stmt(fns)
        s.src = f'fn {s.n}(d: {TY[s.k]}, i: int' + (', w: W' if s.w else '') + ')' + (' -> int' if s.ret else '') + ' {\n\tvar z = i\n' + ''.join('\t' + l + '\n' for l in L) + ('\treturn z\n' if s.ret else '\tif z<0 {\n\t\tprint(z)\n\t}\n') + '}\n'
    def call(s, d, i, w): return f'{s.n}({d}, {i}' + (f', {w}' if s.w else '') + ')'
    def stmt(s, fns):
        r, k = s.r, s.k
        same = [f for f in fns if f.k == k and (s.w or not f.w)]
        c = r.random()
        if same and c < .2:
            f = r.choice(same)
            return [f'{"z += " if f.ret else ""}{f.call("d", "z%100", "w")}']
        if c < .28 and s.w: # keeps it, or a part: the loop must not free it
            o = {'a': ['push(w.rows, d)', 'w.a = d'], 't': ['if len(d)>0 {\n\t\tpush(w.names, d[0])\n\t}', 'w.t = d'], 'p': ['if len(d)>0 {\n\t\tpush(w.hist, d[0])\n\t}', 'if len(d)>0 {\n\t\tw.one = d[len(d)-1]\n\t}', 'w.p = d', 'for q in d {\n\t\tpush(w.hist, q)\n\t}', 'if len(d)>0 {\n\t\tpush(w.names, d[0].s)\n\t}'],
                 'g': ['if len(d)>0 {\n\t\tpush(w.rows, d[0])\n\t}', 'for q in d {\n\t\tpush(w.rows, q)\n\t}'], 'm': ['w.m = d'], 'mt': ['if has(d, 1) {\n\t\tpush(w.names, d[1])\n\t}'], 'mp': ['if has(d, "k1") {\n\t\tw.one = d["k1"]\n\t}'], 'one': ['push(w.hist, d)', 'w.one = d', 'push(w.names, d.s)', 'w.t = d.tags']}[k]
            return [r.choice(o)]
        if k in ('a', 't', 'p', 'g'):
            read = {'a': 'q', 't': 'len(q)', 'p': 'q.x+len(q.s)+len(q.tags)', 'g': 'q[0]+len(q)'}[k]
            o = [[f'for q in d {{\n\t\tz += {read}\n\t}}'], ['z += len(d)'], [f'push(d, {item(r, k, "z%50")})'], [f'for k in 0..i%6 {{\n\t\tpush(d, {item(r, k, "k+i%9")})\n\t}}'],
                 [f'if len(d)>1 {{\n\t\td[1] = {item(r, k, "i%77")}\n\t}}'], ['if len(d)>3 {\n\t\tlet q = pop(d)\n\t\t' + f'z += {read}' + '\n\t}'], ['if len(d)>2 {\n\t\treverse(d)\n\t}']]
            if k in ('a', 't'): o += [['sort(d)'], [f'insert(d, 0, {item(r, k, "i%13")})']]
            if k == 'p': o += [[f'for q in d {{\n\t\tq.s = {text(r, "i%31")}\n\t}}'], [f'for q in d {{\n\t\tpush(q.tags, {text(r, "i%31")})\n\t}}'], ['if len(d)>0 {\n\t\tlet q = d[0]\n\t\tq.x += 1\n\t\t' + f'q.tags = [{text(r, "i%19")}]' + '\n\t}'],
                               [f'let e = {newp(r, "i%23")}', f'e.s = {text(r, "i%7")}', 'push(d, e)'], [f'let e = {newp(r, "i%23")}', 'push(d, e)', 'z += e.x'], ['if len(d)>1 {\n\t\td[0] = d[1]\n\t}']]
            if k == 'g': o += [['for q in d {\n\t\tpush(q, i%5)\n\t}'], ['if len(d)>1 {\n\t\td[0] = d[1]\n\t}'], ['let e = [i%9]', 'push(e, 3)', 'push(d, e)']]
            return r.choice(o)
        if k == 'one': return r.choice([['z += d.x+len(d.s)'], [f'd.s = {text(r, "i%31")}'], [f'push(d.tags, {text(r, "i%29")})'], ['for q in d.tags {\n\t\tz += len(q)\n\t}'], ['d.tags = []'], ['let q = d.tags', 'push(q, "al")'], [f'd.s += {text(r, "i%5")}']])
        kk = '"k"+str(i%4)' if k != 'mt' else 'i%4'
        it = {'m': 'i%50', 'mt': text(r, 'i%50'), 'mp': newp(r, 'i%50')}[k]
        read = {'m': 'd[q]', 'mt': 'len(d[q])', 'mp': 'd[q].x'}[k]
        ty = '"k"+str(k)' if k != 'mt' else 'k'
        return r.choice([[f'd[{kk}] = {it}'], [f'for q in keys(d) {{\n\t\tz += {read}\n\t}}'], ['z += len(d)'], [f'for k in 0..i%12 {{\n\t\td[{ty}] = {it}\n\t}}'], [f'if has(d, {kk}) {{\n\t\tremove(d, {kk})\n\t}}']])
SHOW = '''fn long_text(s: str, n: int) -> str {
	var t = ""
	for i in 0..n {
		t += s
	}
	return t
}

fn show(w: W) -> str {
	var s = str(len(w.a))+"/"+str(len(w.hist))+"/"+str(len(w.rows))+":"+join(w.t, ",")+":"+join(w.names, ",")
	for x in w.a {
		s += " "+str(x)
	}
	for q in w.p {
		s += " "+str(q.x)+q.s+join(q.tags, "+")
	}
	for q in w.hist {
		s += " h"+str(q.x)+q.s+join(q.tags, "+")
	}
	for q in w.g {
		for x in q {
			s += " "+str(x)
		}
	}
	for q in w.rows {
		for x in q {
			s += " r"+str(x)
		}
	}
	for k in keys(w.m) {
		s += " "+k+str(w.m[k])
	}
	for k in keys(w.mt) {
		s += " "+str(k)+w.mt[k]
	}
	for k in keys(w.mp) {
		s += " "+k+str(w.mp[k].x)+w.mp[k].s+join(w.mp[k].tags, "+")
	}
	return s+w.one.s+str(w.one.x)+join(w.one.tags, "+")
}

fn hash(s: str) -> int {
	var h = 7
	for c in s {
		h = (h*31+c)%1000003
	}
	return h
}
'''
def program(seed):
    r = random.Random(seed)
    fns = []
    for i in range(r.randrange(2, 7)): fns.append(Fn(r, i, fns))
    body = []
    for b in range(r.randrange(1, 4)):
        f = r.choice(fns); k = f.k; v = f'd{b}'
        L = [f'let {v}: {TY[k]} = {make(r, k, "i%60")}']
        for g in r.choices([g for g in fns if g.k == k], k=r.randrange(1, 4)):
            c = g.call(v, 'i%90', 'w')
            L.append(r.choice([f'z += {c}', f'if {c}>5 {{\n\t\t\tz += 1\n\t\t}}', f'let y{b}{len(L)} = {c}\n\t\tz += y{b}{len(L)}']) if g.ret else c)
        c = r.random()
        if k == 'p' and c < .2: L.append(f'for q in {v} {{\n\t\t\tz += q.x\n\t\t}}')
        store = r.choice([f'w.{k} = {v}'] * 4 + [f'if i%3==0 {{\n\t\t\tw.{k} = {v}\n\t\t}}', f'w.{k} = {v}\n\t\tz += {"len(" + v + ")" if k != "one" else v + ".x"}'] + (['push(w.hist, ' + v + ')'] if k == 'one' else []) + (['push(w.rows, ' + v + ')'] if k == 'a' else []))
        L.append(store)
        if r.random() < .15: L.append(r.choice(fns).call(f'w.{k}', 'i', 'w') if False else f'z += w.n')
        g = [g for g in fns if g.k == k]
        if r.random() < .25: c = r.choice(g).call(f'w.{k}', 'i%33', 'w'); L.append(c if not r.choice(g).ret and False else ('z += ' + c if [x for x in g if c.startswith(x.n + '(')][0].ret else c))
        body += L
    trim = '\t\tif len(w.hist)>6 {\n\t\t\tremove(w.hist, 0)\n\t\t}\n\t\tif len(w.rows)>6 {\n\t\t\tremove(w.rows, 0)\n\t\t}\n\t\tif len(w.names)>6 {\n\t\t\tremove(w.names, 0)\n\t\t}\n'
    loop = '\tvar z = 0\n\tfor i in 0..n {\n' + ''.join('\t\t' + l + '\n' for l in body) + trim + '\t\tif i%STEP==0 {\n\t\t\tprint(hash(show(w)), z%1000)\n\t\t}\n\t\tz %= 1000000\n\t}\n'
    loop = loop.replace('print(hash(show(w)), z%1000)', 'print(str(hash(show(w)))+" "+str(z%1000))')
    if r.random() < .5: main = f'fn main() {{\n\tlet n = int(args()[0])\n\tlet w = {EMPTY}\n{loop}\tprint(hash(show(w)))\n}}\n'
    else: main = f'fn run_it(w: W, n: int) {{\n{loop}}}\n\nfn main() {{\n\tlet w = {EMPTY}\n\trun_it(w, int(args()[0]))\n\tprint(hash(show(w)))\n}}\n'
    return (H + '\n' + '\n'.join(f.src for f in fns) + '\n' + SHOW + '\n' + main).replace('STEP', '17')
def sh(*a):
    try: p = subprocess.run(a, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired: return 'timeout'
    return p.stdout + p.stderr + (f' signal {-p.returncode}' if p.returncode < 0 else '')
def main():
    old, new, lo, hi = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    bad = no = 0
    with tempfile.TemporaryDirectory() as d:
        f = d + '/p.fdg'
        for s in range(lo, hi):
            open(f, 'w').write(program(s))
            want = sh(old, 'run', f, '400')
            if '"ok":false' in want and 'FDG1' not in want:
                no += 1
                if 'V' in os.environ: print(s, want[:300])
                continue
            outs = {'run': sh(new, 'run', f, '400'), 'interpret': sh(new, 'run', '--interpret', f, '400')}
            if 'release' in sys.argv:
                r = sh(new, 'build', '--release', '-o', d + '/p', f)
                outs['release'] = sh(d + '/p', '400')
            for k, v in outs.items():
                if v != want:
                    bad += 1
                    print(f'seed {s} {k}: {v[:200]!r} instead of {want[:200]!r}')
    print(f'{hi - lo} programs, {no} not taken, {bad} wrong')
if __name__ == '__main__': main()
