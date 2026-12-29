#!/usr/bin/env python3
"""Random programs with vectors of std/simd; each also does the same lane by lane with plain numbers, and all modes must
print the same. usage: simd_fuzz.py FLEDGE SEED COUNT"""
import os, random, subprocess, sys
T = {'f64x2': (2, 'f64'), 'f64x4': (4, 'f64'), 'f32x4': (4, 'f32'), 'f32x8': (8, 'f32'), 'i64x2': (2, 'long'), 'i32x4': (4, 'int'), 'u8x16': (16, 'u8')}


class G:
    def __init__(s, r):
        s.r, s.o, s.n, s.v, s.m = r, [], 0, [], []

    def lit(s, e):
        r = s.r
        if e in ('f64', 'f32'):
            x = r.choice(['0.0', '-0.0', '1.0', '-1.5', '3.25', '1e30', '-1e-30', '0.1', 'nan', 'inf', '-inf', '7.0', '-2.5', '1e-40', '0.5'])
            return f'{x}_{e}' if x in ('nan', 'inf') else f'-inf_{e}' if x == '-inf' else x if e == 'f64' else f'f32({x})'
        if e == 'long': return r.choice(['0l()', '1', '-1', '9223372036854775807', '-9223372036854775807-1', '5', '-7', '4294967296', '123456789123']).replace('0l()', '0')
        if e == 'int': return str(r.randint(-50, 50))
        return str(r.randint(0, 255))

    def new(s, k):
        s.n += 1
        return f'{k}{s.n}'

    def make(s, t):
        n, e = T[t]
        a, i = s.new('a'), s.new('v')
        conv = {'long': 'long(%s)', 'f32': '%s'}.get(e, '%s')
        s.o.append(f'let {a}: [{e}] = [{", ".join(s.lit(e) for _ in range(n+3))}]')
        k = s.r.randint(0, 3)
        s.o.append(f'let {i} = simd.{t}_load({a}, {k})')
        s.o.append(f'let {i}s: [{e}] = slice({a}, {k}, {k+n})')
        s.v.append((i, t))

    def pick(s, t):
        c = [v for v, u in s.v if u == t]
        return s.r.choice(c)

    def step(s):
        r = s.r
        t = r.choice(s.types)
        n, e = T[t]
        fl = e in ('f64', 'f32')
        a, b, i = s.pick(t), s.pick(t), s.new('v')
        idx = f'range(0, {n})'
        c = r.random()
        def out(vec, lane):
            s.o.append(f'let {i} = {vec}')
            s.o.append(f'let {i}s: [{e}] = map({idx}, q => {lane})')
            s.v.append((i, t))
        def num(x): return f'f32({x})' if e == 'f32' and 'f32' not in x else f'long({x})' if e == 'long' else x
        A, B = f'{a}s[q]', f'{b}s[q]'
        if c < .4:
            op = r.choice('+-*/' if fl else '+-*' if e != 'u8' else '&|^+-')
            if e == 'int':
                op = r.choice('+-'); a2, b2 = f'cut_{t}({a})', f'cut_{t}({b})'; out(f'{a2}{op}{b2}', f'cut({A}){op}cut({B})')
            elif e == 'u8' and op in '+-':
                z = r.choice([15, 63])
                if op == '+': out(f'({a}&simd.u8x16({z}))+({b}&simd.u8x16({z}))', f'(int({A})&{z})+(int({B})&{z})')
                else: out(f'({a}|simd.u8x16(192))-({b}&simd.u8x16({z}))', f'(int({A})|192)-(int({B})&{z})')
            elif r.random() < .3 and e != 'u8': k = s.lit(e); k = f'({num(k)})'; x, y = (f'{a}{op}{k}', f'{A}{op}{k}') if r.random() < .6 else (f'{k}{op}{a}', f'{k}{op}{A}'); out(x, y)
            elif e == 'u8': out(f'{a}{op}{b}', f'int({A}){op}int({B})')
            else: out(f'{a}{op}{b}', f'{A}{op}{B}')
        elif c < .5:
            f = r.choice(['min', 'max']); out(f'{f}({a}, {b})', f'{f}({A}, {B})')
        elif c < .62:
            if fl: f = r.choice(['abs', 'sqrt', 'floor', '-']); out(f'-{a}' if f == '-' else f'{f}({a})', f'-{A}' if f == '-' else f'{f}({A})')
            elif e == 'int': out(f'abs(-{a})', f'abs(-{A})')
            elif e == 'u8': out(f'shuffle({a}, {b}&simd.u8x16(15))', f'{a}s[{B}&15]')
            else: out(f'-{a}', f'-{A}')
        elif c < .85:
            f, o = r.choice([('lt', '<'), ('le', '<='), ('gt', '>'), ('ge', '>='), ('eq', '=='), ('ne', '!=')])
            m = s.new('m')
            s.o.append(f'let {m} = {f}({a}, {b})')
            s.o.append(f'let {m}s = map({idx}, q => {A}{o}{B})')
            s.m.append((m, t))
            ms = [x for x, u in s.m if u == t]
            x, y = r.choice(ms), r.choice(ms)
            z, w = r.choice([(x, f'{x}s[q]'), (f'({x}&{y})', f'({x}s[q]&&{y}s[q])'), (f'({x}|{y})', f'({x}s[q]||{y}s[q])'), (f'(~{x})', f'!{x}s[q]')])
            d, g = s.pick(t), s.pick(t)
            out(f'select({z}, {d}, {g})', f'{w} ? {d}s[q] : {g}s[q]')
            s.o.append(f'print(any({z}), all({z}), count({z}), {z}[{r.randrange(n)}])')
            s.o.append(f'let {m}c = map({idx}, q => {w})')
            s.o.append(f'same(any({z})==any({m}c, q => q)&&all({z})==all({m}c, q => q)&&count({z})==count({m}c, q => q), "mask {m}")')
        elif c < .93:
            s.o.append(f'print(show_{e}([{"f64(" if e == "f32" else "long(" if e in ("int", "u8") else ""}sum({a}){")" if e in ("f32", "int", "u8") else ""}]))' if e not in ('f32', 'u8', 'int') else f'print(str(sum({a})))')
            if e != 'u8': s.o.append(f'print(({a}=={b})==all({idx}, q => {A}=={B}))')
        else:
            z = s.new('z')
            s.o.append(f'let {z}: [{e}] = map(range(0, {n+4}), q => {num(s.lit(e))})')
            k = r.randint(0, 4)
            s.o.append(f'store({a}, {z}, {k})')
            s.o.append(f'print(show_{e}({z}))')

    def program(s):
        r = s.r
        s.types = r.sample(list(T), r.randint(1, 3))
        for t in s.types: s.make(t); s.make(t)
        for _ in range(r.randint(5, 25)): s.step()
        for v, t in s.v:
            n, e = T[t]
            s.o.append(f'same(show_{e}([{", ".join(f"{v}[{i}]" for i in range(n))}])==show_{e}({v}s), "{v}")')
            s.o.append(f'print(show_{e}({v}s))')
        body = ''.join('\t'+x+'\n' for x in s.o)
        return '''use simd
use encoding

let zero = len(args())==9 ? 1.0 : 0.0
let nan_f64 = zero/zero
let inf_f64 = 1.0/zero
let nan_f32 = f32(zero)/f32(zero)
let inf_f32 = f32(1.0)/f32(zero)

fn cut(x: int) -> int = max(-1000000, min(1000000, x))

fn cut_i32x4(v: simd.i32x4) -> simd.i32x4 = max(simd.i32x4(-1000000), min(simd.i32x4(1000000), v))

fn show_f64(a: [f64]) -> str = join(map(a, x => x!=x ? "nan" : encoding.hex(encoding.f64_be(x))), " ")

fn show_f32(a: [f32]) -> str = join(map(a, x => x!=x ? "nan" : encoding.hex(encoding.f32_be(f64(x)))), " ")

fn show_long(a: [long]) -> str = join(map(a, x => str(x)), " ")

fn show_int(a: [int]) -> str = join(map(a, x => str(x)), " ")

fn show_u8(a: [u8]) -> str = join(map(a, x => str(x)), " ")

fn same(ok: bool, what: str) {
	if !ok { print("LANES differ "+what) }
}

fn run() {
'''+body+'''}

fn main() {
	run()
}
'''


def main():
    fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    c = {}
    for j in range(n):
        f = f'sd{seed}'
        open(f+'.fdg', 'w').write(G(random.Random(seed*1000003+j)).program())
        a = subprocess.run([fl, 'run', f+'.fdg'], capture_output=True)
        b = subprocess.run([fl, 'run', '--interpret', f+'.fdg'], capture_output=True)
        p = subprocess.run([fl, 'build', '--release', f+'.fdg', '-o', f+'.bin'], capture_output=True)
        d = subprocess.run(['./'+f+'.bin'], capture_output=True) if p.returncode == 0 else p
        k = 'refused' if b'"errors"' in a.stdout else 'LANES' if b'LANES' in a.stdout+b.stdout+d.stdout else 'MODES' if not a.stdout == b.stdout == d.stdout else 'STOP' if a.returncode else 'ok'
        c[k] = c.get(k, 0)+1
        if k != 'ok' and c[k] < 4:
            print(j, k, a.stdout[-300:] if k in ('refused', 'STOP') else [x for x in a.stdout.split(b'\n')+b.stdout.split(b'\n')+d.stdout.split(b'\n') if b'LANES' in x][:4], a.stderr[-200:], flush=True)
            os.rename(f+'.fdg', f'{f}_{j}.fdg')
    print(c)


main()
