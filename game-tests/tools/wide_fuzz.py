#!/usr/bin/env python3
"""wide_fuzz.py FLEDGE SEED COUNT: loops over arrays of every number type that a C compiler turns into vector code: arithmetic, reductions,
overlapping items, conditions, errors in the middle (overflow, bounds, division, narrow stores). `build --release`, the same with --wide
(and FLEDGE_NO_ASM=1), with --native, and `run` must print what `run --interpret` prints. SHOW=1 prints a program."""
import os, random, re, subprocess, sys, tempfile, concurrent.futures as cf
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
T = {'int': 'int', 'long': 'long', 'f64': 'f64', 'f32': 'f32', 'u8': 'int', 'i16': 'int', 'u32': 'long', 'u16': 'int', 'i8': 'int', 'u64': 'u64', 'bool': 'bool'}
RANGE = {'u8': (0, 255), 'i16': (-32768, 32767), 'u16': (0, 65535), 'i8': (-128, 127), 'u32': (0, 2**32-1)}
def prog(r):
    N = r.choice([1, 3, 7, 8, 15, 16, 17, 31, 33, 64, 100, 257]); ks = list(T); arrs = [(f'a{i}', r.choice(['int', 'f64', 'f32', 'f64', 'f32']+ks)) for i in range(r.randint(2, 5))]; o = []; mode = r.choice(['', '', '', 'checked', 'unchecked'])
    danger = r.random() < .5
    def lit(t):
        if t in ('f64', 'f32'): return r.choice(['0.5', '2.0', '-1.5', '0.0', '3.25', '1e3'])
        if t == 'u64': return f'u64({r.choice([1, 3, 7, 1000])})'
        return str(r.choice([1, 2, 3, 5, 7, 100, 1000 if t != 'int' or danger else 11]))
    def item(t, i='i'):
        c = [a for a, k in arrs if T[k] == t]
        if not c: return None
        x = r.choice([i]*8+[f'(n-1-{i})', f'{i}/2', f'max({i}-1, 0)', f'min({i}+1, n-1)']+([f'{i}+1', f'{i}*2'] if danger and r.random() < .15 else [])); return f'{r.choice(c)}[{x}]'
    def ex(t, d, vs):
        cand = [v for v, k in vs if k == t]
        if d <= 0 or r.random() < .2:
            q = [x for x in (item(t), r.choice(cand) if cand else None) if x]
            if q and r.random() < .85: return r.choice(q)
            return lit(t) if t != 'bool' else r.choice(['true', 'i%2==0', 'i<n/2'])
        e = lambda u: ex(u, d-1, vs); k = r.randrange(10)
        if t == 'bool':
            u = r.choice(['int', 'f64', 'f32', 'long']); return f'({e(u)}{r.choice(["<", "<=", ">", "==", "!="])}{e(u)})' if r.random() < .75 else f'({e("bool")}{r.choice(["&&", "||"])}{e("bool")})'
        if t in ('f64', 'f32'):
            if k < 5: return f'({e(t)}{r.choice("+-*/")}{e(t)})'
            if k == 5: return f'{r.choice(["min", "max"])}({e(t)}, {e(t)})'
            if k == 6: return r.choice([f'sqrt(abs({e(t)}))', f'abs({e(t)})', f'floor({e(t)})', f'(-{e(t)})'])
            if k == 7: return f'({e("bool")} ? {e(t)} : {e(t)})'
            return f'{t}({e(r.choice([u for u in ("int", "long", "f64", "f32") if u != t]))})'
        if k < 3: return f'({e(t)}{r.choice("+-" if not danger else "+-*")}{e(t)})'
        if k == 3: return f'({e(t)}{r.choice("&|^")}{e(t)})'
        if k == 4: return f'({e(t)}{r.choice(["<<", ">>"])}{r.randrange(1, 5)})'
        if k == 5: return f'{r.choice(["min", "max"])}({e(t)}, {e(t)})'
        if k == 6: return f'({e("bool")} ? {e(t)} : {e(t)})'
        if k == 7: return f'({e(t)}{r.choice("/%")}{r.choice([2, 3, 7, 16]) if t != "u64" else "u64(5)"})' if r.random() < .8 else f'({e(t)}/{e(t)})' if danger else e(t)
        if k == 8 and t != 'u64': return f'abs({e(t)})'
        if t == 'long': return f'long({e("int")})'
        return e(t)
    def fit(k, x):
        if k in RANGE and not (danger and r.random() < .1): a, b = RANGE[k]; return f'({x})&{b}' if a == 0 else f'min(max({x}, {a}), {b})'
        return x
    for i in range(r.randint(1, 3)):
        red = [(f's{j}', r.choice(['int', 'long', 'f64', 'f32', 'f64'])) for j in range(r.choice([0, 1, 1, 2]))]
        b = [f'\tvar {v}: {k} = {lit(k)}' for v, k in red]; b.append(r.choice(['\tfor i in 0..n {', '\tfor i in 0..n {', '\tfor i in 1..n {', '\tvar i = 0\n\twhile i<n {', '\tfor i in 0..n step 2 {', '\tfor i in 0..n step 3 {']) if True else ''); w = 'while' in b[-1]
        b[-1] = b[-1].replace(' step 2', '/2').replace(' step 3', '/3'); vs = []
        for j in range(r.randint(1, 3)):
            q = r.random()
            if q < .3: k = r.choice(['int', 'f64', 'f32', 'long']); b.append(f'\t\tlet x{j} = {ex(k, 2, vs)}'); vs.append((f'x{j}', k))
            elif q < .5 and red: v, k = r.choice(red); b.append(f'\t\t{v} {r.choice(["+=", "+=", "-="]) if r.random() < .7 else "="} {ex(k, 2, vs)}' if r.random() < .7 else f'\t\t{v} = {r.choice(["min", "max"])}({v}, {ex(k, 1, vs)})')
            else:
                a, k = r.choice(arrs); x = r.choice(['i']*8+['n-1-i', 'i/2']+(['i+1'] if danger else [])); s = f'{a}[{x}] = {fit(k, ex(T[k], 3, vs))}'
                b.append(f'\t\tif {ex("bool", 1, vs)} {{ {s} }}' if r.random() < .3 else '\t\t'+s)
        if w: b.append('\t\ti += 1')
        b.append('\t}'); b.append('\tprint('+(', '.join(v for v, _ in red) or '"done"')+')')
        o.append((f'f{i}', b))
    init = {'f64': 'f64(i%13)*0.75-3.0', 'f32': 'f32(i%11)*0.5-2.0', 'int': '(i*37+seed)%201-100', 'long': 'long(i*91+seed)%1000-500', 'u8': '(i*37+seed)%256', 'i16': '(i*371+seed)%60000-30000', 'u16': '(i*371+seed)%65536', 'i8': '(i*31+seed)%256-128', 'u32': 'long(i)*100000007%4294967296', 'u64': 'u64(i*17+seed)', 'bool': 'i%3==seed%3'}
    sp = {'f64': ['1.0/zero', '-1.0/zero', 'zero/zero', '-0.0', '1e308'], 'f32': ['f32(1.0/zero)', 'f32(zero/zero)', '-0.0', '3e38'], 'int': ['2147483647', '-2147483647-1'], 'long': ['9223372036854775807'], 'u32': ['4294967295'], 'u64': ['u64(-1)']}
    ps = ', '.join(f'{a}: [{k}]' for a, k in arrs); src = ''
    for f, b in o:
        if mode: b = [b[0] if False else f'\t{mode} {{']+['\t'+x for x in b]+['\t}']
        src += f'fn {f}({ps}, n: int) {{\n'+'\n'.join(b).replace('\n\twhile', '\n\t\twhile' if mode else '\n\twhile')+'\n}\n\n'
    src += 'fn main() {\n\tlet n = len(args())+'+str(N)+'\n\tlet seed = '+str(r.randrange(99))+'\n\tlet zero = f64(len(args()))\n'
    for a, k in arrs:
        src += f'\tlet {a}: [{k}] = array(n, {"false" if k == "bool" else "0.0" if k[0] == "f" else "u64(0)" if k == "u64" else "0"})\n\tfor i in 0..n {{ {a}[i] = {init[k]} }}\n'
        if k in sp and r.random() < (.5 if k[0] == 'f' else .15 if danger else 0):
            for _ in range(r.randint(1, 2)): src += f'\t{a}[{r.randrange(N)}] = {r.choice(sp[k])}\n'
    src += '\tfor round in 0..2 {\n'+''.join(f'\t\t{f}({", ".join(a for a, _ in arrs)}, n)\n' for f, _ in o)+'\t}\n'
    for a, k in arrs: src += f'\tfor x in {a} {{ print(x) }}\n'
    return src+'}\n'
def run(c, d, env={}, t=60):
    try: r = subprocess.run(c, cwd=d, capture_output=True, text=True, timeout=t, env={**os.environ, **env})
    except subprocess.TimeoutExpired: return 'slow'
    o = r.stdout+r.stderr; m = re.search(r'"code":"(FDG1\d+)".*?"at":"([^"]*)"', o); out = re.sub(r'-nan', 'nan', re.sub(r'\{"ok":false.*', '', o, flags=re.S)); return out, m and m[1], r.returncode
def one(k):
    src = prog(random.Random(k))
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg', 'w').write(src); w = run([fl, 'run', '--interpret', 'x.fdg'], d)
        if w == 'slow' or (w[2] and not w[1]):
            c = subprocess.run([fl, 'check', 'x.fdg'], cwd=d, capture_output=True, text=True).stdout; return k, 'refused', c[:300]
        bad = []; res = {'run': run([fl, 'run', 'x.fdg'], d)}
        for name, a in (('release', []), ('wide', ['--wide']), ('native', ['--native'])):
            b = subprocess.run([fl, 'build', '--release', *a, 'x.fdg', '-o', name], cwd=d, capture_output=True, text=True)
            if b.returncode: bad.append((name, b.stdout[:300])); continue
            res[name] = run(['./'+name], d)
            if name == 'wide': res['wide-no-asm'] = run(['./wide'], d, {'FLEDGE_NO_ASM': '1'})
        for name, g in res.items():
            if g[:2] != w[:2]:
                a, b = w[0].split('\n'), g[0].split('\n'); at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))); bad.append((name, w[1], g[1], at, a[at:at+1], b[at:at+1]))
    return k, 'bad' if bad else 'error' if w[1] else 'ok', bad
if os.environ.get('SHOW'): print(prog(random.Random(seed))); sys.exit()
st = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as px:
    for k, s, b in px.map(one, range(seed, seed+n)):
        st[s] = st.get(s, 0)+1
        if s == 'bad' or s == 'refused' and st[s] < 6: print(k, s, b, flush=True)
print(st)
