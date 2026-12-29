#!/usr/bin/env python3
"""Vector and matrix expressions, plain and with every part sent through options, maps, arrays, generic functions,
structs and function values: both must print the same. vector_places_fuzz.py FLEDGE SEED COUNT [MODES]"""
import os, random, subprocess, sys, tempfile
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
modes = (sys.argv[4] if len(sys.argv) > 4 else 'run,interpret').split(',')
Z = {'float': 'f32(0.0)', 'vec2': 'vec2(0.0)', 'vec3': 'vec3(0.0)', 'vec4': 'vec4(0.0)', 'mat3': 'mat3(1.0)', 'mat4': 'mat4(1.0)', 'ivec3': 'ivec3(0)'}
V = {2: 'vec2', 3: 'vec3', 4: 'vec4'}
HEAD = '''struct Out[T] {
	v: T
}

enum Got { G2(vec2), G3(vec3), G4(vec4), M3(mat3), Gf(float) }

fn id[T](x: T) -> T = x
fn opt[T](x: T) -> T? = x
fn res[T](x: T) -> T! = x
fn pick[T](c: bool, a: T, b: T) -> T {
	if c { return a }
	return b
}
fn first[T](xs: [T]) -> T = xs[0]
'''
def carry(e, t, r):
    k = r.randrange(9)
    return [f'id({e})', f'(opt({e}) ?? {Z[t]})', f'(res({e}) ?? {Z[t]})', f'[{e}][0]', f'pick(true, {e}, {Z[t]})', f'pick(false, {Z[t]}, {e})', f'Out {{ v: {e} }}.v', f'first([{e}])', f'({{1: {e}}})[1]'][k]
class Gen:
    def __init__(s, r): s.r = r
    def num(s): return repr(s.r.randint(-24, 24)/8)
    def ex(s, t, d):
        """(plain, carried)"""
        r = s.r
        if d <= 0 or r.random() < .1:
            if t == 'float' and r.random() < .3: x = 'f32('+s.num()+')'; return x, x
            v = r.choice([f'{t}_a', f'{t}_b'] + ([] if t != 'float' else ['p.f']) + ([] if t != 'vec3' else ['p.at']))
            return v, v if r.random() < .3 else (carry(v, t, r) if not v.startswith('p.') else v.replace('p.', r.choice(['id(p).', '[p][0].', '(opt(p) ?? p).', '({1: p})[1].', 'Out { v: p }.v.'])))
        w = lambda f, *a: (f.format(*[x[0] for x in a]), f.format(*[x[1] for x in a]))
        E = lambda t: s.ex(t, d-1)
        if t == 'float':
            c = r.randrange(6); k = r.choice([2, 3, 4])
            if c == 0: o = w('({}).'+r.choice('xyzw'[:k]), E(V[k]))
            elif c == 1: o = w('dot({}, {})', E(V[k]), E(V[k]))
            elif c == 2: o = w('({})['+str(r.randrange(k))+']', E(V[k]))
            elif c == 3: o = w('({}+{})', E(t), E(t)) if r.random() < .5 else w('({}*{})', E(t), E(t))
            elif c == 4: o = w('({})[(one+'+str(r.randrange(k-1))+')]', E(V[k]))
            else: o = w('({})['+str(r.randrange(3))+'].'+r.choice('xyz'), E('mat3'))
        elif t.startswith('vec'):
            k = int(t[3]); c = r.randrange(10)
            if c == 0: o = w('({}'+r.choice('+-*')+'{})', E(t), E(t))
            elif c == 1: o = w('({}*{})', E(t), E('float'))
            elif c == 2: o = w('({}*{})', E('float'), E(t))
            elif c == 3: o = w('(-{})', E(t))
            elif c == 4: j = r.choice([2, 3, 4]); o = w('({}).'+''.join(r.choice('xyzw'[:j]) for _ in range(k)), E(V[j]))
            elif c == 5: o = w(r.choice(['min', 'max'])+'({}, {})', E(t), E(t))
            elif c == 6: o = w('mix({}, {}, {})', E(t), E(t), E('float'))
            elif c == 7: o = w(f'{t}('+', '.join(['{}']*k)+')', *[E('float') for _ in range(k)])
            elif c == 8 and k == 3: o = r.choice([lambda: w('cross({}, {})', E(t), E(t)), lambda: w('({}*{})', E('mat3'), E(t)), lambda: w('({})['+str(r.randrange(3))+']', E('mat3'))])()
            elif c == 8: o = w('abs({})', E(t))
            else: o = w(f'{t}('+'{})', E('float')) if k < 4 else w('vec4({}, {})', E('vec3'), E('float'))
        else:
            c = r.randrange(4)
            o = [lambda: w('({}*{})', E(t), E(t)), lambda: w('transpose({})', E(t)), lambda: w('({}+{})', E(t), E(t)), lambda: w('mat3({}, {}, {})', *[E('vec3') for _ in range(3)])][c]()
        return o[0], carry(o[1], t, r) if r.random() < .35 else o[1]
    def show(s, t, v): return ', '.join(f'{v}.{c}' for c in 'xyzw'[:int(t[3])]) if t.startswith('vec') else v if t == 'float' else ', '.join(f'{v}[{i}].{c}' for i in range(3) for c in 'xyz')
def prog(r):
    g = Gen(r); T = ['float', 'vec2', 'vec3', 'vec4', 'mat3']
    top = ''.join(f'let {t}_{x}: {t} = ' + ('f32('+g.num()+')' if t == 'float' else f'{t}('+', '.join(g.num() for _ in range({'v': int(t[3]), 'm': 9}[t[0]]))+')') + '\n' for t in T for x in 'ab')
    a, b, out = [], [], (a_ := None)
    P, C = [], []
    for i in range(6):
        t = r.choice(T); x, y = g.ex(t, 3)
        if r.random() < .4 and t in ('vec2', 'vec3', 'vec4'):
            # stores: in a variable, and in an item of a map
            z, zz = g.ex(t, 1); f, ff = g.ex('float', 1); op = r.choice(['+=', '-=', '*=', '=']); l = r.choice('xyzw'[:int(t[3])]); sw = r.choice(['xy', 'yx'])
            q, qq = g.ex('vec2', 1)
            body = lambda e, z, f, q, v, decl: f'\t{decl}\n\t{v} {op} {z}\n\t{v}.{l} {op} {f}\n\t{v}[one] = {f}\n\t{v}.{sw} {op} {q}\n\t{v} *= {f}\n\tprint({g.show(t, v)})\n'
            P.append(body(x, z, f, q, f's{i}', f'var s{i}: {t} = {x}'))
            C.append(r.choice([lambda: body(y, zz, ff, qq, f's{i}[1].v', f'var s{i} = {{1: Out {{ v: {y} }}}}'), lambda: body(y, zz, ff, qq, f's{i}', f'var s{i} = id({y})'), lambda: body(y, zz, ff, qq, f's{i}[0]', f'var s{i} = opt([{y}]) ?? []')])())
        else:
            P.append(f'\tlet v{i}: {t} = {x}\n\tprint({g.show(t, f"v{i}")})\n')
            k = r.randrange(4); pr = f'print({g.show(t, f"v{i}")})'
            en = {'vec2': 'G2', 'vec3': 'G3', 'vec4': 'G4', 'mat3': 'M3', 'float': 'Gf'}[t]
            C.append([f'\tlet v{i} = {y}\n\t{pr}\n', f'\tif let v{i} = opt({y}) {{ {pr} }}\n', f'\tmatch {en}({y}) {{\n\t\t{en}(v{i}) => {pr}\n\t\t_ => print("no")\n\t}}\n', f'\tfor v{i} in opt([{y}]) ?? [] {{ {pr} }}\n'][k])
    st = 'struct P {\n\tat: vec3\n\tf: float\n}\n\n'
    main = lambda b: 'fn main() {\n\tlet one = len(args())+1\n\tlet p = P { at: vec3_a*2.0, f: 0.5 }\n'+''.join(b)+'}\n'
    return st+HEAD+top+main(P), st+HEAD+top+main(C)
bad = same = 0; why = {}
d = tempfile.mkdtemp()
def run(src, name, mode):
    f = os.path.join(d, name); open(f, 'w').write(src)
    p = subprocess.run([fl, 'run'] + (['--interpret'] if mode == 'interpret' else []) + [f], capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + (p.stderr if p.returncode else '')
for k in range(seed, seed+n):
    p, c = prog(random.Random(k)); rs = [run(p, 'p.fdg', 'run')] + [run(c, 'c.fdg', m) for m in modes]
    if all(x == rs[0] for x in rs) and rs[0][0] == 0: same += 1; continue
    bad += 1
    if bad <= 5:
        open(f'{d}/p{k}.fdg', 'w').write(p); open(f'{d}/c{k}.fdg', 'w').write(c); print(k, f'{d}/c{k}.fdg'); [print('  ', x[0], x[1][:400].replace('\n', ' | ')) for x in rs]
print('same', same, 'bad', bad)
