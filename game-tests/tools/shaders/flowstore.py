#!/usr/bin/env python3
"""flowstore.py COMPILER SEED N: compute shaders that write fields of structs in buffers, in branches, loops and called
functions, --target hlsl50 through real FXC and asmrun.py. The same program on the CPU says what is right"""
import os, random, subprocess, sys
import asmrun
from natstore import T, C, lay
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); D = H+'/ns'; F = sys.argv[1]; N = 3; ROWS = 12
def struct(r):
    fs = [r.choice(['int', 'int', 'float', 'float', 'vec3', 'vec3', 'vec2', 'vec4', 'ivec2', 'ivec4']) for _ in range(r.randint(2, 6))]
    out = []; at = 0; al = max(T[t][1] for t in fs)
    for t in fs+['end']:
        n, a = T.get(t, (0, al))
        while at % a: out.append(r.choice(['int', 'float'])); at += 1
        if n: out.append(t); at += n
    return out
def con(t, n): return {'int': str(n), 'float': f'{n}.0'}.get(t) or (f'{t}({n}, {n+1}{", 3" if T[t][0] > 2 else ""}{", 4" if T[t][0] > 3 else ""})' if t[0] == 'i' else f'{t}({n}.0, {n+1}.0{", 3.0" if T[t][0] > 2 else ""}{", 4.0" if T[t][0] > 3 else ""})')
def gen(r):
    fs = struct(r); funcs = []
    def store(ix, bufs=('o', 'o', 'q')):
        b = r.choice(bufs); at = f'{b}[{r.choice(ix)}]'; k = r.random()
        if k < .2: return f'{at} = a[{r.choice(ix)}]'
        i = r.randrange(len(fs)); t = fs[i]; e = r.choice([con(t, r.randint(1, 9)), f'a[{r.choice(ix)}].f{i}', f'a[i].f{i}+{con(t, r.randint(1, 9))}', f'{r.choice(["o", "q"])}[{r.choice(ix)}].f{i}+{con(t, 1)}'])
        if T[t][0] > 1 and k < .35: return f'{at}.f{i}.{r.choice("xy")} = {r.randint(1, 9)}{".0" if t[0] == "v" else ""}'
        if k < .45: return f'{at}.f{i} += {con(t, r.randint(1, 5))}'
        return f'{at}.f{i} = {e}'
    def block(d, ix, ind, n):
        s = []
        for _ in range(n):
            k = r.random()
            if d and k < .12:
                s += [f'{ind}if a[i].f{I} % 2 == {r.randint(0, 1)} {{']+block(d-1, ix, ind+'\t', r.randint(1, 3)) + ([f'{ind}}} else {{']+block(d-1, ix, ind+'\t', r.randint(1, 3)) if r.random() < .4 else [])+[ind+'}']
            elif d and k < .22:
                v = f'k{d}'; s += [f'{ind}for {v} in 0..{r.choice(["2", "3", "4", f"(a[i].f{I}&3)"])} {{']+block(d-1, ix+[f'i+{v}', f'{v}', f'i+3-{v}', f'{v}*2'], ind+'\t', r.randint(1, 3))+[ind+'}']
            elif d and k < .32 and len(funcs) < 3:
                n = len(funcs); funcs.append(None); funcs[n] = [f'fn set{n}(a: [P], o: [P], q: [P], i: int, j: int) {{']+block(0, ['i', 'j'], '\t', r.randint(1, 3))+['}']
                s.append(f'{ind}set{n}(a, o, q, i, {r.choice(ix)})')
            elif funcs and k < .4 and d: s.append(f'{ind}set{r.randrange(len(funcs))}(a, o, q, {r.choice(ix)}, i)')
            else: s.append(ind+store(ix))
        return s
    if 'int' not in fs: fs += ['int']*(4 if max(T[t][1] for t in fs) == 4 else 2)
    I = fs.index('int'); b = block(2, ['i', 'i', 'i', 'i+1'], '\t', r.randint(2, 6))
    return fs, [f for f in funcs if f], b
def src(fs, funcs, b):
    s = 'struct P {\n'+''.join(f'\tf{i}: {C.get(t, t)}\n' for i, t in enumerate(fs))+'}\n\n'+''.join('\n'.join(f)+'\n\n' for f in funcs)
    s += '@compute(1)\nfn go(@builtin(global_invocation_id) id: uvec3, a: [P], o: [P], q: [P]) {\n\tlet i = int(id.x)*4\n'+'\n'.join(b)+'\n}\n\n'
    def lit(j):
        at, _ = lay(fs); return 'P { '+', '.join(f'f{i}: '+(lambda t, x: {'int': str(x), 'float': f'{x}.0'}.get(t) or f'{t}('+', '.join(f'{x+z}'+('.0' if t[0] == 'v' else '') for z in range(T[t][0]))+')')(t, j*7+at[i]+1) for i, t in enumerate(fs))+' }'
    zero = 'P { '+', '.join(f'f{i}: '+({'int': '0', 'float': '0.0'}.get(t) or f'{t}('+('0' if t[0] == 'i' else '0.0')+')') for i, t in enumerate(fs))+' }'
    s += f'fn show(x: P) {{\n'+''.join(f'\tprint(int(x.f{i}{("."+"xyzw"[j]) if T[t][0] > 1 else ""}))\n' for i, t in enumerate(fs) for j in range(T[t][0]))+'}\n\n'
    s += 'fn main() {\n\tlet a: [P] = []\n\tlet o: [P] = []\n\tlet q: [P] = []\n'+''.join(f'\tpush(a, {lit(j)})\n' for j in range(ROWS+4))+f'\tfor j in 0..{ROWS+4} {{\n\t\tpush(o, {zero})\n\t\tpush(q, {zero})\n\t}}\n\tfor t in 0..{N} {{ go(uvec3(u32(t), 0, 0), a, o, q) }}\n\tfor x in o {{ show(x) }}\n\tfor x in q {{ show(x) }}\n}}\n'
    return s
def test(p, k):
    fs = p[0]; open(f'{D}/{k}.fdg', 'w').write(src(*p))
    e = subprocess.run([F, 'run', f'{k}.fdg'], cwd=D, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100).stdout.decode()
    try: want = [int(x) for x in e.split()]
    except ValueError: return 'cpu '+e[:300]
    subprocess.run(['bash', '-c', f'cd {D}; rm -f {k}.asm; {F} shader {k}.fdg --target hlsl50 -o {k}.hlsl > {k}.log && timeout 100 {H}/dis.sh {k}.hlsl cs_5_0 go > {k}.asm 2> {k}.err </dev/null'])
    if not os.path.exists(f'{D}/{k}.asm'): return 'no asm '+open(f'{D}/{k}.log').read()[:300]
    a = open(f'{D}/{k}.asm', encoding='latin1').read().replace('\r', '').replace('\0', '')
    if 'ret' not in a: return 'no code: '+a[:200]+open(f'{D}/{k}.err', encoding='latin1').read()[:300]
    at, size = lay(fs); fl = [t[0] in 'vf' for t in fs for _ in range(T[t][0])]
    A = [(asmrun.b(float(j*7+x+1)) if fl[x] else j*7+x+1) for j in range(ROWS+4) for x in range(size)]
    b = {'t0': A, **{z: [0]*len(A) for z in ('t1', 't2', 'u0', 'u1')}}
    names = {}
    for l in open(f'{D}/{k}.hlsl'):
        if l.startswith('// go: go_') or (l.startswith('// go: ') and ' is ' in l): n, r = l[7:].strip().split(' is '); names[n.split('_')[-1]] = r
    try: e = asmrun.run(a, b, N)
    except Exception as x: return f'runner {x!r}'
    got = []
    for n in 'oq':
        v = b.get(names.get(n, 'none'), [0]*len(A)); got += [int(asmrun.f(x)) if fl[j % size] else asmrun.s(x) for j, x in enumerate(v)]
    return '' if got == want and not e else f'{e or ""} {sum(x != y for x, y in zip(got, want))} wrong, first {[(j, x, y) for j, (x, y) in enumerate(zip(got, want)) if x != y][:3]}'
def small(p, k):
    fs, fu, b = p; go = True
    while go:
        go = False
        for L in (b, *fu):
            for i in range(len(L)):
                if L is not b and i in (0, len(L)-1): continue
                m = 1
                if L[i].endswith('{'):
                    d = 0
                    for m, l in enumerate(L[i:], 1):
                        d += l.count('{')-l.count('}')
                        if d == 0: break
                elif L[i].strip().startswith('}'): continue
                was = L[i:i+m]; del L[i:i+m]
                if 'wrong' in test(p, k): go = True; break
                L[i:i] = was
            if go: break
    return p
if __name__ == '__main__':
    seed, n = int(sys.argv[2]), int(sys.argv[3]); bad = 0; other = 0
    def one(j): x = gen(random.Random(seed*100000+j)); return j, x, test(x, f'{seed}_{j}')
    with ThreadPoolExecutor(4) as ex:
        for j, x, r in ex.map(one, range(n)):
            if r and 'wrong' not in r:
                other += 1
                if other <= 4: print(j, r, flush=True)
            elif r:
                bad += 1
                if bad <= 5: print(j, r); print(src(*small(x, f'm{seed}_{j}')).split('fn show')[0], flush=True)
    print(n, 'programs', bad, 'bad', other, 'not compared')
