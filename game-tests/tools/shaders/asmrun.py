#!/usr/bin/env python3
"""Runs the assembly of a cs_5_0 shader (D3DDisassemble) for a few threads: integers, floats, loops, raw buffers.
run(asm, bufs, n): bufs {'t0': [ints], 'u0': [ints]}, changes the u ones."""
import re, struct
U = 0xffffffff
def s(x): x &= U; return x - (1 << 32) if x >> 31 else x
def f(x): return struct.unpack('f', struct.pack('I', x & U))[0]
def b(x):
    try: return struct.unpack('I', struct.pack('f', x))[0]
    except OverflowError: return 0x7f800000 if x > 0 else 0xff800000
def split(a):
    out, d, c = [], 0, ''
    for ch in a:
        d += (ch in '([') - (ch in ')]')
        if ch == ',' and d == 0: out.append(c.strip()); c = ''
        else: c += ch
    return out + ([c.strip()] if c.strip() else [])
def lit(x):
    x = x.strip()
    if x.startswith('0x'): return int(x, 16)
    if re.fullmatch(r'-?\d+', x): return int(x) & U
    return b(float(x.replace('1.#INF', 'inf')))
def parse(asm):
    code = []; icb = []; 
    for l in asm.split('\n'):
        l = l.strip()
        if l.startswith('dcl_immediateConstantBuffer') or l.startswith('{'):
            for m in re.finditer(r'\{ *([^{}]+)\}', l): icb.append([lit(x) for x in m[1].split(',')])
            continue
        if not l or l.startswith('//') or l.startswith('dcl') or l.startswith('cs_'): continue
        op, _, a = l.partition(' '); code.append((re.sub(r'\(.*', '', op), split(a)))
    return code, icb
MASK = 'xyzw'
class Run:
    def __init__(self, code, icb, bufs, tid): self.c, self.icb, self.b, self.tid = code, icb, bufs, tid; self.r = {}; self.x = {}
    def src(self, a, flt=False):
        neg = a.startswith('-'); a = a[1:] if neg else a
        ab = a.startswith('|'); a = a.strip('|')
        if a.startswith('l('):
            v = [lit(x) for x in a[2:-1].split(',')]; v = v*4 if len(v) == 1 else v
        else:
            m = re.fullmatch(r'(\w+?)(\d*)((?:\[[^\]]*\])*)\.(\w+)', a); assert m, a
            n, k, ix, sw = m.groups()
            if n == 'vThreadID': q = [self.tid, 0, 0, 0]
            elif n == 'icb': q = self.icb[self.idx(ix[1:-1])]
            elif n == 'x': q = self.x.get((k, self.idx(ix[1:-1])), [0]*4)
            else: q = self.r.setdefault(n+k, [0]*4)
            sw = sw*4 if len(sw) == 1 else (sw + sw[-1]*3)[:4]
            v = [q[MASK.index(c)] for c in sw]
        if ab: v = [x & 0x7fffffff for x in v]
        if neg: v = [(x ^ 0x80000000) if flt else (-x) & U for x in v]
        return v
    def idx(self, t):
        n = 0
        for p in t.split('+'):
            p = p.strip(); n += int(p) if p.isdigit() else s(self.src(p)[0])
        return n
    def dst(self, a, v, sat=False):
        if a == 'null': return
        m = re.fullmatch(r'(\w+?)(\d*)((?:\[[^\]]*\])*)\.(\w+)', a); n, k, ix, sw = m.groups()
        q = self.x.setdefault((k, self.idx(ix[1:-1])), [0]*4) if n == 'x' else self.r.setdefault(n+k, [0]*4)
        for c in sw: q[MASK.index(c)] = v[MASK.index(c)] & U
    def go(self):
        c = self.c; pc = 0; steps = 0; stack = []
        ends = {}; st = []
        for i, (o, a) in enumerate(c):
            if o in ('if_nz', 'if_z', 'loop'): st.append([i])
            elif o == 'else': st[-1].append(i)
            elif o in ('endif', 'endloop'):
                h = st.pop(); 
                for j in h: ends[j] = (h[1] if len(h) > 1 and j == h[0] else i, i)
                ends[i] = h[0]
        loops = [[(i, ends[i][1]) for i in range(len(c)) if c[i][0] == 'loop' and i < k < ends[i][1]] for k in range(len(c))]
        while pc < len(c):
            steps += 1
            if steps > 200000: return 'endless'
            o, a = c[pc]
            sat = o.endswith('_sat'); o = o[:-4] if sat else o
            if o == 'ret': return
            if o in ('retc_nz', 'retc_z'):
                if (self.src(a[0])[0] != 0) == (o == 'retc_nz'): return
            elif o in ('if_nz', 'if_z'):
                if (self.src(a[0])[0] != 0) != (o == 'if_nz'): pc = ends[pc][0]
            elif o == 'else': pc = ends[pc][1]
            elif o in ('endif', 'loop') or o.startswith('sync'): pass
            elif o == 'endloop': pc = ends[pc]
            elif o in ('break', 'breakc_nz', 'breakc_z'):
                if o == 'break' or (self.src(a[0])[0] != 0) == (o == 'breakc_nz'): pc = loops[pc][-1][1]
            elif o in ('continue', 'continuec_nz', 'continuec_z'):
                if o == 'continue' or (self.src(a[0])[0] != 0) == (o == 'continuec_nz'): pc = loops[pc][-1][0]
            elif o == 'store_raw':
                k, sw = a[0].split('.'); at = self.src(a[1])[0]//4; v = self.src(a[2]); q = self.b[k]
                for i, _ in enumerate(sw):
                    if at+i < len(q): q[at+i] = v[i]
            elif o in ('ld_raw', 'ld_raw_indexable'):
                at = self.src(a[1])[0]//4; k, sw = a[2].split('.'); q = self.b[k]; sw = sw*4 if len(sw) == 1 else sw
                self.dst(a[0], [q[at+MASK.index(x)] if at+MASK.index(x) < len(q) else 0 for x in sw])
            elif o == 'udiv':
                x, y = self.src(a[2]), self.src(a[3]); self.dst(a[1], [(p % q if q else U) for p, q in zip(x, y)]) if a[0] == 'null' else None
                if a[0] != 'null':
                    r = [(p % q if q else U) for p, q in zip(x, y)]; self.dst(a[0], [(p//q if q else U) for p, q in zip(x, y)]); self.dst(a[1], r)
            elif o in ('imul', 'umul'):
                x, y = self.src(a[2]), self.src(a[3]); assert a[0] == 'null'; self.dst(a[1], [(p*q) & U for p, q in zip(x, y)])
            elif o in ('dp2', 'dp3', 'dp4'):
                x, y = self.src(a[1], True), self.src(a[2], True); self.dst(a[0], [b(sum(f(x[i])*f(y[i]) for i in range(int(o[2]))))]*4)
            elif o in ('bfi', 'swapc'):
                v = [self.src(x) for x in a[1 if o == 'bfi' else 2:]]
                if o == 'bfi': self.dst(a[0], [((q[2] << (q[1] & 31)) & m | q[3] & ~m) & U for q in zip(*v) for m in [(((1 << (q[0] & 31))-1) << (q[1] & 31)) & U]])
                else: self.dst(a[0], [y if c else x for c, x, y in zip(*v)]); self.dst(a[1], [x if c else y for c, x, y in zip(*v)])
            elif o in ('ubfe', 'ibfe'):
                w, p, x = [self.src(q) for q in a[1:]]
                def ex(w, p, x):
                    w &= 31; p &= 31; r = (x >> p) & ((1 << w)-1); return (r - (1 << w)) & U if o == 'ibfe' and w and r >> (w-1) else r
                self.dst(a[0], [ex(*q) for q in zip(w, p, x)])
            else:
                flt = o in ('add', 'mul', 'mad', 'div', 'lt', 'ge', 'eq', 'ne', 'min', 'max', 'ftoi', 'ftou', 'round_ni', 'round_z', 'mov', 'movc', 'frc', 'sqrt')
                v = [self.src(x, flt) for x in a[1:]]; self.dst(a[0], [self.op(o, *[q[i] for q in v], sat=sat) for i in range(4)])
            pc += 1
    def op(self, o, x, y=0, z=0, sat=False):
        T = lambda c: U if c else 0
        I = {'mov': lambda: x, 'movc': lambda: y if x else z, 'and': lambda: x & y, 'or': lambda: x | y, 'xor': lambda: x ^ y, 'not': lambda: ~x,
             'ineg': lambda: -x, 'iadd': lambda: x + y, 'imad': lambda: x*y + z, 'umad': lambda: x*y + z, 'ieq': lambda: T(x == y), 'ine': lambda: T(x != y), 'ilt': lambda: T(s(x) < s(y)),
             'ige': lambda: T(s(x) >= s(y)), 'ult': lambda: T(x < y), 'uge': lambda: T(x >= y), 'imin': lambda: min(s(x), s(y)), 'imax': lambda: max(s(x), s(y)),
             'umin': lambda: min(x, y), 'umax': lambda: max(x, y), 'ishl': lambda: x << (y & 31), 'ishr': lambda: s(x) >> (y & 31), 'ushr': lambda: x >> (y & 31),
             'itof': lambda: b(float(s(x))), 'utof': lambda: b(float(x)), 'ftoi': lambda: int(f(x)), 'ftou': lambda: max(0, int(f(x)))}
        if o in I: return I[o]() & U
        F = {'add': lambda: f(x)+f(y), 'mul': lambda: f(x)*f(y), 'mad': lambda: f(x)*f(y)+f(z), 'div': lambda: f(x)/f(y), 'min': lambda: min(f(x), f(y)), 'max': lambda: max(f(x), f(y)),
             'round_ni': lambda: float(__import__('math').floor(f(x))), 'round_z': lambda: float(int(f(x)))}
        if o in F: r = F[o](); return b(min(1.0, max(0.0, r)) if sat else r)
        C = {'lt': lambda: T(f(x) < f(y)), 'ge': lambda: T(f(x) >= f(y)), 'eq': lambda: T(f(x) == f(y)), 'ne': lambda: T(f(x) != f(y))}
        if o in C: return C[o]()
        if o == 'mov' : return b(min(1.0, max(0.0, f(x)))) if sat else x
        raise Exception('op ' + o)
def run(asm, bufs, n):
    code, icb = parse(asm)
    for t in range(n):
        r = Run(code, icb, bufs, t).go()
        if r: return r
if __name__ == '__main__':
    import sys
    a = open(sys.argv[1], 'rb').read().decode('latin1').replace('\0', ''); bufs = {'t0': list(range(8)), 'u0': [0]*8}; print(run(a, bufs, 8) or bufs['u0'])
