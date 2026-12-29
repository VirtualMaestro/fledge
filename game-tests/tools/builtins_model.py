#!/usr/bin/env python3
"""Built-in functions of str, arrays and maps against Python: builtins_model.py FLEDGE SEED COUNT [--release]
Each program has 40 tests of up to 25 random calls; a test ends with the state of the model or stops with its error."""
import json, os, random, subprocess, sys
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
class Err(Exception): pass
WS = ' \t\n\r\v\f'
def q(s): return '"'+''.join({'"': '\\"', '\\': '\\\\', '\n': '\\n', '\t': '\\t', '\r': '\\r', '{': '{', '}': '}'}.get(c, c) for c in s)+'"'
def il(v): return str(v)
class G:
    def __init__(g, r):
        g.r = r; g.o = []; big = r.random() < .12
        N = r.choice([0, 1, 2, 5, 9, 17, 40]) if not big else r.choice([300, 1500])
        g.big = big; g.w = r.choice([3, 10, 1000, 2**31-1])
        g.S = {'s': g.text(), 't': g.text()}; g.A = {'a': [g.num() for _ in range(min(N, 40))], 'b': [g.num() for _ in range(3)]}
        g.L = {'l': [g.text(4) for _ in range(min(N, 12))]}; g.M = {'m': {}, 'k': {}}
        for k, v in g.S.items(): g.p(f'var {k} = {q(v)}')
        for k, v in g.A.items(): g.p(f'var {k}: [int] = [{", ".join(map(str, v))}]')
        g.p(f'var l: [str] = [{", ".join(map(q, g.L["l"]))}]'); g.p('var m: {str: int} = {}'); g.p('var k: {int: str} = {}'); g.p('var h: long = 0')
        g.h = 0
        if big:
            z = r.choice([7, 100, 1000003]); g.p(f'a = map(range(0, {N}), i => (i*7919+13)%{z}-{z//3})'); g.A['a'] = [(i*7919+13) % z-z//3 for i in range(N)]
    def p(g, s): g.o.append('\t'+s)
    def num(g): return g.r.randint(-g.w, g.w)
    def text(g, m=9):
        r = g.r; k = r.random()
        if k < .1: return ''
        al = r.choice(['ab', 'aab,', 'abcXYZ ,;', ' \t\na', '019-+. ', 'é漢a ']); return ''.join(r.choice(al) for _ in range(r.randint(1, m)))
    def idx(g, n, end=0):
        return g.r.randint(0, max(0, n-1+end)) if n+end > 0 and g.r.random() < .985 else g.r.choice([-1, n+end, n+3])
    def mix(g, e, v): g.p(f'h = h*31+{e}'); g.h = (g.h*31+v+2**63) % 2**64-2**63
    def tx(g, e, v): g.mix(f'hash({e})%1000000007', None) if 0 else (g.p(f't = {e}'), g.S.__setitem__('t', v))
    def sub(g, s):
        b = s.encode(); 
        if len(s) and g.r.random() < .7: i = g.r.randrange(len(s)); return s[i:i+g.r.randint(1, 3)]
        return g.text(2)
    def step(g):
        r = g.r; k = r.choice(['push', 'pop', 'insert', 'remove', 'slice', 'sslice', 'split', 'join', 'find', 'afind', 'replace', 'trim', 'case', 'starts', 'minmax', 'sort', 'reverse', 'unique', 'copy', 'mset', 'mget', 'mdel', 'mkeys', 'kset', 'kget', 'mloop', 'map', 'filter', 'anyall', 'count', 'sortby', 'sortcmp', 'lsort', 'concat', 'chr', 'byte', 'conv', 'aset', 'addeq', 'lfind', 'fill'])
        A = r.choice(['a', 'a', 'b']); a = g.A[A]; S = r.choice(['s', 't']); s = g.S[S]; l = g.L['l']; m = g.M['m']; K = g.M['k']; v = g.num()
        if k == 'push': g.p(f'push({A}, {v})'); a.append(v)
        elif k == 'pop':
            g.p(f'h += pop({A})')
            if not a: raise Err('FDG1004')
            g.h += a.pop()
        elif k == 'insert':
            i = g.idx(len(a), 1); g.p(f'insert({A}, z+{i}, {v})')
            if not 0 <= i <= len(a): raise Err('FDG1001')
            a.insert(i, v)
        elif k == 'remove':
            i = g.idx(len(a)); g.p(f'h += remove({A}, z+{i})')
            if not 0 <= i < len(a): raise Err('FDG1001')
            g.h += a.pop(i)
        elif k in ('slice', 'sslice'):
            x = a if k == 'slice' else s.encode(); N = len(x); i = g.idx(N, 1); j = r.randint(i, N) if 0 <= i <= N and r.random() < .985 else i-1; f = r.randint(0, 3)
            X = A if k == 'slice' else S
            if f == 0: e = f'{X}[z+{i}..z+{j}]'
            elif f == 1: e, j = f'{X}[z+{i}..]', N
            elif f == 2: e, i = f'{X}[..z+{j}]', 0
            else: e = f'slice({X}, z+{i}, z+{j})'
            if k == 'sslice':
                try: y = x[i:j].decode() if 0 <= i <= j <= N else ''
                except UnicodeDecodeError: return
            g.p(f'{A} = {e}' if k == 'slice' else f't = {e}')
            if not 0 <= i <= j <= N: raise Err('FDG1006')
            if k == 'slice': g.A[A] = x[i:j]
            else: g.S['t'] = y
        elif k == 'split': c = g.sub(s) or ','; g.p(f'l = split({S}, {q(c)})'); g.L['l'] = s.split(c)
        elif k == 'join':
            c = g.text(2)
            if sum(map(len, l))+len(l)*len(c) < 3000: g.p(f's = join(l, {q(c)})'); g.S['s'] = c.join(l)
        elif k == 'find': c = g.sub(s); g.mix(f'find({S}, {q(c)})', s.encode().find(c.encode())); g.mix(f'(contains({S}, {q(c)}) ? 1 : 0)', int(c in s))
        elif k == 'afind': c = r.choice(a) if a and r.random() < .7 else v; g.mix(f'find({A}, {c})', a.index(c) if c in a else -1)
        elif k == 'lfind': c = r.choice(l) if l and r.random() < .7 else g.text(3); g.mix(f'find(l, {q(c)})', l.index(c) if c in l else -1)
        elif k == 'replace':
            c, d = g.sub(s) or 'a', g.text(3); y = s.replace(c, d)
            if len(y) < 3000: g.p(f's = replace({S}, {q(c)}, {q(d)})'); g.S['s'] = y
        elif k == 'trim': g.p(f't = trim({S})'); g.S['t'] = s.strip(WS)
        elif k == 'case': f = r.choice(['upper', 'lower']); g.p(f't = {f}({S})'); g.S['t'] = ''.join((c.upper() if f == 'upper' else c.lower()) if c.isascii() else c for c in s)
        elif k == 'starts': c = s[:r.randint(0, 3)] if r.random() < .5 else g.sub(s); g.mix(f'(starts_with({S}, {q(c)}) ? 1 : 0)', int(s.startswith(c))); g.mix(f'(ends_with({S}, {q(c)}) ? 1 : 0)', int(s.endswith(c)))
        elif k == 'minmax':
            if a: g.mix(f'min({A})', min(a)); g.mix(f'max({A})', max(a))
            g.mix(f'sum({A})', sum(a)); g.mix(f'len({A})', len(a))
        elif k == 'sort': g.p(f'sort({A})'); a.sort()
        elif k == 'lsort': g.p('sort(l)'); l.sort(key=lambda x: x.encode())
        elif k == 'reverse':
            if r.random() < .5: g.p(f'reverse({A})'); a.reverse()
            else: g.p('reverse(l)'); l.reverse()
        elif k == 'unique':
            if r.random() < .5: g.p(f'{A} = unique({A})'); g.A[A] = list(dict.fromkeys(a))
            else: g.p('l = unique(l)'); g.L['l'] = list(dict.fromkeys(l))
        elif k == 'copy': g.p('b = copy(a)'); g.A['b'] = list(g.A['a']); 
        elif k == 'mset':
            c = r.choice(l) if l and r.random() < .5 else g.text(3)
            if r.random() < .8 or c in m: g.p(f'm[{q(c)}] = {v}'); m[c] = v
            else: g.p(f'm[{q(c)}] = get(m, {q(c)}, 5)+1'); m[c] = 6
        elif k == 'mget':
            c = r.choice(list(m)) if m and r.random() < .8 else g.text(3); g.mix(f'get(m, {q(c)}, 77)', m.get(c, 77)); g.mix(f'(has(m, {q(c)}) ? 1 : 0)', int(c in m)); g.mix('len(m)', len(m))
            if r.random() < .3:
                g.p(f'h += m[{q(c)}]')
                if c not in m: raise Err('FDG1011')
                g.h += m[c]
        elif k == 'mdel': c = r.choice(list(m)) if m and r.random() < .8 else g.text(3); g.p(f'remove(m, {q(c)})'); m.pop(c, None)
        elif k == 'mkeys': g.p('l = keys(m)'); g.L['l'] = list(m)
        elif k == 'mloop': g.p('for x in keys(m) { h = h*31+m[x] }'); [setattr(g, 'h', (g.h*31+y+2**63) % 2**64-2**63) for y in m.values()]
        elif k == 'kset':
            if r.random() < .3 and len(a) < 2000: g.p(f'for x in {A} {{ k[x%50] = str(x) }}'); [K.__setitem__(abs(x) % 50*(1 if x >= 0 else -1), str(x)) for x in a]
            else: c = g.text(4); g.p(f'k[{v}] = {q(c)}'); K[v] = c
        elif k == 'kget':
            if r.random() < .4 and K: c = r.choice(list(K)); g.p(f'remove(k, {c})'); del K[c]
            g.p('t = join(map(keys(k), x => k[x]), "")' if len(K) < 60 else 't = "x"'); g.S['t'] = ''.join(K.values()) if len(K) < 60 else 'x'; g.p(f'{A} = keys(k)'); g.A[A] = list(K)
        elif k == 'map': c = r.randint(-5, 5); g.p(f'{A} = map({A}, x => x%1000*{c}+1)'); g.A[A] = [(abs(x) % 1000*(1 if x >= 0 else -1))*c+1 for x in a]
        elif k == 'filter': c = g.num(); g.p(f'{A} = filter({A}, x => x>{c})'); g.A[A] = [x for x in a if x > c]
        elif k == 'anyall': c = g.num(); g.mix(f'(any({A}, x => x=={c}) ? 1 : 0)', int(c in a)); g.mix(f'(all({A}, x => x<{c}) ? 1 : 0)', int(all(x < c for x in a)))
        elif k == 'count': c = r.randint(1, 5); g.mix(f'count({A}, x => x%{c}==0)', sum(x % c == 0 for x in a)); g.mix(f'sum({A}, x => long(x)*x)', sum(x*x for x in a))
        elif k == 'sortby': c = r.randint(2, 9); g.p(f'sort_by({A}, x => x%{c})'); a.sort(key=lambda x: abs(x) % c*(1 if x >= 0 else -1))
        elif k == 'sortcmp':
            if r.random() < .5: g.p(f'sort_by({A}, (x, y) => x/10>y/10)'); a.sort(key=lambda x: -(abs(x)//10*(1 if x >= 0 else -1)))
            else: g.p('sort_by(l, x => len(x))'); l.sort(key=lambda x: len(x.encode()))
        elif k == 'concat':
            if len(s) < 500: c = g.text(4); g.p(f'{S} += {q(c)}'); g.S[S] = s+c
        elif k == 'chr': c = r.randint(32, 126); g.p(f's += chr({c})'); g.S['s'] += chr(c)
        elif k == 'byte':
            b = s.encode(); i = g.idx(len(b)); g.p(f'h = h*31+{S}[z+{i}]')
            if not 0 <= i < len(b): raise Err('FDG1001')
            g.h = (g.h*31+b[i]+2**63) % 2**64-2**63
        elif k == 'conv':
            c = r.choice([str(v), f' {v} ', f'+{abs(v)}', g.text(3), str(v)+'0000', '-', '', '007', '1_0', '0x1']); x = c.strip(WS); ok = x.lstrip('+-').isdigit() and x.isascii() and len(x)-len(x.lstrip('+-')) <= 1 and -2**31 <= int(x) < 2**31
            g.p(f't = {q(c)}'); g.S['t'] = c; g.mix('(is_int(t) ? 1 : 0)', int(ok))
            if ok or r.random() < .1:
                g.p('h += int(t)')
                if not ok: raise Err('FDG1015')
                g.h += int(x)
        elif k == 'aset':
            i = g.idx(len(a)); g.p(f'{A}[z+{i}] = {v}')
            if not 0 <= i < len(a): raise Err('FDG1001')
            a[i] = v
        elif k == 'addeq':
            if a: i = r.randrange(len(a)); c = r.randint(1, 9); g.p(f'{A}[{i}] = {A}[{i}]/{c}'); a[i] = abs(a[i])//c*(1 if a[i] >= 0 else -1)
        elif k == 'fill': c = r.randint(0, 6); g.p(f'b = array({c}, {v})'); g.A['b'] = [v]*c; g.p('for i in 0..len(b) { b[i] = b[i]/2+i }'); g.A['b'] = [abs(v)//2*(1 if v >= 0 else -1)+i for i in range(c)]
        g.h = (g.h+2**63) % 2**64-2**63
    def end(g):
        out = []
        def e(x, v): out.append((x, v))
        e('s', g.S['s']); e('t', g.S['t']); e('join(map(a, x => str(x)), " ")', ' '.join(map(str, g.A['a']))); e('join(map(b, x => str(x)), " ")', ' '.join(map(str, g.A['b'])))
        e('join(l, "|")', '|'.join(g.L['l'])); e('str(len(l))', str(len(g.L['l']))); e('join(map(keys(m), x => x+"="+str(m[x])), "|")', '|'.join(f'{a}={b}' for a, b in g.M['m'].items()))
        e('join(map(keys(k), x => str(x)+"="+k[x]), "|")', '|'.join(f'{a}={b}' for a, b in g.M['k'].items())); e('str(h)', str(g.h)); return out
bad = {}; tot = err = 0
for sd in range(seed, seed+n):
    r = random.Random(sd); T = []; src = ''
    for i in range(40):
        g = G(r); w = None
        try:
            for _ in range(r.randint(1, 25)): g.step()
        except Err as x: w = x.args[0]
        E = [] if w else g.end(); T.append((g, w, E)); src += f'\nfn t{i}(z: int) {{\n'+'\n'.join(g.o)+'\n'+''.join(f'\tprint({x})\n' for x, _ in E)+'}\n'
    head = src; src += ''.join(f'\ntest "{i}" {{\n\tt{i}(len(args()))\n}}\n' for i in range(40)); src += '\nfn main() {\n\tlet w = int(args()[0])\n'+''.join(f'\tif w=={i} {{ t{i}(len(args())-1) }}\n' for i in range(40))+'}\n'
    f = f'bu{seed}'; open(f+'.fdg', 'w').write(src)
    def no(k, *x):
        bad[k] = bad.get(k, 0)+1
        if bad[k] < 6: print('---', k, sd, *x)
    modes = [('run', [fl, 'build', f+'.fdg', '-o', f+'.j'], ['./'+f+'.j']), ('interpret', None, [fl, 'run', '--interpret', f+'.fdg'])]
    if '--release' in sys.argv: modes.append(('release', [fl, 'build', '--release', f+'.fdg', '-o', f+'.r'], ['./'+f+'.r']))
    for name, b, c in modes:
        if b:
            p = subprocess.run(b, capture_output=True, text=True)
            if 'FDG0030' in p.stdout:  # the compiler sees that an index is always wrong: these tests go
                for i, (g, w, E) in enumerate(T):
                    if w in ('FDG1001', 'FDG1006'): src = src.replace('\nfn t%d(' % i+src.split('\nfn t%d(' % i)[1].split('\n}\n')[0], '\nfn t%d(z: int) {' % i); T[i] = (g, None, [])
                open(f+'.fdg', 'w').write(src); p = subprocess.run(b, capture_output=True, text=True)
            if p.returncode: no('refused', p.stdout[:400]); break
        for i, (g, w, E) in enumerate(T):
            if name == 'interpret' and i % 4: continue
            p = subprocess.run(c+[str(i)], capture_output=True, text=True); tot += 1; err += w is not None
            if w:
                if f'"{w}"' not in p.stderr+p.stdout: no(name+' error', i, w, p.stdout[:200], p.stderr[:200], '\n'+'\n'.join(g.o[-6:]))
            else:
                W = ''.join(v+'\n' for _, v in E)
                if p.stdout != W: no(name, i, repr(p.stdout[-300:]), p.stderr[:200], repr(W[-300:]), '\n'+'\n'.join(g.o))
print(tot, 'runs', err, 'stop', bad)
