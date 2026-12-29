#!/usr/bin/env python3
"""Runs the assembly of a ps_3_0 shader (D3DDisassemble) without textures. run(asm, consts, inputs) -> oC0"""
import math, re, struct
def F(x):
    try: return struct.unpack('f', struct.pack('f', x))[0]
    except OverflowError: return math.copysign(math.inf, x)
S = {c: i for i, c in enumerate('xyzw')}
def parse(asm):
    code = []; defs = {}
    for l in asm.split('\n'):
        l = l.strip()
        if not l or l.startswith('//') or l == 'ps_3_0': continue
        op, _, a = l.partition(' '); a = [x.strip() for x in a.split(',')]
        if op in ('def', 'defi', 'defb'): defs[a[0]] = [(x == 'true') if op == 'defb' else float(x.replace('1.#INF', 'inf')) for x in a[1:]]; continue
        if op.startswith('dcl_texcoord'): defs['in '+a[0].partition('.')[0]] = int(op.split('_')[1][8:] or 0)
        if op.startswith('dcl'): continue
        code.append((op, a))
    return code, defs
def run(asm, consts, inputs):
    code, defs = parse(asm); ins = {k[3:]: v for k, v in defs.items() if k.startswith('in ')}; defs = {k: v for k, v in defs.items() if not k.startswith('in ')}; reg = {f'c{i}': list(v) for i, v in enumerate(consts)}; reg.update({k: list(map(F, v)) if k[0] == 'c' else v for k, v in defs.items()})
    reg.update({k: list(inputs[i]) for k, i in ins.items()}); aL = []
    def src(a):
        neg = a.startswith('-'); no = a.startswith('!'); a = a.lstrip('-!'); n, _, sw = a.partition('.'); ab = n.endswith('_abs'); n = n[:-4] if ab else n
        if n not in reg: raise Exception('read of '+n)
        q = reg[n]; sw = (sw or 'xyzw'); sw = (sw+sw[-1]*4)[:4]; v = [q[S[c]] for c in sw]
        if ab: v = [abs(x) for x in v]
        if neg: v = [-x for x in v]
        if no: v = [not x for x in v]
        return v
    CMP = {'gt': lambda x, y: x > y, 'lt': lambda x, y: x < y, 'ge': lambda x, y: x >= y, 'le': lambda x, y: x <= y, 'eq': lambda x, y: x == y, 'ne': lambda x, y: x != y}
    ends = {}; st = []
    for i, (o, a) in enumerate(code):
        if o.startswith('if') or o in ('rep', 'loop'): st.append([i])
        elif o == 'else': st[-1].append(i)
        elif o in ('endif', 'endrep', 'endloop'):
            h = st.pop()
            for j in h: ends[j] = (h[1] if len(h) > 1 and j == h[0] else i, i)
            ends[i] = (h[0], h[0])
    loops = []; pc = 0; steps = 0; pred = [False]*4
    while pc < len(code):
        steps += 1
        if steps > 100000: raise Exception('endless')
        o, a = code[pc]; gate = None
        m = re.match(r'\((!?)p0(?:\.(\w))?\) ?(.*)', ' '.join([o]+[', '.join(a)]))
        if m:
            on = pred[S[m[2]]] if m[2] else pred; gate = [on]*4 if m[2] else list(on)
            if m[1]: gate = [not x for x in gate]
            o, _, r = m[3].partition(' '); a = [x.strip() for x in r.split(',')]
        b = o.replace('_pp', ''); sat = b.endswith('_sat'); b = b[:-4] if sat else b
        if b.startswith('if'):
            t = src(a[0])[0] if b == 'if' else CMP[b[3:]](src(a[0])[0], src(a[1])[0])
            if b == 'if' and a[0].lstrip('!').startswith('p0'): t = pred[S[a[0][-1]]] ^ a[0].startswith('!')
            if not t: pc = ends[pc][0]
        elif b == 'else': pc = ends[pc][1]
        elif b == 'endif': pass
        elif b in ('rep', 'loop'):
            n = int(reg[a[-1]][0]); loops.append([pc, n])
            if n <= 0: loops.pop(); pc = ends[pc][1]
        elif b in ('endrep', 'endloop'):
            loops[-1][1] -= 1
            if loops[-1][1] > 0: pc = loops[-1][0]
            else: loops.pop()
        elif b.startswith('break'):
            t = True if b == 'break' and (not a or a == ['']) else (pred[S[a[0][-1]]] ^ a[0].startswith('!') if b in ('break', 'breakp') else CMP[b[6:]](src(a[0])[0], src(a[1])[0]))
            if gate: t = t and gate[0]
            if t: pc = ends[loops.pop()[0]][1]
        elif b.startswith('setp'):
            x, y = src(a[1]), src(a[2]); mask = a[0].partition('.')[2] or 'xyzw'
            for c in mask: pred[S[c]] = CMP[b[5:]](x[S[c]], y[S[c]])
        else:
            v = [src(x) for x in a[1:]]; x = v[0]; y = v[1] if len(v) > 1 else None; z = v[2] if len(v) > 2 else None
            n, _, mask = a[0].partition('.'); mask = mask or 'xyzw'
            E = lambda f: [f(i) for i in range(4)]
            if b == 'mov': r = x
            elif b == 'add': r = E(lambda i: x[i]+y[i])
            elif b == 'mul': r = E(lambda i: x[i]*y[i])
            elif b == 'mad': r = E(lambda i: F(x[i]*y[i])+z[i])
            elif b == 'min': r = E(lambda i: min(x[i], y[i]))
            elif b == 'max': r = E(lambda i: max(x[i], y[i]))
            elif b == 'cmp': r = E(lambda i: y[i] if x[i] >= 0 else z[i])
            elif b == 'lrp': r = E(lambda i: x[i]*(y[i]-z[i])+z[i])
            elif b == 'frc': r = E(lambda i: x[i]-math.floor(x[i]))
            elif b == 'abs': r = E(lambda i: abs(x[i]))
            elif b == 'dp2add': r = [x[0]*y[0]+x[1]*y[1]+z[0]]*4
            elif b in ('dp3', 'dp4'): r = [sum(x[i]*y[i] for i in range(int(b[2])))]*4
            elif b == 'rcp': r = [1/x[0] if x[0] else math.copysign(3.4028234663852886e38, x[0])]*4
            elif b == 'rsq': r = [1/math.sqrt(abs(x[0])) if x[0] else 3.4028234663852886e38]*4
            elif b == 'exp': r = [2.0**x[0]]*4
            elif b == 'log': r = [math.log2(abs(x[0])) if x[0] else -3.4028234663852886e38]*4
            elif b == 'pow': r = [abs(x[0])**y[0]]*4
            elif b == 'nrm': l = math.sqrt(sum(q*q for q in x[:3])); r = [q/l if l else 0 for q in x]
            elif b == 'crs': r = [x[1]*y[2]-x[2]*y[1], x[2]*y[0]-x[0]*y[2], x[0]*y[1]-x[1]*y[0], 0]
            elif b == 'sincos': r = [math.cos(x[0]), math.sin(x[0]), 0, 0]
            else: raise Exception('op '+o)
            q = reg.setdefault(n, [0.0]*4)
            for c in mask:
                i = S[c]
                if gate and not gate[i]: continue
                w = F(r[i]); q[i] = min(1.0, max(0.0, w)) if sat else w
        pc += 1
    return reg['oC0']
