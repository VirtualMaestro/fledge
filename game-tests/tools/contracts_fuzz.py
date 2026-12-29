#!/usr/bin/env python3
"""Stores that break invariants through names, items, calls and loops, against a model: contracts_fuzz.py FLEDGE SEED COUNT
Each program has 25 tests; a test ends at the first false clause (FDG1028) or with the state that the model has."""
import json, os, random, subprocess, sys
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
HEAD = '''struct R {
	lo: int
	hi: int
	xs: [int]
	invariant lo<=hi
	invariant len(xs)<4
}

struct O {
	r: R
	n: int
	rs: [R]
	invariant r.lo<=n
	invariant all(rs, x => x.lo<=n)
	invariant len(rs)<4
}

struct W {
	o: O
	os: [O]
	max: int
	invariant o.r.hi<=max
	invariant all(os, x => x.n<=max)
}

fn set_lo(r: R, v: int) requires v<900 {
	r.lo = v
}

fn set_hi(r: R, v: int) -> int ensures result>=old(r.lo) {
	r.hi = v
	return r.hi
}

fn deeper(r: R, v: int) {
	set_lo(r, v)
}

fn add(r: R, v: int) {
	push(r.xs, v)
}

fn first(rs: [R], v: int) {
	rs[0].lo = v
}

fn in_o(o: O, v: int) {
	o.r.lo = v
}

fn alias_o(o: O, v: int) {
	let q = o.r
	q.lo = v
}

fn down(r: R, v: int, d: int) {
	if d==0 {
		r.lo = v
		return
	}
	down(r, v, d-1)
}

fn mr(lo: int, hi: int) -> R = R { lo: lo, hi: hi, xs: [lo] }

fn sr(r: R) -> str = str(r.lo)+":"+str(r.hi)+":"+join(map(r.xs, x => str(x)), ",")

fn so(o: O) -> str = sr(o.r)+"/"+str(o.n)+"/"+join(map(o.rs, x => sr(x)), ";")

fn sw(w: W) -> str = so(w.o)+"|"+join(map(w.os, x => so(x)), "|")+"|"+str(w.max)
'''
class Stop(Exception): pass
class R:
    T = 'R'
    def __init__(s, lo, hi): s.lo, s.hi, s.xs = lo, hi, [lo]; s.check()
    def check(s):
        if not s.lo <= s.hi: raise Stop(f'invariant lo<=hi of R failed: lo = {s.lo}, hi = {s.hi}')
        if not len(s.xs) < 4: raise Stop(f'invariant len(xs)<4 of R failed: len(xs) = {len(s.xs)}')
    def s(s): return f'{s.lo}:{s.hi}:'+','.join(map(str, s.xs))
class O:
    T = 'O'
    def __init__(s, r, n, rs): s.r, s.n, s.rs = r, n, rs; s.check()
    def check(s):
        if not s.r.lo <= s.n: raise Stop(f'invariant r.lo<=n of O failed: n = {s.n}, r.lo = {s.r.lo}')
        if not all(x.lo <= s.n for x in s.rs): raise Stop(f'invariant all(rs, x => x.lo<=n) of O failed: len(rs) = {len(s.rs)}, n = {s.n}')
        if not len(s.rs) < 4: raise Stop(f'invariant len(rs)<4 of O failed: len(rs) = {len(s.rs)}')
    def s(s): return s.r.s()+f'/{s.n}/'+';'.join(x.s() for x in s.rs)
class W:
    T = 'W'
    def __init__(s, o, os, m): s.o, s.os, s.max = o, os, m; s.check()
    def check(s):
        if not s.o.r.hi <= s.max: raise Stop(f'invariant o.r.hi<=max of W failed: max = {s.max}, o.r.hi = {s.o.r.hi}')
        if not all(x.n <= s.max for x in s.os): raise Stop(f'invariant all(os, x => x.n<=max) of W failed: len(os) = {len(s.os)}, max = {s.max}')
    def s(s): return s.o.s()+'|'+'|'.join(x.s() for x in s.os)+f'|{s.max}'

class Gen:
    def __init__(g, rnd): g.r = rnd; g.out = []; g.v = []; g.k = 0; g.stop = None; g.kinds = []; g.shared = False
    def p(g, s, d=1): g.out.append('\t'*d+s)
    def name(g): g.k += 1; return f'v{g.k}'
    def num(g): return g.r.randint(1, 60)
    # a place: text, object, the objects around it from the outside in
    def places(g):
        L = []
        for t, o, own in g.v:
            L.append((t, o, own))
            if o.T == 'W': L.append((t+'.o', o.o, own+[o])); L += [(f'{t}.os[{i}]', x, own+[o]) for i, x in enumerate(o.os)]
        for t, o, own in list(L):
            if o.T == 'O': L.append((t+'.r', o.r, own+[o])); L += [(f'{t}.rs[{i}]', x, own+[o]) for i, x in enumerate(o.rs)]
        return L
    def pick(g, T): return g.r.choice([x for x in g.places() if x[1].T == T])
    # spec/contracts.md: calls carry the checks of `x`, `x.f`, `x.f[i]`, not of `x.f.g`
    def shallow(g, T): return g.r.choice([x for x in g.places() if x[1].T == T and x[0].count('.') < 2])
    def check(g, o, own):
        o.check()
        for x in reversed(own): x.check()
    def new_r(g):
        lo = g.num(); hi = lo+g.r.randint(0, 40); return f'mr({lo}, {hi})', (lambda: R(lo, hi))
    def step(g):
        r = g.r; k = r.choice(g.K); g.kinds.append(k); v = g.num(); i = None
        if k == 'store':
            t, o, own = g.pick('R'); f = r.choice(['lo', 'hi']); op = r.choice(['=', '+=', '-='])
            if op != '=': v = v % 12
            g.p(f'{t}.{f} {op} {v}'); setattr(o, f, v if op == '=' else getattr(o, f)+(v if op == '+=' else -v)); g.check(o, own)
        elif k == 'store n':
            t, o, own = g.pick('O'); g.p(f'{t}.n = {v+30}'); o.n = v+30; g.check(o, own)
        elif k == 'push':
            t, o, own = g.pick('R'); g.p(f'push({t}.xs, {v})'); o.xs.append(v); g.check(o, own)
        elif k == 'pop':
            t, o, own = g.pick('R')
            if o.xs: g.p(f'pop({t}.xs)'); o.xs.pop(); g.check(o, own)
        elif k == 'push r':
            t, o, own = g.pick('O'); s, mk = g.new_r(); g.p(f'push({t}.rs, {s})'); o.rs.append(mk()); g.check(o, own)
        elif k == 'name':
            t, o, own = g.pick(r.choice('RRO')); a = g.name(); g.p(f'{r.choice(["let","let","var"])} {a} = {t}'); g.v.append((a, o, own))
        elif k == 'replace':
            t, o, own = g.pick('O'); s, mk = g.new_r(); j = r.randrange(len(o.rs)+1)
            if j == len(o.rs): g.p(f'{t}.r = {s}'); o.r = mk()
            else: g.p(f'{t}.rs[{j}] = {s}'); o.rs[j] = mk()
            g.check(o, own)
        elif k == 'xs name':
            t, o, own = g.pick('R'); a = g.name(); g.p(f'let {a} = {t}.xs'); g.p(f'push({a}, {v})'); o.xs.append(v); g.check(o, own)
        elif k == 'loop':
            t, o, own = g.pick('O'); a = g.name(); v %= 9; f = r.choice(['lo', 'hi']); al = r.random() < .4
            g.p(f'for {a} in {t}.rs {{')
            if al: g.p(f'let {a}b = {a}', 2)
            g.p(f'{a}{"b" if al else ""}.{f} += {v}', 2); g.p('}')
            for x in list(o.rs): setattr(x, f, getattr(x, f)+v); g.check(x, own+[o])
        elif k == 'range':
            t, o, own = g.pick('O'); a = g.name(); v %= 9
            g.p(f'for {a} in 0..len({t}.rs) {{'); g.p(f'{t}.rs[{a}].lo += {v}', 2); g.p('}')
            for x in list(o.rs): x.lo += v; g.check(x, own+[o])
        elif k == 'if':
            t, o, own = g.pick('R'); w = g.num(); a = g.name()
            g.p(f'if {t}.lo<{w} {{'); g.p(f'let {a} = {t}', 2); g.p(f'{a}.lo = {v}', 2); g.p('} else {'); g.p(f'{t}.hi = {v+20}', 2); g.p('}')
            if o.lo < w: o.lo = v
            else: o.hi = v+20
            g.check(o, own)
        elif k == 'call':
            f = r.choice(['set_lo', 'set_hi', 'deeper', 'add', 'down', 'in_o', 'alias_o', 'first'])
            if f in ('in_o', 'alias_o'):
                t, o, own = g.shallow('O'); g.p(f'{f}({t}, {v})'); o.r.lo = v; g.check(o.r, own+[o])
            elif f == 'first':
                t, o, own = g.r.choice([x for x in g.places() if x[1].T == 'O' and '.' not in x[0]])
                if o.rs: g.p(f'first({t}.rs, {v})'); o.rs[0].lo = v; g.check(o.rs[0], own+[o])
            else:
                t, o, own = g.shallow('R')
                if f == 'down': g.p(f'down({t}, {v}, {r.randint(0,3)})'); o.lo = v; g.check(o, own)
                elif f == 'add': g.p(f'add({t}, {v})'); o.xs.append(v); g.check(o, own)
                elif f == 'set_hi':
                    old = o.lo; g.p(r.choice([f'let {g.name()} = ', ''])+f'set_hi({t}, {v})') ; o.hi = v; g.check(o, own)
                    if not v >= old: raise Stop(f'ensures result>=old(r.lo) of set_hi failed: result = {v}, old(r.lo) = {old}, v = {v}')
                else: g.p(f'{f}({t}, {v})'); o.lo = v; g.check(o, own)
        elif k == 'var':
            a = g.name(); t, o, own = g.pick('R'); g.p(f'var {a} = {t}'); t, o, own = g.pick('R'); g.p(f'{a} = {t}'); g.v.append((a, o, own))
        elif k == 'take':
            t, o, own = g.pick('O')
            if o.rs: a = g.name(); g.p(f'let {a} = pop({t}.rs)'); x = o.rs.pop(); g.check(o, own); g.v.append((a, x, []) if g.lost else (a, x, own+[o]))
        elif k == 'list':
            L = [x for x in g.v if x[1].T == 'O']
            if len(L) > 1:
                a = g.name(); L = r.sample(L, 2); g.p(f'let {a} = [{L[0][0]}.r, {L[1][0]}.r]'); q = r.randrange(2); g.p(f'{a}[{q}].lo = {v}')
                L[q][1].r.lo = v; g.check(L[q][1].r, L[q][2]+[L[q][1]])
    def case(g):
        r = g.r; g.lost = False
        g.K = r.choice([['store', 'store n', 'push', 'pop', 'push r', 'name', 'loop', 'range', 'call'], ['store', 'name', 'name', 'xs name', 'loop', 'replace', 'if', 'call'], ['call', 'call', 'name', 'push r', 'store n', 'if'], ['store', 'var', 'list', 'call', 'replace', 'name', 'range', 'store n']])
        def o():
            a, b = g.new_r(), g.new_r(); N = 100+r.randint(0, 30); return f'O {{ r: {a[0]}, n: {N}, rs: [{b[0]}] }}', O(a[1](), N, [b[1]()])
        for q in ('p', 'q'):
            s, x = o(); g.p(f'let {q} = {s}'); g.v.append((q, x, []))
        s, x = o(); s2, x2 = o(); g.p(f'let w = W {{ o: {s}, os: [{s2}], max: 150 }}'); w = W(x, [x2], 150); g.v.append(('w', w, [])); roots = [('p', g.v[0][1]), ('q', g.v[1][1])]
        # narrow limits, so that later stores break them
        for t, y in roots+[('w.o', w.o), ('w.os[0]', w.os[0])]:
            m = max([y.r.lo]+[z.lo for z in y.rs])+r.randint(3, 40); g.p(f'{t}.n = {m}'); y.n = m
        try:
            for _ in range(r.randint(2, 12)): g.step()
            for t, y in roots: g.p(f'assert so({t})=="{y.s()}"')
            g.p(f'assert sw(w)=="{w.s()}"'); return None
        except Stop as e: return str(e)
bad = {}; tot = brk = 0
for s in range(seed, seed+n):
    rnd = random.Random(s); T = []; src = HEAD
    for i in range(25):
        g = Gen(rnd); e = g.case(); T.append((e, g)); src += f'\ntest "{i}" {{\n'+'\n'.join(g.out)+'\n}\n'
    f = f'co{seed}.fdg'; open(f, 'w').write(src); res = []
    for m in ([], ['--interpret']):
        p = subprocess.run([fl, 'test', *m, f], capture_output=True)
        try: j = json.loads(p.stdout); z = {x['name']: (x['ok'], x.get('error', {}).get('message', '')) for x in j['tests']}; res.append([z.get(str(i), (True, '')) for i in range(25)]); assert j['passed']+j['failed'] == 25
        except Exception: res.append(None); print('no answer', s, m, p.stdout[:400], p.stderr[:200]); open(f'bad{s}.fdg', 'w').write(src)
    if None in res: bad['stop'] = bad.get('stop', 0)+1; continue
    if res[0] != res[1]: print('modes differ', s); bad['modes'] = bad.get('modes', 0)+1
    for i, (e, g) in enumerate(T):
        tot += 1; brk += e is not None
        if (res[0][i][0], res[0][i][1]) != (e is None, e or ''):
            k = g.kinds[-1]; bad[k] = bad.get(k, 0)+1
            if bad[k] < 3: print(f'--- {s}/{i} {k}: want {e}\n    got {res[0][i][1]}\n'+'\n'.join(g.out[7:]))
print(n, 'programs', tot, 'tests', brk, 'end at a clause', bad)
