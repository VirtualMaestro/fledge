#!/usr/bin/env python3
"""Which new values keep memory when a loop puts them into older data: each kind of value in each kind of place, in the loop,
through a `let` and through a function, as a release build: literal_growth.py FLEDGE PEAK_PROGRAM [PART]. Prints what grows."""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
fl, pk = map(os.path.abspath, sys.argv[1:3]); part = sys.argv[3] if len(sys.argv) > 3 else ''
HEAD = '''value struct V {
	x: int
	y: int
}

struct P {
	n: int
	s: str
}

struct Q {
	p: P
	v: V
	at: [int]
}

enum E { Rest, At(V), To(P), Many([int], str) }

fn mk(i: int) -> P {
	return P { n: i, s: $"p{i}" }
}

'''
# type: values of round i
V = {'{int: V}': ['{1: V { x: i, y: 1 }}'], '{str: V}': ['{$"k{i}": V { x: i, y: 1 }}'], '{u64: int}': ['{u64(i): i}'], '{u64: V}': ['{u64(i): V { x: i, y: 1 }}'], '{long: P}': ['{long(i): P { n: i, s: "a" }}'],
 '{int: P}': ['{1: P { n: i, s: $"a{i}" }}', '{1: mk(i)}'], '{int: [int]}': ['{1: [i, 2]}'], '{int: {int: int}}': ['{1: {2: i}}'], '{int: {int: V}}': ['{1: {2: V { x: i, y: 2 }}}'], '{int: E}': ['{1: At(V { x: i, y: 1 })}', '{1: To(mk(i)), 2: Rest}', '{1: Many([i], $"z{i}")}'],
 '{int: P?}': ['{1: none}'], '{int: Q}': ['{1: Q { p: mk(i), v: V { x: i, y: i }, at: [i] }}'], '{int: u128}': ['{1: u128(i)}'], '{str: str}': ['{"a": $"b{i}"}'],
 '[V]': ['[V { x: i, y: 1 }]'], '[P]': ['[P { n: i, s: $"a{i}" }]', '[mk(i), mk(2)]'], '[[V]]': ['[[V { x: i, y: 1 }], []]'], '[{int: V}]': ['[{1: V { x: i, y: 1 }}]'], '[{str: P}]': ['[{"a": mk(i)}]'], '[E]': ['[Rest, At(V { x: i, y: 1 }), To(mk(i)), Many([i], "q")]'],
 '[P?]': ['array(3, none)'], '[u128]': ['[u128(i), u128(2)]'], '[(int) -> int]': [], 'P': ['P { n: i, s: $"a{i}" }', 'mk(i)'], 'Q': ['Q { p: mk(i), v: V { x: i, y: i }, at: [i, 2] }'], 'E': ['To(mk(i))', 'Many([i, 1], $"x{i}")', 'At(V { x: i, y: 1 })'], '[str]': ['[$"a{i}", "b"]', 'split($"a {i}", " ")'], 'str': ['$"a{i}"'],
 '{vec2: int}': [], '[vec3]': ['[vec3(1.0), vec3(float(i))]'], '{int: vec3}': ['{1: vec3(float(i))}'], '{int: mat4}': ['{1: mat4(1.0)}'], '[mat4]': ['[mat4(1.0)]'], '[f16]': ['[f16(1.0)]'], '{int: [vec2]}': ['{1: [vec2(1.0)]}']}
PLACE = {'field': 'w.f = X', 'item': 'w.a[i%3] = X', 'map value': 'w.m[i%3] = X', 'option': 'w.o = X', 'in struct': 'w.b = B { t: X, n: i }', 'deep': 'w.b.t = X', 'push': 'push(w.a, X)\n\tif len(w.a)>5 { remove(w.a, 0) }', 'pop': 'push(w.a, X)\n\tpop(w.a)', 'enum': 'w.e = Has(X)', 'insert': 'insert(w.a, 0, X)\n\tpop(w.a)', 'array of it': 'w.a = [X, X]', 'branch': 'if i%2==0 { w.f = X } else { w.a[0] = X }'}
def zero(t): return 'none' if t == 'P?' else '{}' if t[0] == '{' else '[]' if t[0] == '[' else {'P': 'mk(0)', 'Q': 'Q { p: mk(0), v: V { x: 0, y: 0 }, at: [] }', 'E': 'Rest', 'str': '""'}[t]
def text(t, v, place, how):
    s = HEAD+f'enum H {{ Nil, Has({t}) }}\n\nstruct B {{\n\tt: {t}\n\tn: int\n}}\n\nstruct W {{\n\tf: {t}\n\ta: [{t}]\n\tm: {{int: {t}}}\n\to: {t}?\n\tb: B\n\te: H\n}}\n\nfn make(i: int) -> {t} {{\n\treturn {v}\n}}\n\n'
    b = '\t'+(PLACE[place].replace('X', v) if how in ('loop', 'fn') else f'let x: {t} = {v}\n\t'+PLACE[place].replace('X', 'x') if how == 'let' else PLACE[place].replace('X', 'make(i)'))+'\n'
    s += f'fn step(w: W, i: int) {{\n{b}}}\n\n'
    z = zero(t)
    s += f'fn main() {{\n\tlet n = int(args()[0])\n\tlet w = W {{ f: {z}, a: [{z}, {z}, {z}], m: {{}}, o: none, b: B {{ t: {z}, n: 0 }}, e: Nil }}\n\tfor i in 0..n {{\n'
    return s+('\t\tstep(w, i)\n' if how == 'fn' else b.replace('\t', '\t\t', 1).replace('\n\t', '\n\t\t'))+'\t}\n\tprint(len(w.a), len(w.m), w.b.n)\n}\n'
d = tempfile.mkdtemp()
def one(job):
    k, (t, v, p, how) = job; f = f'{d}/{k}'
    open(f+'.fdg', 'w').write(text(t, v, p, how))
    b = subprocess.run([fl, 'build', '--release', f+'.fdg', '-o', f], capture_output=True, text=True)
    if b.returncode: return f'REFUSED {t} | {v} | {p} | {how}: {b.stdout[60:260]}'
    m = []
    for n in ('40000', '160000'):
        subprocess.run([pk, f, n], capture_output=True, env={**os.environ, 'PEAK': f+'.pk'}); m.append(int(open(f+'.pk').read()))
    os.remove(f)
    return (t, v, p, how, round((m[1]-m[0])/120000)) if m[1]-m[0] > 1500000 else None
jobs = [(t, v, p, how) for t, vs in V.items() for v in vs for p in PLACE for how in ('loop', 'let', 'fn', 'call') if part in t]
with ThreadPoolExecutor(3) as ex: res = [r for r in ex.map(one, enumerate(jobs)) if r]
for r in res: print(r if isinstance(r, str) else ' | '.join(map(str, r[:4]))+f': {r[4]} bytes a round')
print(len(jobs), 'programs,', len(res), 'not flat')
