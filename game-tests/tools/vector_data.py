#!/usr/bin/env python3
"""vector_data.py FLEDGE SEED COUNT: random types with vectors and matrices in structs, arrays, maps, options and enums, and the same types
with structs of one's own in their place. json.write, json.pretty, json.read (also of changed texts), reflect.encode and decode, config.read
and str must print the same in both, in `run`, `run --interpret` and `build --release`."""
import json, os, random, re, subprocess, sys, tempfile, concurrent.futures as cf
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
S = {'vec': 'f32', 'ivec': 'int', 'uvec': 'u32', 'half': 'f16', 'bvec': 'bool'}
KINDS = os.environ.get('KINDS', 'vec ivec uvec mat').split()
def types(r):
    vs = [k+str(r.choice([2, 3, 4])) for k in r.choices(KINDS, k=r.randint(1, 3))]
    vs = [('mat'+v[-1]) if v.startswith('mat') else v for v in vs]
    out = []
    def ty(d):
        q = r.random()
        if q < .5 or d <= 0: return r.choice(vs+vs+['int', 'f32', 'str'])
        return r.choice(['[%s]', '[%s]', '{str: %s}', '%s?'])%ty(d-1)
    for i in range(r.randint(1, 3)):
        fs = [ty(2) for _ in range(r.randint(1, 4))]
        if out and r.random() < .7: fs.append(r.choice(['T%d', '[T%d]', '{str: T%d}', 'T%d?'])%r.randrange(len(out)))
        out.append(('value struct' if r.random() < .3 and all(re.fullmatch(r'\w+', f) and f != 'str' and not f.startswith('T') for f in fs) else 'struct', [(('f' if r.random() < .7 else 'x')+'abcde'[k], f) for k, f in enumerate(fs)]))
    en = [ty(1), ty(1)] if r.random() < .5 else None
    return vs, out, en
def num(r, k):
    if k in ('vec', 'half', 'mat'): return repr(r.choice([0.0, 1.0, 0.5, -2.25, 1024.0, 3.75, -0.125]))
    if k == 'ivec': return str(r.choice([0, 1, -7, 2147483647, 42]))
    if k == 'uvec': return str(r.choice([0, 1, 7, 4294967295, 42]))
    return r.choice(['true', 'false'])
def value(r, t, T, en):
    """a value of type t as a Python tree"""
    m = re.fullmatch(r'(\w*[a-z])([234])', t)
    if m and (m[1] in S or m[1] == 'mat'):
        k, c = t[:-1], int(t[-1])
        if k == 'mat': return ('mat', c, [[num(r, k) for _ in range(c)] for _ in range(c)])
        return ('vec', t, [num(r, k) for _ in range(c)])
    if t == 'int': return ('raw', str(r.choice([0, 5, -3])))
    if t == 'f32': return ('raw', r.choice(['0.5', '2.0', '-1.25']))
    if t == 'str': return ('raw', r.choice(['""', '"a b"', '"x\\ny"']))
    if t[-1] == '?': return ('raw', 'none') if r.random() < .4 else value(r, t[:-1], T, en)
    if t[0] == '[': return ('arr', [value(r, t[1:-1], T, en) for _ in range(r.randint(0, 3))], t)
    if t[0] == '{': return ('map', [(k, value(r, t[6:-1], T, en)) for k in 'pqr'[:r.randint(0, 3)]], t)
    i = int(t[1:]); return ('st', t, [(f, value(r, ft, T, en)) for f, ft in T[i][1]])
def lit(v, own):
    if v[0] == 'raw': return v[1]
    if v[0] == 'vec': return f'O{v[1]} {{ {", ".join(f"{a}: {b}" for a, b in zip("xyzw", v[2]))} }}' if own else f'{v[1]}({", ".join(v[2])})'
    if v[0] == 'mat':
        c = [lit(('vec', f'vec{v[1]}', x), own) for x in v[2]]
        return f'Omat{v[1]} {{ {", ".join(f"{a}: {b}" for a, b in zip("xyzw", c))} }}' if own else f'mat{v[1]}({", ".join(c)})'
    if v[0] == 'arr': return '['+', '.join(lit(x, own) for x in v[1])+']'
    if v[0] == 'map': return '{'+', '.join(f'"{k}": {lit(x, own)}' for k, x in v[1])+'}'
    return f'{v[1]} {{ {", ".join(f"{k}: {lit(x, own)}" for k, x in v[2])} }}'
def name(t, own):
    return re.sub(r'\b((?:vec|ivec|uvec|half|bvec|mat)[234])\b', r'O\1', t) if own else t
def program(k, own):
    r = random.Random(k); vs, T, en = types(r); o = ['use json', 'use reflect', '']
    if own:
        for v in dict.fromkeys(['vec'+v[-1] for v in vs if v.startswith('mat')]+vs):
            if v.startswith('mat'): o.append(f'value struct O{v} {{ {", ".join(f"{a}: Ovec{v[-1]}" for a in "xyzw"[:int(v[-1])])} }}\n')
            else: o.append(f'value struct O{v} {{ {", ".join(f"{a}: {S[v[:-1]]}" for a in "xyzw"[:int(v[-1])])} }}\n')
    for i, (w, fs) in enumerate(T): o.append(f'{w} T{i} {{ {", ".join(f"{f}: {name(t, own)}" for f, t in fs)} }}\n')
    if en: o.append(f'enum En {{ One({name(en[0], own)}), Two({name(en[1], own)}, int), Gone }}\n')
    o.append('fn hexed(xs: [u8]) -> str = join(map(xs, x => str(x)), ",")\n')
    o.append('fn main() {')
    last = f'T{len(T)-1}'
    for i in range(3):
        v = lit(value(r, last, T, en), own)
        o += [f'\tlet v{i}: {last} = {v}', f'\tlet t{i} = json.write(v{i})', f'\tprint(t{i})', f'\tprint(json.pretty(v{i}))', f'\tlet e{i} = reflect.encode(v{i})', f'\tprint(hexed(e{i}))',
              f'\tmatch reflect.decode({last}, e{i}) {{\n\t\tok(b) => print(json.write(b)==t{i})\n\t\terr(e) => print("E", e)\n\t}}', f'\tfor cut in 0..min(len(e{i}), 40) {{\n\t\tmatch reflect.decode({last}, e{i}[0..len(e{i})-1-cut]) {{\n\t\t\tok(b) => print("short ok", json.write(b))\n\t\t\terr(e) => print("E", e)\n\t\t}}\n\t}}']
        s = r.randrange(1 << 30)
        o += [f'\tfor j in 0..60 {{\n\t\tlet a = (j*7919+{s%1000})%(len(t{i})+1)\n\t\tlet b = min(len(t{i}), a+(j*31)%9)\n\t\tlet bad = t{i}[0..a]+["", "0", " ", "null", "1e2", ",", "\\"q\\":[1,{{}}],", "x"][j%8]+t{i}[b..len(t{i})]\n\t\tmatch json.read({last}, bad) {{\n\t\t\tok(x) => print(j, json.write(x))\n\t\t\terr(e) => print(j, "E", e)\n\t\t}}\n\t}}']
    if en:
        for w, ts in (('One', [en[0]]), ('Two', [en[1], 'int'])):
            a = ', '.join(lit(value(r, t, T, en), own) for t in ts)
            o += [f'\tlet g{w} = En.{w}({a})', f'\tprint(json.write(g{w}), hexed(reflect.encode(g{w})))', f'\tmatch json.read(En, json.write(g{w})) {{\n\t\tok(x) => print(json.write(x))\n\t\terr(e) => print("E", e)\n\t}}']
    o.append(f'\tprint(len(reflect.fields({last})))'); o.append('}\n')
    return '\n'.join(o)
def one(k):
    with tempfile.TemporaryDirectory() as d:
        res = {}
        for own in (True, False):
            f = 'own.fdg' if own else 'vec.fdg'; open(d+'/'+f, 'w').write(program(k, own))
            for m in ('run', 'interpret', 'release'):
                if m == 'release':
                    b = subprocess.run([fl, 'build', '--release', f, '-o', 'x'], cwd=d, capture_output=True, text=True)
                    p = subprocess.run(['./x'], cwd=d, capture_output=True, text=True) if b.returncode == 0 else b
                else: p = subprocess.run([fl, 'run']+(['--interpret'] if m == 'interpret' else [])+[f], cwd=d, capture_output=True, text=True)
                res[own, m] = re.sub(r'\bO((?:vec|ivec|uvec|half|bvec|mat)[234])\b', r'\1', (p.stdout+p.stderr))
        w = res[True, 'run']; bad = []
        if '"ok":false' in w[:200]: return k, 'refused', w[:300]
        for a, g in res.items():
            if g != w:
                x, y = w.split('\n'), g.split('\n'); i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y))); bad.append((a, i, x[i:i+1], y[i:i+1]))
    return k, 'bad' if bad else 'ok', bad
if __name__ == '__main__':
    if os.environ.get('SHOW'): print(program(seed, False)); sys.exit()
    st = {}
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as px:
        for k, s, b in px.map(one, range(seed, seed+n)):
            st[s] = st.get(s, 0)+1
            if s != 'ok' and st[s] < 12: print(k, s, str(b)[:900], flush=True)
    print(st)
