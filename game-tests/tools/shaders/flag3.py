#!/usr/bin/env python3
"""flag3.py COMPILER SEED N MODE: the programs of loop3.py with break, written with a flag. MODE idle: the rounds go on empty; cond: the flag is in the condition (a while loop)"""
import sys, random, re
G, seed, n, mode = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; sys.argv = ['x', G, '1', '1', 'break']
import loop3, old_fuzz as f
from concurrent.futures import ThreadPoolExecutor
def conv(L, i, ind, flag, c):
    """lines from i to the closing brace of this block; returns (lines, next)"""
    o = []
    while i < len(L):
        l = L[i]; t = l.strip()
        if t == '}': return o, i
        m = re.fullmatch(r'for (\w+) in 0\.\.(.*) \{', t)
        if m:
            c[0] += 1; g = f'run{c[0]}'; b, j = conv(L, i+1, ind+'\t', g, c)
            if mode == 'idle': o += [f'{ind}var {g} = true', f'{ind}for {m[1]} in 0..{m[2]} {{', f'{ind}\tif {g} {{']+b+[f'{ind}\t}}', ind+'}']
            else: o += [f'{ind}var {g} = true', f'{ind}var {m[1]} = 0', f'{ind}let e{g} = {m[2]}', f'{ind}while {g}&&{m[1]}<e{g} {{']+b+[f'{ind}\t{m[1]} += 1', ind+'}']
            i = j+1; continue
        m = re.fullmatch(r'if (.*) \{ break \}', t)
        if m:
            b, j = conv(L, i+1, ind+'\t', flag, c)
            o += [f'{ind}if {m[1]} {{', f'{ind}\t{flag} = false', f'{ind}}} else {{']+b+[ind+'}']
            return o, j
        o.append(l); i += 1
    return o, i
def flagged(s):
    h, b = s.split('-> vec4 {\n'); L = b.rstrip().split('\n')[:-1]
    return h+'-> vec4 {\n'+'\n'.join(conv(L, 0, '\t', '', [0])[0])+'\n}\n\n'
bad = other = 0; ff = []
def one(j): s = loop3.gen(random.Random(seed*100000+j)); q = flagged(s); return j, f.test(q, f'g{mode}{seed}_{j}')
with ThreadPoolExecutor(4) as ex:
    for j, r in ex.map(one, range(n)):
        if r and 'wrong' not in r: other += 1; ff.append(r[:200])
        elif r: bad += 1; ff.append(j)
print(mode, n, 'programs', bad, 'bad', other, 'not compared', ff[:5])
