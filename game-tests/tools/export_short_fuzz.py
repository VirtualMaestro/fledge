#!/usr/bin/env python3
"""Exported functions of arithmetic, called from C with values at the edges, against the same calls in `run --interpret`: value, or
the code of the runtime error and that the next call is right again. export_short_fuzz.py FLEDGE SEED COUNT [release|debug|asan]"""
import os, random, re, subprocess, sys, tempfile
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); kind = sys.argv[4] if len(sys.argv) > 4 else 'release'
CT = {'int': 'int32_t', 'long': 'int64_t', 'f64': 'double', 'f32': 'float', 'bool': 'bool', 'u8': 'uint8_t', 'i16': 'int16_t', 'u64': 'uint64_t', 'V': 'V', 'P': 'P'}
NUM = ['int', 'long', 'f64', 'f32', 'u64']
EDGE = {'int': [0, 1, -1, 7, 2**31-1, -2**31, 46341, -100], 'long': [0, 1, -1, 2**63-1, -2**63, 2**40, -77, 2**53+1], 'u64': [0, 1, 2**64-1, 2**63, 12345], 'f64': ['0.0', '-0.0', '1.5', '-2.25', '1e300', '-1e-310', 'inf', '-inf', 'nan', '9.3e18', '2147483648.0', '0.1'],
        'f32': ['0.0', '-0.0', '1.5', '-3.25', '3e38', 'inf', 'nan', '0.1', '16777217.0'], 'bool': [0, 1], 'u8': [0, 1, 255, 100], 'i16': [0, -32768, 32767, -5]}
def prog(r):
    fns = []; nm = [0]
    def ex(t, d, sc):
        vs = [a for a, b in sc if b == t]+[f'{a}.{f}' for a, b in sc if b == 'V' for f, ft in (('x', 'f64'), ('n', 'int')) if ft == t]
        if d <= 0 or r.random() < .15:
            if vs and r.random() < .85: return r.choice(vs)
            return {'int': str(r.choice([0, 1, 3, 1000, 2147483647])), 'long': f'long({r.choice([0, 5, -9, 100000])})', 'u64': f'u64({r.choice([0, 7])})', 'f64': r.choice(['0.5', '2.0', '1e10', '0.0']), 'f32': f'f32({r.choice(["0.5", "3.0"])})', 'bool': r.choice(['true', 'false'])}[t]
        e = lambda u: ex(u, d-1, sc); k = r.randrange(12)
        if t == 'bool':
            u = r.choice(NUM); return r.choice([f'({e(u)}{r.choice(["<", "<=", ">", "==", "!="])}{e(u)})', f'({e("bool")}&&{e("bool")})', f'({e("bool")}||{e("bool")})', f'(!{e("bool")})'])
        if k < 4: return f'({e(t)}{r.choice("+-*")}{e(t)})'
        if k == 4: return f'({e(t)}/{e(t)})' if t in ('f64', 'f32') or r.random() < .5 else f'({e(t)}%{e(t)})'
        if k == 5: return f'{r.choice(["min", "max"])}({e(t)}, {e(t)})'
        if k == 6: return f'({e("bool")} ? {e(t)} : {e(t)})'
        if k == 7 and t in ('int', 'long'): return r.choice([f'({e(t)}&{e(t)})', f'({e(t)}^{e(t)})', f'({e(t)}<<{r.randrange(31)})', f'({e(t)}>>{r.randrange(31)})', f'abs({e(t)})', f'(-{e(t)})'])
        if k == 7 and t in ('f64', 'f32'): return r.choice([f'sqrt({e(t)})', f'abs({e(t)})', f'(-{e(t)})', f'floor({e(t)})', f'{t}(math.sin(f64({e(t)})))', f'{t}(math.ceil(f64({e(t)})))'])
        if k == 8 and t in ('int', 'long', 'f64', 'f32'): return f'{t}({e(r.choice([u for u in NUM if u != "u64" and u != t]))})'
        if k == 9 and fns and [f for f in fns if f[2] == t]: f = r.choice([f for f in fns if f[2] == t]); return f'{f[0]}('+', '.join(ex(p[1], d-2, sc) if p[1] in NUM+['bool'] else next((a for a, b in sc if b == p[1]), None) or f'V {{ x: {ex("f64", 0, sc)}, n: {ex("int", 0, sc)} }}' for p in f[1])+')'
        return e(t)
    for i in range(12):
        ps = [(f'p{j}', r.choice(NUM+['int', 'f64', 'f64', 'bool', 'V'])) for j in range(r.randint(1, 5))]; t = r.choice(NUM+['bool', 'V', 'f64'])
        body = ''; sc = list(ps)
        for j in range(r.choice([0, 0, 1, 2])): u = r.choice(NUM); body += f'\tlet x{j} = {ex(u, 2, sc)}\n'; sc.append((f'x{j}', u))
        if r.random() < .25: body += f'\tif {ex("bool", 1, sc)} {{ return {"V { x: "+ex("f64", 1, sc)+", n: 1 }" if t == "V" else ex(t, 1, sc)} }}\n'
        body += f'\treturn {"V { x: "+ex("f64", 2, sc)+", n: "+ex("int", 2, sc)+" }" if t == "V" else ex(t, 3, sc)}\n'
        fns.append((f'f{i}', ps, t, body))
    return fns
def val(t, v, c):
    if t == 'V': return (f'(V){{{val("f64", v[0], c)}, {val("int", v[1], c)}}}' if c else f'V {{ x: {val("f64", v[0], c)}, n: {val("int", v[1], c)} }}')
    if t in ('f64', 'f32'):
        s = {'inf': 'INFINITY', '-inf': '-INFINITY', 'nan': 'NAN'}.get(v, v) if c else {'inf': 'big(1.0)', '-inf': 'big(-1.0)', 'nan': '(big(1.0)-big(1.0))'}.get(v, v if v[0] != '-' else f'(0.0*-1.0)' if v == '-0.0' else f'({v})')
        return (f'({CT[t]})({s})' if c else s if t == 'f64' else f'f32({s})')
    if t == 'bool': return ('true' if v else 'false')
    if t == 'int': return f'(int32_t)({v}LL)' if c else (str(v) if v > -2**31 else '(-2147483647-1)')
    if t == 'long': return (f'({v}LL)' if v > -2**63 else '(-9223372036854775807LL-1)') if c else (f'long({v})' if v > -2**63 else '(long(-9223372036854775807)-long(1))')
    return f'{v}ULL' if c else f'u64({v})'
d = tempfile.mkdtemp(); st = dict(ok=0, refused=0, bad=0, calls=0, errors=0)
for k in range(seed, seed+n):
    r = random.Random(k); fns = prog(r); w = f'{d}/{k}'; os.mkdir(w)
    lib = 'use math\n\nvalue struct V {\n\tx: f64\n\tn: int\n}\n\n'+'\n'.join(f'@export fn {f}({", ".join(a+": "+b for a, b in ps)}) -> {t} {{\n{b}}}\n' for f, ps, t, b in fns)
    calls = [(f, [((r.choice(EDGE['f64']), r.choice(EDGE['int'])) if p[1] == 'V' else r.choice(EDGE[p[1]])) for p in f[1]]) for f in fns for _ in range(12)]
    show = {'int': ('%d', 'x'), 'long': ('%lld', '(long long)x'), 'u64': ('%llu', '(unsigned long long)x'), 'bool': ('%d', 'x')}
    c = '#include "lib.h"\n#include <math.h>\n#include <stdio.h>\n#include <string.h>\nstatic void bits(double x) { unsigned long long b; if (x != x) { printf("nan"); return; } memcpy(&b, &x, 8); printf("%llu", b); }\nstatic int failed(void) { const char *e = lib_error(); if (!e) return 0; const char *p = strstr(e, "FDG1"); printf("%.7s\\n", p ? p : e); return 1; }\nint main(void) {\n'
    for (f, ps, t, _), a in calls:
        c += f'{{ {CT[t]} x = {f}({", ".join(val(p[1], v, True) for p, v in zip(ps, a))}); if (!failed()) {{ '
        c += 'bits(x.x); printf(" %d\\n", x.n);' if t == 'V' else 'bits(x); printf("\\n");' if t in ('f64', 'f32') else f'printf("{show[t][0]}\\n", {show[t][1]});'
        c += ' } }\n'
    open(w+'/lib.fdg', 'w').write(lib); open(w+'/host.c', 'w').write(c+'return 0; }\n')
    b = subprocess.run([fl, 'build', *{'release': ['--release'], 'debug': [], 'asan': ['--asan']}[kind], '--lib', 'static', 'lib.fdg', '-o', 'liblib.a'], cwd=w, capture_output=True, text=True)
    if b.returncode:
        st['refused'] += 1
        if st['refused'] < 3 or 'FDG00' not in b.stdout: print(k, 'refused', b.stdout[:300])
        continue
    b = subprocess.run(['clang', '-w', '-O1', *(['-fsanitize=address'] if kind == 'asan' else []), 'host.c', 'liblib.a', '-lm', '-lpthread', '-o', 'host'], cwd=w, capture_output=True, text=True)
    if b.returncode: print(k, w, 'host does not build', b.stderr[:500]); st['bad'] += 1; continue
    got = subprocess.run([w+'/host'], capture_output=True, text=True, env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'}).stdout.split('\n')
    # one call after the other in the interpreter: each error ends a program, so it runs as tests
    ts = lib.replace('@export ', '')+'\nfn big(x: f64) -> f64 {\n\treturn x*1e308*10.0\n}\n\nfn bits(x: f64) -> str {\n\treturn x!=x ? "nan" : str(long(0)+0)\n}\n\n'
    ts = 'use c\n\n'+ts.replace('str(long(0)+0)', 'str(c.f64_bits(x))') if False else ts
    for i, ((f, ps, t, _), a) in enumerate(calls):
        g = got[i] if i < len(got) else ''; x = f'{f}({", ".join(val(p[1], v, False) for p, v in zip(ps, a))})'
        ts += f'test "{i}" {{\n\tlet x = {x}\n'
        import struct
        def fl_(b, t='f64'):
            if b == 'nan': return None
            v = struct.unpack('d', struct.pack('Q', int(b)))[0]; return v
        def same(e, b):
            if b == 'nan': return f'\tassert {e}!={e}\n'
            v = fl_(b)
            if v in (float('inf'), float('-inf')): return f'\tassert f64({e})==big({"1.0" if v > 0 else "-1.0"})\n'
            return f'\tassert f64({e})=={"(" if v < 0 else ""}{v!r}{")" if v < 0 else ""}{f" && 1.0/f64({e}){chr(60) if str(v)[0] == chr(45) else chr(62)}0.0" if v == 0 else ""}\n'
        if g.startswith('FDG') or g == '': ts += '\tprint("no error", x==x)\n' if t != 'V' else '\tprint("no error", x.n)\n'
        elif t == 'V': b_, n_ = g.split(' '); ts += same('x.x', b_)+f'\tassert x.n=={val("int", int(n_), False)}\n'
        elif t in ('f64', 'f32'): ts += same('x', g)
        elif t == 'bool': ts += f'\tassert x=={"true" if g == "1" else "false"}\n'
        else: ts += f'\tassert x=={val(t, int(g), False)}\n'
        ts += '}\n\n'
    open(w+'/t.fdg', 'w').write(ts)
    x = subprocess.run([fl, 'test', '--interpret', 't.fdg'], cwd=w, capture_output=True, text=True).stdout
    if '"errors"' in x[-3000:] and '"tests"' not in x: print(k, w, 'test refused', x[:300]); st['bad'] += 1; continue
    import json
    last = json.loads(x.strip().split('\n')[-1]); fails = {t_['name']: t_['error'].get('code') for t_ in last.get('tests', []) if not t_['ok']}; bad = []
    for i in range(len(calls)):
        g = got[i] if i < len(got) else ''; st['calls'] += 1
        if g.startswith('FDG'):
            st['errors'] += 1
            if fails.get(str(i)) != g[:7]: bad.append((i, g, fails.get(str(i))))
        elif str(i) in fails: bad.append((i, g, fails[str(i)]))
    if bad: st['bad'] += 1; print(k, w, bad[:4], [(calls[i][0][0], calls[i][1]) for i, *_ in bad[:3]])
    else: st['ok'] += 1; subprocess.run(['rm', '-rf', w])
print(st)
