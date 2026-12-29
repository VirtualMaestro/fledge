#!/usr/bin/env python3
"""Floats to and from text, conversions and arithmetic against numpy: floats_model.py FLEDGE SEED COUNT"""
import math, os, random, struct, subprocess, sys
import numpy as np
np.seterr(all='ignore')
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); r = random.Random(seed)
F = lambda b: struct.unpack('<d', struct.pack('<Q', b & (1 << 64)-1))[0]
bits = lambda x: struct.unpack('<q', struct.pack('<d', x))[0]
def one(): return float(one_())
def one_():
    k = r.random()
    if k < .3: return F(r.getrandbits(64))
    if k < .5: return float(np.uint32(r.getrandbits(32)).view(np.float32))
    if k < .6: return r.uniform(-1e4, 1e4)
    if k < .7: return float(r.randint(-10**r.randint(1, 25), 10**r.randint(1, 25)))
    if k < .8: return r.randint(-10**6, 10**6)/10**r.randint(0, 6)
    if k < .85: return r.choice([0.0, -0.0, math.inf, -math.inf, math.nan, 5e-324, 2.2250738585072014e-308, 1.7976931348623157e308, 1.401298464324817e-45, 3.4028234663852886e38, 3.4028235677973366e38, 1e21, 1e22, 1e23, 1e16, 9007199254740993.0, 1e-5, 1e-4, 0.1, 2147483647.5, 9.223372036854775e18, 1.8446744073709552e19])
    if k < .95: x = 2.0**r.randint(-1074, 1023); return r.choice([x, np.nextafter(x, 0), np.nextafter(x, np.inf)])*r.choice([1, -1])
    a = np.float32(abs(F(r.getrandbits(64)) % 1e30)); return (float(a)+float(np.nextafter(a, np.float32(np.inf))))/2
def text():
    k = r.random()
    if k < .3: return repr(abs(one())) if math.isfinite(x := one()) else '1.5'
    if k < .6: return f'{r.randint(0, 10**r.randint(1, 22))}.{r.randint(0, 10**r.randint(1, 25))}e{r.randint(-60, 12)}'
    if k < .8:  # near the middle of two f64 or f32
        x = abs(one()); x = x if math.isfinite(x) and 1e-290 < x < 1e300 else 1.1
        from fractions import Fraction as Q
        y = np.float32(x) if r.random() < .5 and 1e-30 < x < 1e30 else np.float64(x); q = (Q(float(y))+Q(float(np.nextafter(y, y.dtype.type(np.inf)))))/2
        e = math.floor(math.log10(x)); d = r.choice([17, 20, 30, 60]); v = q*Q(10)**(d-e); v = v.numerator//v.denominator+r.choice([0, 0, 1]); return f'{v}e{e-d}'
    return ('-' if r.random() < .3 else '')+str(r.randint(0, 10**r.randint(1, 40)))
Q = []
for _ in range(n):
    k = r.random()
    if k < .4: Q.append(('s', one()))
    elif k < .65:
        while True:
            t = text(); x = float(t)
            if math.isfinite(x) and abs(x) < 3e38: break
        Q.append(('p', 0.0, t))
    elif k < .75: Q.append(('i', 0.0, r.getrandbits(r.randint(1, 127))*r.choice([1, -1]), r.choice([r.getrandbits(64)-(1 << 63), r.getrandbits(r.randint(1, 62)), (1 << r.randint(25, 62))+r.randint(-3, 3)])))
    else: x = one(); Q.append(('a', x, one() if r.random() < .7 else x*r.choice([1, -1, 1+2**-52, 3])))
f = f'fl{seed}'
open(f+'.in', 'w').write('\n'.join(' '.join([q[0], str(bits(q[1]))]+[str(bits(z)) if isinstance(z, float) else str(z) for z in q[2:]]) for q in Q)+'\n')
bad = {}
def no(k, *x):
    bad[k] = bad.get(k, 0)+1
    if bad[k] < 5: print(k, *x)
def f32txt(s): z = f32txt_(s); return -z if s.startswith('-') and z == 0 and not np.signbit(z) else z
def f32txt_(s):  # correct rounding of a decimal text to f32, by exact numbers
    from fractions import Fraction as X
    q = X(s); y = np.float32(float(q)); c = [z for z in (np.nextafter(y, np.float32(-np.inf)), y, np.nextafter(y, np.float32(np.inf))) if np.isfinite(z)]
    m = min(abs(X(float(z))-q) for z in c); c = [z for z in c if abs(X(float(z))-q) == m]; return c[0] if len(c) == 1 else [z for z in c if z.view(np.uint32) % 2 == 0][0]
def same(s, x, t):  # the shortest text that reads back
    x = t(x)
    if math.isnan(x): return s == 'nan'
    if math.isinf(x): return s == ('inf' if x > 0 else '-inf')
    if t is np.float32 and f32txt(s) != x: return False
    if t is np.float64 and float(s) != x: return False
    if math.copysign(1, float(s)) != math.copysign(1, x): return False
    D = lambda z: z.lstrip('-').lower().split('e')[0].replace('.', '').strip('0')
    return len(D(s)) == len(D(np.format_float_scientific(x, unique=True, trim='-')))
clamp = lambda x, a, b: 0 if math.isnan(x) else a if x <= a else b if x >= b else int(x)
subprocess.run([fl, 'build', '--release', 'floats_model.fdg', '-o', f+'.bin'], capture_output=True)
outs = [subprocess.run(c, capture_output=True, text=True).stdout for c in (['./'+f+'.bin', f+'.in'], [fl, 'run', 'floats_model.fdg', f+'.in'], [fl, 'run', '--interpret', 'floats_model.fdg', f+'.in'])]
if outs[0] != outs[1] or outs[0] != outs[2]: no('modes', [x for x in zip(*[o.split('\n') for o in outs]) if len(set(x)) > 1][:3])
L = outs[0].split('\n')
if len(L) != len(Q)+1: no('lines', len(L), Q[len(L)-1])
D, S = np.float64, np.float32
for q, l in zip(Q, L):
    o = l.split(' ')
    if q[0] == 's':
        x = float(q[1]); y = S(x); w = [clamp(x, -(1 << 31), (1 << 31)-1), clamp(x, -(1 << 63), (1 << 63)-1), clamp(x, 0, (1 << 64)-1), clamp(x, -(1 << 127), (1 << 127)-1), clamp(x, 0, (1 << 128)-1)]
        if not same(o[0], x, D): no('str f64', repr(x), o[0])
        if not same(o[1], y, S): no('str f32', y, o[1])
        if not same(o[2], float(y), D): no('f64 of f32', y, o[2])
        if [int(z) for z in o[3:]] != w: no('to int', repr(x), o[3:], w)
    elif q[0] == 'p':
        if int(o[0]) != bits(float(q[2])): no('f64(text)', q[2], o[0], bits(float(q[2])))
        if not same(o[1], float(f32txt(q[2])), D): no('f32(text)', q[2], o[1], f32txt(q[2]))
    elif q[0] == 'i':
        k, m = q[2], q[3]; u = m & (1 << 64)-1
        for a, b, t in zip(o, [k, k, m, m, u, u, m >> 32], [D, S, D, S, D, S, S]):
            w = float(b) if t is D else f32txt(str(b))
            if not same(a, w, t): no('of int', b, t.__name__, a, w)
    else:
        x, y = D(q[1]), D(q[2]); a, b = S(x), S(y)
        w = [x+y, x-y, x*y, x/y, a+b, a-b, a*b, a/b, np.sqrt(abs(x)), np.sqrt(abs(a)), np.floor(x), np.floor(a), y if y < x else x, b if b > a else a]
        for i, (g, z) in enumerate(zip(o, w)):
            if not same(g, z, type(z)): no('arith', i, repr(x), repr(y), g, z)
        if o[14:] != [str(bool(v)).lower() for v in (x < y, a >= b, x == y)]: no('compare', x, y, o[14:])
print(n, bad)
