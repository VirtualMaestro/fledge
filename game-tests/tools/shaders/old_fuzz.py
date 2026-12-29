#!/usr/bin/env python3
"""old_fuzz.py COMPILER SEED N : random fragment shaders, --target hlsl30 (Direct3D 9) through real FXC and asm3.py,
against the CPU. Numbers stay small multiples of 1/8, so that floats are exact and comparisons agree"""
import os, random, subprocess, sys
import asm3
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); D = H+'/o3'; F = sys.argv[1]
class G:
    def __init__(s, r): s.r = r; s.uni = True; s.n = 0; s.funcs = []; s.sigs = []
    def pick(s, c):
        import inspect
        while True:
            f = s.r.choice(c)
            if s.uni or not any('u.' in str(x) for x in f.__code__.co_consts): return f
    def name(s, p): s.n += 1; return f'{p}{s.n}'
    def lit(s, t):
        r = s.r
        if t == 'f': return r.choice(['0.5', '1.0', '2.0', '-1.5', '0.25', '3.0', '-2.0', '0.0'])
        if t == 'i': return str(r.randint(0, 6))
        if t == 'b': return r.choice(['true', 'false'])
        return f'vec{t[1]}('+', '.join(s.lit('f') for _ in range(int(t[1])))+')'
    def ex(s, t, sc, d):
        r = s.r; vs = [n for n, (ty, _) in sc.items() if ty == t]
        if d <= 0 or r.random() < .2: return r.choice(vs) if vs and r.random() < .8 else s.lit(t)
        e = lambda t: s.ex(t, sc, d-1)
        cs = [(f, k) for f, k in s.sigs if k[1] == t]
        if cs and r.random() < .25: f, k = r.choice(cs); return f'{f}('+', '.join(e(x) for x in k[0])+')'
        if t == 'b': return r.choice([lambda: f'({e("f")}{r.choice(["<", ">", "<=", ">=", "==", "!="])}{e("f")})', lambda: f'({e("i")}{r.choice(["<", ">", "<=", ">=", "==", "!="])}{e("i")})', lambda: f'({e("b")}{r.choice(["&&", "||"])}{e("b")})', lambda: f'!{e("b")}'])()
        if t == 'i': return r.choice([lambda: f'({e("i")}{r.choice("+-")}{e("i")})', lambda: f'({e("i")}*{r.randint(0, 3)})', lambda: f'({e("i")}/{r.randint(1, 4)})', lambda: f'({e("i")}%{r.randint(1, 5)})', lambda: f'int({e("f")})', lambda: f'select({e("i")}, {e("i")}, {e("b")})',
                                         lambda: f'{r.choice(["min", "max"])}({e("i")}, {e("i")})', lambda: f'abs({e("i")})', lambda: f'clamp({e("i")}, 0, 3)', lambda: f'-({e("i")})'])()
        if t == 'f':
            return s.pick([lambda: f'({e("f")}{r.choice("+-")}{e("f")})', lambda: f'({e("f")}*{r.choice(["0.5", "2.0", "-1.0"])})', lambda: f'{r.choice(["min", "max"])}({e("f")}, {e("f")})', lambda: f'abs({e("f")})', lambda: f'floor({e("f")})', lambda: f'fract({e("f")})',
                             lambda: f'float({e("i")})', lambda: f'select({e("f")}, {e("f")}, {e("b")})', lambda: f'{e("v4")}.{r.choice("xyzw")}', lambda: f'{e("v3")}.{r.choice("xyz")}', lambda: f'{e("v2")}[clamp({e("i")}, 0, 1)]', lambda: f'{e("v3")}[clamp({e("i")}, 0, 2)]',
                             lambda: f'dot({e("v2")}, {s.lit("v2")})', lambda: f'dot({s.lit("v3")}, {e("v3")})', lambda: f'u.rows[clamp({e("i")}, 0, 3)].{r.choice("xyzw")}', lambda: f'u.m[clamp({e("i")}, 0, 1)][clamp({e("i")}, 0, 3)]', lambda: f'u.pair.{r.choice("xy")}', lambda: 'u.one', lambda: f'sign({e("f")})', lambda: f'clamp({e("f")}, -1.0, 2.0)', lambda: f'ceil({e("f")})', lambda: f'trunc({e("f")})'])()
        n = int(t[1]); o = ['v2', 'v3', 'v4']
        c = [lambda: f'({e(t)}{r.choice("+-")}{e(t)})', lambda: f'({e(t)}*{r.choice(["0.5", "2.0", "-1.0"])})', lambda: f'{r.choice(["min", "max"])}({e(t)}, {e(t)})', lambda: f'floor({e(t)})', lambda: f'abs({e(t)})', lambda: f'select({e(t)}, {e(t)}, {e("b")})', lambda: f'vec{n}({e("f")})',
             lambda: f'vec{n}('+', '.join(e('f') for _ in range(n))+')', lambda: f'{e("v4")}.{"".join(r.choice("xyzw") for _ in range(n))}', lambda: f'{e("v3")}.{"".join(r.choice("xyz") for _ in range(n))}', lambda: f'-({e(t)})', lambda: f'fract({e(t)})', lambda: f'mix({e(t)}, {e(t)}, 0.5)']
        if n == 4: c += [lambda: f'u.rows[clamp({e("i")}, 0, 3)]', lambda: 'u.a', lambda: f'(u.m*{s.lit("v4")})', lambda: f'({s.lit("v4")}*u.m)', lambda: f'vec4({e("v3")}, {e("f")})', lambda: f'vec4({e("v2")}, {e("v2")})', lambda: f'u.m[clamp({e("i")}, 0, 3)]']
        if n == 3: c += [lambda: 'u.at', lambda: f'vec3({e("f")}, {e("v2")})', lambda: f'cross({s.lit("v3")}, {e("v3")})', lambda: f'(mat3({e("v3")}, vec3(0.0, 1.0, 0.0), {s.lit("v3")})*{s.lit("v3")})']
        if n == 2: c += [lambda: 'u.pair', lambda: f'(mat2({e("v2")}, {s.lit("v2")})*{s.lit("v2")})']
        return s.pick(c)()
    def block(s, sc, ind, n, d, loop, ret):
        r = s.r; sc = dict(sc); o = []
        for _ in range(n):
            k = r.random(); mu = [(v, t) for v, (t, m) in sc.items() if m]
            if k < .3 or not mu: t = r.choice(['f', 'f', 'i', 'v2', 'v3', 'v4', 'b']); v = s.name('v'); o.append(f'{ind}var {v} = {s.ex(t, sc, 2)}'); sc[v] = (t, True)
            elif k < .36: v = s.name('a'); L = r.randint(2, 4); o.append(f'{ind}var {v} = array({L}, float({s.ex("f", sc, 1)}))'); o.append(f'{ind}{v}[clamp({s.ex("i", sc, 1)}, 0, {L-1})] = {s.ex("f", sc, 2)}'); w = s.name('v'); o.append(f'{ind}let {w} = {v}[clamp({s.ex("i", sc, 1)}, 0, {L-1})]+{v}[{r.randrange(L)}]'); sc[w] = ('f', False)
            elif k < .62:
                v, t = r.choice(mu)
                if t[0] == 'v' and r.random() < .5:
                    if r.random() < .5: o.append(f'{ind}{v}.{r.choice("xyzw"[:int(t[1])])} = {s.ex("f", sc, 2)}')
                    elif r.random() < .5: o.append(f'{ind}{v}[clamp({s.ex("i", sc, 1)}, 0, {int(t[1])-1})] = {s.ex("f", sc, 2)}')
                    else: o.append(f'{ind}{v}.{r.choice(["xy", "yx"])} = {s.ex("v2", sc, 2)}')
                elif t in ('f', 'i') and r.random() < .4: o.append(f'{ind}{v} {r.choice(["+", "-"])}= {s.ex(t, sc, 1)}')
                else: o.append(f'{ind}{v} = {s.ex(t, sc, 2)}')
            elif d and k < .8:
                o += [f'{ind}if {s.ex("b", sc, 2)} {{']+s.block(sc, ind+'\t', r.randint(1, 3), d-1, loop, ret)
                if r.random() < .5: o += [f'{ind}}} else {{']+s.block(sc, ind+'\t', r.randint(1, 3), d-1, loop, ret)
                o.append(ind+'}')
            elif d and k < .92:
                v = s.name('k'); q = dict(sc); q[v] = ('i', False); w = r.random()
                if w < .6: o += [f'{ind}for {v} in {r.choice(["0", "0", "1"])}..{r.choice(["2", "3", "4", "5"]) if r.random() < .6 else "clamp("+s.ex("i", sc, 1)+", 0, 4)"} {{']+s.block(q, ind+'\t', r.randint(1, 3), d-1, True, ret)+[ind+'}']
                else: o += [f'{ind}var {v} = 0', f'{ind}while {v}<{r.randint(1, 5)} {{', f'{ind}\t{v} += 1']+s.block(q, ind+'\t', r.randint(1, 3), d-1, True, ret)+[ind+'}']
            elif loop and k < .97: o += [f'{ind}if {s.ex("b", sc, 1)} {{ {r.choice(["break", "continue"])} }}']
            elif ret: o += [f'{ind}if {s.ex("b", sc, 1)} {{ return {s.ex(ret, sc, 1)} }}']
        return o
    def body(s, sc, ret, n, d):
        # what the block makes must reach the result
        keep = s.name('out'); q = dict(sc); q[keep] = (ret, True)
        return [f'\tvar {keep} = {s.ex(ret, sc, 1)}']+s.block(q, '\t', n, d, False, ret)+[f'\treturn {s.ex(ret, q, 1)}+{keep}' if ret != 'b' else f'\treturn {keep}']
def gen(r):
    g = G(r); T = {'f': 'float', 'i': 'int', 'b': 'bool', 'v2': 'vec2', 'v3': 'vec3', 'v4': 'vec4'}
    for _ in range(r.randint(0, 2)):
        ps = [r.choice(['f', 'i', 'v2', 'v3', 'v4', 'b']) for _ in range(r.randint(1, 3))]; ret = r.choice(['f', 'i', 'v3', 'v4', 'v2']); n = g.name('fn')
        sc = {f'p{i}': (t, False) for i, t in enumerate(ps)}; g.uni = False; b = g.body(sc, ret, r.randint(1, 4), 2); g.uni = True
        g.funcs.append([f'fn {n}('+', '.join(f'p{i}: {T[t]}' for i, t in enumerate(ps))+f') -> {T[ret]} {{']+b+['}']); g.sigs.append((n, (ps, ret)))
    b = g.body({'v': ('v4', False), 'w': ('v2', False)}, 'v4', r.randint(3, 7), 2)
    import re
    fix = lambda l: l
    s = 'struct U {\n\ta: vec4\n\trows: [vec4; 4]\n\tm: mat4\n\tat: vec3\n\tone: float\n\tpair: vec2\n\ttwo: vec2\n}\n\n'
    names = [n for n, _ in g.sigs]
    def callfix(l):
        return l
        # the uniform goes to every function
        for n in names:
            i = 0
            while (i := l.find(n+'(', i)) >= 0:
                j = i+len(n)+1; d = 1
                while d: d += (l[j] == '(')-(l[j] == ')'); j += 1
                if not l.startswith('fn '): l = l[:j-1]+', u'+l[j-1:]
                i += len(n)+1
        return l
    for f in g.funcs: s += '\n'.join(callfix(l) if not l.startswith('fn ') else l for l in f)+'\n\n'
    s += '@fragment\nfn go(@location(0) v: vec4, @location(1) w: vec2, u: U) -> vec4 {\n'+'\n'.join(map(callfix, b))+'\n}\n\n'
    return s
UNI = [[1.0, -2.0, 0.5, 3.0]]+[[i+0.5, -i, 2.0*i, 0.25*i] for i in range(4)]+[[1.0, 2.0, 0.0, -1.0], [0.5, 1.0, 0.0, 0.0], [0.0, -1.0, 2.0, 0.25], [3.0, 0.0, 1.0, 1.0]]+[[0.25, 1.5, -3.0, 0.75], [2.0, -0.5, 4.0, 5.0]]
PTS = [([0.5, 1.0, -1.5, 2.0], [0.25, 0.75]), ([-2.0, 0.0, 3.0, 0.125], [1.0, -1.0]), ([1.0, 1.0, 0.0, -4.0], [2.5, 0.0]), ([3.25, -0.5, 6.0, 1.0], [-0.75, 4.0])]
def full(s):
    v = lambda q: f'vec{len(q)}('+', '.join(str(float(x)) for x in q)+')'
    u = f'U {{ a: {v(UNI[0])}, rows: [{", ".join(v(x) for x in UNI[1:5])}], m: mat4({", ".join(v(x) for x in UNI[5:9])}), at: {v(UNI[9][:3])}, one: {UNI[9][3]}, pair: {v(UNI[10][:2])}, two: {v(UNI[10][2:])} }}'
    s += f'fn main() {{\n\tlet u = {u}\n'
    for p, w in PTS: s += f'\tfor x in [go({v(p)}, {v(w)}, u)] {{\n\t\tprint(x.x)\n\t\tprint(x.y)\n\t\tprint(x.z)\n\t\tprint(x.w)\n\t}}\n'
    return s+'}\n'
def test(s, k):
    open(f'{D}/{k}.fdg', 'w').write(full(s))
    try: e = subprocess.run([F, 'run', f'{k}.fdg'], cwd=D, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=5).stdout.decode()
    except subprocess.TimeoutExpired: return 'cpu endless'
    try: want = [float(x) for x in e.split()]
    except ValueError: return 'cpu '+e[:300]
    subprocess.run(['bash', '-c', f'cd {D}; rm -f {k}.asm; {F} shader {k}.fdg --target hlsl30 -o {k}.hlsl > {k}.log 2>&1 && timeout 100 {H}/dis.sh {k}.hlsl ps_3_0 go > {k}.asm 2> {k}.err </dev/null'])
    if not os.path.exists(f'{D}/{k}.asm'): return 'no hlsl '+open(f'{D}/{k}.log').read()[:300]
    a = open(f'{D}/{k}.asm', encoding='latin1').read().replace('\r', '').replace('\0', '')
    if 'oC0' not in a: return 'fxc '+' '.join(l for l in open(f'{D}/{k}.err', encoding='latin1').read().replace('\0', '').split('\n') if 'error' in l)[-300:]
    got = []
    try:
        for p, w in PTS: got += asm3.run(a, UNI, [p, w+[0.0, 0.0]])
    except Exception as x: return f'runner {x!r}'
    d = [(i, x, y) for i, (x, y) in enumerate(zip(got, want)) if not (abs(x-y) <= 1e-3*max(1, abs(y)) or x != x and y != y)]
    return f'{len(d)} wrong, first {d[:3]}' if d else ''
def small(s, k, what):
    go = True
    while go:
        go = False; L = s.split('\n')
        for i in range(len(L)):
            if L[i].startswith(('struct', '@', '}')) or 'return' in L[i] and L[i].startswith('\treturn'): continue
            if L[i].strip().startswith('}'): continue
            m = 1
            if L[i].endswith('{'):
                d = 0
                for m, l in enumerate(L[i:], 1):
                    d += l.count('{')-l.count('}')
                    if d == 0: break
            q = '\n'.join(L[:i]+L[i+m:])
            if test(q, k).startswith(what) if what != 'wrong' else 'wrong' in test(q, k): s = q; go = True; break
    test(s, k); return s
if __name__ == '__main__':
    seed, n = int(sys.argv[2]), int(sys.argv[3]); bad = 0; other = {}
    def one(j): s = gen(random.Random(seed*100000+j)); return j, s, test(s, f'{seed}_{j}')
    with ThreadPoolExecutor(4) as ex:
        for j, s, r in ex.map(one, range(n)):
            if r and 'wrong' not in r: k = r.split()[0]; other.setdefault(k, []).append((j, r))
            elif r:
                bad += 1
                if bad <= 40: print(j, r, flush=True)
    for k, v in other.items(): print(k, len(v), v[:3])
    print(n, 'programs', bad, 'bad', sum(map(len, other.values())), 'not compared')
