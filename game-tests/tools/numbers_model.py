#!/usr/bin/env python3
"""Integers of every size against exact arithmetic (spec/numbers.md): numbers_model.py FLEDGE SEED COUNT
Each program has 60 tests: an expression over variables gives the value of the model or stops with its error."""
import json, os, random, subprocess, sys
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
B = {'int': (32, 1), 'long': (64, 1), 'u64': (64, 0), 'i128': (128, 1), 'u128': (128, 0)}
SM = {'i8': (8, 1), 'i16': (16, 1), 'u8': (8, 0), 'u16': (16, 0), 'u32': (32, 0)}
class Err(Exception): pass
def rng(t): b, s = {**B, **SM}[t]; return (-(1 << b-1), (1 << b-1)-1) if s else (0, (1 << b)-1)
def wrap(v, t): b, s = {**B, **SM}[t]; v &= (1 << b)-1; return v-(1 << b) if s and v >> b-1 else v
def fit(v, t, m):
    lo, hi = rng(t)
    if lo <= v <= hi: return v
    if m == 'checked' or (m is None and t == 'int'): raise Err('FDG1017')
    return wrap(v, t)
def wide(a, b): return b if a == 'int' or (a == 'long' and b == 'i128') or (a == 'u64' and b in ('i128', 'u128')) else a
class G:
    def __init__(g, r): g.r = r; g.vars = {}; g.k = 0; g.pre = []
    def val(g, t):
        lo, hi = rng(t); r = g.r
        v = r.choice([r.randint(-9, 9), r.randint(-9, 9), lo, hi, lo+r.randint(0, 3), hi-r.randint(0, 3), r.randint(lo, hi), r.randint(-70000, 70000), 1 << r.randrange(0, {**B, **SM}[t][0]-1), r.randint(-(1 << 31), (1 << 31)-1)])
        return max(lo, min(hi, v))
    def lit(g, v, t):
        if t == 'int': return str(v) if v != -(1 << 31) else '(-2147483647-1)'
        if t == 'long' and v == -(1 << 63): return '(-9223372036854775807-1)'
        if t in ('i128', 'u128') or t == 'u64': return f'{t}("{v}")'
        return str(v)
    def var(g, t):
        L = [k for k, x in g.vars.items() if x[0] == t]
        if len(L) < 3:
            k = f'{t[0]}{g.k}'; g.k += 1; v = g.val(t); g.vars[k] = (t, v)
            g.pre.append(f'	var {k}: {t} = {g.lit(v, t)}'+('' if g.r.random() < .5 else f'\n	if len(args())>90 {{ {k} = {g.lit(0, t)} }}')); return k
        return g.r.choice(L)
    # a tree: (kind, type, ...)
    def ex(g, t, d):
        r = g.r
        if d <= 0 or r.random() < .12:
            q = r.random()
            if t in ('long', 'i128') and q < .3: return ('var', 'int', g.var('int'))
            if t == 'u128' and q < .4: return ('var', 'u64', g.var('u64'))
            if t == 'i128' and q < .5: return ('var', 'long', g.var('long'))
            if t in ('int', 'long') and q < .5: return ('lit', 'int', r.choice([0, 1, 2, 3, 7, 10, 255, 65536, 2147483647]))
            return ('var', t, g.var(t))
        k = r.random()
        if k < .45:
            op = r.choice('+-*'); a = g.ex(t, d-1); b = g.ex(t, d-1); return ('bin', wide(a[1], b[1]) if a[1] != b[1] else a[1], op, a, b)
        if k < .56:
            a = g.ex(t, d-1); b = g.ex(t, d-1); return ('bin', wide(a[1], b[1]) if a[1] != b[1] else a[1], r.choice('/%'), a, b)
        if k < .66:
            a = g.ex(t, d-1); b = g.ex(t, d-1); return ('bin', wide(a[1], b[1]) if a[1] != b[1] else a[1], r.choice('&|^'), a, b)
        if k < .75: a = g.ex(t, d-1); return ('shift', a[1], r.choice(['<<', '>>']), a, g.ex('int', d-2))
        if k < .80 and t in ('int', 'long', 'i128'): a = g.ex(t, d-1); return ('neg', a[1], a)
        if k < .84 and t in ('int', 'long', 'i128'): a = g.ex(t, d-1); return ('abs', a[1], a)
        if k < .90: f = r.choice(list(B)); return ('conv', t, g.ex(f, d-1))
        if k < .96: a = g.ex(t, d-1); return (r.choice(['checked', 'unchecked']), a[1], a)
        a = g.ex(t, d-1); b = g.ex(t, d-1); return ('var', a[1], g.var(a[1])) if a[1] != b[1] else ('min' if r.random() < .5 else 'max', a[1], a, b)
    def src(g, e):
        k = e[0]
        if k == 'var': return e[2]
        if k == 'lit': return str(e[2])
        if k in ('bin', 'shift'): return f'({g.src(e[3])}{e[2]}{g.src(e[4])})'
        if k == 'neg': return f'(-{g.src(e[2])})' if g.src(e[2])[0] != '-' else f'(-({g.src(e[2])}))'
        if k == 'conv': return f'{e[1]}({g.src(e[2])})'
        if k in ('min', 'max'): return f'{k}({g.src(e[2])}, {g.src(e[3])})'
        return f'{k}({g.src(e[2])})'
    # the value of e where `want` is wanted, in mode m: (type, value)
    def ev(g, e, want, m):
        k, t = e[0], e[1]
        T = wide(t, want) if want else t
        if want and T != want and wide(want, T) != T: T = t
        if k == 'var': return T, g.vars[e[2]][1]
        if k == 'lit': return T, e[2]
        if k == 'bin':
            a = g.ev(e[3], T, m)[1]; b = g.ev(e[4], T, m)[1]; o = e[2]
            if o in '/%':
                if b == 0: raise Err('FDG1002')
                if b == -1 and a == rng(T)[0] and a: raise Err('FDG1003')
                q = abs(a)//abs(b); q = -q if (a < 0) != (b < 0) else q; return T, q if o == '/' else a-q*b
            if o in '&|^': return T, wrap(a & b if o == '&' else a | b if o == '|' else a ^ b, T)
            return T, fit(a+b if o == '+' else a-b if o == '-' else a*b, T, m)
        if k == 'shift':
            a = g.ev(e[3], T, m)[1]; s = g.ev(e[4], None, m)[1] & ({**B}[T][0]-1); return T, wrap(a << s, T) if e[2] == '<<' else a >> s
        if k == 'neg': return T, fit(-g.ev(e[2], T, m)[1], T, m)
        if k == 'abs': return T, fit(abs(g.ev(e[2], T, m)[1]), T, m)
        if k in ('checked', 'unchecked'): t2, v = g.ev(e[2], None, k); return T, v
        if k in ('min', 'max'): a = g.ev(e[2], T, m)[1]; b = g.ev(e[3], T, m)[1]; return T, (min if k == 'min' else max)(a, b)
        # conversion: the inside is computed as wide as the target
        f = e[2][1]; w = {('int', 'long'): 'long', ('int', 'u64'): 'long', ('int', 'i128'): 'i128', ('long', 'i128'): 'i128', ('int', 'u128'): 'i128', ('long', 'u128'): 'i128', ('u64', 'u128'): 'u128', ('u64', 'i128'): 'i128'}.get((f, t)); f, v = g.ev(e[2], w, m)
        lo, hi = rng(t)
        if lo <= v <= hi: return T, v
        if m == 'checked': raise Err('FDG1017')
        if m == 'unchecked': return T, wrap(v, t)
        if t == 'int' or (f in ('i128', 'u128') and t == 'long'): raise Err('FDG1017')
        return T, wrap(v, t)
if __name__ == '__main__':
    bad = {}; tot = err = 0
    for s in range(seed, seed+n):
        r = random.Random(s); out = 'struct Small {\n'+''.join(f'\t{t}: {t}\n' for t in SM)+'}\n'; T = []
        for i in range(60):
            g = G(r); t = r.choice(list(B)); e = g.ex(t, r.randint(1, 4)); small = r.choice(list(SM)) if t == 'int' and r.random() < .3 else None
            how = r.choice(['str', 'let', 'let'])
            try:
                v = g.ev(e, 'long' if small == 'u32' else t if how == 'let' or small else None, None)[1]
                if small: v = fit(v, small, 'checked')
                w = str(v)
            except Err as x: w = x.args[0]
            c = g.src(e)
            if small: b = f'	let s = Small {{ i8: 0, i16: 0, u8: 0, u16: 0, u32: 0 }}\n	s.{small} = {c}\n	let z = str(s.{small})'
            elif how == 'let': b = f'	let q: {t} = {c}\n	let z = str(q)'
            else: b = f'	let z = str({c})'
            pre = '\n'.join(g.pre); T.append((w, pre+'\n'+b)); out += f'\ntest "{i}" {{\n{pre}\n{b}\n	assert z=="{w}"\n}}\n'
        f = f'nu{seed}.fdg'; open(f, 'w').write(out); R = []
        for m in ([], ['--interpret']):
            p = subprocess.run([fl, 'test', *m, f], capture_output=True, text=True)
            try: j = json.loads(p.stdout); assert j['passed']+j['failed'] == 60; R.append({x['name']: x['error'] for x in j['tests']})
            except Exception:
                R.append(None)
                if 'does not fit in' in p.stdout: continue  # a constant that never fits
                bad['refused'] = bad.get('refused', 0)+1
                if bad['refused'] < 6 and 'does not fit in' not in p.stdout: print('refused', s, p.stdout[:500], p.stderr[:200])
        if None in R:
            continue
        if R[0] != R[1]:
            bad['modes'] = bad.get('modes', 0)+1; print('modes', s, [(k, R[0].get(k), R[1].get(k)) for k in {**R[0], **R[1]} if R[0].get(k) != R[1].get(k)][:3])
        for i, (w, b) in enumerate(T):
            tot += 1; err += w[0] == 'F'; g = R[0].get(str(i)); g = g and g['code']
            if g != (w if w[0] == 'F' else None):
                bad['value'] = bad.get('value', 0)+1
                if bad['value'] < 8: print(f'--- {s}/{i} want {w} got {g} {R[0].get(str(i), {}).get("message", "")}\n{b}')
        if '--release' not in sys.argv: continue
        # the same as a release build under UBSan: all that give a value in one run, each that stops in its own
        o = out.split('\ntest ')[0]+''.join(f'\nfn t{i}() {{\n{b}\n\tprint({i}, z)\n}}\n' for i, (w, b) in enumerate(T))
        o += '\nfn main() {\n\tlet k = int(args()[0])\n'+''.join(f'\tif k=={i}||k<0 {{ t{i}() }}\n' if w[0] != 'F' else f'\tif k=={i} {{ t{i}() }}\n' for i, (w, b) in enumerate(T))+'}\n'
        q = f'nr{seed}'; open(q+'.fdg', 'w').write(o); p = subprocess.run([fl, 'build', '--release', q+'.fdg', '-o', q, '--emit-c', q+'.c'], capture_output=True, text=True)
        if p.returncode: print('release', s, p.stdout[:400]); bad['build'] = bad.get('build', 0)+1; continue
        subprocess.run(['clang', '-O1', '-fsanitize=undefined', '-fno-sanitize-recover=undefined', '-fwrapv', '-w', q+'.c', '-o', q+'u', '-lm', '-pthread', '-ldl'])
        for b in ('./'+q, f'./{q}u'):
            p = subprocess.run([b, '-1'], capture_output=True, text=True); w = ''.join(f'{i} {w}\n' for i, (w, _) in enumerate(T) if w[0] != 'F')
            if p.stdout != w: bad['release'] = bad.get('release', 0)+1; print('release', b, s, [x for x in zip(p.stdout.split('\n'), w.split('\n')) if x[0] != x[1]][:2], p.stderr[:300])
            for i, (w, _) in enumerate(T):
                if w[0] == 'F':
                    p = subprocess.run([b, str(i)], capture_output=True, text=True)
                    if f'"{w}"' not in p.stderr+p.stdout: bad['release'] = bad.get('release', 0)+1; print('release', b, s, i, w, p.stdout[:100], p.stderr[:300])
    print(tot, 'tests', err, 'stop', bad)
