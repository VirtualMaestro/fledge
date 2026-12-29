#!/usr/bin/env python3
"""storefuzz.py SEED N [STYLE]: random groups of Load/Store on a RWByteAddressBuffer in HLSL, through real FXC and
asmrun.py, against a direct count. A program is a list of stores (offset words, width, source).
STYLE: 'n' offsets as naga writes them (i*S+k for a whole struct, k+i*S for a field), 'c' always i*S+k"""
import os, random, subprocess, sys
import asmrun
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); D = H+'/st'
W = {1: '', 2: '2', 3: '3', 4: '4'}
def gen(r):
    if os.environ.get('SHUF'):
        size=r.choice([4,6,8,12,16,20,24]); at=0; p=[]
        while at<size:
            w=min(r.choice([1,1,2,3,3,4]),size-at); p.append((at,w,r.choice(['copy','const','add','cb']),'w')); at+=w
        r.shuffle(p); return size, p[:r.randint(2,len(p))] if len(p)>2 else p
    size = r.choice([2, 3, 4, 6, 8, 12]); fs = []; at = 0
    while at < size:
        w = min(r.choice([1, 1, 2, 3, 3, 4]), size-at); fs.append((at, w)); at += w
    p = []
    if r.random() < .8: p += [(a, w, 'copy', 'w') for a, w in fs]
    for _ in range(r.randint(1, 5)):
        a, w = r.choice(fs); k = r.random()
        if w > 1 and k < .3: j = r.randrange(w); a, w = a+j, 1
        s = r.choice(['copy', 'const', 'add', 'cb']); p.append((a, w, s, 'f'))
    return size, p
V = os.environ.get('VAR', '')
def hl(size, p, style):
    o = []
    if V == 'sorted': p = sorted(p, key=lambda x: x[0]) if len({x[0] for x in p}) == len(p) else p
    for n, (a, w, s, k) in enumerate(p):
        at = f'i*{size*4}+{a*4}' if k == 'w' or style == 'c' else f'{a*4}+i*{size*4}'
        ld = f'a.Load{W[w]}(i*{size*4}+{a*4})'; t = f'uint{w if w > 1 else ""}'
        v = {'copy': ld, 'const': f'{t}({", ".join(str(100+n*10+j) for j in range(w))})' if w > 1 else str(100+n*10), 'add': f'({ld}+{n+1})', 'cb': f'({ld}^{n+7})'}[s]
        if V == 'lanes' and w > 1:
            o.append(f'  {{ {t} v = {v}; ' + ' '.join(f'o.Store({at}+{4*j}, v[{j}]);' for j in range(w)) + ' }')
        elif V == 'inter': o.append(f'  {{ uint z; o.InterlockedExchange({at}, {v}, z); }}' if w == 1 else f'  o.Store{W[w]}({at}, {v});')
        elif V == 'one' and w == 1: o.append(f'  o.Store2({at}, uint2({v}, 0));')
        elif V == 'if': o.append(f'  if (i >= 0) {{ o.Store{W[w]}({at}, {v}); }}')
        elif V == 'branch': o.append(f'  [branch] if (id.y == {n}) {{ o.Store{W[w]}({at}, {v}); }}')
        elif V == 'loop1': o.append(f'  [loop] while (true) {{ o.Store{W[w]}({at}, {v}); break; }}')
        elif V == 'while': o.append(f'  [loop] while (true) {{ o.Store{W[w]}({at}, {v}); break; }}')
        elif V == 'do': o.append(f'  do {{ o.Store{W[w]}({at}, {v}); }} while (false);')
        elif V == 'back' and any(a < q[0]+q[1] for q in p[:n]): o.append(f'  [loop] while (true) {{ o.Store{W[w]}({at}, {v}); break; }}')
        elif V == 'last' and n and a < p[n-1][0]+p[n-1][1]: o.append(f'  [loop] while (true) {{ o.Store{W[w]}({at}, {v}); break; }}')
        elif V == 'mark' and n and a < p[n-1][0]+p[n-1][1]: o.append(f'  [loop] while (true) {{ break; }} o.Store{W[w]}({at}, {v});')
        elif V == 'bar': o.append(f'  o.Store{W[w]}({at}, {v}); DeviceMemoryBarrier();')
        elif V == 'barall' and n: o.append(f'  DeviceMemoryBarrier(); o.Store{W[w]}({at}, {v});')
        else: o.append(f'  o.Store{W[w]}({at}, {v});')
    return 'ByteAddressBuffer a : register(t0);\nRWByteAddressBuffer o : register(u0);\n[numthreads(1,1,1)] void go(uint3 id : SV_DispatchThreadID) {\n  int i = int(id.x);\n' + '\n'.join(o) + '\n}\n'
def want(size, p, A, n):
    O = [0]*(size*n)
    for i in range(n):
        for k, (a, w, s, _) in enumerate(p):
            for j in range(w):
                x = A[i*size+a+j]; O[i*size+a+j] = {'copy': x, 'const': 100+k*10+j, 'add': x+k+1, 'cb': x ^ (k+7)}[s]
    return O
def test(size, p, k, style):
    open(f'{D}/{k}.hlsl', 'w').write(hl(size, p, style))
    subprocess.run(['bash', '-c', f'cd {D}; timeout 60 {H}/dis.sh {k}.hlsl cs_5_0 go {os.environ.get("FLAGS","0")} > {k}.asm 2> {k}.err </dev/null'])
    a = open(f'{D}/{k}.asm', encoding='latin1').read().replace('\r', '').replace('\0', '')
    if 'ret' not in a: return 'no code: '+a[:200]
    A = [1000+7*x for x in range(size*4)]; b = {'t0': A[:], 'u0': [0]*(size*4)}
    try: e = asmrun.run(a, b, 4)
    except Exception as x: return f'runner {x!r}'
    w = want(size, p, A, 4)
    return '' if b['u0'] == w and not e else f'{sum(x != y for x, y in zip(b["u0"], w))} wrong, first {[(j, x, y) for j, (x, y) in enumerate(zip(b["u0"], w)) if x != y][:3]}'
def small(size, p, k, style):
    go = True
    while go:
        go = False
        for i in range(len(p)):
            q = p[:i]+p[i+1:]
            if q and 'wrong' in test(size, q, k, style): p = q; go = True; break
    return p
if __name__ == '__main__':
    seed, n, style = int(sys.argv[1]), int(sys.argv[2]), (sys.argv+['n'])[3] if len(sys.argv) > 3 else 'n'
    def one(j): s, p = gen(random.Random(seed*100000+j)); return j, s, p, test(s, p, f'{style}{j}', style)
    bad = 0
    with ThreadPoolExecutor(4) as ex:
        for j, s, p, r in ex.map(one, range(n)):
            if r:
                bad += 1
                if bad <= 8:
                    q = small(s, p, f'{style}m{j}', style) if 'wrong' in r else p
                    print(j, r, '\n', hl(s, q, style).split('id.x);\n')[1], flush=True)
    print(style, n, 'programs', bad, 'bad')
