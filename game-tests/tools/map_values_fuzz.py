#!/usr/bin/env python3
"""Maps whose values are value structs, vectors, options, enums or u128 that go into older data in many ways, with other
names for them, functions and branches and `delete`: map_values_fuzz.py FLEDGE SEED COUNT. The interpreter against release C under ASan."""
import os, random, subprocess, sys, tempfile
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
T = {'V': ('V {{ x: {0}, y: {0}+1 }}', '{0}.x*3+{0}.y'), 'W': ('W {{ v: V {{ x: {0}, y: 2 }}, f: 0.5, b: {0}%2==0 }}', '{0}.v.x+({0}.b ? 1 : 2)'),
     'u128': ('u128({0})*u128(1000000000000)', 'int({0}%u128(1000))'), 'V?': ('({0})%3==0 ? none : V {{ x: {0}, y: 1 }}', 'opt({0})'),
     'E': ('({0})%3==0 ? Rest : At(V {{ x: {0}, y: 5 }})', 'en({0})'), 'P': ('P {{ n: {0}, s: $"p{{{0}}}" }}', '{0}.n+len({0}.s)'), 'str': ('$"t{{{0}}}"', 'len({0})'), 'int': ('{0}', '{0}')}
HEAD = '''value struct V {
	x: int
	y: int
}

value struct W {
	v: V
	f: f64
	b: bool
}

struct P {
	n: int
	s: str
}

enum E { Rest, At(V) }

fn opt(o: V?) -> int {
	if let x = o { return x.x+x.y }
	return 7
}

fn en(e: E) -> int {
	match e {
		Rest => { return 3 }
		At(v) => { return v.x+v.y }
	}
}

'''
def prog(r):
    dels = r.random() < .5
    ts = r.sample(list(T), 3); ks = [r.choice(['int', 'str']) for _ in ts]
    key = lambda i, e: f'$"k{{{e}}}"' if ks[i] == 'str' else f'({e})'
    mt = [f'{{{k}: {t}}}' for k, t in zip(ks, ts)]
    s = HEAD
    # a value that is a choice has to stand in a function: inside of a literal it is not allowed
    for i, t in enumerate(ts):
        s += f'fn val{i}(k: int) -> {t} {{\n\treturn {T[t][0].format("k")}\n}}\n\n'
        s += f'fn sum{i}(m: {mt[i]}) -> int {{\n\tvar s = len(m)\n\tfor k in keys(m) {{\n\t\tlet v = m[k]\n\t\ts = (s*31+{T[t][1].format("v")})%10007\n\t}}\n\treturn s\n}}\n\n'
        s += f'struct B{i} {{\n\tm: {mt[i]}\n\tname: str\n}}\n\n'
    s += 'struct G {\n'+''.join(f'\tm{i}: {mt[i]}\n\to{i}: {mt[i]}\n\ta{i}: [{mt[i]}]\n\tb{i}: B{i}\n\td{i}: {{int: {mt[i]}}}\n\tq{i}: {mt[i]}?\n\tz{i}: {mt[i]}\n' for i in range(3))+'}\n\n'
    def val(i, e):
        t = ts[i]
        return T[t][0].format(e) if t in ('V', 'W', 'P', 'str', 'int', 'u128') and r.random() < .7 else f'val{i}({e})'
    def lit(i, e): return '{'+', '.join(f'{key(i, f"{e}+{j}" if r.random() < .8 else str(j))}: {val(i, f"{e}+{j}")}' for j in range(r.choice([1, 2, 2, 3, 9])))+'}'
    c = [0]
    def new(): c[0] += 1; return f'x{c[0]}'
    def src(i, e, fns):
        return r.choice([lit(i, e)]*4+[f'make{i}({e})', f'g.m{i}', f'copy(g.o{i})', f'g.a{i}[({e})%2]'] if fns else [lit(i, e)]*4+[f'copy(g.m{i})'])
    def dst(i, e): return r.choice([f'g.m{i}', f'g.m{i}', f'g.o{i}', f'g.a{i}[({e})%2]', f'g.b{i}.m', f'g.d{i}[({e})%4]', f'g.q{i}'])
    def body(d, depth, fns):
        out = ''; tab = '\t'*d
        for _ in range(r.randint(1, 4)):
            i = r.randrange(3); e = r.choice(['i', 'i+1', 'i*2', '3']); k = r.randrange(14+3*dels); x = new()
            if k < 4: out += f'{tab}{dst(i, e)} = {src(i, e, fns)}\n'
            elif k == 4: out += f'{tab}let {x} = {src(i, e, fns)}\n{tab}{dst(i, e)} = {x}\n'
            elif k == 5: out += f'{tab}let {x} = {lit(i, e)}\n{tab}{dst(i, e)} = {x}\n{tab}t += sum{i}({x})\n'
            elif k == 6: out += f'{tab}let {x} = {lit(i, e)}\n{tab}{dst(i, e)} = {x}\n{tab}{x}[{key(i, e)}] = {val(i, e)}\n'
            elif k == 7: out += f'{tab}g.b{i} = B{i} {{ m: {src(i, e, fns)}, name: $"b{{i}}" }}\n'
            elif k == 8: out += f'{tab}push(g.a{i}, {src(i, e, fns)})\n{tab}if len(g.a{i})>5 {{ remove(g.a{i}, {r.randint(0, 2)}) }}\n'
            elif k == 9 and depth: out += f'{tab}if ({e})%{r.randint(2, 4)}==0 {{\n{body(d+1, depth-1, fns)}{tab}}}\n'
            elif k == 10 and depth: out += f'{tab}for j{x} in 0..{r.randint(1, 3)} {{\n{body(d+1, depth-1, fns)}{tab}}}\n'
            elif k == 11 and fns: out += f'{tab}t += step{r.randrange(2)}(g, {e})\n'
            elif k == 12: out += f'{tab}let {x} = g.o{i}\n{tab}g.o{i} = {lit(i, e)}\n{tab}t += sum{i}({x})\n'
            elif k == 13: out += f'{tab}t = (t+sum{i}(g.m{i})+len($"a{{i}}"))%100003\n'
            elif k == 14: out += f'{tab}let {x} = g.z{i}\n{tab}g.z{i} = {r.choice([lit(i, e), f"make{i}({e})"]) if fns else lit(i, e)}\n{tab}t += sum{i}({x})\n{tab}delete {x}\n'
            elif k == 15: out += f'{tab}let {x} = {lit(i, e)}\n{tab}t += sum{i}({x})\n{tab}delete {x}\n'
            elif k == 16: out += f'{tab}delete g.z{i}\n{tab}g.z{i} = {lit(i, e)}\n{tab}g.z{i}[{key(i, "77")}] = {val(i, e)}\n'
        return out or f'{tab}t += 1\n'
    for i in range(3): s += f'fn make{i}(i: int) -> {mt[i]} {{\n\treturn {lit(i, "i")}\n}}\n\n' if r.random() < .5 else f'fn make{i}(i: int) -> {mt[i]} {{\n\tlet m: {mt[i]} = {{}}\n\tfor j in 0..i%4 {{ m[{key(i, "j")}] = val{i}(i+j) }}\n\treturn m\n}}\n\n'
    for k in range(2): s += f'fn step{k}(g: G, i: int) -> int {{\n\tvar t = 0\n{body(1, 1, 0)}\treturn t%1000\n}}\n\n'
    s += 'fn main() {\n\tlet g = G { '+', '.join(f'm{i}: {{}}, o{i}: {{}}, a{i}: [{{}}, {{}}, {{}}], b{i}: B{i} {{ m: {{}}, name: "" }}, d{i}: {{}}, q{i}: none, z{i}: {{}}' for i in range(3))+' }\n\tvar t = 0\n'
    for _ in range(r.randint(1, 2)): s += f'\tfor i in 0..{r.choice([3, 30, 200])} {{\n{body(2, 2, 1)}\t\tt %= 100003\n\t}}\n'
    for i in range(3): s += f'\tprint(sum{i}(g.m{i}), sum{i}(g.o{i}), sum{i}(g.b{i}.m), g.b{i}.name, len(g.a{i}))\n\tfor m in g.a{i} {{ print(sum{i}(m)) }}\n\tfor k in keys(g.d{i}) {{ print(k, sum{i}(g.d{i}[k])) }}\n\tprint(sum{i}(g.z{i}))\n\tif let m = g.q{i} {{ print(sum{i}(m)) }}\n'
    return s+'\tprint(t)\n}\n'
d = tempfile.mkdtemp(); st = {'ok': 0, 'refused': 0, 'bad': 0}
for k in range(seed, seed+n):
    f = f'{d}/m{k}.fdg'; open(f, 'w').write(prog(random.Random(k)))
    a = subprocess.run([fl, 'run', '--interpret', f], capture_output=True, text=True)
    if a.returncode:
        st['refused'] += 1
        if st['refused'] < 4: print(k, f, a.stdout[-400:])
        continue
    b = subprocess.run([fl, 'build', '--release', f, '-o', f'{d}/p', '--emit-c', f'{d}/p.c'], capture_output=True, text=True)
    c = subprocess.run(['clang', '-g', '-O1', '-w', '-fwrapv', '-fsanitize=address,undefined', '-fno-sanitize=alignment', f'{d}/p.c', '-o', f'{d}/a', '-lm', '-lpthread', '-ldl'], capture_output=True, text=True) if not b.returncode else b
    x = subprocess.run([f'{d}/a'], capture_output=True, text=True, env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'}) if not c.returncode else c
    y = subprocess.run([f'{d}/p'], capture_output=True, text=True) if not b.returncode else b
    if x.stdout != a.stdout or y.stdout != a.stdout or x.returncode: st['bad'] += 1; print(k, f, (x.stderr or x.stdout)[:500])
    else: st['ok'] += 1; os.remove(f)
print(st)
