#!/usr/bin/env python3
"""natstore.py COMPILER SEED N: a struct with usual fields, whose fields a compute shader writes in some order (sometimes
the whole struct first), --target hlsl50 through real FXC and asmrun.py. Integers only, so that the count is exact"""
import os, random, subprocess, sys
import asmrun
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); D = H+'/nt'; F = sys.argv[1]
T = {'int': (1, 1), 'uint': (1, 1), 'ivec2': (2, 2), 'ivec4': (4, 4), 'uvec4': (4, 4), 'vec2': (2, 2), 'vec3': (3, 4), 'vec4': (4, 4), 'float': (1, 1)}
C = {'int': 'int', 'uint': 'u32', 'float': 'float'}
def lay(fs):
    at, al, o = 0, 1, []
    for t in fs: n, a = T[t]; at = (at+a-1)//a*a; o.append(at); at += n; al = max(al, a)
    return o, (at+al-1)//al*al
def gen(r):
    fs = [r.choice(['int', 'int', 'float', 'float', 'vec3', 'vec3', 'vec2', 'vec4', 'ivec2', 'ivec4', 'uint']) for _ in range(r.randint(2, 7))]
    out = []; at = 0; al = max(T[t][1] for t in fs)
    for t in fs+['end']:
        n, a = T.get(t, (0, al))
        while at % a: out.append(r.choice(['int', 'float'])); at += 1
        if n: out.append(t); at += n
    fs = out; w = []
    if r.random() < .4: w.append(('all',))
    q = list(range(len(fs))); r.shuffle(q)
    for k in q[:r.randint(2, max(2, len(q)))]: w.append((k, r.choice(['copy', 'const', 'add']), r.randint(1, 9)))
    if r.random() < .3: w.append((r.choice(q), 'const', r.randint(1, 9)))
    return fs, w
def src(fs, w):
    s = 'struct P {\n'+''.join(f'\tf{i}: {C.get(t, t)}\n' for i, t in enumerate(fs))+'}\n\n@compute(1)\nfn go(@builtin(global_invocation_id) id: uvec3, a: [P], o: [P]) {\n\tlet i = int(id.x)\n'
    for x in w:
        if x[0] == 'all': s += '\to[i] = a[i]\n'; continue
        k, how, n = x; t = fs[k]; e = {'int': str(n), 'uint': f'u32({n})', 'float': f'{n}.0'}.get(t) or f'{t}({n}.0)' if t in ('vec2', 'vec3', 'vec4') else {'int': str(n), 'uint': f'u32({n})', 'float': f'{n}.0'}.get(t) or (f'{t}({n})' if t[0] == 'i' else f'{t}(u32({n}))')
        s += f'\to[i].f{k} = ' + {'copy': f'a[i].f{k}', 'const': e, 'add': f'a[i].f{k}+{e}'}[how] + '\n'
    return s+'}\n\nfn main() {}\n'
def test(fs, w, k):
    open(f'{D}/{k}.fdg', 'w').write(src(fs, w))
    p = subprocess.run(['bash', '-c', f'cd {D}; {F} shader {k}.fdg --target hlsl50 -o {k}.hlsl && timeout 60 {H}/dis.sh {k}.hlsl cs_5_0 go > {k}.asm 2> {k}.err </dev/null'], stdout=subprocess.PIPE)
    try: a = open(f'{D}/{k}.asm', encoding='latin1').read().replace('\r', '').replace('\0', '')
    except OSError: return 'no asm '+p.stdout.decode()[:300]
    if 'ret' not in a: return 'no code: '+a[:200]+p.stdout.decode()[:200]
    at, size = lay(fs); isf = {}
    for t, o in zip(fs, at):
        for j in range(T[t][0]): isf[o+j] = t[0] in 'vf'
    A = [(asmrun.b(float(x+2)) if isf.get(x % size) else x+2) for x in range(size*3)]; b = {'t0': A[:], 'u0': [0]*(size*3)}
    try: e = asmrun.run(a, b, 3)
    except Exception as x: return f'runner {x!r}'
    O = [0]*(size*3)
    for i in range(3):
        for x in w:
            if x[0] == 'all':
                for j in isf: O[i*size+j] = A[i*size+j]
                continue
            kk, how, n = x
            for j in range(T[fs[kk]][0]):
                q = i*size+at[kk]+j; fl = fs[kk][0] in 'vf'
                O[q] = {'copy': lambda: A[q], 'const': lambda: asmrun.b(float(n)) if fl else n, 'add': lambda: asmrun.b(asmrun.f(A[q])+n) if fl else A[q]+n}[how]()
    return '' if b['u0'] == O and not e else f'{sum(x != y for x, y in zip(b["u0"], O))} wrong, first {[(j, x, y) for j, (x, y) in enumerate(zip(b["u0"], O)) if x != y][:3]}'
def small(fs, w, k):
    go = True
    while go:
        go = False
        for i in range(len(w)):
            q = w[:i]+w[i+1:]
            if q and 'wrong' in test(fs, q, k): w = q; go = True; break
        for i in range(len(fs)):
            if go or any(x[0] == i for x in w) or len(fs) < 3: continue
            g = fs[:i]+fs[i+1:]
            o, z = lay(g)
            if z != sum(T[t][0] for t in g): continue
            q = [x if x[0] == 'all' else (x[0]-(x[0] > i),)+x[1:] for x in w]
            if 'wrong' in test(g, q, k): fs, w = g, q; go = True; break
    return fs, w
if __name__ == '__main__':
    seed, n = int(sys.argv[2]), int(sys.argv[3]); bad = 0
    def one(j): x = gen(random.Random(seed*100000+j)); return j, x, test(*x, f'{seed}_{j}')
    with ThreadPoolExecutor(4) as ex:
        for j, x, r in ex.map(one, range(n)):
            if r:
                bad += 1
                if bad <= 6: print(j, r); print(src(*(small(*x, f'm{seed}_{j}') if 'wrong' in r else x)).split('fn main')[0], flush=True)
    print(n, 'programs', bad, 'bad')
