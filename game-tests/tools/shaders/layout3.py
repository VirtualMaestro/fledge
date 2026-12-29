#!/usr/bin/env python3
"""layout3.py COMPILER SEED N : random uniform structs for --target hlsl30 through the real FXC; the number at byte 4*k is k"""
import os, random, re, subprocess, sys
import asm3
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); D = H+'/l3'; os.makedirs(D, exist_ok=True); F, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def info(t, st):
    'size, alignment'
    if t == 'float': return 4, 4
    if t[:3] == 'vec': k = int(t[3]); return 4*k, {2: 8, 3: 16, 4: 16}[k]
    if t == 'mat2': return 16, 8
    if t[:3] == 'mat': return 16*int(t[3]), 16
    if t[0] == '[': it, c = t[1:-1].split('; '); s, a = info(it, st); return s*int(c), a
    return st[t][0], 16
def make(r, name, st, types):
    fs, o, pads, big = [], 0, 0, 4
    for j in range(r.randint(1, 6)):
        t = r.choice(types); s, a = info(t, st); big = max(big, a)
        while o % a: fs.append((f'_pad{pads}', 'float', o)); pads += 1; o += 4
        fs.append((f'f{j}', t, o)); o += s
    while o % 16: fs.append((f'_pad{pads}', 'float', o)); pads += 1; o += 4
    st[name] = (o, fs)
def gen(r):
    st = {}; base = ['float', 'float', 'vec2', 'vec3', 'vec4', 'mat3', 'mat4']; arr = lambda ts: [f'[{r.choice(ts)}; {r.randint(1, 5)}]' for _ in range(3)]
    make(r, 'In', st, base); make(r, 'Mid', st, base+['In', 'In']); make(r, 'U', st, base+['In', 'Mid', '[In; 2]', f'[Mid; {r.randint(1, 3)}]']+arr(['vec4', 'mat3', 'mat4']))
    reads = []
    def index(k): return str(r.randrange(k)) if r.random() < .4 else None
    def path(x, t, o):
        """one random number in it: (expression, how the offset depends on the index i): value = a + b*(i%c)"""
        while True:
            if t == 'float': return x, o
            if t[:3] == 'vec':
                k = int(t[3]); q = r.randrange(k)
                if r.random() < .25: return f'{x}[clamp(i, 0, {k-1})]', ('v', o, 4, k)
                return x+'.'+'xyzw'[q], o+4*q
            if t[:3] == 'mat':
                k = int(t[3]); c = r.randrange(k); s = 8 if k == 2 else 16
                if r.random() < .3 and k > 2 and not dyn: q = r.randrange(k); return f'{x}[clamp(i, 0, {k-1})].{"xyzw"[q]}', ('v', o+4*q, s, k)
                if r.random() < .3: q = r.randrange(k); e = ', '.join('1.0' if j == c else '0.0' for j in range(k)); return f'({x}*vec{k}({e})).{"xyzw"[q]}', o+s*c+4*q
                if r.random() < .3: q = r.randrange(k); e = ', '.join('1.0' if j == q else '0.0' for j in range(k)); return f'(vec{k}({e})*{x}).{"xyzw"[c]}', o+s*c+4*q
                x += f'[{c}]'; o += s*c; t = f'vec{k}'; continue
            if t[0] == '[':
                it, c = t[1:-1].split('; '); c = int(c); s = info(it, st)[0]
                if r.random() < .5:
                    # the index chooses the item, then a fixed way on
                    y, o2 = fixed(f'{x}[clamp(i, 0, {c-1})]', it, o); return y, ('v', o2, s, c)
                q = r.randrange(c); x += f'[{q}]'; o += s*q; t = it; continue
            f, ft, fo = r.choice([g for g in st[t][1] if g[0][0] != '_']); x += '.'+f; o += fo; t = ft
    def fixed(x, t, o):
        nonlocal dyn
        while True:
            if t == 'float': return x, o
            if t[:3] == 'vec': q = r.randrange(int(t[3])); return x+'.'+'xyzw'[q], o+4*q
            if t[:3] == 'mat': k = int(t[3]); c = r.randrange(k); x += f'[{c}]'; o += (8 if k == 2 else 16)*c; t = f'vec{k}'; continue
            f, ft, fo = r.choice([g for g in st[t][1] if g[0][0] != '_']); x += '.'+f; o += fo; t = ft
    dyn = False
    for _ in range(12): reads.append(path('u', 'U', 0))
    s = ''.join(f'struct {k} {{\n'+''.join(f'\t{f}: {t}\n' for f, t, _ in v[1])+'}\n\n' for k, v in st.items())
    s += '@fragment\nfn go(@location(0) v: vec4, u: U) -> vec4 {\n\tlet i = int(v.x)\n\tlet w = int(v.y)\n\tif w==0 { return vec4('+', '.join(x for x, _ in reads[:4])+') }\n\tif w==1 { return vec4('+', '.join(x for x, _ in reads[4:8])+') }\n\treturn vec4('+', '.join(x for x, _ in reads[8:])+')\n}\n\nfn main() {}\n'
    return s, st['U'][0], [o for _, o in reads]
def one(j):
    s, size, reads = gen(random.Random(seed*100000+j)); k = f'{seed}_{j}'; open(f'{D}/{k}.fdg', 'w').write(s)
    p = subprocess.run([F, 'shader', f'{D}/{k}.fdg', '--target', 'hlsl30', '-o', f'{D}/{k}.hlsl'], capture_output=True, text=True)
    if '"ok":true' not in p.stdout: return j, 'refused '+p.stdout[:400]
    a = subprocess.run([H+'/dis.sh', f'{D}/{k}.hlsl', 'ps_3_0', 'go'], stdin=subprocess.DEVNULL, capture_output=True); e = a.stderr.decode('latin1').replace('\0', ''); a = a.stdout.decode('latin1').replace('\0', '').replace('\r', '')
    if 'oC0' not in a: return j, 'fxc '+(a+e)[:400]
    U = [[4.0*q+x for x in range(4)] for q in range(size//16)]; bad = []
    for i in range(6):
        for w in range(3):
            got = asm3.run(a, U, [[i+.0, w+.0, 0, 0]])
            for q, o in enumerate(reads[4*w:4*w+4]):
                x = (o if isinstance(o, int) else o[1]+o[2]*min(i, o[3]-1))/4
                if got[q] != x: bad.append((i, w, q, got[q], x))
    return j, f'WRONG {len(bad)} {bad[:3]}' if bad else ''
cnt = {}
with ThreadPoolExecutor(4) as ex:
    for j, r in ex.map(one, range(n)):
        k = r.split(' ')[0]; cnt[k] = cnt.get(k, 0)+1
        if r and cnt[k] <= 4: print(j, r, flush=True)
print(cnt)
