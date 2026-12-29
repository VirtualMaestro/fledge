#!/usr/bin/env python3
"""Value structs of random layouts, `@c` and plain, against the same code in C: cvalue_fuzz.py FLEDGE SEED COUNT
Changes in place, copies, calls, options, closures, maps; as a program in every mode and as a library called from C."""
import os, random, re, subprocess, sys, tempfile
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
os.chdir(tempfile.mkdtemp())
CT = {'i8': 'int8_t', 'i16': 'int16_t', 'u8': 'uint8_t', 'u16': 'uint16_t', 'u32': 'uint32_t', 'int': 'int32_t', 'long': 'int64_t', 'u64': 'uint64_t', 'f32': 'float', 'f64': 'double', 'bool': 'bool', 'E': 'E'}
VEC = {'vec2': ('f32', 'xy'), 'vec3': ('f32', 'xyz'), 'vec4': ('f32', 'xyzw'), 'ivec2': ('int', 'xy'), 'ivec3': ('int', 'xyz'), 'ivec4': ('int', 'xyzw')}
def leaves(t, D):
    if t in CT: return [('', t)]
    if t in VEC: return [('.'+c, VEC[t][0]) for c in VEC[t][1]]
    if t == 'mat4': return [(f'[{c}].{d}', 'f32') for c in range(4) for d in 'xyzw']
    return [('.'+f+p, u) for f, ft in D[t][1] for p, u in leaves(ft, D)]
def lit(t, D, r):
    if t == 'bool': return r.choice([('true', 'true'), ('false', 'false')])
    if t == 'E': k = r.choice('ABC'); return k, 'E_'+k
    if t in ('f32', 'f64'): v = str(r.randint(-400, 400)/8); return v, v+('f' if t == 'f32' else '')
    if t in CT:
        b = {'i8': 7, 'i16': 15, 'u8': 8, 'u16': 16, 'u32': 32, 'int': 31, 'long': 63, 'u64': 62}[t]; v = r.choice([r.getrandbits(b), r.randint(0, 9), (1 << b)-1]) if b < 63 else r.getrandbits(62)
        if t in ('i8', 'i16', 'int', 'long') and r.random() < .5: v = -v
        return (f'u64({v})', f'{v}ull') if t == 'u64' else (str(v), f'{v}ll')
    if t in VEC: a = [lit(VEC[t][0], D, r) for _ in VEC[t][1]]; return f'{t}({", ".join(x for x, _ in a)})', f'(n{t}){{{", ".join(y for _, y in a)}}}'
    if t == 'mat4': a = [lit('vec4', D, r) for _ in range(4)]; return f'mat4({", ".join(x for x, _ in a)})', f'(nmat4){{{", ".join(y for _, y in a)}}}'
    a = [(f, lit(ft, D, r)) for f, ft in D[t][1]]; return f'{t} {{ {", ".join(f+": "+x for f, (x, _) in a)} }}', f'(N{t}){{{", ".join("."+f+" = "+y for f, (_, y) in a)}}}'
def bump(p, t, z=''):
    if t == 'bool': return f'{p} = !{p}', f'{z or p} = !{z or p};'
    if t == 'E': return f'{p} = B', f'{z or p} = E_B;'
    c = z or p
    if t == 'f32': return f'{p} = {p}*0.5+1.0', f'{c} = {c}*0.5f+1.0f;'
    if t == 'f64': return f'{p} = {p}*0.5+1.0', f'{c} = {c}*0.5+1.0;'
    if t == 'u64': return f'{p} = {p}/u64(2)+u64(1)', f'{c} = {c}/2+1;'
    return f'{p} = {p}/2+1', f'{c} = {c}/2+1;'
def show(p, t):
    if t == 'bool': return f'({p} ? 1 : 0)', p
    if t == 'E': return f'en({p})', p
    if t in ('f32', 'f64'): return f'long({p}*1024.0)', f'{p}*1024'
    return p, p
def one(s):
    r = random.Random(s); D = {}
    for i in range(r.randint(2, 4)):
        fs = []
        for j in range(r.randint(1, 7)):
            t = r.choice(list(CT)+list(CT)+list(VEC)+['mat4']+list(D)*4); fs.append((f'f{j}', t))
        D[f'S{i}'] = (r.random() < .65, fs)
    deep = lambda t: t not in D or (D[t][0] and all(deep(u) for _, u in D[t][1]))  # only then is it the struct of C to its bottom
    fd = 'enum E { A, B, C }\n\nfn en(e: E) -> int = match e { A => 0, B => 1, C => 2 }\n'; nat = 'typedef struct nvec2 { float x, y; } nvec2; typedef struct nvec3 { float x, y, z; } nvec3; typedef struct nvec4 { float x, y, z, w; } nvec4;\ntypedef struct nivec2 { int32_t x, y; } nivec2; typedef struct nivec3 { int32_t x, y, z; } nivec3; typedef struct nivec4 { int32_t x, y, z, w; } nivec4; typedef struct nmat4 { nvec4 x, y, z, w; } nmat4;\n'
    cn = lambda t: CT.get(t) or ('n'+t if t in VEC or t == 'mat4' else 'N'+t)
    host = ''; main = ''; cmain = ''
    for t, (c, fs) in D.items():
        fd += f'\n{"@c " if c else ""}value struct {t} {{\n'+''.join(f'\t{f}: {u}\n' for f, u in fs)+'}\n'
        nat += f'typedef struct N{t} {{ '+' '.join(f'{cn(u)} {f};' for f, u in fs)+f' }} N{t};\n'
    for t, (c, fs) in D.items():
        L = leaves(t, D); k = t[1:]
        fd += f'\nstruct H{t} {{\n\tn: int\n\tv: {t}\n}}\n\nfn pr{k}(s: {t}) {{\n\tprint($"'+' '.join('{'+show('s'+p, u)[0]+'}' for p, u in L)+'")\n}\n'
        fmt = lambda ty, nm: f'static void {nm}(const {ty} *s) {{\n'+''.join(f'\tprintf("%lld ", (long long)({show("s->"+p[1:], u)[1]}));\n' for p, u in L)+'\tprintf("\\n");\n}\n'
        host += fmt(t, 'pr'+t)+fmt('N'+t, 'prN'+t)
        host += f'static void to{t}({t} *d, const N{t} *s) {{ '+(f'FL_STATIC_ASSERT(sizeof({t}) == sizeof(N{t})); memcpy(d, s, sizeof *d);' if deep(t) else ' '.join(f'd->{p[1:]} = s->{p[1:]};' for p, u in L))+' }\n'
        host += f'static void from{t}(N{t} *d, const {t} *s) {{ '+' '.join(f'd->{p[1:]} = s->{p[1:]};' for p, u in L)+' }\n'
        ch = [bump('c'+p, u) for p, u in r.sample(L, min(len(L), r.randint(1, 3)))]
        fd += f'\n@export fn chg{k}(s: {t}) -> {t} {{\n\tvar c = s\n'+''.join(f'\t{a}\n' for a, _ in ch)+'\treturn c\n}\n'
        host += f'static N{t} nchg{k}(N{t} c) {{ '+' '.join(b for _, b in ch)+' return c; }\n'
        host += f'static {t} back{k}(void *ctx, {t} s) {{ N{t} a; {t} b; from{t}(&a, &s); a = nchg{k}(a); to{t}(&b, &a); return b; }}\n'
        F = []; C = []; sub = {}
        def walk(q, ty):
            if ty not in CT: sub.setdefault(ty, []).append(q)
            if ty in D:
                for f, u in D[ty][1]: walk(q+'.'+f, u)
        walk('', t); q = 0
        for _ in range(r.randint(2, 9)):
            q += 1; i, j = r.randrange(3), r.randrange(3); p, u = r.choice(L); w = r.randrange(14); a, b = bump(f'xs[{i}]{p}', u)
            if w <= 1: F.append(a); C.append(b)
            elif w == 2: x, y = bump(f'c{q}{p}', u); F += [f'var c{q} = xs[{i}]', x, f'xs[{j}] = c{q}']; C.append(f'{{ N{t} c{q} = xs[{i}]; {y} xs[{j}] = c{q}; }}')
            elif w == 3: F.append(f'xs[{i}] = xs[{j}]'); C.append(f'xs[{i}] = xs[{j}];')
            elif w == 4:
                T, P = r.choice(list(sub.items())); g, h = r.choice(P), r.choice(P); F.append(f'xs[{i}]{g} = xs[{j}]{h}'); C.append(f'{{ {cn(T) if T not in D else "N"+T} z = xs[{j}]{h}; xs[{i}]{g} = z; }}')
            elif w == 5: F += [f'let c{q} = xs[{i}]', a, f'xs[{j}] = c{q}']; C.append(f'{{ N{t} c = xs[{i}]; {b} xs[{j}] = c; }}')
            elif w == 6: F.append(f'xs[{i}] = chg{k}(xs[{j}])'); C.append(f'xs[{i}] = nchg{k}(xs[{j}]);')
            elif w == 7: x, y = bump(f'xs[i]{p}', u); F += ['for i in 0..len(xs) {', '\t'+x, '}']; C.append(f'for (int i = 0; i < 3; i++) {{ {y} }}')
            elif w == 8: x, y = bump(f'm{q}[7]{p}', u, f'c{p}'); F += [f'let m{q} = {{ 7: xs[{i}], 8: xs[{j}] }}', x, f'xs[{j}] = m{q}[7]', f'xs[{i}] = m{q}[8]']; C.append(f'{{ N{t} c = xs[{i}], e = xs[{j}]; {y} xs[{j}] = c; xs[{i}] = e; }}')
            elif w == 9: F += [f'var o{q}: {t}? = xs[{i}]', a, f'if let v = o{q} {{ xs[{j}] = v }}']; C.append(f'{{ N{t} c = xs[{i}]; {b} xs[{j}] = c; }}')
            elif w == 10: F += [f'let c{q} = xs[{i}]', f'let g{q}: fn(int) -> {t} = k => c{q}', a, f'xs[{j}] = g{q}(1)']; C.append(f'{{ N{t} c = xs[{i}]; {b} xs[{j}] = c; }}')
            elif w == 11: x, y = bump(f'h{q}.v{p}', u, f'c{p}'); F += [f'let h{q} = H{t} {{ n: 1, v: xs[{i}] }}', x, f'xs[{j}] = h{q}.v']; C.append(f'{{ N{t} c = xs[{i}]; {y} xs[{j}] = c; }}')
            elif w == 12: x, y = bump(f'l{q}[0]{p}', u, f'c{p}'); F += [f'let l{q} = map(xs, x => x)', f'push(l{q}, xs[{i}])', f'insert(l{q}, 0, pop(l{q}))', x, f'xs[{j}] = remove(l{q}, 0)']; C.append(f'{{ N{t} c = xs[{i}]; {y} xs[{j}] = c; }}')
            else: F += [f'let l{q} = filter(xs, x => true)', a, f'reverse(l{q})', f'xs[{j}] = l{q}[{i}]']; C.append(f'{{ N{t} c = xs[{2-i}]; {b} xs[{j}] = c; }}')
        fd += f'\n@export fn go{k}(xs: [{t}]) {{\n'+''.join(f'\t{x}\n' for x in F)+'}\n'
        host += f'static void ngo{k}(N{t} *xs) {{\n'+''.join(f'\t{x}\n' for x in C)+'}\n'
        fd += f'\n@export fn opt{k}(s: {t}?, w: int) -> {t}? {{\n\tif let v = s {{\n\t\tif w>0 {{ return chg{k}(v) }}\n\t\treturn v\n\t}}\n\treturn none\n}}\n'
        fd += f'\n@export fn cb{k}(xs: [{t}], f: fn({t}) -> {t}) {{\n\tfor i in 0..len(xs) {{ xs[i] = f(xs[i]) }}\n}}\n'
        V = [lit(t, D, r) for _ in range(3)]
        main += f'\tlet a{k}: [{t}] = [{", ".join(x for x, _ in V)}]\n\tgo{k}(a{k})\n\tfor x in a{k} {{ pr{k}(x) }}\n\tpr{k}(chg{k}(a{k}[1]))\n\tif let v = opt{k}(a{k}[2], 1) {{ pr{k}(v) }}\n\tif let v = opt{k}(none, 1) {{ pr{k}(v) }}\n\tcb{k}(a{k}, chg{k})\n\tfor x in a{k} {{ pr{k}(x) }}\n'
        cmain += f'''	{{ N{t} m[3] = {{ {", ".join(y for _, y in V)} }}; {t} h[3], o; N{t} z; if (lib) {{ for (int i = 0; i < 3; i++) to{t}(&h[i], &m[i]); fl_arr_{t} A = {{ h, 3 }};
		go{k}(A); for (int i = 0; i < 3; i++) pr{t}(&h[i]); o = chg{k}(h[1]); pr{t}(&o); if (opt{k}(&h[2], 1, &o) == 0) pr{t}(&o); if (opt{k}(NULL, 1, &o) == 0) pr{t}(&o);
		fl_fn_{t}__{t} f = {{ back{k}, NULL }}; cb{k}(A, f); for (int i = 0; i < 3; i++) pr{t}(&h[i]); }} else {{
		ngo{k}(m); for (int i = 0; i < 3; i++) prN{t}(&m[i]); z = nchg{k}(m[1]); prN{t}(&z); z = nchg{k}(m[2]); prN{t}(&z); for (int i = 0; i < 3; i++) {{ m[i] = nchg{k}(m[i]); prN{t}(&m[i]); }} }} }}
'''
    fd += '\nfn main() {\n'+main+'}\n'
    return fd, re.sub(r'(\bf\d+)\[(\d)\]', lambda m: m[1]+'.'+'xyzw'[int(m[2])], f'#include "cv{seed}.h"\n#include <stdio.h>\n#include <string.h>\n{nat}\n{host}\nint main(int n, char **v) {{ int lib = n > 1;\n{cmain}	return 0; }}\n')
bad = {}
def no(k, s, *x):
    bad[k] = bad.get(k, 0)+1
    if bad[k] < 4: print('---', k, s, *x)
f = f'cv{seed}'
for s in range(seed, seed+n):
    a, c = one(s); open(f+'.fdg', 'w').write(a); open(f+'_h.c', 'w').write(c); R = lambda *x: subprocess.run(x, capture_output=True, text=True, errors='replace')
    p = R(fl, 'build', '--release', '--lib', 'static', f+'.fdg', '-o', f+'.a')
    if p.returncode: no('build', s, p.stdout[:500]); continue
    p = R('gcc', '-O1', '-w', f+'_h.c', f+'.a', '-lm', '-lpthread', '-ldl', '-o', f+'.host')
    if p.returncode: no('host', s, p.stderr[:700]); continue
    w = R('./'+f+'.host').stdout.replace(' \n', '\n'); R(fl, 'build', '--release', f+'.fdg', '-o', f+'.rel')
    for k, o in (('lib', R('./'+f+'.host', 'lib')), ('release', R('./'+f+'.rel')), ('run', R(fl, 'run', f+'.fdg')), ('interpret', R(fl, 'run', '--interpret', f+'.fdg'))):
        o.stdout = o.stdout.replace(' \n', '\n')
        if o.stdout != w: d = [(i, x, y) for i, (x, y) in enumerate(zip(o.stdout.split('\n'), w.split('\n'))) if x != y][:1]; no(k, s, d, o.stderr[:300], o.stdout[:300] if not w else '')
print(n, bad)
