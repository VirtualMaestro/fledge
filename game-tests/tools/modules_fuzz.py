#!/usr/bin/env python3
"""modules_fuzz.py COMPILER FROM TO: programs of 2 to 6 files whose types, functions, globals, constants, interfaces and variants share
names, against the same program in one file where every name is its own. RELEASE=1: also as C. SHOW=1: keeps the programs of all seeds."""
import random, subprocess, sys, os, re, shutil
F, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
FILES = ['a', 'b', 'a_b', 'a/b', 'b/a', 'x/geo', 'y/geo', 'x_geo', 'geo', 'a/b_f', 'f', 'S', 'main_', 'x/y/geo', 'g/g', 'len_', 'tn', 'b_S', 'a/a']
FN = ['f', 'b_f', 'g', 'geo_f', 'row', 'S_f', 'f_int', 'a_f', 'run', 'step', 'f_1', 'g_int']
TY = ['S', 'T', 'Geo', 'b_S', 'Row', 'E', 'P', 'Vf', 'Box', 'Err']
VA = ['A', 'B', 'C', 'Num', 'S', 'Row', 'Nil', 'Box']
GL = ['nn', 'state', 'K', 'f_n', 'count', 'b_n', 'LIMIT', 'total']


class Mod:
    pass


def make(seed):
    r = random.Random(seed)
    paths = r.sample(FILES, r.randint(1, 5))
    mods = []
    for i, p in enumerate(paths + ['main']):
        m = Mod()
        m.path, m.i, m.main = p, i, p == 'main'
        t = r.sample(TY, 6)
        m.S, m.E, m.P, m.Er, m.I, m.V = t
        f = r.sample(FN, 11)
        m.f, m.g, m.mk, m.show, m.w, m.fail, m.pair, m.part, m.sz, m.hof, m.kinds = f
        m.G, m.K, m.L = r.sample(GL, 3)
        m.vs = r.sample(VA, 3)
        m.vk = [r.choice(['', 'int', 'str']) for _ in m.vs]
        m.es = r.sample(VA, 2)
        m.k = r.randint(1, 99)
        m.gk = r.randint(1, 9)
        m.fields = r.sample([('x', 'int'), ('y', 'str'), ('z', 'f64'), ('b', 'bool'), ('l', 'long')], r.randint(2, 5))
        if ('x', 'int') not in m.fields:
            m.fields.append(('x', 'int'))
        m.val = r.random() < .3
        if m.val:
            m.fields = [x for x in m.fields if x[1] != 'str']
        m.ggen = r.random() < .6
        mods.append(m)
    # names of the files as others see them: `use path` gives the last part, `as` another
    for m in mods:
        m.alias = {}
        used = set()
        for o in mods[:-1]:
            if o is m or r.random() < .15 and not m.main:
                continue
            a = o.path.split('/')[-1]
            own = {m.S, m.E, m.P, m.Er, m.I, m.V, m.f, m.g, m.mk, m.show, m.w, m.fail, m.pair, m.part, m.sz, m.hof, m.kinds, m.G, m.K, m.L}
            if a in used or a in own or r.random() < .2:
                a = f'q{o.i}'
            used.add(a)
            m.alias[o.i] = a
    return r, mods


def render(r0, mods, many):
    """the text of each file; many: one file for each module"""
    r = random.Random(r0)
    out = []

    def ref(m, o, n):
        if not many:
            return f'm{o.i}q_{n}'
        return n if m is o else f'{m.alias[o.i]}.{n}'

    for m in mods:
        d = lambda n: n if many else f'm{m.i}q_{n}'
        others = [mods[i] for i in m.alias]
        pick = lambda: r.choice(others + [m]) if others else m
        lits = lambda: {'int': str(r.randint(0, 9)), 'str': '"s%d"' % r.randint(0, 9), 'f64': '%d.5' % r.randint(0, 9), 'bool': r.choice(['true', 'false']), 'long': f'long({r.randint(0, 9)})'}
        t = []
        A = t.append
        A(f'const {d(m.K)} = {m.k}')
        A(f'var {d(m.G)} = {m.gk}')
        A(f'let {d(m.L)} = [{r.randint(1, 9)}, {d(m.K)}]')
        A(f'{"value " if m.val else ""}struct {d(m.S)} {{\n' + '\n'.join(f'\t{a}: {b}' for a, b in m.fields) + '\n}')
        o = pick()
        A(f'struct {d(m.V)} {{\n\ts: {ref(m, o, o.S)}\n\to: {ref(m, m, m.S)}?\n}}')
        vo = o
        A(f'enum {d(m.E)} {{\n' + '\n'.join(f'\t{v}({k})' if k else f'\t{v}' for v, k in zip(m.vs, m.vk)) + '\n}')
        A(f'enum {d(m.Er)} {{\n' + '\n'.join(f'\t{v}' for v in m.es) + '\n}')
        A(f'struct {d(m.P)}[X] {{\n\tp: X\n\tk: int\n}}')
        A(f'interface {d(m.I)} {{\n\tfn {d(m.sz)}(s: Self) -> int\n}}')
        for q in {id(x): x for x in [m, pick()]}.values():
            A(f'impl {ref(m, q, q.I)} for {d(m.S)} {{\n\tfn {q.sz if many else ref(m, q, q.sz)}(s: Self) -> int {{\n\t\treturn s.x*{r.randint(2, 9)}+{d(m.K)}\n\t}}\n}}')
            m.impl = getattr(m, 'impl', set()) | {q.i}
        A(f'fn {d(m.f)}(x: int) -> int {{\n\t{d(m.G)} += 1\n\treturn x*{r.randint(2, 5)}+{d(m.K)}+{d(m.L)}[0]\n}}')
        A(f'fn {d(m.mk)}(x: int) -> {d(m.S)} {{\n\treturn {d(m.S)} {{ ' + ', '.join(f'{a}: ' + ('x' if a == 'x' else lits()[b]) for a, b in m.fields) + ' }\n}')
        A(f'fn {d(m.show)}(s: {d(m.S)}) -> str {{\n\treturn $"' + ' '.join('{s.' + a + '}' for a, b in m.fields) + '"\n}')
        A(f'fn {d(m.g)}{"[X: eq](x: X)" if m.ggen else "(x: int)"} -> str {{\n\tlet w = {d(m.P)} {{ p: x, k: {d(m.K)} }}\n\treturn $"g{m.i} {{w.k}} {{w.p}}"\n}}')
        A(f'fn {d(m.w)}[X](x: X, n: int) -> {d(m.P)}[X] {{\n\treturn {d(m.P)} {{ p: x, k: n+{d(m.K)} }}\n}}')
        A(f'fn {d(m.fail)}(n: int) -> int!{d(m.Er)} {{\n\tif n%3==1 {{ fail({d(m.Er)}.{m.es[1]}) }}\n\tif n%3==2 {{ fail({d(m.Er)}.{m.es[0]}) }}\n\treturn n\n}}')
        A(f'fn {d(m.part)}(n: int) -> {d(m.E)} {{\n' + ''.join(f'\tif n%3=={i} {{ return {d(m.E)}.{v}' + {'': '', 'int': '(n)', 'str': '(str(n))'}[k] + ' }\n' for i, (v, k) in enumerate(zip(m.vs[:2], m.vk))) + f'\treturn {d(m.E)}.{m.vs[2]}' + {'': '', 'int': '(n)', 'str': '(str(n))'}[m.vk[2]] + '\n}')
        A(f'fn {d(m.kinds)}(e: {d(m.E)}) -> str {{\n\treturn match e {{\n' + '\n'.join(f'\t\t{v}{"(v)" if k else ""} => ' + (f'"{m.i}{v}"' + ('+str(v)' if k else '')) for v, k in r.sample(list(zip(m.vs, m.vk)), 3)) + '\n\t}\n}')
        A(f'fn {d(m.hof)}(h: fn(int) -> int, x: int) -> int {{\n\treturn h(x)+h({d(m.K)})\n}}')
        A(f'fn {d(m.pair)}[X: {d(m.I)}](xs: [X]) -> int {{\n\tvar n = 0\n\tfor x in xs {{ n += {d(m.sz)}(x) }}\n\treturn n\n}}')
        # what uses all of that
        body = []
        for k in range(r.randint(3, 9) + 10 * m.main):
            o, q = pick(), pick()
            R = lambda n, o=o: ref(m, o, n)
            Q = lambda n, q=q: ref(m, q, n)
            x = r.randint(0, 9)
            c = r.randrange(15)
            v = f'v{k}'
            body.append([
                lambda: f'print({R(o.f)}({x}), {R(o.G)}, {R(o.K)}, {R(o.L)}[0])',
                lambda: f'let {v} = {R(o.mk)}({x})\n\tprint({R(o.show)}({v}))',
                lambda: f'print({R(o.g)}({x}), {R(o.g)}({Q(q.K)}))',
                lambda: f'print({R(o.w)}({Q(q.mk)}({x}), {x}).p.x, {R(o.w)}("t", 2).k)',
                lambda: f'if let v = {R(o.fail)}({x}) {{\n\t\tprint(v)\n\t}} else e {{\n\t\tprint(e, e=={R(o.Er)}.{o.es[0]})\n\t}}',
                lambda: f'print({R(o.kinds)}({R(o.part)}({x})))',
                lambda: f'print({R(o.hof)}({Q(q.f)}, {x}), {R(o.hof)}(z => z+{Q(q.G)}, {x}))',
                lambda: f'print({R(o.pair)}([{Q(q.mk)}({x}), {Q(q.mk)}(1)]))' if o.i in q.__dict__.get('impl', ()) else f'{R(o.G)} += {x}',
                lambda: f'let {v}: [{R(o.I)}] = [{Q(q.mk)}({x})]\n\tprint({R(o.sz)}({v}[0]))' if o.i in q.__dict__.get('impl', ()) else f'{R(o.L)}[0] = {x}',
                lambda: f'print(sum(map([1, 2], {R(o.f)})))\n\tprint(sum(map([{x}, 2], {R(o.mk)}), s => s.x))',
                lambda: f'let {v}: {{str: {R(o.S)}}} = {{"k": {R(o.mk)}({x})}}\n\tprint({v}["k"].x)',
                lambda: f'let {v} = {R(o.P)} {{ p: {Q(q.P)} {{ p: {Q(q.mk)}({x}), k: 1 }}, k: 2 }}\n\tprint({v}.p.p.x)',
                lambda: f'let {v} = {R(o.E)}.{o.vs[0]}' + {'': '', 'int': '(7)', 'str': '("u")'}[o.vk[0]] + f'\n\tprint({R(o.kinds)}({v}))',
                lambda: f'let {v} = {R(o.fail)}({x}) ?? {Q(q.K)}\n\tprint({v})',
                lambda: f'let {v}: ({R(o.S)}?) = none\n\tprint({v}==none, {R(o.Er)}.{o.es[0]}=={R(o.Er)}.{o.es[1]})'.replace('(' + R(o.S) + '?)', R(o.S) + '?'),
            ][c]())
        A(f'fn {"use_all" if many else f"m{m.i}q_use_all"}() {{\n\t' + '\n\t'.join(body) + '\n}')
        head = ''
        if many:
            us = []
            for i, a in m.alias.items():
                us.append(f'use {mods[i].path}' + ('' if a == mods[i].path.split('/')[-1] else f' as {a}'))
            random.Random(r0 + m.i).shuffle(us)
            head = '\n'.join(us) + '\n\n'
        tail = ''
        if m.main:
            tail = '\n\nfn main() {\n' + ''.join('\t' + ref(m, o, 'use_all') + '()\n' for o in mods for _ in (1,)) + '}\n'
        out.append((m.path + '.fdg', head + '\n\n'.join(t) + tail + '\n'))
    return out


env = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}


def run(cmd, d):
    try:
        p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors='replace', timeout=60, env=env)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 'slow', '', ''


def norm(s):
    return re.sub(r'\bm\d+q_', '', s)


count = {}
for seed in range(A, B):
    d = f'mf{seed}'
    shutil.rmtree(d, ignore_errors=True)
    r, mods = make(seed)
    for m in mods:
        m.impl = set()
    many = render(seed, mods, True)
    for m in mods:
        m.impl = set()
    one = render(seed, mods, False)
    for n, t in many:
        p = f'{d}/many/{n}'
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w').write(t)
    os.makedirs(f'{d}/one')
    # globals are set in the order of the files; here no value depends on another file
    open(f'{d}/one/main.fdg', 'w').write('\n'.join(t for _, t in one))
    w = run([F, 'run', 'main.fdg'], d + '/one')
    res = 'ok'
    if w[0] != 0:
        res = 'one file fails'
    ways = {'run': [F, 'run', 'main.fdg'], 'interp': [F, 'run', '--interpret', 'main.fdg']}
    if os.environ.get('RELEASE'):
        ways['release'] = ['sh', '-c', f'{F} build --release main.fdg -o prog.out > log 2>&1 && ./prog.out || cat log']
    for k, c in ways.items():
        g = run(c, d + '/many')
        if w[0] != 0 and g[0] == 0:
            res = 'only many files work'
        elif w[0] == 0 and (g[0] != 0 or norm(g[1]) != norm(w[1])):
            res = f'WRONG {k}'
            print(seed, res, (g[1] + g[2])[:500] if g[0] else '')
            break
    count[res] = count.get(res, 0) + 1
    if res == 'one file fails' and count[res] < 4 or res == 'only many files work':
        print(seed, res, (w[1] + w[2])[:400])
    if res == 'ok' and not os.environ.get('SHOW'):
        shutil.rmtree(d)
print(count)
