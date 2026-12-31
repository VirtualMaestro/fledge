#!/usr/bin/env python3
"""finds_fuzz.py COMPILER FROM TO [run|release|asan]: functions that give back what they found in the data of their parameters,
also in a new value (`U?`, `Hit { u: .. }`, `[U]`), and some that give a new value, both, or put something new there first.
Loops store what they give, next to stores that replace the same data. The output must be that of --interpret.
SHOW=1 prints the program FROM, ROUNDS its rounds."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
HEAD = '''struct K { name: str, tags: [str] }
struct U { id: int, hp: int, name: str, target: U?, k: K, pals: [U] }
struct Hit { u: U, at: int, s: str }
struct Duo { a: [U], h: Hit, b: [U], hs: [Hit] }
struct Tree { u: U, kids: [Tree] }
struct Deep { u: U, l: [int], k: K }
enum E {
	Non
	One(U)
	Two(U, str)
	Lst([U])
	Bag(Hit)
}
struct W { us: [U], sel: U, near: [U], hit: Hit?, h: Hit, e: E, ks: [K], k: K, m: {int: U}, g: [[U]], dp: Deep?, hs: [Hit], ho: [Hit], du: Duo, tr: Tree }
fn mk(i: int) -> K = K { name: $"k{i}", tags: [$"a{i}", $"b{i}"] }
fn mu(i: int) -> U = U { id: i, hp: i*7%11, name: $"u{i}", target: none, k: mk(i), pals: [] }
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = (h*31+c)%1000003 }
	return h
}
fn hk(k: K) -> int = (hs(k.name)*31+hs(join(k.tags, ",")))%1000003
fn hu(u: U, d: int) -> int {
	var h = (u.id*31+u.hp*7+hs(u.name)+hk(u.k)*3)%1000003
	if d > 0 {
		if let t = u.target { h = (h*31+hu(t, d-1))%1000003 }
		for x in u.pals { h = (h*31+hu(x, d-1))%1000003 }
	}
	return h
}
fn hl(a: [U]) -> int {
	var h = len(a)
	for u in a { h = (h*31+hu(u, 1))%1000003 }
	return h
}
fn he(e: E) -> int = match e {
	Non => 1
	One(u) => hu(u, 1)
	Two(u, s) => hu(u, 1)+hs(s)
	Lst(a) => hl(a)
	Bag(h) => (hu(h.u, 1)+h.at*7+hs(h.s))%1000003
}
fn seek(t: Tree, i: int) -> U? {
	if t.u.hp == i%11 { return t.u }
	for k in t.kids { if let x = seek(k, i) { return x } }
	return none
}
fn deep(w: W, u: U, i: int) -> U {
	if i < 2 || u.hp > i%7 { return u }
	return deep(w, w.us[i%5], i-1)
}
fn hw(w: W) -> int {
	var h = hl(w.us)
	h = (h*31+hu(w.sel, 2))%1000003
	h = (h*31+hl(w.near))%1000003
	if let x = w.hit { h = (h*31+hu(x.u, 1)+x.at+hs(x.s))%1000003 }
	if let x = w.dp { h = (h*31+hu(x.u, 1)+len(x.l)+hk(x.k))%1000003 }
	for x in w.hs { h = (h*31+hu(x.u, 0)+x.at+hs(x.s))%1000003 }
	for x in w.ho { h = (h*31+hu(x.u, 0)+x.at+hs(x.s))%1000003 }
	h = (h*31+hl(w.du.a)+hl(w.du.b)*3+hu(w.du.h.u, 0)+w.du.h.at+len(w.du.hs))%1000003
	for x in w.du.hs { h = (h*31+hu(x.u, 0)+x.at)%1000003 }
	h = (h*31+hu(w.h.u, 1)+w.h.at+hs(w.h.s))%1000003
	h = (h*31+he(w.e))%1000003
	for k in w.ks { h = (h*31+hk(k))%1000003 }
	h = (h*31+hk(w.k))%1000003
	for k in keys(w.m) { h = (h*31+k+hu(w.m[k], 1))%1000003 }
	for r in w.g { h = (h*31+hl(r))%1000003 }
	return h
}
'''
IND = chr(9)
class P:
    def __init__(s, seed):
        s.r = random.Random(seed)
        s.n = 0
        s.f = {t: [] for t in ('U', 'U?', '[U]', 'Hit', 'E', 'K', 'Deep', '[Hit]', 'Duo')}
        s.f['U'].append(('deep', 0))
        s.out = []

    def v(s):
        s.n += 1
        return f'v{s.n}'

    def ix(s):
        return s.r.choice(['i%5', '(i+1)%5', '(i+3)%5', '0', '2'])

    def call(s, t, own=True):
        """a call of a function that gives a t"""
        l = s.f[t]
        if not l: return None
        n, new = s.r.choice(l)
        u = s.r.choice(['w.sel', f'w.us[{s.ix()}]', 'w.h.u'] + (['mu(i)'] if s.r.random() < .15 else []))
        return f'{n}(w, {u}, i)'

    # the value of a place, mostly older
    def old(s, t, names, d=0):
        r = s.r
        o = [n for n, x in names if x == t]
        if o and r.random() < .5: return r.choice(o)
        if t == 'U?' and r.random() < .1: return 'seek(w.tr, i)'
        if r.random() < (.6 if d == 0 else .3) and d < 2:
            c = s.call(t)
            if c: return c
        if t == 'U':
            o = ['w.sel', f'w.us[{s.ix()}]', 'w.h.u', f'w.us[{s.ix()}]']
            us = [n for n, x in names if x == 'U']
            c = s.call('Hit')
            if c: o.append(c + '.u')
            hs = [n for n, x in names if x == 'Hit']
            o += [h + '.u' for h in hs]
            if r.random() < .1: o = ['mu(i)']
            if d < 2 and r.random() < .15: return f'(i%{r.randint(2, 4)}==0 ? {s.old(t, names, d+1)} : {s.old(t, names, d+1)})'
            return r.choice(o)
        if t == 'U?':
            o = [n + '.target' for n, x in names if x == 'U'] + ['w.sel.target', f'w.us[{s.ix()}].target', 'none']
            if r.random() < .5: return s.old('U', names, d+1)
            return r.choice(o)
        if t == '[U]':
            o = ['w.near', 'w.us', f'w.g[i%3]', 'w.sel.pals'] + [n + '.pals' for n, x in names if x == 'U']
            x = r.random()
            if x < .3: return f'filter({r.choice(o)}, x => x.hp > i%{r.randint(2, 9)})'
            if x < .4: return f'{r.choice(o)}[..0]'
            if x < .55: return f'[{s.old("U", names, d+1)}, {s.old("U", names, d+1)}]'
            if x < .6: return '[mu(i)]'
            return r.choice(o)
        if t == 'Hit':
            if r.random() < .3: return 'w.h'
            return f'Hit {{ u: {s.old("U", names, d+1)}, at: i, s: {r.choice([chr(36)+chr(34)+"h{i}"+chr(34), "w.sel.name", chr(34)+"q"+chr(34)])} }}'
        if t == '[Hit]':
            x = r.random()
            if x < .3: return r.choice(['w.hs', 'w.ho', 'w.du.hs'])
            if x < .5: return 'filter(w.hs, x => x.at > i%3)'
            return f'[{s.old("Hit", names, d+1)}, {s.old("Hit", names, d+1)}]'
        if t == 'Duo':
            if r.random() < .2: return 'w.du'
            return f'Duo {{ a: {s.old("[U]", names, d+1)}, h: {s.old("Hit", names, d+1)}, b: {s.old("[U]", names, d+1)}, hs: {s.old("[Hit]", names, d+1)} }}'
        if t == 'Deep':
            return f'Deep {{ u: {s.old("U", names, d+1)}, l: [i, 2], k: {s.old("K", names, d+1)} }}'
        if t == 'E':
            x = r.random()
            if x < .15: return 'w.e'
            if x < .25: return 'Non'
            if x < .5: return f'One({s.old("U", names, d+1)})'
            if x < .6: return f'Bag({s.old("Hit", names, d+1)})'
            if x < .75: return f'Two({s.old("U", names, d+1)}, {chr(36)}"e{{i}}")'
            return f'Lst({s.old("[U]", names, d+1)})'
        if t == 'K':
            o = ['w.k', f'w.ks[{s.ix()}]', 'w.sel.k'] + [n + '.k' for n, x in names if x == 'U']
            if r.random() < .1: return 'mk(i)'
            return r.choice(o)

    PLACES = {'U': ['w.sel', 'w.us[I]', 'w.h.u', 'w.m[i%4]', 'w.near[N]'], 'U?': ['w.sel.target', 'w.us[I].target', 'X.target'], '[U]': ['w.near', 'w.g[i%3]', 'w.sel.pals', 'X.pals'],
              'Hit': ['w.h', 'w.hit'], 'E': ['w.e'], 'K': ['w.k', 'w.ks[I]', 'w.sel.k', 'X.k'], 'Deep': ['w.dp'], '[Hit]': ['w.hs', 'w.ho', 'w.du.hs'], 'Duo': ['w.du']}

    def store(s, ind, names):
        r = s.r
        t = r.choice(list(s.PLACES))
        have = [x for x in s.PLACES if s.f[x] and x != 'U'] # mostly what the functions of this program give
        if have and r.random() < .6: t = r.choice(have)
        us = [n for n, x in names if x == 'U']
        p = r.choice([x for x in s.PLACES[t] if us or 'X' not in x])
        p = p.replace('I', s.ix()).replace('X', r.choice(us or ['w.sel']))
        x = r.random()
        if x < .12:
            v = {'U': 'mu(i+20)', 'U?': 'mu(i+30)', '[U]': '[mu(i+40)]', 'Hit': 'Hit { u: mu(i+50), at: 1, s: "n" }', 'E': 'Two(mu(i+60), "n")', 'K': 'mk(i+70)', 'Deep': 'Deep { u: mu(i+80), l: [], k: mk(i) }', '[Hit]': '[Hit { u: mu(i+50), at: 2, s: "m" }]', 'Duo': 'Duo { a: [], h: Hit { u: mu(i), at: 3, s: "d" }, b: [], hs: [] }'}[t]
        else:
            v = s.old(t, names)
        if 'N]' in p:
            return [f'{ind}if len(w.near) > 0 {{ w.near[0] = {v} }}']
        if t in ('U', '[U]', 'Hit', 'K', 'E', '[Hit]', 'Duo') and r.random() < .4:
            n = s.v()
            mid = []
            if t in ('[U]', '[Hit]') and r.random() < .6 and not v.startswith('w.'):
                q = s.old(t[1:-1], names)
                if r.random() < .3: q = r.choice(['pop(w.near)'] if t == '[U]' else ['pop(w.hs)', 'remove(w.ho, 0)'])
                c = f'len({q[4:-1] if q.startswith("pop") else q[7:-4]}) > 1' if q[:3] in ('pop', 'rem') else f'len({n}) < 7'
                mid = [f'{ind}if {c} {{ push({n}, {q}) }}']
            if r.random() < .25:
                b = f'b{n}'
                us = [x for x, q in names if q == 'U'] + ['w.sel']
                return [f'{ind}var {b}: U? = none', f'{ind}for x in w.us {{ if x.hp > i%7 {{ {b} = x }} }}', f'{ind}{r.choice(us)}.target = {b}']
            var = [f'{ind}let {n} = {v}']
            if r.random() < .3: # one of two values
                var = [f'{ind}var {n} = {v}', f'{ind}if i%{r.randint(2, 4)} == 1 {{ {n} = {s.old(t, names)} }}']
            late = s.change(ind, n, t) if r.random() < .5 else []
            return var + mid + [f'{ind}{p} = {n}' if r.random() < .7 else f'{ind}if i%3 == 0 {{ {p} = {n} }}'] + ([f'{ind}{p} = {n}'] if r.random() < .1 else []) + late
        return [f'{ind}{p} = {v}' if r.random() < .7 else f'{ind}if i%3 == {r.randint(0, 2)} {{ {p} = {v} }}']

    def change(s, ind, n, t):
        """changes parts of the value in variable n, after it was stored: every place that has it sees that"""
        r = s.r
        u = lambda x: r.choice([f'{x}.hp += 3', f'{x}.name = {chr(36)}"c{{i}}"', f'{x}.k = mk(i+90)', f'{x}.target = w.sel', f'push({x}.k.tags, "z")'])
        if t == 'U': return [ind + u(n)]
        if t == 'K': return [f'{ind}if len({n}.tags) < 9 {{ push({n}.tags, "y") }}']
        if t == 'Hit': return [ind + r.choice([f'{n}.at += 5', f'{n}.u = w.us[{s.ix()}]', f'{n}.s = {chr(36)}"g{{i}}"', u(n + '.u')])]
        if t == '[U]': return [f'{ind}if len({n}) > 0 && len({n}) < 8 {{ {r.choice([f"{n}[0] = w.sel", f"push({n}, w.sel)", u(n + "[0]")])} }}']
        if t == '[Hit]': return [f'{ind}if len({n}) > 0 {{ {n}[0].at += 7 }}']
        if t == 'Duo': return [ind + r.choice([f'{n}.h.at += 3', f'{n}.h = w.h', f'{n}.a = w.near'])]
        if t == 'E':
            return [f'{ind}match {n} {{', f'{ind}{IND}One(x) => {{ {u("x")} }}', f'{ind}{IND}Two(x, _) => {{ {u("x")} }}', f'{ind}{IND}Lst(x) => {{ if len(x) < 8 {{ push(x, w.sel) }} }}', f'{ind}{IND}Bag(x) => {{ x.at += 11 }}', f'{ind}{IND}_ => {{}}', ind + '}']
        return []

    def stmts(s, ind, names, n, d=0):
        r, out = s.r, []
        names = list(names)
        for _ in range(n):
            x = r.random()
            sub = ind + IND
            if x < .4: out += s.store(ind, names)
            elif x < .5:
                t = r.choice(['U', '[U]', 'Hit', 'E', 'K', 'U?'])
                nm = s.v()
                if t == 'U?': continue
                out.append(f'{ind}let {nm} = {s.old(t, names)}')
                names.append((nm, t))
            elif x < .6 and d < 2:
                nm = s.v()
                a = s.old('[U]', names)
                if a.startswith('['): a = 'w.near'
                out += [f'{ind}for {nm} in {a} {{'] + s.stmts(sub, names + [(nm, 'U')], r.randint(1, 2), d+1) + [ind + '}']
            elif x < .7 and d < 2:
                nm = s.v()
                c = s.call('U?') or 'w.sel.target'
                out += [f'{ind}if let {nm} = {c} {{'] + s.stmts(sub, names + [(nm, 'U')], r.randint(1, 2), d+1) + [ind + '}']
            elif x < .75:
                us = [n for n, q in names if q == 'U'] + ['w.sel', f'w.us[{s.ix()}]']
                out.append(f'{ind}{r.choice(us)}.name = {chr(36)}"r{{i}}"')
            elif x < .8:
                us = [n for n, q in names if q == 'U'] + ['w.sel']
                out.append(f'{ind}{r.choice(us)}.hp = i%13')
            elif x < .88:
                a = r.choice(['w.near', f'w.g[i%3]', 'w.sel.pals'] + [n for n, q in names if q == '[U]'])
                out += [f'{ind}if len({a}) < 6 {{ push({a}, {s.old("U", names)}) }}']
            elif x < .93:
                out.append(f'{ind}if len(w.near) > 2 {{ {r.choice(["remove(w.near, 0)", "w.sel = pop(w.near)", "w.near = []"])} }}')
            elif x < .97 and d < 2:
                nm = s.v()
                out += [f'{ind}var {nm} = {s.old("U", names)}', f'{ind}for x in w.us {{ if x.hp < {nm}.hp {{ {nm} = x }} }}']
                names.append((nm, 'U'))
            else:
                us = [n for n, q in names if q == 'U'] + ['w.sel']
                out.append(f'{ind}t += hu({r.choice(us)}, 1)' if ind != IND or True else '')
        return out

    def func(s, k):
        r = s.r
        t = r.choice(['U', 'U', 'U?', 'U?', '[U]', '[U]', 'Hit', 'E', 'K', 'Deep', '[Hit]', '[Hit]', 'Duo'])
        names, b, i1, i2 = [('u', 'U')], [], IND, IND*2
        name = f'f{k}'
        if r.random() < .12:
            b += s.stmts(i1, names, r.randint(1, 2), 1)
        x = r.random()
        if x < .3 and t == 'U?':
            b += [f'{i1}for x in w.us {{', f'{i2}if x.hp > i%{r.randint(3, 9)} {{ return {r.choice(["x", "x", "x.target", s.old("U?", names + [("x", "U")])])} }}', i1 + '}', f'{i1}return {r.choice(["none", "none", s.old("U?", names)])}']
        elif x < .5 and t in ('U', 'U?', 'E'):
            a = {'U': s.old('U', names), 'U?': 'none', 'E': 'Non'}[t]
            v = {'U': 'x', 'U?': 'x', 'E': r.choice(['One(x)', 'Two(x, x.name)'])}[t]
            ty = {'U': '', 'U?': ': U?', 'E': ': E'}[t]
            b += [f'{i1}var b{ty} = {a}', f'{i1}for x in {s.old("[U]", names) if r.random() < .5 else "w.us"} {{ if x.hp > i%{r.randint(3, 9)} {{ b = {v} }} }}']
            if r.random() < .15 and t == 'E': b.append(f'{i1}w.e = b')
            b.append(f'{i1}return b')
        elif x < .7 and t == '[U]':
            b += [f'{i1}var b: [U] = {r.choice(["[]", "[]", "[u]", "w.near", s.old("[U]", names)])}', f'{i1}for x in w.us {{ if x.hp > i%{r.randint(3, 9)} && len(b) < 9 {{ push(b, {r.choice(["x", "x", "x", "u", "mu(i)"])}) }} }}']
            if r.random() < .15: b.append(f'{i1}w.near = b')
            if r.random() < .2: b.append(f'{i1}reverse(b)')
            if r.random() < .1: b.append(f'{i1}if len(b) > 0 {{ b[0] = {s.old("U", names)} }}')
            b.append(f'{i1}return b' + r.choice(['', '', '', '[..len(b)/2]']))
        elif x < .7 and t == '[Hit]':
            b += [f'{i1}let b: [Hit] = []' if r.random() < .6 else f'{i1}let b = {s.old("[Hit]", names)}', f'{i1}for x in w.us {{ if x.hp > i%{r.randint(3, 9)} && len(b) < 7 {{ push(b, {r.choice(["Hit { u: x, at: i, s: x.name }", "Hit { u: x, at: i, s: x.name }", "w.h", s.old("Hit", names + [("x", "U")])])}) }} }}', f'{i1}return b{r.choice(["", "", "[..len(b)/2]"])}']
        elif x < .7 and t == 'Hit':
            b += [f'{i1}var b = {s.old("Hit", names)}', f'{i1}for x in w.us {{ if x.hp > i%{r.randint(3, 9)} {{', f'{i2}b.u = {r.choice(["x", "x", "x", "mu(i)"])}', f'{i2}b.at = x.hp', i1 + '} }', f'{i1}return b']
        else:
            for _ in range(r.randint(0, 2)):
                b.append(f'{i1}if i%{r.randint(2, 5)}=={r.randint(0, 1)} {{ return {s.old(t, names)} }}')
            b.append(f'{i1}return {s.old(t, names)}')
        s.f[t].append((name, 0))
        if any('t += ' in x for x in b): b.insert(0, IND + 'var t = 0')
        s.out.append(f'fn {name}(w: W, u: U, i: int) -> {t} {{\n' + '\n'.join(b) + '\n}\n')

    def focus(s):
        """stores of what the functions give, and little else"""
        r, out = s.r, []
        have = [t for t in s.PLACES if [f for f in s.f[t] if f[0] != 'deep']]
        for _ in range(r.randint(1, 2)):
            t = r.choice(have)
            p = r.choice([x for x in s.PLACES[t] if 'X' not in x and 'N' not in x]).replace('I', s.ix())
            c = s.call(t)
            when = r.choice(['', '', 'if i%2 == 0 { ', 'if i%5 < 3 { '])
            end = ' }' if when else ''
            if t in ('[U]', '[Hit]') and r.random() < .6:
                n = s.v()
                q = {'[U]': ['w.sel', 'w.us[i%5]', 'pop(w.near)'], '[Hit]': ['w.h', 'w.h', 'pop(w.hs)', 'Hit { u: w.sel, at: i, s: "z" }', 'w.du.h']}[t]
                q = r.choice(q)
                push = f'push({n}, {q})'
                if q.startswith('pop'): push = f'if len({q[4:-1]}) > 1 {{ {push} }}'
                out += [f'{IND*2}let {n} = {c}', IND*2 + push, f'{IND*2}{when}{p} = {n}{end}']
            elif t in ('Hit', '[Hit]', '[U]') and r.random() < .3:
                d = {'Hit': f'Duo {{ a: w.near, h: {c}, b: w.us, hs: w.ho }}', '[Hit]': f'Duo {{ a: w.near, h: w.h, b: w.us, hs: {c} }}', '[U]': f'Duo {{ a: {c}, h: w.h, b: w.us, hs: w.ho }}'}[t]
                out.append(f'{IND*2}{when}w.du = {d}{end}')
            else:
                out.append(f'{IND*2}{when}{p} = {c}{end}')
        return out

    def prog(s, rounds):
        r = s.r
        # one store that cannot be kept stops the loop from freeing anything: most programs are short
        small = r.random() < .75
        for k in range(r.randint(1, 3) if small else r.randint(2, 5)): s.func(k)
        if r.random() < (.3 if small else .6):
            b = s.stmts(IND, [('u', 'U')], r.randint(1, 3))
            s.out.append('fn act(w: W, u: U, i: int) {\n' + IND + 'var t = 0\n' + '\n'.join(b) + '\n' + IND + 'u.hp += t%3\n}\n')
            act = [IND*2 + r.choice(['act(w, w.sel, i)', 'for x in w.us { act(w, x, i) }', 'act(w, w.us[i%5], i)'])]
        else: act = []
        if small and not act and r.random() < .5: # one store in a function, of a value that it goes on to change
            t = r.choice(['E', 'E', 'E', 'Hit', '[U]', 'Duo', '[Hit]', 'U'])
            p = r.choice([x for x in s.PLACES[t] if 'X' not in x and 'N' not in x]).replace('I', s.ix())
            new = {'U': 'mu(i+20)', '[U]': '[mu(i+40)]', 'Hit': 'Hit { u: mu(i+50), at: 1, s: "n" }', 'E': r.choice(['Bag(Hit { u: w.sel, at: i, s: "n" })', 'Two(mu(i+60), "n")', 'Lst([w.us[i%5]])', 'Lst([])', 'One(mu(i))']), '[Hit]': '[Hit { u: w.sel, at: 2, s: "m" }]', 'Duo': 'Duo { a: [], h: Hit { u: mu(i), at: 3, s: "d" }, b: [], hs: [] }'}[t]
            a, b = r.choice([(new, s.old(t, [('u', 'U')])), (new, s.old(t, [('u', 'U')])), (s.old(t, [('u', 'U')]), new)])
            l = [IND + r.choice(['for x in w.us { if x.hp == i%9 { return } }', 'if i%5 == 4 { return }', ''])] + [f'{IND}var e = {a}'] + ([f'{IND}if i%{r.randint(2, 9)} == 1 {{ e = {b} }}'] if r.random() < .7 else []) + [f'{IND}{p} = e'] + s.change(IND, 'e', t)
            s.out.append('fn step(w: W, u: U, i: int) {\n' + '\n'.join(x for x in l if x.strip()) + '\n}\n')
            return s.main(rounds, [IND*2 + r.choice(['step(w, w.sel, i)', 'step(w, w.us[i%5], i)', 'if i%3 < 2 { step(w, w.sel, i) }'])])
        body = s.focus() if small and [t for t in s.PLACES if [f for f in s.f[t] if f[0] != 'deep']] and r.random() < .8 else sum((s.store(IND*2, []) for _ in range(r.randint(1, 2))), []) if small else s.stmts(IND*2, [], r.randint(1, 4))
        body.insert(r.randint(0, 0) if r.random() < .5 else len(body), '\n'.join(act)) if act else None
        return s.main(rounds, body)

    def main(s, rounds, body):
        return HEAD + ''.join(s.out) + 'fn main() {\n\tlet us = map(range(0, 5), k => mu(k))\n\tlet w = W { us: us, sel: us[0], near: [us[1]], hit: none, h: Hit { u: us[2], at: 0, s: "" }, e: Non, ks: map(range(0, 5), k => mk(k+9)), k: mk(8), m: {}, g: [[], [us[1]], []], dp: none, hs: [], ho: [Hit { u: us[0], at: 9, s: "o" }], du: Duo { a: [], h: Hit { u: us[2], at: 0, s: "" }, b: [], hs: [] }, tr: Tree { u: us[0], kids: map(range(0, 3), k => Tree { u: us[k+1], kids: [Tree { u: us[4], kids: [] }] }) } }\n\tvar t = 0\n\tfor i in 0..' + str(rounds) + ' {\n\t\tlet junk = $"round {i} {w.sel.name}"\n\t\tlet e = map(range(0, 40), k => [i, k+i, k, k*i%77])\n\t\tt += len(e)+hw(w)%1000\n' + '\n'.join(body) + '\n\t\tlet g = map(range(0, 40), k => [k, i, k+i, k*i%77])\n\t\tprint(hs(junk)+hw(w)+t%1000+g[3][2]+len(g))\n\t}\n}\n'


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
        if r.startswith('WRONG') or r.split()[0] not in ('ok', 'slow') and n[r.split()[0]] < 25:
            print(seed, r, flush=True)
print(n)
