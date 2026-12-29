#!/usr/bin/env python3
"""std/fixed against exact arithmetic (needs mpmath): fixed_model.py FLEDGE SEED COUNT"""
import os, random, subprocess, sys
from fractions import Fraction as Fr
import mpmath as mp
mp.mp.prec = 300
S32, S16 = 1 << 32, 1 << 16
LO32, HI32, LO16, HI16 = -2**63, 2**63-1, -2**31, 2**31-1

SRC = '''use fixed

fn q(s: str) -> fixed.Q32 = fixed.raw32(i128(s))

fn opt(x: fixed.Q32?) -> str = match x {
	some(v) => str(v.raw)
	none => "none"
}

fn main() {
	let l = split(read_file(args()[0]), "\\n")
	for s in l {
		if s=="" { continue }
		let p = split(s, " ")
		if p[0]=="t" {
			print(opt(fixed.parse32(p[1])))
			continue
		}
		if p[0]=="r" {
			print(fixed.ratio32(long(p[1]), long(p[2])).raw, fixed.ratio16(int(p[3]), int(p[4])).raw)
			continue
		}
		if p[0]=="s" {
			let a = fixed.raw16(long(p[1]))
			let b = fixed.raw16(long(p[2]))
			print((a+b).raw, (a-b).raw, (a*b).raw, b.raw==0 ? 0 : (a/b).raw, (-a).raw, a<b, a==b)
			continue
		}
		let a = q(p[1])
		let b = q(p[2])
		let t = q(p[3])
		print((a+b).raw, (a-b).raw, (a*b).raw, b.raw==0 ? long(0) : (a/b).raw, (-a).raw, a<b, a==b, abs(a).raw, min(a, b).raw, max(a, b).raw)
		print(fixed.q32_floor(a).raw, fixed.q32_round(a).raw, fixed.q32_lerp(a, b, t).raw, fixed.q32_sqrt(a).raw, fixed.q32_whole(a), fixed.q32_float(a))
		print(fixed.q32_sin_turns(a).raw, fixed.q32_cos_turns(a).raw, fixed.q32_tan_turns(a).raw, fixed.q32_atan2_turns(a, b).raw, fixed.q32_asin_turns(t).raw, fixed.q32_acos_turns(t).raw)
		let x = fixed.q32_text(a)
		print(x, opt(fixed.parse32(x)))
	}
}
'''


def sat(x, lo, hi): return max(lo, min(hi, x))
def tz(f): return int(f)  # Fraction: toward zero


def num(r):
    c = r.random()
    if c < .1: return r.choice([0, 1, -1, S32, -S32, HI32, LO32, LO32+1, HI32-1, S32//2, -S32//2, S32//4, 3*S32//4, S32//8, S32//6, S32//12])
    if c < .4: return sat(r.randint(-2**r.randint(1, 63), 2**r.randint(1, 63)), LO32, HI32)
    if c < .6: return r.randint(-S32, S32)
    if c < .8: return r.choice([-1, 1])*(r.randint(0, 40)*S32//r.choice([1, 2, 4, 8, 3, 12, 360]))+r.randint(-3, 3)
    return r.randint(-100*S32, 100*S32)


def near(got, want, what, tol=mp.mpf('0.5'), slack=mp.mpf(2)**-20):
    """got is the nearest to want, or next to a tie its neighbour"""
    return abs(mp.mpf(got)-want) <= tol+slack


def text(r):
    c = r.random()
    if c < .3: return ('-' if r.random() < .4 else '')+str(r.randrange(10**r.randint(1, 10)))+'.'+''.join(r.choice('0123456789') for _ in range(r.randint(1, 25)))
    if c < .5:  # next to a tie
        x = Fr(2*r.randint(-2**r.randint(1, 62), 2**r.randint(1, 62))+1, 2*S32)
        s = '-' if x < 0 else ''; x = abs(x)
        d = r.choice([33, 34, 40]); n = tz(x*10**d)+r.choice([0, 0, 1, -1]) if d > 33 else tz(x*10**33)
        n = max(n, 0); z = str(n).rjust(d+1, '0')
        return s+z[:-d]+'.'+z[-d:]
    if c < .6: return str(r.randint(-2**32, 2**32))
    if c < .7: return r.choice(['2147483647.99999999988', '2147483647.9999999999', '-2147483648', '-2147483648.0000000001', '2147483648', '-2147483649', '-0', '0.0', '-0.0', '00012.5', '+1', '1.', '.5', '-.5', '-', '.', '1e3', '1_000', '0x10', '1.5.', '--1', '1.-5', 'nan', '99999999999999999999999999999999999999999999', '0.'+'0'*60+'1', '0.'+'9'*70])
    s = list('12.75'); s[r.randrange(5)] = r.choice(list('+-.ex ,_/:a')); return ''.join(s).replace(' ', '~')


def parse(s):
    import re
    # also '+1', '1.' and '.5'; digits after the 28th of the fraction do not count
    m = re.fullmatch(r'([+-]?)(\d*)(?:\.(\d*))?', s)
    if not m or not (m[2] or m[3]): return 'bad'
    return Fr(m[1]+(m[2] or '0')+'.'+(m[3] or '0')[:28])*S32


def main():
    fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    r = random.Random(seed)
    open(f'fm{seed}.fdg', 'w').write(SRC)
    qs = []
    for _ in range(n):
        c = r.random()
        if c < .2: qs.append(('t', text(r)))
        elif c < .3: qs.append(('r', num(r), num(r) or 1, r.randint(LO16, HI16) >> r.randrange(31), (r.randint(LO16, HI16) >> r.randrange(31)) or 1))
        elif c < .45: qs.append(('s', *(r.choice([LO16, HI16, 0, 1, -1, S16, r.randint(LO16, HI16) >> r.randrange(31), r.randint(LO16, HI16) >> r.randrange(31)]) for _ in range(2))))
        else: qs.append(('q', num(r), num(r), r.randint(-S32-9, S32+9) if r.random() < .8 else num(r)))
    open(f'fm{seed}.in', 'w').write('\n'.join(' '.join(map(str, q)) for q in qs)+'\n')
    p = subprocess.run([fl, 'build', '--release', f'fm{seed}.fdg', '-o', f'fm{seed}.bin'], capture_output=True)
    if p.returncode: print(p.stdout.decode()[:900]); return
    p = subprocess.run([f'./fm{seed}.bin', f'fm{seed}.in'], capture_output=True)
    if p.returncode: print('stopped', p.stderr[-300:], p.stdout[-300:])
    q2 = subprocess.run([fl, 'run', '--interpret', f'fm{seed}.fdg', f'fm{seed}.in'], capture_output=True)
    if q2.stdout != p.stdout: print('INTERPRET differs')
    o = iter(p.stdout.decode().split('\n'))
    bad = {}
    def no(k, *x):
        bad[k] = bad.get(k, 0)+1
        if bad[k] < 4: print(k, *x)
    pi = mp.pi
    for q in qs:
        if q[0] == 't':
            g, w = next(o), parse(q[1])
            if w == 'bad': 
                if g != 'none': no('parse takes', q[1], g)
                continue
            if g == 'none': 
                if LO32 <= w <= HI32: no('parse refuses', q[1])
                continue
            if abs(int(g)-w) > Fr(1, 2) and LO32 <= w <= HI32: no('parse', q[1], g, float(w))
            if not LO32 <= w <= HI32 and int(g) not in (LO32, HI32): no('parse range', q[1], g)
            continue
        if q[0] == 'r':
            g = list(map(int, next(o).split()))
            w = [sat(tz(Fr(q[1]*S32, q[2])), LO32, HI32), sat(tz(Fr(q[3]*S16, q[4])), LO16, HI16)]
            if g != w: no('ratio', q, g, w)
            continue
        if q[0] == 's':
            g = next(o).split(); a, b = q[1:]
            w = [sat(a+b, LO16, HI16), sat(a-b, LO16, HI16), sat(tz(Fr(a*b, S16)), LO16, HI16), sat(tz(Fr(a*S16, b)), LO16, HI16) if b else 0, sat(-a, LO16, HI16), a < b, a == b]
            if g != [str(x).lower() for x in w]: no('q16', q, g, w)
            continue
        a, b, t = q[1:]
        s = lambda x: sat(x, LO32, HI32)
        g = next(o).split()
        w = [s(a+b), s(a-b), s(tz(Fr(a*b, S32))), s(tz(Fr(a*S32, b))) if b else 0, s(-a), a < b, a == b, s(abs(a)), min(a, b), max(a, b)]
        if g != [str(x).lower() for x in w]: no('q32', q, g, w)
        g = next(o).split()
        import math
        k = sat(t, 0, S32)
        rd = (abs(a)+S32//2)//S32*S32*(1 if a >= 0 else -1)
        w = [a//S32*S32, s(rd), s(a+tz(Fr((b-a)*k, S32))), math.isqrt(a*S32) if a > 0 else 0]
        if list(map(int, g[:4])) != w: no('floor round lerp sqrt', q, g, w)
        if int(g[4]) != tz(Fr(a, S32)): no('whole', a, g[4])
        if float(g[5]) != a/S32: no('float', a, g[5], a/S32)
        g = list(map(int, next(o).split()))
        x, y, z = mp.mpf(a)/S32, mp.mpf(b)/S32, mp.mpf(sat(t, -S32, S32))/S32
        fr = mp.mpf(a % S32)/S32
        for v, w, name in [(g[0], mp.sinpi(2*fr)*S32, 'sin'), (g[1], mp.cospi(2*fr)*S32, 'cos'), (g[4], mp.asin(z)/(2*pi)*S32, 'asin'), (g[5], mp.acos(z)/(2*pi)*S32, 'acos')]:
            if not near(v, w, name): no(name, a if name in ('sin', 'cos') else t, v, mp.nstr(w, 25))
        w = mp.atan2(x, y)/(2*pi)*S32 if a or b else mp.mpf(0)
        if w <= -S32//2+mp.mpf('0.5'): w += S32  # -1/2 is given as 1/2
        if not near(g[3], w, 'atan2'): no('atan2', a, b, g[3], mp.nstr(w, 25))
        if mp.cospi(2*fr) != 0:
            w = mp.sinpi(2*fr)/mp.cospi(2*fr)*S32
            if abs(w) < 16*S32 and abs(g[2]-w) > 1: no('tan', a, g[2], mp.nstr(w, 25))
            if abs(w) >= 16*S32 and abs(g[2]-sat(w, LO32, HI32))/abs(sat(w, LO32, HI32)) > mp.mpf(10)**-6: no('tan big', a, g[2], mp.nstr(w, 25))
        g = next(o).split()
        if g[1] != str(a): no('text back', a, g)
        x = Fr(g[0])*S32
        if abs(x-a) > Fr(1, 2): no('text', a, g)
        d = len(g[0].split('.')[1])
        if d > 1:
            m = Fr(a, S32)*10**(d-1)
            for c in (m.__floor__(), m.__floor__()+1):
                e = Fr(c, 10**(d-1))*S32
                if abs(e-a) < Fr(1, 2): no('text shorter', a, g[0], float(e/S32)); break
    print(n, bad)


main()
