#!/usr/bin/env python3
"""cstruct_fuzz.py FLEDGE SEED COUNT: random `@c value struct`s with numbers, vectors, enums and structs in them. A C program
has the same structs with its own names and passes an array of them, one struct, and takes one back; Fledge changes single fields and whole
items. C must see what `run --interpret` prints for the same data; `run` and `build --release` of the program too. SHOW=1 prints a program."""
import os, random, subprocess, sys, tempfile, concurrent.futures as cf
fl = os.path.abspath(sys.argv[1]); seed, count = int(sys.argv[2]), int(sys.argv[3])
N = {'bool': 'bool', 'u8': 'uint8_t', 'i8': 'int8_t', 'u16': 'uint16_t', 'i16': 'int16_t', 'u32': 'uint32_t', 'int': 'int32_t', 'long': 'int64_t', 'u64': 'uint64_t', 'f32': 'float', 'f64': 'double'}
V = {'vec2': 2, 'vec3': 3, 'vec4': 4}
def program(r):
    S = []  # name, [(field, type)]
    def ty(): 
        k = r.random()
        if S and k < .25: return r.choice(S)[0]
        if k < .4: return r.choice(list(V))
        if k < .47: return 'Mode'
        return r.choice(list(N))
    for i in range(r.randint(1, 4)): S.append((f'S{i}', [(f'f{k}', ty()) for k in range(r.randint(1, 7))]))
    D = dict(S); top = S[-1][0]
    def leaves(t, path):  # (path, type)
        if t in D: return [x for f, u in D[t] for x in leaves(u, path+[f])]
        return [(path, t)]
    L = leaves(top, [])
    def under(t): return {t} | {x for _, u in D[t] if u in D for x in under(u)}
    S = [x for x in S if x[0] in under(top)]
    def lit(t):
        if t in D: return t+' { '+', '.join(f'{f}: {lit(u)}' for f, u in D[t])+' }'
        if t in V: return f'{t}('+', '.join(f'{r.randint(-8, 8)*.5}' for _ in range(V[t]))+')'
        if t == 'Mode': return 'Mode.'+r.choice('ABC')
        if t == 'bool': return r.choice(['true', 'false'])
        if t in ('f32', 'f64'): return f'{r.randint(-40, 40)*.25}'
        return str(r.randint(0, 50) if t[0] == 'u' else r.randint(-50, 50))
    def c(l): # the same literal in C
        out = l.replace('vec2(', '{').replace('vec3(', '{').replace('vec4(', '{').replace(')', '}').replace('Mode.A', '0').replace('Mode.B', '1').replace('Mode.C', '2')
        for n in D: out = out.replace(n+' {', '{')
        import re
        return re.sub(r'f\d+: ', '', out)
    data = [lit(top) for _ in range(r.randint(1, 5))]
    ops = []
    def op(base):
        p, t = r.choice(L); x = base+'.'+'.'.join(p); same = [q for q, u in L if u == t]; y = base+'.'+'.'.join(r.choice(same))
        if t == 'bool': return r.choice([f'{x} = !{x}', f'{x} = {y}'])
        if t == 'Mode': return r.choice([f'{x} = {y}', f'{x} = Mode.B', f'if {x}==Mode.A {{ {x} = Mode.C }}'])
        if t in V:
            a = 'xyzw'[r.randrange(V[t])]; b = 'xyzw'[r.randrange(V[t])]
            return r.choice([f'{x}.{a} += {y}.{b}', f'{x} = {y}*2.0', f'{x} -= {y}', f'{x}.xy = {y}.yx'])
        if t in ('f32', 'f64'): return r.choice([f'{x} += {y}', f'{x} *= 0.5', f'{x} = {y}-1.0'])
        return r.choice([f'{x} += 1', f'{x} = {y}', f'{x} = {x}/2', f'{x} ^= 1'])
    q = top
    for _ in range(r.randint(2, 9)): ops.append('\t\t'+op('bs[i]'))
    if r.random() < .5: ops.append('\t\tlet t = bs[0]\n\t\tbs[0] = bs[i]\n\t\tbs[i] = t')
    if r.random() < .5: ops.append(f'\t\tvar u = bs[i]\n\t\t{op("u")}\n\t\tbs[len(bs)-1-i] = u')
    r.shuffle(ops); ops = [o.replace('let t ', f'let t{k} ').replace('= t\n', f'= t{k}\n') if 'let t' in o else o for k, o in enumerate(ops)]
    ops = [o if 'let t' not in o else o[:-1]+o[o.index('let t')+4:o.index(' = bs')] for o in ops]
    if sum('var u' in o for o in ops) > 1: ops = [o for o in ops if 'var u' not in o]
    show = lambda b: '$"'+' '.join(f'{{{b}.{".".join(p)}{"."+a if a else ""}}}' if t != 'Mode' else f'{{num({b}.{".".join(p)})}}' for p, t in L for a in ('xyzw'[:V[t]] if t in V else [''])) + '"'
    src = 'enum Mode { A, B, C }\n\nfn num(m: Mode) -> int = m==Mode.A ? 0 : m==Mode.B ? 1 : 2\n\n'+'\n'.join(f'@c value struct {n} {{\n'+''.join(f'\t{f}: {t}\n' for f, t in fs)+'}\n' for n, fs in S)
    src += f'\n@export fn go(bs: [{q}]) {{\n\tfor i in 0..len(bs) {{\n'+'\n'.join(ops)+'\n\t}\n}\n'
    one = [op('b') for _ in range(3)]
    src += f'\n@export fn one(a: {q}) -> {q} {{\n\tvar b = a\n\t'+'\n\t'.join(one)+'\n\treturn b\n}\n'
    src += f'\n@export fn size(bs: [{q}]) -> int {{\n\treturn len(bs)\n}}\n'
    src += f'\nfn main() {{\n\tlet bs = [{", ".join(data)}]\n\tgo(bs)\n\tfor b in bs {{ print({show("b")}) }}\n\tlet o = one(bs[0])\n\tprint({show("o")})\n}}\n'
    ct = lambda f, t: f'{N[t]} {f}' if t in N else f'float {f}[{V[t]}]' if t in V else f'uint8_t {f}' if t == 'Mode' else f'My{t} {f}'
    host = '#include "p.h"\n#include <stdio.h>\n#include <string.h>\n#include <stddef.h>\n'+''.join(f'typedef struct {{ {"; ".join(ct(f, t) for f, t in fs)}; }} My{n};\n_Static_assert(sizeof(My{n}) == sizeof({n}) && _Alignof(My{n}) == _Alignof({n}), "{n}");\n'+''.join(f'_Static_assert(offsetof(My{n}, {f}) == offsetof({n}, {f}), "{n}.{f}");\n' for f, _ in fs) for n, fs in S)
    pr = []
    for p, t in L:
        x = 'b->'+'.'.join(p)
        for k in range(V.get(t, 1)):
            y = x+(f'[{k}]' if t in V else '')
            pr.append(f'puts({y} ? "true" : "false")' if t == 'bool' else f'num({y})' if t in ('f32', 'f64') or t in V else f'printf("%lld\\n", (long long){y})')
    host += 'static void num(double x) { printf("%.6g\\n", x); }\n'+f'static void show(My{q} *b) {{ {"; ".join(pr)}; }}\n'
    host += f'int main(void) {{\n  My{q} bs[] = {{ {", ".join(c(d) for d in data)} }};\n  int n = sizeof bs/sizeof *bs;\n  fl_arr_{q} a = {{ ({q} *)bs, n }};\n  go(a); if (size(a) != n) return 9;\n  for (int i = 0; i < n; i++) show(bs+i);\n  {q} x; memcpy(&x, bs, sizeof x); {q} y = one(x); My{q} z; memcpy(&z, &y, sizeof z); show(&z);\n  return 0;\n}}\n'
    return src, host
def words(t):
    out = []
    for w in t.split():
        try: out.append(f'{float(w)+0.0:.6g}')
        except ValueError: out.append(w)
    return [w if w != '-0' else '0' for w in out]
def one(k):
    r = random.Random(f'{seed}/{k}'); src, host = program(r)
    if os.environ.get('SHOW'): print(src, host)
    with tempfile.TemporaryDirectory() as d:
        open(d+'/p.fdg', 'w').write(src); open(d+'/h.c', 'w').write(host)
        run = lambda *a: subprocess.run(a, cwd=d, capture_output=True, text=True, timeout=120)
        a = run(fl, 'run', '--interpret', 'p.fdg')
        if a.returncode: return k, 'refused' if '"ok":false' in a.stdout else 'error', (a.stdout+a.stderr)[:400]
        want = words(a.stdout)
        b = run(fl, 'run', 'p.fdg')
        if words(b.stdout) != want: return k, 'run', b.stdout[:300]+b.stderr[:300]
        run(fl, 'build', '--release', 'p.fdg', '-o', 'p.x'); b = run('./p.x')
        if words(b.stdout) != want: return k, 'release', b.stdout[:300]+b.stderr[:300]
        for extra in ([], ['--release']):
            b = run(fl, 'build', *extra, '--lib', 'static', 'p.fdg', '-o', 'libp.a')
            if b.returncode or '"ok":true' not in b.stdout: return k, 'lib', b.stdout[:400]
            b = run('cc', '-w', '-O1', '-std=c11', '-fno-strict-aliasing', 'h.c', 'libp.a', '-lm', '-lpthread', '-ldl', '-o', 'h')
            if b.returncode: return k, 'host', b.stderr[:600]
            b = run('./h')
            if words(b.stdout) != want: return k, 'C'+' '.join(extra), f'{b.returncode} '+' '.join(words(b.stdout))[:300]+'\n   '+' '.join(want)[:300]+b.stderr[:200]
    return k, 'ok', ''
import collections
n = collections.Counter()
with cf.ThreadPoolExecutor(4) as ex:
    for k, w, t in ex.map(one, range(count)):
        n[w] += 1
        if w != 'ok' and n[w] < 5: print(k, w, t, flush=True)
print(dict(n))
