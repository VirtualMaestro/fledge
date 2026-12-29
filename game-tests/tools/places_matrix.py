#!/usr/bin/env python3
"""places_matrix.py FLEDGE: every kind of expression in every place where an expression can stand. The same program with the value in
a `let` first says whether it is right and what it prints. Prints the places that refuse the expression or give something else."""
import collections, os, re, subprocess, sys, tempfile, concurrent.futures as cf
fl = os.path.abspath(sys.argv[1]); MODE = sys.argv[2:] or []
HEAD = '''use math

struct P {
	x: int
	name: str
}

struct Box[T] {
	v: T
}

value struct V {
	x: int
	f: f64
}

enum E { Nil, One(int), Two(int, str) }

const LIMIT = 7

fn id[T](x: T) -> T = x

fn two[T](a: T, b: T) -> T = b

fn yes() -> bool = len("a")==1

fn may(x: int) -> int? = x>0 ? x : none

fn res(x: int) -> int! {
	if x<0 { fail("neg") }
	return x
}

fn names() -> [str] = ["a", "b", "c"]

'''
# type: (how it is printed, expressions)
F = {
 'int': ('X', ['5', '-5', '0x1F', "len(xs)", 'xs[1]', 'n+1', 'n*2-1', '(n+1)*2', '~n', '-n', 'n<<2', 'n>>1', 'n&3', 'n|8', 'p.x', 'v.x', 'm["a"]', 'may(3)??0', 'may(0)??n', 'yes() ? 1 : 2', 'n>2 ? n : -n', 'n==3 ? may(1)??2 : 4', 'id(n)', 'int(2.5)', 'xs[n-2]', 'len("a b")', 'min(n, 2)', 'LIMIT', 'get(m, "zz", 9)', 'res(4)??1', "may(3)??may(4)??5", 'sum(xs[1..])', 'sum(map(xs, x => x*2))', 'len(names()[0])', 'P { x: 4, name: "q" }.x', 'Box { v: 6 }.v', '[7, 8][1]', '{"k": 3}["k"]', 'fs[0](2)', 'bx.v.x', 'index(xs, 2)']),
 'bool': ('X', ['true', '!yes()', 'n>2', 'n==3&&yes()', 'n<2||yes()', '!(n>2)', 'yes() ? false : true', '2 in xs', '"a" in m', 'has(m, "a")', 'n>2==true', 'any(xs, x => x>2)', '"a"<"b"', 'may(3)==none', 'p.name=="pq"', 'starts_with(p.name, "p")', '!yes()||n<5']),
 'f64': ('X', ['1.5', '-1.5', 'v.f', 'v.f*2.0', '1.0/4.0', 'f64(n)', 'math.sqrt(4.0)', 'sqrt(2.0)', 'math.PI', 'yes() ? 1.0 : 2.0', '1e-3', 'max(v.f, 0.25)', 'floor(2.75)', 'math.sin(0.5)+1.0']),
 'str': ('X', ['"t"', '"a\\"b"', '$"n{n}"', '$"{n} {p.name}!"', '"a"+"b"', 'p.name', 'str(n)', 'names()[1]', 'names()[n-1]', 'upper(p.name)', 'p.name[0..1]', 'yes() ? "y" : "z"', 'yes() ? $"q{n}" : "z"', 'join(names(), ",")', 'id("i")', '$"{yes() ? 1 : 2}"', '$"{m["a"]}"', '"""raw"""', 'n>2 ? str(n) : p.name', "'c'"]),
 '[int]': ('len(X), X[0]', ['[1, 2]', 'xs', '[n]', 'xs[1..]', 'xs[..2]', 'map(xs, x => x+1)', 'filter(xs, x => x>1)', 'range(1, 4)', 'array(3, 9)', 'copy(xs)', 'yes() ? xs : [4]', 'yes() ? [1] : [2, 3]', 'xs+[4]', 'id(xs)', '[[1], [2]][0]', 'reverse(xs)', 'sorted(xs)']),
 '{str: int}': ('len(X), get(X, "a", 0)', ['{"a": 1}', 'm', '{"a": n, "b": 2}', 'copy(m)', 'yes() ? m : {"b": 1}', 'yes() ? {"a": 4} : m', 'id(m)', '{str(n): 1}', '{p.name: n+1}']),
 'P': ('X.x, X.name', ['p', 'P { x: 1, name: "a" }', 'ps[0]', 'yes() ? p : P { x: 9, name: "z" }', 'yes() ? P { x: 9, name: "z" } : p', 'id(p)', 'copy(p)', 'P { x: n, name: $"n{n}" }', 'bx.v', '[p][0]', 'Box { v: p }.v']),
 'V': ('X.x, X.f', ['v', 'V { x: 1, f: 0.5 }', 'yes() ? v : V { x: 2, f: 1.0 }', 'id(v)', '[v, v][1]']),
 'E': ('match X { Nil => 0, One(a) => a, Two(a, b) => a+len(b) }', ['Nil', 'One(3)', 'Two(n, "ab")', 'yes() ? One(1) : Nil', 'id(One(4))', '[Nil, One(2)][1]', 'e']),
 'int?': ('X??-1', ['may(3)', 'none', 'yes() ? may(2) : none', 'yes() ? none : may(2)', 'find(xs, x => x>1)', 'may(may(3)??1)', 'opt']),
 'fn(int) -> int': ('X(4)', ['x => x+1', 'x => { return x*2 }', '(x: int) => x+3', 'g', 'fs[0]', 'yes() ? g : fs[0]', 'x => yes() ? x : -x', 'x => x>2 ? x : n']),
}
NUM = ('int', 'f64')
# place: (types, template with X; the value alone goes to `show`)
P = {
 'argument': (None, 'let r = id(X)\nshow(r)'), 'second argument': (None, 'let r = two(k0, X)\nshow(r)'), 'item': (None, 'let r = [k0, X]\nshow(r[1])'), 'first item': (None, 'let r = [X, k0]\nshow(r[0])'),
 'last item, comma': (None, 'let r = [\n\tk0,\n\tX,\n]\nshow(r[1])'), 'map value': (None, 'let r = {"q": X}\nshow(r["q"])'), 'map value of two': (None, 'let r = {"q": X, "w": k0}\nshow(r["q"])'),
 'map value on lines': (None, 'let r = {\n\t"q": X,\n\t"w": k0,\n}\nshow(r["q"])'),
 'field': (None, 'let r = Box { v: X }\nshow(r.v)'), 'field on lines': (None, 'let r = Box {\n\tv: X,\n}\nshow(r.v)'), 'yes arm': (None, 'let r = yes() ? X : k0\nshow(r)'), 'no arm': (None, 'let r = !yes() ? k0 : X\nshow(r)'),
 'yes arm in ( )': (None, 'let r = id(yes() ? X : k0)\nshow(r)'), 'no arm in ( )': (None, 'let r = id(!yes() ? k0 : X)\nshow(r)'), 'yes arm in item': (None, 'let r = [yes() ? X : k0]\nshow(r[0])'), 'arm in map': (None, 'let r = {"q": yes() ? X : k0}\nshow(r["q"])'),
 'arm in field': (None, 'let r = Box { v: yes() ? X : k0 }\nshow(r.v)'), 'arm in arm': (None, 'let r = yes() ? !yes() ? k0 : X : k0\nshow(r)'), 'in ( )': (None, 'let r = (X)\nshow(r)'), 'let of a type': (None, 'let r: TY = X\nshow(r)'), 'assignment': (None, 'var r = k0\nr = X\nshow(r)'),
 'item store': (None, 'let r = [k0]\nr[0] = X\nshow(r[0])'), 'map store': (None, 'let r = {"q": k0}\nr["w"] = X\nshow(r["w"])'), 'field store': (None, 'let r = Box { v: k0 }\nr.v = X\nshow(r.v)'), 'push': (None, 'let r = [k0]\npush(r, X)\nshow(r[1])'),
 'match arm': (None, 'let r = match n { 3 => X, _ => k0 }\nshow(r)'), 'match arm on lines': (None, 'let r = match n {\n\t3 => X\n\t_ => k0\n}\nshow(r)'), 'last match arm': (None, 'let r = match n { 1 => k0, _ => X }\nshow(r)'),
 'after ??': (None, 'let o: Box[TY]? = none\nlet r = (o??Box { v: X }).v\nshow(r)'), 'return': (None, 'show(FN)'), 'expression body': (None, 'show(FE)'), 'closure body': (None, 'let r = [1].map(z => X)' if False else 'let r = map([1], z => X)\nshow(r[0])'),
 'closure return': (None, 'let r = map([1], z => { return X })\nshow(r[0])'), 'default': (('int', 'str', 'f64', 'bool'), 'let r = get({"a": k0}, "zz", X)\nshow(r)'),
 'if': (('bool',), 'if X { print(1) } else { print(2) }'), 'if &&': (('bool',), 'if X&&yes() { print(1) } else { print(2) }'), 'while': (('bool',), 'var c = 0\nwhile X {\n\tc += 1\n\tif c>2 { break }\n}\nprint(c)'), 'if in ( )': (('bool',), 'if (X) { print(1) } else { print(2) }'),
 'not': (('bool',), 'print(!(X))'), 'condition': (('bool',), 'print((X) ? 1 : 2)'), 'bare condition': (('bool',), 'print(X ? 1 : 2)'), 'assert': (('bool',), 'assert (X)||yes()\nprint(1)'), 'compare': (('bool', 'int', 'str', 'f64'), 'print(k0==X, X==k0)'),
 'index': (('int',), 'print(big[abs(X)%8])'), 'slice end': (('int',), 'print(len(big[0..abs(X)%8]))'), 'slice start': (('int',), 'print(len(big[abs(X)%8..]))'), 'for range': (('int',), 'var c = 0\nfor i in 0..X { c += i }\nprint(c)'), 'range start': (('int',), 'var c = 0\nfor i in X..40 { c += i }\nprint(c)'),
 'match on': (('int', 'str', 'bool'), 'let r = match X { k0 => 1, _ => 2 }\nprint(r)' if False else 'match X {\n\tK => print(1)\n\t_ => print(2)\n}'), 'operand': (NUM, 'print(k0+X, X-k0, k0*X)'), 'left of <': (NUM, 'print(X<k0, k0>=X)'), '+=': (NUM+('str',), 'var r = k0\nr += X\nshow(r)'),
 'interpolation': (('int', 'f64', 'str', 'bool'), 'print($"<{X}>")'), 'interpolation of two': (('int', 'f64', 'str', 'bool'), 'print($"{X}{k0} {X}")'), 'for in': (('[int]', '{str: int}'), 'for q in FORIN { print(q) }'), 'map key': (('int', 'str'), 'let r = {X: 1}\nprint(len(r), keys(r)[0])'), 'key': (('int', 'str'), 'let r = {k0: 1}\nr[X] = 2\nprint(len(r))'),
 'print': (('int', 'f64', 'str', 'bool'), 'print(X)'), 'print second': (('int', 'f64', 'str', 'bool'), 'print(1, X, 2)'), 'if let': (('int?',), 'if let q = X { print(q) } else { print("no") }'), 'while let': (('int?',), 'var c = 0\nwhile let q = X {\n\tc += q\n\tif c>9 { break }\n}\nprint(c)'), '??': (('int?',), 'print(X??n)'), '== none': (('int?',), 'print((X)==none, (X)!=none)'),
 'called': (('fn(int) -> int',), 'print((X)(3))'), 'callback': (('fn(int) -> int',), 'print(map(xs, X)[0])'), 'field of ( )': (('P', 'V'), 'print((X).x)'), 'field of it': (('P', 'V'), 'print(X.x)'), 'index of ( )': (('[int]',), 'print((X)[0])'), 'len': (('[int]', '{str: int}', 'str'), 'print(len(X))'), 'two in one': (None, 'let r = [Box { v: X }, Box { v: X }]\nshow(r[1].v)'),
 'send': (None, 'let ch = chan[TY](1)\nsend(ch, X)\nif let r = recv(ch) { show(r) }'), 'variant': (None, 'let o: TY? = X\nif let r = o { show(r) } else { print("no") }'),
}
K0 = {'int': '11', 'bool': 'false', 'f64': '0.5', 'str': '"k"', '[int]': '[9, 9]', '{str: int}': '{"a": 7}', 'P': 'P { x: 0, name: "k" }', 'V': 'V { x: 0, f: 0.0 }', 'E': 'Two(1, "c")', 'int?': 'may(5)', 'fn(int) -> int': 'g'}
CTX = ['let n = 3', 'let xs = [1, 2, 3]', 'let big = range(0, 9)', 'let m = {"a": 1, "b": 2}', 'let p = P { x: 2, name: "pq" }', 'let ps = [p]', 'let v = V { x: 5, f: 2.5 }', 'let e = Two(2, "x")', 'let bx = Box { v: p }', 'let opt = may(8)', 'let g: fn(int) -> int = x => x*10', 'let fs: [fn(int) -> int] = [x => x-1]']
def prog(ty, x, tpl, inline):
    if x in ('x => { return x*2 }',) and False: pass
    show = lambda a: ('print(' + F[ty][0].replace('X', f'{a}') + ')') if ty != 'E' else f'print(num({a}))'
    top = HEAD+'fn num(e: E) -> int {\n\tmatch e {\n\t\tNil => return 0\n\t\tOne(a) => return a\n\t\tTwo(a, b) => return a+len(b)\n\t}\n}\n\n'
    lines = list(CTX); k0 = f'let k0: {ty} = {K0[ty]}'; ctx = '\n'.join('\t'+l for l in CTX+[k0])
    y = x if inline else 't_'; pre = [] if inline else [f'let t_: {ty} = {x}']
    b = tpl
    if 'FN' in b or 'FE' in b:
        a = 'n: int, xs: [int], m: {str: int}, p: P, ps: [P], v: V, e: E, bx: Box[P], opt: int?, g: fn(int) -> int, fs: [fn(int) -> int]'; c = 'part(n, xs, m, p, ps, v, e, bx, opt, g, fs)'
        if 'FN' in b: top += f'fn part({a}) -> {ty} {{\n'+''.join(f'\t{q}\n' for q in pre)+f'\treturn {y}\n}}\n\n'
        else: top += f'fn part({a}) -> {ty} = {x}\n\n' if inline else f'fn part({a}) -> {ty} {{\n\t{pre[0]}\n\treturn t_\n}}\n\n'
        b = f'let r = {c}\nshow(r)'; pre = []
    b = b.replace('FORIN', f'sorted(keys({y}))' if ty[0] == '{' else y)
    b = re.sub(r'\bX\b', lambda _: y, b); b = b.replace('TY', ty).replace('K =>', f'{K0[ty]} =>')
    b = re.sub(r'show\((.*?)\)(?= \}|$)', lambda q: show(q[1]), b, flags=re.M)
    return top+'fn main() {\n'+ctx+'\n'+''.join('\t'+l+'\n' for l in pre+b.split('\n'))+'}\n'
def run(src, d, name):
    open(f'{d}/{name}.fdg', 'w').write(src); r = subprocess.run([fl, 'run', *MODE, f'{name}.fdg'], cwd=d, capture_output=True, text=True, timeout=60); return r.stdout+r.stderr
def one(a):
    ty, x, pl = a
    with tempfile.TemporaryDirectory() as d:
        w = run(prog(ty, x, P[pl][1], False), d, 'w'); g = run(prog(ty, x, P[pl][1], True), d, 'g')
    er = lambda o: re.search(r'"code":"(FDG\d+)","message":"((?:[^"\\]|\\.)*)"', o)
    if er(w): return a, 'both' if er(g) else 'only let', er(w)[0][:200]
    return a, 'same' if g == w else 'DIFFERS', (er(g)[2] if er(g) else g[:100]+' / '+w[:100])
if __name__ == '__main__':
    J = [(t, x, p) for p, (ts, _) in P.items() for t in F if ts is None or t in ts for x in F[t][1]]; n = collections.Counter(); by = collections.defaultdict(list)
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as px:
        for (t, x, p), s, m in px.map(one, J):
            n[s] += 1
            if s != 'same': by[(s, re.sub(r'`[^`]*`', '`X`', m)[:130])].append((p, x))
    for (s, m), v in sorted(by.items(), key=lambda q: (q[0][0], -len(q[1]))): print(f'{s} {len(v)}: {m}\n      '+' | '.join(f'{p}: {x}' for p, x in v[:7]))
    print(dict(n))
