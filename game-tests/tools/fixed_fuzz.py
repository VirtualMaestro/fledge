#!/usr/bin/env python3
"""std/fixed (Q32 and Q16) against exact numbers (fractions and mpmath), by the rules of spec/modules/fixed.md.
Usage: fixed_fuzz.py FLEDGE SEED N [run|interpret]"""
import json, math, os, random, subprocess, sys, tempfile
from fractions import Fraction as Fr
import mpmath as M
M.mp.prec = 200
C, seed, N = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4:] and sys.argv[4] == "interpret"
r = random.Random(seed)
ONE, LO, HI = 1 << 32, -(1 << 63), (1 << 63) - 1


def num():
    k = r.randrange(7)
    if k == 0: return r.choice([0, 1, -1, ONE, -ONE, ONE // 2, -ONE // 2, LO, HI, LO + 1, ONE // 4, 3 * ONE // 2])
    if k < 3: return r.randrange(-2 * ONE, 2 * ONE)
    if k == 3: return r.randrange(-1000, 1000)
    if k == 4: return r.randrange(-1000, 1000) * ONE // r.choice([1, 2, 3, 8, 10])
    return r.randrange(-(1 << r.randrange(1, 64)), 1 << r.randrange(1, 64)) if k == 5 else r.randrange(LO, HI)


SRC = """use fixed
use json

fn b(x: bool) -> long = x ? 1 : 0

fn main() {
	let all = json.read([[long]], read_file(args()[0]))??[]
	for c in all {
		let x = fixed.raw32(i128(c[0]))
		let y = fixed.raw32(i128(c[1]))
		let t = fixed.raw32(i128(c[2]))
		let o: [long] = [(x+y).raw, (x-y).raw, (x*y).raw, y.raw==0 ? 0 : (x/y).raw, (-x).raw, b(x<y), b(x==y), b(x>=y)]
		push(o, fixed.q32_abs(x).raw)
		push(o, fixed.q32_min(x, y).raw)
		push(o, fixed.q32_max(x, y).raw)
		push(o, fixed.q32_floor(x).raw)
		push(o, fixed.q32_round(x).raw)
		push(o, fixed.q32_lerp(x, y, t).raw)
		push(o, fixed.q32_sqrt(x).raw)
		push(o, fixed.q32_sin_turns(x).raw)
		push(o, fixed.q32_cos_turns(x).raw)
		push(o, fixed.q32_tan_turns(x).raw)
		push(o, fixed.q32_atan2_turns(y, x).raw)
		push(o, fixed.q32_asin_turns(t).raw)
		push(o, fixed.q32_acos_turns(t).raw)
		push(o, long(fixed.q32_whole(x)))
		let s = fixed.q32_text(x)
		push(o, (fixed.parse32(s)??fixed.q32(77)).raw)
		let a = fixed.raw16(c[0]/65536/65536)
		let d = fixed.raw16(c[1]/65536/32768)
		push(o, long((a+d).raw))
		push(o, long((a*d).raw))
		push(o, d.raw==0 ? 0 : long((a/d).raw))
		push(o, long(a.raw))
		push(o, long(d.raw))
		print(json.write(o)+s+" "+str(fixed.q32_float(x)))
	}
}
"""
cs = [[num(), num(), r.choice([num(), r.randrange(0, ONE), r.randrange(-ONE, ONE)])] for _ in range(N)]
with tempfile.TemporaryDirectory() as d:
    open(d + "/a.fdg", "w").write(SRC); json.dump(cs, open(d + "/c.json", "w"))
    o = subprocess.run([C, "run"] + (["--interpret"] if MODE else []) + [d + "/a.fdg", d + "/c.json"], capture_output=True, text=True)
if o.returncode: print(o.stdout[-1500:], o.stderr[-800:])
bad = {}
sat = lambda v, lo=LO, hi=HI: max(lo, min(hi, v))
tz = lambda q: math.trunc(q)


def say(k, c, got, want):
    bad[k] = bad.get(k, 0) + 1
    if bad[k] < 5: print(k, c, "got", got, "want", want)


def near(v):
    """v (mpf) in raw units: the nearest integer and the distance of a tie"""
    n = int(M.nint(v)); return n, abs(abs(v - M.floor(v)) - M.mpf(1) / 2) < M.mpf(2) ** -20


for c, l in zip(cs, o.stdout.split("\n")):
    x, y, t = c
    i = l.index("]") + 1
    g = json.loads(l[:i]); s, f = l[i:].rsplit(" ", 1)
    u = max(0, min(ONE, t))
    half = lambda v: (abs(v) * 2 + ONE) // (2 * ONE) * (1 if v >= 0 else -1)
    w = [sat(x + y), sat(x - y), sat(tz(Fr(x * y, ONE))), sat(tz(Fr(x * ONE, y))) if y else 0, sat(-x), x < y, x == y, x >= y, sat(abs(x)), min(x, y), max(x, y),
         x // ONE * ONE, sat(half(x) * ONE), None, math.isqrt(x * ONE) if x > 0 else 0]
    names = "add sub mul div neg lt eq ge abs min max floor round lerp sqrt".split()
    dl = y - x; w[13] = sat(x + tz(Fr(dl * u, ONE)))
    for n, a, b in zip(names, g, w):
        if a != b: say(n, c, a, int(b))
    ang = M.mpf(x % ONE) / ONE
    tt = M.mpf(max(-ONE, min(ONE, t))) / ONE
    two = 2 * M.pi
    for n, a, v in [("sin", g[15], M.sin(two * ang)), ("cos", g[16], M.cos(two * ang)), ("atan2", g[18], M.atan2(y, x) / two if x or y else M.mpf(0)), ("asin", g[19], M.asin(tt) / two), ("acos", g[20], M.acos(tt) / two)]:
        k, tie = near(v * ONE)
        if n == "atan2" and k == -ONE // 2: k = ONE // 2  # above -1/2
        if a != k and not (tie and abs(a - k) == 1): say(n, c, a, k)
    co = M.cos(two * ang)
    if abs(co) > M.mpf(2) ** -150:
        v = M.tan(two * ang) * ONE
        if abs(v) < 16 * ONE and abs(a := g[17] - v) > 1: say("tan", c, g[17], int(v))
    if g[21] != tz(Fr(x, ONE)) and g[21] != x // ONE: say("whole", c, g[21], tz(Fr(x, ONE)))
    if g[22] != x: say("text back", c, s, x)
    if float(f) != float(Fr(x, ONE)): say("float", c, f, float(Fr(x, ONE)))
    # a shorter text that reads as x too?
    digits = s.lstrip("-").split(".")
    if len(digits[1]) > 1:
        k = len(digits[1]) - 1
        q = Fr(round(Fr(x * 10 ** k, ONE)), 10 ** k)
        if round(q * ONE) == x and abs(q * ONE - x) < Fr(1, 2): say("text not shortest", c, s, str(float(q)))
    p, q = g[26], g[27]; l16, h16 = -(1 << 31), (1 << 31) - 1
    if p != tz(Fr(x, 1 << 32)) or q != sat(tz(Fr(tz(Fr(y, 65536)), 32768)), l16, h16): say("raw16", c, [p, q], "")
    for n, a, b in zip(["add16", "mul16", "div16"], g[23:26], [p + q, tz(Fr(p * q, 65536)), tz(Fr(p * 65536, q)) if q else 0]):
        if a != sat(b, l16, h16): say(n, c, a, b)
print(len(cs), "cases, differ:", bad)
