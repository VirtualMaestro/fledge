#!/usr/bin/env python3
"""link_fuzz.py COMPILER SEED N : the pairs of stages of vary_fuzz.py through the real FXC; every input of the fragment shader must stand in the register where the vertex shader writes it"""
import os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); F, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
src = open(H+'/vary_fuzz.py').read(); src = src[src.index("TY = ["):src.index("texs = []")]; exec(src); D = H+'/l'; os.makedirs(D, exist_ok=True); DIS = os.environ.get('DIS', H+'/../fxc/dis.sh')
def sig(text, prof, e):
    a = subprocess.run([DIS, text, prof, e], stdin=subprocess.DEVNULL, capture_output=True).stdout.decode('latin1').replace('\0', '').replace('\r', ''); part = {'vs_5_0': 1, 'ps_5_0': 0}[prof]
    if 'signature:' not in a: raise Exception('fxc '+a[:200])
    t = re.split('Input signature:|Output signature:', a)[1:][part]; return {(m[1], int(m[2])): (m[3].replace(' ', ''), int(m[4]), m[5]) for m in re.finditer(r'// (TEXCOORD|SV_Position)\s+(\d+)\s\s([xyzw ]{4})\s+(\d+)\s+\w+\s+(\w+)', t)}
def one(j):
    r = random.Random(seed*100000+j); s, *_ = gen(r); q = f'{D}/{seed}_{j}'
    if r.random() < .3 and 'fs(v: Vary)' not in s: s = s.replace('fn fs(', 'fn fs(@builtin(position) where: vec4, ').replace('let o = fs(', 'let o = fs(vec4(0.0), ')
    open(q+'.fdg', 'w').write(s); p = subprocess.run([F, 'shader', q+'.fdg', '--target', 'hlsl50', '-o', q+'.hlsl'], capture_output=True, text=True)
    if '"ok":true' not in p.stdout: return j, 'refused '+p.stdout[:300]
    try: a, b = sig(q+'.hlsl', 'vs_5_0', 'vs'), sig(q+'.hlsl', 'ps_5_0', 'fs')
    except Exception as x: return j, str(x)
    bad = [(k, v, a.get(k)) for k, v in b.items() if k not in a or a[k][1] != v[1] or a[k][2] != v[2] or not set(v[0]) <= set(a[k][0])]
    return j, f'WRONG {bad[:2]}' if bad else ''
cnt = {}
with ThreadPoolExecutor(4) as ex:
    for j, r in ex.map(one, range(n)):
        c = r.split(' ')[0]; cnt[c] = cnt.get(c, 0)+1
        if r and cnt[c] <= 2: print(j, r[:400], flush=True)
print(cnt)
