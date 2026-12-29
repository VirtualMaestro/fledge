#!/usr/bin/env python3
"""numbers_matrix.py FLEDGE [--release]: expressions of number literals in every place that wants an f32, long, u64, i128, u128, u8, i16.. or f16:
what one place takes, all should take, with the same value. Prints for each type the expressions that some places refuse."""
import collections, os, re, subprocess, sys, tempfile, concurrent.futures as cf
fl = os.path.abspath(sys.argv[1]); REL = '--release' in sys.argv
FL = ['1.5', '-1.5', '(1.5)', '1.0+0.5', '2.0*1.5', '-(1.5)', 'yes() ? 1.5 : 2.0', 'yes() ? -1.5 : 2.0', 'max(1.5, 0.5)', 'min(2.0, 1.0)+1.0', 'abs(-1.5)', 'sqrt(4.0)', 'floor(2.5)', 'none_f()??1.5', 'yes() ? yes() ? 1.5 : 1.0 : 2.0', '1e2', '3.0/2.0', '0.1', '0.1+0.2', '[1.5, 2.0][0]', 'n>2 ? 0.0 : 1.0']
IN = ['5', '(5)', '5+2', '3*4', '1<<5', '7%4', '9/2', 'yes() ? 5 : 6', 'max(5, 2)', 'min(5, 2)+1', 'abs(-5)', 'none_i()??5', 'yes() ? yes() ? 5 : 6 : 7', '0x1F', "'a'", '6&3', '6|1', '6^3', 'n', 'n+1', 'n*2', 'yes() ? n : 5', 'max(n, 2)', 'n>2 ? n : 0', 'len("abc")', '[5, 6][0]', 'n<<2', 'n%2', 'LIMIT', 'LIMIT+1', 'sum([1, 2])']
NEG = ['-5', '-(5)', '2-5', '-n', 'yes() ? -5 : 6', '~5', '-5/2', '-5%3', '-5>>1']
BIG = {'long': ['3000000000', '100000*100000', 'n*1000000000', '1<<40', 'yes() ? 3000000000 : 1', '-3000000000', '2147483647+1', 'max(n, 3000000000)'], 'u64': ['3000000000', '18446744073709551615', '100000*100000', '1<<40', 'yes() ? 18446744073709551615 : 1', '9223372036854775808'], 'i128': ['3000000000', '100000*100000', '170141183460469231731687303715884105727', '1<<100', 'yes() ? 9223372036854775808 : 1', '9223372036854775807+1'], 'u128': ['3000000000', '340282366920938463463374607431768211455', '1<<100']}
TY = {'f32': FL, 'f64': FL, 'long': IN+NEG+BIG['long'], 'u64': IN+BIG['u64'], 'i128': IN+NEG+BIG['i128'], 'u128': IN+BIG['u128'], 'int': IN+NEG}
SMALL = {'u8': IN, 'i16': IN+NEG, 'u32': IN+['3000000000'], 'i8': IN+NEG, 'u16': IN}
PL = {'let': 'let r: TY = X\nprint(r)', 'argument': 'print(f(X))', 'second argument': 'print(g(k0, X))', 'field': 'print(S { v: X }.v)', 'value field': 'print(V { v: X }.v)', 'field store': 'let r = S { v: k0 }\nr.v = X\nprint(r.v)', 'assignment': 'var r = k0\nr = X\nprint(r)', 'item': 'let r: [TY] = [k0, X]\nprint(r[1])',
 'item beside': 'let r = [k0, X]\nprint(r[1])', 'item before': 'let r = [X, k0]\nprint(r[0])', 'item store': 'let r = [k0]\nr[0] = X\nprint(r[0])', 'push': 'let r = [k0]\npush(r, X)\nprint(r[1])', 'map value': 'let r: {str: TY} = {"a": X}\nprint(r["a"])', 'map store': 'let r = {"a": k0}\nr["b"] = X\nprint(r["b"])', 'return': 'print(back(n))', 'body': 'print(body(n))',
 'array': 'let r: [TY] = array(2, X)\nprint(r[1])', 'option': 'let r: TY? = X\nprint(r??k0)', 'variant': 'match Num(X) { Num(q) => print(q) }', 'after ??': 'let o: TY? = none\nprint(o??X)', 'other arm': 'print(!yes() ? k0 : (X))', 'first arm': 'print(yes() ? (X) : k0)', 'closure': 'let c: fn() -> TY = () => X\nprint(c())', 'option argument': 'print(h(X)??k0)', 'array argument': 'print(first([X]))',
 'beside in max': 'print(max(k0, X)==(X) || max(k0, X)==k0)', 'plus': 'print(k0-k0+(X))', 'plus after': 'print((X)+k0-k0)', '+=': 'var r = k0-k0\nr += X\nprint(r)', 'compare': 'let r: TY = X\nprint(r==(X))', 'compare after': 'let r: TY = X\nprint((X)==r)', 'default of get': 'print(get({"a": k0}, "q", X))', 'generic': 'print(id[TY](X))', 'result': 'print(res(n)??k0)', 'match arm': 'let r: TY = match n { 3 => X, _ => k0 }\nprint(r)', 'const': 'print(C)', 'struct of arrays': 'let r = A { v: [X], m: {"q": X} }\nprint(r.v[0], r.m["q"])', 'nested': 'let r: [[TY]] = [[k0], [X]]\nprint(r[1][0])', 'global': 'print(glob)', 'conversion': 'print(TY(X))', 'loop': 'for q in [k0, X] { if q!=k0 { print(q) } }'}
SP = {'item': 'let r: [TY] = [1, X]\nprint(r[1])', 'item store': 'let r: [TY] = [1]\nr[0] = X\nprint(r[0])', 'push': 'let r: [TY] = [1]\npush(r, X)\nprint(r[1])', 'field': 'print(S { v: X }.v)', 'value field': 'print(V { v: X }.v)', 'field store': 'let r = S { v: 1 }\nr.v = X\nprint(r.v)', 'array': 'let r: [TY] = array(2, X)\nprint(r[1])', 'map value': 'let r: {str: TY} = {"a": X}\nprint(r["a"])', 'map store': 'let r: {str: TY} = {}\nr["b"] = X\nprint(r["b"])', 'variant': 'match Num(X) { Num(q) => print(q) }', 'nested': 'let r: [[TY]] = [[1], [X]]\nprint(r[1][0])', 'array argument': 'print(first([X]))', 'struct of arrays': 'let r = A { v: [X], m: {"q": X} }\nprint(r.v[0], r.m["q"])', 'field +=': 'let r = S { v: 0 }\nr.v += X\nprint(r.v)'}
def prog(ty, x, pl, tpl, small):
    k0 = '0.25' if ty[0] == 'f' else '2'
    h = f'const LIMIT = 7\n\n'+(f'const C: {ty} = {x}\n\n' if pl == 'const' else '')+(f'var glob: {ty} = {x}\n\n' if pl == 'global' else '')
    h += f'struct S {{\n\tv: {ty}\n}}\n\nvalue struct V {{\n\tv: {ty}\n}}\n\nstruct A {{\n\tv: [{ty}]\n\tm: {{str: {ty}}}\n}}\n\nenum N {{ Num({ty}) }}\n\nfn yes() -> bool = len("a")==1\n\nfn none_f() -> {ty if ty[0] == "f" else "f64"}? = none\n\nfn none_i() -> {"int" if ty[0] == "f" or small else ty}? = none\n\nfn first(a: [{ty}]) -> {"long" if ty == "u32" else "int" if small else ty} = a[0]\n\n'
    if not small:
        h += f'fn f(x: {ty}) -> {ty} = x\n\nfn g(a: {ty}, b: {ty}) -> {ty} = b\n\nfn h(x: {ty}?) -> {ty}? = x\n\nfn id[T](x: T) -> T = x\n\n'
        if pl == 'return': h += f'fn back(n: int) -> {ty} {{\n\treturn {x}\n}}\n\n'
        if pl == 'body': h += f'fn body(n: int) -> {ty} = {x}\n\n'
        if pl == 'result': h += f'fn res(n: int) -> {ty}! {{\n\tif n<0 {{ fail("neg") }}\n\treturn {x}\n}}\n\n'
    b = ('' if small else f'let k0: {ty} = {k0}\n')+tpl
    return h+'fn main() {\n\tlet n = 3\n'+''.join('\t'+l+'\n' for l in re.sub(r'\bX\b', lambda _: x, b.replace('TY', ty)).split('\n'))+'}\n'
def one(a):
    ty, x, pl, small = a
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg', 'w').write(prog(ty, x, pl, (SP if small else PL)[pl], small))
        if REL:
            r = subprocess.run([fl, 'build', '--release', 'x.fdg', '-o', 'x'], cwd=d, capture_output=True, text=True)
            if r.returncode == 0: r = subprocess.run(['./x'], cwd=d, capture_output=True, text=True)
        else: r = subprocess.run([fl, 'run', 'x.fdg'], cwd=d, capture_output=True, text=True)
    o = r.stdout+r.stderr; m = re.search(r'"code":"(FDG\d+)","message":"((?:[^"\\]|\\.)*)"', o)
    return a, (m[1]+' '+m[2][:110]) if m else '= '+o.strip()[:80]
J = [(t, x, p, False) for t in TY for x in TY[t] for p in PL if not (p in ('const', 'global') and re.search(r'\bn\b', x))]+[(t, x, p, True) for t in SMALL for x in SMALL[t] for p in SP]
tab = collections.defaultdict(lambda: collections.defaultdict(list))
with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as px:
    for (t, x, p, _), o in px.map(one, J): tab[t, x][o].append(p)
bad = 0; ok = {'compare', 'compare after', 'beside in max', 'struct of arrays'}
for (t, x), v in tab.items():
    vals = {k: [p for p in w if p not in ok] for k, w in v.items() if k[0] == '='}; vals = {k: w for k, w in vals.items() if w}; refused = {k: w for k, w in v.items() if k[0] != '='}
    odd = [k for k, w in v.items() if k == '= false']
    if len(vals) > 1 or (vals and refused) or odd:
        bad += 1; main_ = max(vals, key=lambda k: len(vals[k]))
        print(f'{t}: {x}   {main_} in {len(vals[main_])}'); [print('     ', k, '<-', ', '.join(w)) for k, w in {**vals, **refused, **{k: v[k] for k in odd}}.items() if k != main_]
print(len(J), 'programs', bad, 'expressions with a difference')
