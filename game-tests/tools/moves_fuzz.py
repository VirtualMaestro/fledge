#!/usr/bin/env python3
"""moves_fuzz.py COMPILER FROM TO [run|release|asan]: swaps of two places, `a[k] = a[len(a)-1]` with `pop(a)`, and some that only
look so, and values that a `pop` or `remove` takes out and a store (or two, or one in a branch) takes over, and items that go back to a place where another array may be by then, in functions and loops, next to stores of the same types and removals.
The output must be that of --interpret. SHOW=1 prints the program FROM, ROUNDS its rounds."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
FEW = float(os.environ.get('FEW', '.3'))
BACK = float(os.environ.get('BACK', '.2'))
HEAD = """struct Tu { a: [U], b: [U] }
struct Tg { a: [[int]], b: [[int]] }
fn putTu(t: Tu, w: W, i: int) {
	if i%2 == 0 { t.a = w.us } else { t.b = [mu(i), mu(i+1)] }
}
fn putTg(t: Tg, w: W, i: int) {
	if i%2 == 0 { t.a = w.g } else { t.b = [[i], [i, 2]] }
}
fn freshTu(t: Tu, w: W, i: int) -> int {
	putTu(t, w, i)
	return i%2
}
fn freshTg(t: Tg, w: W, i: int) -> int {
	putTg(t, w, i)
	return i%2
}
struct U { id: int, name: str, tags: [int] }
enum E {
	Non
	Say(str)
	Path([int])
	Got(U)
	Two(U, [str])
	In(E?)
}
struct W { q: [E], r: [E], hist: [[E]], us: [U], old: [U], o: [U?], p: [U?], g: [[int]], h: [[int]], last: E, best: U?, row: [int], cur: U, m: {int: U}, ms: {str: [int]}, mt: {str: str}, tu: Tu, tg: Tg, n: int }
fn mu(i: int) -> U = U { id: i, name: $"unit {i}", tags: [i, i*3] }
fn me(i: int) -> E = match i%6 {
	0 => Non
	1 => Say($"say {i}")
	2 => Path([i, i+1])
	3 => Got(mu(i))
	4 => Two(mu(i), [$"a{i}", $"b{i}"])
	_ => In(Say($"in {i}"))
}
fn lo(i: int) -> U! {
	if i%4 == 0 { fail($"no {i}") }
	return mu(i)
}
fn op(i: int) -> U? {
	if i%3 == 0 { return none }
	return mu(i)
}
fn ch(i: int) -> U! {
	let u = lo(i)?
	return U { id: u.id+1, name: u.name+"!", tags: u.tags }
}
fn fd(w: W, i: int) -> U? {
	if i%3 == 0 { return none }
	return w.us[i%len(w.us)]
}
fn mx(w: W, i: int) -> U? {
	if i%3 == 0 { return w.cur }
	return mu(i)
}
fn tk(w: W, i: int) -> U? {
	if i%4 == 0 || len(w.us) < 3 { return none }
	return remove(w.us, i%len(w.us))
}
fn last(w: W) -> U = w.us[len(w.us)-1]
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = (h*31+c)%1000003 }
	return h
}
fn hr(a: [int]) -> int {
	var h = len(a)
	for x in a { h = (h*31+x)%1000003 }
	return h
}
fn hu(u: U) -> int = (u.id*31+hs(u.name)*7+hr(u.tags))%1000003
fn ho(u: U?) -> int {
	if let x = u { return hu(x) }
	return 5
}
fn he(e: E) -> int = match e {
	Non => 1
	Say(s) => hs(s)
	Path(a) => hr(a)
	Got(u) => hu(u)
	Two(u, l) => (hu(u)+hs(join(l, ",")))%1000003
	In(x) => hin(x)
}
fn hin(e: E?) -> int {
	if let x = e { return he(x)+3 }
	return 2
}
fn hq(q: [E]) -> int {
	var h = len(q)
	for e in q { h = (h*31+he(e))%1000003 }
	return h
}
fn hw(w: W) -> int {
	var h = (hq(w.q)*3+hq(w.r))%1000003
	for q in w.hist { h = (h*31+hq(q))%1000003 }
	for u in w.us { h = (h*31+hu(u))%1000003 }
	for u in w.old { h = (h*31+hu(u))%1000003 }
	for u in w.o { h = (h*31+ho(u))%1000003 }
	for u in w.p { h = (h*31+ho(u))%1000003 }
	for a in w.g { h = (h*31+hr(a))%1000003 }
	for a in w.h { h = (h*31+hr(a))%1000003 }
	for k in keys(w.m) { let u = w.m[k]
		 h = (h+k*31+hu(u)*17)%1000003 }
	for k in keys(w.ms) { let a = w.ms[k]
		 h = (h+hs(k)*31+hr(a)*13)%1000003 }
	for u in w.tu.a { h = (h*31+hu(u))%1000003 }
	for u in w.tu.b { h = (h*31+hu(u))%1000003 }
	for a in w.tg.a { h = (h*31+hr(a))%1000003 }
	for a in w.tg.b { h = (h*31+hr(a))%1000003 }
	for k in keys(w.mt) { let t = w.mt[k]
		 h = (h+hs(k)*31+hs(t)*11)%1000003 }
	return (h*31+he(w.last)+ho(w.best)*3+hr(w.row)+hu(w.cur))%1000003
}
"""
class P:
    def __init__(s, seed):
        s.r = random.Random(seed)
        s.n = 0
    def v(s):
        s.n += 1
        return f'x{s.n}'
    # a removal from one place: (condition, place, index, type)
    def spot(s):
        r = s.r
        k = r.choice(['i%len({})', '0', 'len({})-1'])
        p, t, least = r.choice([('w.us', 'U', 2), ('w.us', 'U', 2), ('w.us', 'U', 2), ('w.old', 'U', 0), ('w.o', 'U?', 0), ('w.q', 'E', 0), ('w.g', '[int]', 0), ('w.g', '[int]', 0), ('w.m', 'mU', 0), ('w.m', 'mU', 0), ('w.ms', 'ma', 0), ('w.mt', 'mt', 0)])
        if t[0] == 'm' and t != 'mu':
            return p, r.choice(['i%5', '(i+3)%7']) if t == 'mU' else r.choice(['$"k{i%5}"', '$"k{(i+2)%6}"']), t, None
        return p, k.format(p), t, f'len({p}) > {least}'
    def use(s, x, t):
        r = s.r
        if t in ('U', 'mU'): return r.choice([f'w.cur = {x}', f'w.best = {x}', f'push(w.old, {x})', f'push(w.us, {x})', f'w.m[i%5] = {x}', f'{x}.id += 1', f'push({x}.tags, i)', f'w.n = (w.n+hu({x}))%1000003', f'w.row = {x}.tags', f'push(w.g, {x}.tags)', f'w.last = Got({x})', f'w.cur.name = {x}.name', f'push(w.o, {x})'])
        if t in ('[int]', 'ma'): return r.choice([f'w.row = {x}', f'push(w.h, {x})', f'push({x}, i)', f'w.n = (w.n+hr({x}))%1000003', f'w.ms[$"k{{i%5}}"] = {x}', f'w.last = Path({x})', f'w.cur.tags = {x}'])
        if t == 'E': return r.choice([f'w.last = {x}', f'push(w.r, {x})', f'w.n = (w.n+he({x}))%1000003'])
        if t == 'mt': return r.choice([f'w.cur.name = {x}', f'w.n = (w.n+hs({x}))%1000003'])
        return r.choice([f'w.best = {x}', f'push(w.p, {x})', f'w.n = (w.n+ho({x}))%1000003'])
    def rem(s, ind, calls=()):
        r, out = s.r, []
        p, k, t, c = s.spot()
        x, y = s.v(), s.v()
        m = t[0] == 'm'
        cond = c or f'has({p}, {k})'
        get = f'{p}[{k}]'
        gone = f'remove({p}, {k})' if m or r.random() < .75 else f'pop({p})'
        q = r.random()
        if q < .45: out = [gone]
        elif q < .6: out = [f'let {x} = {get}', gone, s.use(x, t)]
        elif q < .72: out = [f'let {x} = {get}', s.use(x, t), gone]
        elif q < .8: out = [s.use(get, t) if t != 'mt' else 'w.n += 1', gone]
        elif q < .9 and not m: out = [f'let {x} = {gone}', s.use(x, t)]
        else: out = [gone, r.choice(['w.cur = mu(i)', 'push(w.us, mu(i+1))', 'w.m[i%5] = mu(i)', 'push(w.g, [i, 2])', 'w.last = me(i)'])]
        out = [f'if {cond} {{'] + ['\t'+o for o in out] + ['}']
        if r.random() < .2 and t in ('U', '[int]'):
            f = f'{p}[j].id%4 == i%4' if t == 'U' else f'len({p}[j]) == i%4'
            out = [f'for j in 0..len({p}) {{', f'\tif {f} && len({p}) > 2 {{', f'\t\tremove({p}, j)', '\t\t' + r.choice(['break', 'break', 'return@']), '\t}', '}']
        return [ind+o for o in out]
    def store(s, ind):
        r = s.r
        return ind + r.choice(['push(w.us, mu(i))', 'push(w.us, mu(i))', 'w.cur = mu(i)', 'push(w.g, [i, i+1])', 'push(w.g, map(range(0, i%4), k => k*i))', 'w.m[i%5] = mu(i)', 'w.m[i%7] = mu(i+1)', 'w.ms[$"k{i%5}"] = [i, 3]', 'w.mt[$"k{i%6}"] = $"text {i}"', 'push(w.q, me(i))', 'push(w.o, mu(i))', 'push(w.old, mu(i))', 'w.last = me(i)', 'w.best = mu(i)', (lambda z: f'let {z} = mu(i)\n{ind}push(w.us, {z})\n{ind}{z}.id += 2')(s.v()), 'if len(w.us) > 1 { w.cur = w.us[i%len(w.us)] }', 'if len(w.us) > 1 { w.us[0] = mu(i) }', 'if len(w.us) > 1 { push(w.old, w.us[0]) }'])
    # an item goes back into the array at the same place, where another one may be by then
    def back(s, ind, of=None):
        r = s.r
        t, x, out = s.v(), s.v(), []
        u = r.random() < .7 if of is None else of
        A, B, mk = ('w.us', 'w.old', 'mu(i%s)') if u else ('w.g', 'w.h', '[i%s, 7]')
        ty = 'Tu' if u else 'Tg'
        def arr(): return r.choice([A, A, B, '['+', '.join(mk % ('+'+str(k)) for k in range(3))+']', f'copy({A})'])
        k = r.random() if of is None else 2
        lit = lambda: f'{ty} {{ a: {arr()}, b: {arr()} }}'
        if k < .5: out.append(f'let {t} = {lit()}')
        elif k < .75: out.append(f'let {t} = i%2 == 0 ? {"w.tu" if u else "w.tg"} : {lit()}')
        elif k == 2: t = 't'
        else: t = 'w.tu' if u else 'w.tg'
        f, g = r.choice([('a', 'b'), ('b', 'a')])
        q = f'{t}.{f}'
        need = f'len({q}) > 1 && len({A}) > 1 && len({B}) > 1 && len({t}.{g}) > 1'
        ix = lambda: r.choice(['0', '1', 'i%2', f'len({q})-1'])
        change = lambda: r.choice([f'{q} = {t}.{g}', f'{q} = {t}.{g}', f'{q} = {A}', f'{q} = {B}', f'{q} = copy({q})', f'{t}.{g} = {q}', f'put{ty}({t}, w, i)', s.store(''), f'{A} = {q}', f'w.n += len({q})'])
        body = []
        z = r.random()
        if z < .7:
            body.append(f'let {x} = {q}[{ix() if r.random() < .8 else f"fresh{ty}({t}, w, i)"}]')
            for _ in range(r.randint(0, 2)): body.append(change())
            st = f'{q}[{ix()}] = {x}'
            y = r.random()
            if y < .6: body.append(st)
            elif y < .8: body += [f'if i%3 > 0 {{', '\t'+st, '}']
            else: body += ['for z in 0..2 {', '\t'+st, '\t'+change(), '}']
        elif z < .85: body += [f'for {x} in {q} {{', '\t'+change(), f'\tif len({q}) > 1 {{ {q}[{ix()}] = {x} }}', '}']
        else: body.append(f'{q}[{r.choice([ix(), f"fresh{ty}({t}, w, i)"])}] = {q}[{r.choice([ix(), f"fresh{ty}({t}, w, i)"])}]')
        if r.random() < .3: body.append(change())
        b = out + [f'if {need} {{'] + ['\t'+o for o in body] + ['}']
        return [ind+o for o in ['if i >= 0 {'] + ['\t'+o for o in b] + ['}']]
    # a value that a pop takes out, and what takes it over
    def move(s, ind):
        r = s.r
        x = s.v()
        p, t = r.choice([('w.us', 'U'), ('w.us', 'U'), ('w.us', 'U'), ('w.old', 'U'), ('w.g', '[int]'), ('w.g', '[int]'), ('w.o', 'U?'), ('w.q', 'E')])
        def idx(a): return r.choice(['0', '0', f'i%len({a})', f'len({a})-1', '1'])
        def to():
            z = r.random()
            if t == 'U': c = [('w.us', 1), ('w.us', 1), ('w.old', 1), ('w.cur', 0), ('w.best', 0), ('w.m[i%5]', 0), ('w.last = Got', 2), ('w.us[0].tags[0] = ', 3), ('w.o', 1)]
            elif t == '[int]': c = [('w.g', 1), ('w.g', 1), ('w.h', 1), ('w.row', 0), ('w.cur.tags', 0), ('w.us[0].tags', 0), ('w.ms[$"k{i%5}"]', 0), ('w.last = Path', 2)]
            elif t == 'U?': c = [('w.o', 1), ('w.p', 1), ('w.best', 0)]
            else: c = [('w.q', 1), ('w.r', 1), ('w.last', 0)]
            a, k = r.choice(c)
            if k == 2: return [f'{a}({x})']
            if k == 3: return [f'w.us[0] = U {{ id: 3, name: {x}.name, tags: {x}.tags }}']
            if k == 0: return [f'{a} = {x}']
            if z < .4: return [f'push({a}, {x})']
            if z < .5: return [f'insert({a}, 0, {x})']
            g = [f'{a}[{idx(a)}] = {x}']
            return [f'if len({a}) > 1 {{ {g[0]} }}'] if z < .9 else [f'if len({a}) > 1 {{', '\t'+g[0], f'}} else {{ push({a}, {x}) }}']
        def calm(): return r.choice([f'w.n = (w.n+{dict(U="hu", E="he").get(t, "ho" if t == "U?" else "hr")}({x}))%1000003', s.store('')] + ([f'{x}.id += 1', f'push({x}.tags, i)', f'{x}.tags = [i, 4]', f'{x}.name = $"x{{i}}"'] if t == 'U' else [f'push({x}, i)', f'if len({x}) > 0 {{ {x}[0] = i }}'] if t == '[int]' else []))
        out, y = [], None
        if r.random() < .35: y = s.v(); out.append(f'let {y} = {p}[{idx(p)}]')
        c = r.choice([f'pop({p})', f'pop({p})', f'remove({p}, {idx(p)})'])
        out.append(f'{"var" if r.random() < .1 else "let"} {x} = {c}')
        var = out[-1].startswith('var')
        if r.random() < .3: out.append(calm())
        q = r.random()
        if q < .4: out += to()
        elif q < .6: out += [f'if i%3 == {r.randint(0, 2)} {{'] + ['\t'+o for o in to()] + (['} else {'] + ['\t'+o for o in to()] if r.random() < .6 else []) + ['}']
        elif q < .7: out += ['match i%3 {'] + [f'\t{k} => {{\n' + '\n'.join(ind+'\t\t\t'+o for o in to()) + f'\n{ind}\t\t}}' for k in ('0', '1', '_')] + ['}']
        elif q < .78: out += to()+to()
        elif q < .84: out += [f'if i%2 == 0 {{'] + ['\t'+o for o in to()] + ['}'] + to()
        elif q < .9: out += ['for z in 0..2 {'] + ['\t'+o for o in to()] + ['}']
        elif q < .95: out += to() + [f'if len({p}) > 2 {{ pop({p}) }}']
        else: out += [s.use(x, t)] if t != 'U?' else to()
        if r.random() < .3: out.append(calm())
        if r.random() < .15: out += [s.store('')]
        if var: out.append(f'{x} = {p}[0]' if r.random() < .5 else f'{x} = ' + {'U': 'mu(i)', '[int]': '[i]', 'U?': 'none', 'E': 'me(i)'}[t])
        if var and r.random() < .5: out += to()
        if y: out.append(s.use(y, t) if r.random() < .5 or t == 'U?' else f'w.n = (w.n+{dict(U="hu", E="he").get(t, "hr")}({y}))%1000003')
        b = [f'if len({p}) > 2 && len(w.us) > 3 {{'] + ['\t'+o for o in out] + ['}']
        if r.random() < .15: b = [f'for z in 0..3 {{'] + ['\t'+o for o in b] + ['}']
        return [ind+o for o in b]
    # a swap, or something near to one: the lines of a block
    def swap(s, ind):
        r = s.r
        if r.random() < BACK: return s.back(ind)
        if r.random() < .65: return s.move(ind)
        q, x, c, out = r.random(), s.v(), [], []
        def idx(a): return r.choice([f'i%len({a})', '0', f'len({a})-1', f'(i+1)%len({a})', '1'])
        def cell(t):
            if t == 'U': p = r.choice(['w.us', 'w.us', 'w.us', 'w.old', 'w.cur', 'l'])
            elif t == '[int]': p = r.choice(['w.g', 'w.g', 'w.h', 'w.row', 'w.cur.tags', 'w.us[0].tags', 'w.us[1].tags'])
            elif t == 'U?': p = r.choice(['w.o', 'w.p', 'w.best'])
            elif t == 'E': p = r.choice(['w.q', 'w.r', 'w.last'])
            elif t == '[U]': return r.choice(['w.us', 'w.old'])
            else: return r.choice(['w.g', 'w.h'])
            if p in ('w.us', 'w.old', 'w.g', 'w.h', 'w.o', 'w.p', 'w.q', 'w.r', 'l'):
                if p == 'l': c.append('L')
                else: c.append(f'len({p}) > 1')
                return f'{p}[{idx(p)}]'
            return p
        if q < .6:
            t = r.choice(['U', 'U', 'U', '[int]', '[int]', 'U?', 'E', '[U]', '[[int]]'])
            a, b = cell(t), cell(t)
            c.append('len(w.us) > 1')
            if r.random() < .3 and '%' in a:
                k = s.v(); m = a[a.index('[')+1:-1]; a = a[:a.index('[')]+f'[{k}]'; out.append(f'let {k} = {m}')
            out += [f'let {x} = {a}', f'{a} = {b}', f'{b} = {x}']
            z = r.random()
            if z < .1: out.insert(r.choice([-1, -2]), s.store(''))
            elif z < .15: out[-1] = f'{cell(t)} = {x}'
            elif z < .2: out = out[:-1]+[out[-1], f'{cell(t)} = {x}']
            elif z < .3 and t in ('U', '[int]', 'E'): out.append(s.use(x, t))
            elif z < .35 and t in ('U', '[int]'): out.insert(-1, s.use(x, t))
        else:
            p, t = r.choice([('w.us', 'U'), ('w.us', 'U'), ('w.us', 'U'), ('w.old', 'U'), ('w.g', '[int]'), ('w.o', 'U?'), ('w.q', 'E')])
            c.append(f'len({p}) > 2')
            e = f'len({p})-1'
            if r.random() < .3: out.append(f'let {x} = {e}'); e = x
            z = r.random()
            if z < .06: e = f'len({p})-2'
            elif z < .1: e = '0'
            g = f'pop({p})'
            k = r.choice([f'i%len({p})', '0', f'len({p})-1', '1'])
            if r.random() < .2: k0 = s.v(); out.insert(0, f'let {k0} = {p}[{k}]'); out.append('USE'+k0)
            out.append(f'{p}[{k}] = {p}[{e}]')
            if z > .94: out.append(s.store(''))
            if z > .85 and z < .94: y = s.v(); g = f'let {y} = pop({p})'; out += [g, s.use(y, t)]
            else: out.append(g)
            use = [o for o in out if o.startswith('USE')]
            if use: out.remove(use[0]); out.append(s.use(use[0][3:], t))
        if 'L' in c:
            out.insert(0, r.choice(['let l = [mu(i), mu(i+1)]', 'let l = [mu(i), w.us[0]]', 'let l = w.us', 'let l = i%2 == 0 ? w.us : w.old']))
            c = [y for y in c if y != 'L'] + ['len(w.old) > 1']
        c = list(dict.fromkeys(c))
        if r.random() < .2: return [f'{ind}if {" && ".join(c)} {{ for z in 0..3 {{'] + [ind+'\t'+o.replace('%len', '%len').replace('i%', '(i+z)%').replace('(i+1)%', '(i+z)%') for o in out] + [ind+'} }']
        return [f'{ind}if {" && ".join(c)} {{'] + [ind+'\t'+o for o in out] + [ind+'}']
    def adder(s, n, names):
        r = s.r
        x, b = s.v(), []
        ret = r.choice(['-> U ', '-> U ', '-> U ', '-> U? ', '-> [int] ', '-> [int] '])
        if ret == '-> [int] ':
            make = r.choice(['[i, 2]', '[i, i*3, 5]', 'map(range(0, i%5), k => k+i)', 'copy(w.row)', 'map(range(0, 1200), k => k%7)', 'range(0, i%4)'])
            put = r.choice(['push(w.g, @)', 'push(w.g, @)', 'w.row = @', 'w.cur.tags = @', 'push(w.h, @)', 'w.us[0].tags = @', 'w.us[i%len(w.us)].tags = @', 'w.ms["k1"] = @', 'last(w).tags = @', 'if i%3 > 0 { push(w.g, @) }'])
            change = [f'push({x}, i)', f'if len({x}) > 0 {{ {x}[0] = i }}', f'w.n = (w.n+len({x}))%1000003', f'w.n = (w.n+hr({x}))%1000003', f'if len({x}) > 2 {{ pop({x}) }}', f'w.row = {x}', f'push(w.h, {x})']
        else:
            make = r.choice(['mu(i)', 'mu(i)', 'mu(i)', 'U { id: i, name: "n", tags: [] }', 'U { id: i, name: $"n{i}", tags: range(0, i%5) }', 'U { id: i, name: w.cur.name, tags: [i] }', 'U { id: i, name: $"n{i}", tags: map(range(0, 1200), k => k%9) }', 'U { id: i, name: "s", tags: w.row }', 'op(i) ?? mu(3)'])
            put = r.choice(['push(w.us, @)', 'push(w.us, @)', 'push(w.us, @)', 'push(w.old, @)', 'w.cur = @', 'w.cur = @', 'w.m[i%5] = @', 'w.m[i%5] = @', 'w.best = @', 'push(w.o, @)', 'w.us[i%len(w.us)] = @', 'w.last = Got(@)', 'if i%3 > 0 { push(w.us, @) }', 'let l = w.us\npush(l, @)', 'let l = i%2 == 0 ? w.us : w.old\npush(l, @)'])
            change = [f'{x}.id += 1', f'{x}.name = $"now {{i}}"', f'push({x}.tags, i)', f'{x}.tags = [i, 8]', f'{x}.tags = w.row', f'w.n = (w.n+{x}.id)%1000003', f'w.n = (w.n+len({x}.name))%1000003', f'w.n = (w.n+hu({x}))%1000003', f'w.sel(', f'w.cur = {x}', f'push(w.old, {x})', f'w.row = {x}.tags']
            change = [c for c in change if c[-1] != '(']
        few = change[:-2] if ret == '-> [int] ' else change[:7]
        def ch(): return r.choice(few if r.random() < .9 else change)
        put = put.replace('@', x)
        b.append(f'let {x} = {make}')
        for _ in range(r.randint(0, 2)): b.append(ch())
        b += put.split('\n')
        for _ in range(r.randint(0, 3)):
            q = r.random()
            if q < .2: b.append(ch())
            elif q < .45: b += [o[1:] for o in s.swap('\t')]
            elif q < .6: b += [o[1:] for o in s.rem('\t')]
            elif q < .7: b.append('for j in 0..3 {\n\t\tlet e = map(range(0, 30), k => [i, k+j])\n\t\t' + r.choice(['w.cur = mu(i+j)', 'if len(w.us) > 3 { pop(w.us) }', 'w.row = [j, i]', 'w.m[i%5] = mu(j)', 'push(w.us, mu(j))\n\t\tw.us = w.us[1..]', 'if len(w.g) > 1 { pop(w.g) }']) + '\n\t\tw.n = (w.n+len(e[2]))%1000003\n\t}')
            elif q < .85: b.append(r.choice(['w.us = [mu(i), mu(i+1), mu(i+2)]', 'if len(w.us) > 3 { w.us = w.us[2..] }', 'w.cur = mu(i+5)', 'w.m = {}', 'w.g = []', 'w.row = []', 'w.old = []', 'w.best = none']))
            elif names: b.append(f'{r.choice(names)[0]}(w, i+1)')
        if r.random() < .15: b.append(f'if i%4 == 0 {{ return {x if r.random() < .5 else ("mu(i)" if ret != "-> [int] " else "[i]")} }}')
        same = [g for g, t in names if t == ret]
        q = r.random()
        if ret != '-> [int] ' and q < .1: b.append(f'return w.us[len(w.us)-1]')
        elif same and q < .2: b.append(f'return {r.choice(same)}(w, i)')
        else: b.append(f'return {x}')
        names.append((f'f{n}', ret))
        text = '\n'.join('\t'+o for o in b).replace('return@', 'break')
        return f'fn f{n}(w: W, i: int) {ret}{{\n{text}\n}}\n'
    def prog(s, rounds):
        r, I = s.r, '\t\t'
        fns, names = [], []
        for n in range(r.randint(1, 3)): fns.append(s.adder(n, names))
        for n in range(10, 10+r.randint(0, 2)):
            ret = r.choice(['', '', '', '-> bool ', '-> int ', '-> U ', '-> U? ', '-> [int] '])
            val = {'': '', '-> bool ': 'i%2 == 0', '-> int ': 'len(w.us)', '-> U ': 'w.us[0]', '-> U? ': 'none', '-> [int] ': '[i]'}[ret]
            b = []
            back = None
            if ret == '-> U ' and r.random() < .7:
                b.append('\tlet back = w.us[0]'); back = 'back'
                if r.random() < .6: b.append('\tif len(w.us) > 2 { remove(w.us, 0) }')
            # the last thing that it does is to give back what it takes out
            taken = None
            if r.random() < .6:
                x = s.v()
                q = r.choice(['w.us', 'w.us', 'w.old'])
                out = r.choice([f'remove({q}, 0)', f'pop({q})', f'remove({q}, i%len({q}))'])
                if ret == '-> U ': taken = r.choice([f'if len(w.us) < 3 {{ return mu(i) }}\n\treturn {out.replace("w.old", "w.us")}', f'if len({q}) < 3 {{ return w.cur }}\n\treturn {out}', f'if len({q}) < 3 {{ return mu(i) }}\n\tlet {x} = {out}\n\t{s.use(x, "U")}\n\treturn {x}'])
                elif ret == '-> U? ': taken = r.choice([f'if len({q}) < 3 {{ return none }}\n\treturn {out}', f'if len(w.o) < 2 {{ return none }}\n\treturn pop(w.o)', f'for j in 0..len({q}) {{ if {q}[j].id%3 == i%3 && len({q}) > 2 {{ return remove({q}, j) }} }}\n\treturn none', f'if len({q}) < 3 {{ return w.best }}\n\tlet {x} = {out}\n\t{x}.name = $"was {{i}}"\n\treturn {x}'])
                elif ret == '-> [int] ': taken = r.choice(['if len(w.g) < 2 { return [i] }\n\treturn pop(w.g)', 'if len(w.g) < 2 { return w.row }\n\treturn remove(w.g, 0)'])
            if ret == '-> U? ' and r.random() < .7:
                b.append('\tif len(w.us) > 2 {\n\t\tlet back = w.us[0]\n\t\tremove(w.us, 0)\n\t\treturn back\n\t}')
            if ret == '-> [int] ' and r.random() < .7:
                b.append('\tif len(w.g) > 2 {\n\t\tlet back = w.g[i%len(w.g)]\n\t\tpop(w.g)\n\t\treturn back\n\t}')
            for _ in range(r.randint(1, 2)): b += s.swap('\t') if r.random() < .7 else s.rem('\t')
            if r.random() < .35: b.append(s.store('\t'))
            if names and r.random() < .4:
                g, gr = r.choice(names)
                b.append(f'\t{g}(w, i+1)')
            r.shuffle(b) if False else None
            text = '\n'.join(b).replace('return@', f'return {val}'.rstrip())
            if taken: text = (text+'\n' if r.random() < .5 else '') + '\t' + taken
            elif ret: text += f'\n\treturn {back or val}'
            fns.append(f'fn f{n}(w: W, i: int) {ret}{{\n{text}\n}}\n')
            names.append((f'f{n}', ret))
        body = [s.store(I) for _ in range(r.randint(1, 3))] + ['\n'.join(s.swap(I)) for _ in range(r.randint(1, 2))]
        for _ in range(r.randint(1, 3)):
            g, ret = r.choice(names)
            x = s.v()
            c = f'{g}(w, i{r.choice(["", "", "+1", "*3"])})'
            if ret == '-> bool ': c = r.choice([c, f'if {c} {{ w.n += 1 }}', f'if {c} {{ w.cur = mu(i) }}'])
            elif ret == '-> int ': c = r.choice([c, f'w.n = (w.n+{c})%1000003'])
            elif ret == '-> U ': c = r.choice([c, f'let {x} = {c}\n{I}{s.use(x, "U")}', f'w.cur = {c}', f'push(w.old, {c})', f'w.n = (w.n+hu({c}))%1000003'])
            elif ret == '-> U? ': c = r.choice([c, f'if let {x} = {c} {{ {s.use(x, "U")} }}', f'w.best = {c}', f'let {x} = {c} ?? mu(i)\n{I}{s.use(x, "U")}'])
            elif ret == '-> [int] ': c = r.choice([c, f'let {x} = {c}\n{I}{s.use(x, "[int]")}', f'w.row = {c}', f'push(w.h, {c})'])
            elif r.random() < .15: c = f'for k in 0..2 {{ {g}(w, i+k) }}'
            q = r.random()
            if q < .15: c = f'if i%3 == 0 {{\n{I}\t{c}\n{I}}}'
            elif q < .3:
                h = s.v()
                c = f'if len(w.us) > 1 {{\n{I}let {h} = w.us[{r.choice(["0", "i%len(w.us)", "len(w.us)-1"])}]\n{I}{c}\n{I}{s.use(h, "U")}\n{I}}}'
            body.append(I+c)
        # few statements: more of these loops free
        if r.random() < FEW:
            fns, body = [], []
            for n in range(r.randint(1, 2)):
                if r.random() < .5: body.append('\n'.join(r.choice([s.back, s.swap, s.move, s.rem])(I)).replace('return@', 'break'))
                else:
                    u = r.random() < .7
                    ty, two = ('Tu', '[mu(i), mu(i+1)]') if u else ('Tg', '[[i], [i, 5]]')
                    old, more = ('w.us', 'w.old') if u else ('w.g', 'w.h')
                    fns.append(f'fn g{n}(t: {ty}, w: W, i: int) {{\n' + '\n'.join(s.back('\t', u)) + '\n}\n')
                    c = r.choice([f'{ty} {{ a: {two}, b: {old} }}', f'{ty} {{ a: {old}, b: {two} }}', f'{ty} {{ a: {two}, b: {more} }}', 'w.tu' if u else 'w.tg', f'i%2 == 0 ? {"w.tu" if u else "w.tg"} : {ty} {{ a: {two}, b: {two} }}'])
                    y = s.v()
                    body.append(f'{I}let {y} = {c}\n{I}g{n}({y}, w, i)')
            if r.random() < .4: body.append(s.store(I))
            body.append(f'{I}if len(w.g) < 2 {{ w.g = [[i, 1], [i, 2]] }}\n{I}if len(w.old) < 2 {{ w.old = [mu(i), mu(i+9)] }}\n{I}if len(w.h) < 2 {{ w.h = [[i], [i, 4, 5]] }}')
        r.shuffle(body)
        if r.random() < .3: body.append(s.store(I))
        body += [I+'if len(w.us) > 9 { w.us = w.us[5..] }', I+'if len(w.us) < 2 { w.us = [mu(i), mu(i+1), mu(i+2)] }', I+'if len(w.old) > 9 { w.old = [] }', I+'if len(w.o) > 9 { w.o = [] }', I+'if len(w.p) > 9 { w.p = [] }', I+'if len(w.q) > 9 { w.q = [] }', I+'if len(w.r) > 9 { w.r = [] }', I+'if len(w.g) > 9 { w.g = w.g[5..] }', I+'if len(w.h) > 9 { w.h = [] }']
        return HEAD + ''.join(fns) + 'fn main() {\n\tlet w = W { q: [], r: [], hist: [[], []], us: map(range(0, 5), k => mu(k)), old: [], o: [], p: [], g: [], h: [], last: Non, best: none, row: [], cur: mu(0), m: {}, ms: {}, mt: {}, tu: Tu { a: [mu(1), mu(2)], b: [mu(3), mu(4)] }, tg: Tg { a: [[1], [2]], b: [[3], [4]] }, n: 0 }\n\tfor i in 0..' + str(rounds) + ' {\n\t\tlet e = map(range(0, 40), k => [i, k+i, k, k*i%77])\n\t\tw.n = (w.n+hw(w)+len(e))%1000003\n' + '\n'.join(body) + '\n\t\tlet g = map(range(0, 40), k => [k, i, k+i, k*i%77])\n\t\tprint(hw(w), w.n+g[3][2]+len(g))\n\t}\n}\n'


MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
N = int(os.environ.get('ROUNDS', '12'))
if os.environ.get('SHOW'):
    print(P(A).prog(N))
    sys.exit()


def run(c, d, t=20):
    e = dict(os.environ, ASAN_OPTIONS='detect_leaks=0', FLEDGE_THREADS='1')
    lim = None if MODE == 'asan' and c[0].endswith('/x') else lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
    try:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=e, preexec_fn=lim)
        return r.returncode, r.stdout[-3000:], r.stderr[-1500:]
    except subprocess.TimeoutExpired:
        return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(P(seed).prog(N))
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if w[0] == 'slow':
            return seed, 'slow'
        if '"errors"' in w[1]:
            return seed, 'refused ' + w[1][:300]
        if MODE == 'run':
            g = run([C, 'run', 'x.fdg'], d)
        else:
            b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 90)
            if b[0]:
                return seed, 'WRONG build ' + b[1][:200]
            if MODE == 'asan':
                b = run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'x', '-lm', '-pthread'], d, 90)
                if b[0]:
                    return seed, 'refused clang ' + b[2][:200]
            g = run([d + '/x'], d)
        if g[0] == 'slow':
            return seed, 'slow'
        if (g[0] == 0) != (w[0] == 0) or g[1] != w[1]:
            return seed, f'WRONG {w[0]} {g[0]} {g[2][:400]}'
        return seed, 'ok' if w[0] == 0 else 'stopped ' + w[1][-200:] + w[2][:200]


n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as x:
    for seed, r in x.map(one, range(A, B)):
        n[r.split()[0]] = n.get(r.split()[0], 0) + 1
        if r.startswith('WRONG') or r.split()[0] not in ('ok', 'slow') and n[r.split()[0]] < 4:
            print(seed, r, flush=True)
print(n)
