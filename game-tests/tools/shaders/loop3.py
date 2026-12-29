#!/usr/bin/env python3
"""loop3.py COMPILER SEED N KIND: small fragment shaders with loops for hlsl30; KIND of the exits: break, continue, return, all, none"""
import sys, random
G, seed, n, kind = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; sys.argv = ['x', G]
import old_fuzz as f
from concurrent.futures import ThreadPoolExecutor
HEAD = f.gen(random.Random(1)).split('@fragment')[0].split('fn ')[0]
def gen(r):
    c = [0]
    def val(vs): return r.choice(vs+vs+['v.x', 'v.y', 'u.one', '0.5', '1.0', '-1.0', '2.0'])
    def cond(vs, ks): return r.choice([lambda: f'{val(vs)}{r.choice("<>")}{val(vs)}', lambda: f'{r.choice(ks)}{r.choice(["==", ">", "<"])}{r.randint(0, 3)}'])()
    def stm(vs, ks, ind, d):
        k = r.random(); a = r.choice(vs)
        ex = {'break': ['break'], 'continue': ['continue'], 'return': ['return'], 'all': ['break', 'continue', 'return'], 'none': []}[kind]
        if k < .35 and ex and ks: x = r.choice(ex); return [f'{ind}if {cond(vs, ks)} {{ '+(f'return vec4({r.choice(vs)}, {val(vs)}, 3.0, 4.0)' if x == 'return' else x)+' }']
        if k < .5 and d: c[0] += 1; q = f'k{c[0]}'; return [f'{ind}for {q} in 0..{r.choice(["2", "3", "4", "6", "int(w.x*4.0)"])} {{']+sum((stm(vs, ks+[q], ind+'\t', d-1) for _ in range(r.randint(1, 4))), [])+[ind+'}']
        if k < .6 and ks: return [f'{ind}if {cond(vs, ks)} {{ {a} += {val(vs)} }}']
        if k < .7 and ks: return [f'{ind}{a} += float({r.choice(ks)})']
        return [f'{ind}{a} {r.choice(["+=", "-=", "="])} {r.choice([val(vs), "min("+val(vs)+", "+val(vs)+")", val(vs)+"*0.5"])}']
    vs = ['a', 'b']
    b = ['\tvar a = '+val([]) if 0 else '\tvar a = v.z', '\tvar b = w.y']
    c[0] += 1
    b += ['\tfor k1 in 0..'+r.choice(['3', '4', '5', '8'])+' {']+sum((stm(vs, ['k1'], '\t\t', 1) for _ in range(r.randint(2, 5))), [])+['\t}', '\treturn vec4(a, b, a+b, 1.0)']
    return HEAD+'@fragment\nfn go(@location(0) v: vec4, @location(1) w: vec2, u: U) -> vec4 {\n'+'\n'.join(b)+'\n}\n\n'
if __name__ == '__main__':
    bad = 0; other = 0; first = []
    def one(j): s = gen(random.Random(seed*100000+j)); return j, s, f.test(s, f'l{kind}{seed}_{j}')
    with ThreadPoolExecutor(4) as ex:
        for j, s, r in ex.map(one, range(n)):
            if r and 'wrong' not in r: other += 1; first.append(r[:150])
            elif r: bad += 1; first.append(f'{j}')
    print(kind, n, 'programs', bad, 'bad', other, 'not compared', first[:6])
