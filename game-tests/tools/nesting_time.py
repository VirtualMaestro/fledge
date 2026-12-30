#!/usr/bin/env python3
"""nesting_time.py COMPILER [DEPTHS]: how long check, run and build --release take when one form stands in itself N times deep. Prints
the forms whose time more than doubles for a few levels more: work that is done again on each level."""
import os, subprocess, sys, tempfile, time
C = os.path.abspath(sys.argv[1])
D = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [6, 10, 14, 18]
PRE = '''struct P {
	x: int
	next: P?
	all: [P]
}

value struct V {
	a: int
	b: int
}

enum E {
	A(int)
	B(P)
	N
}

fn id[T](x: T) -> T = x

fn ap[T, R](x: T, f: fn(T) -> R) -> R = f(x)

fn may(x: int) -> int! {
	if x>1000000 { fail("large") }
	return x
}

fn two(a: int, b: int) -> int = a+b

fn main() {
	let xs = [6]
	let ws = ["a", "b"]
	var n = 1
'''


def nest(n, f, base):
    s = base
    for i in range(n): s = f(s, i)
    return s


EXPR = {
    'any': (lambda s, i: f'any(xs, a{i} => {s})', 'n>5'),
    'any uses all': (lambda s, i: f'any(xs, a{i} => a{i}>9 || {s})', 'n>5'),
    'sum': (lambda s, i: f'sum(xs, a{i} => a{i}+{s})', '1'),
    'map sum': (lambda s, i: f'sum(map(xs, a{i} => a{i}+{s}))', '1'),
    'filter len': (lambda s, i: f'len(filter(xs, a{i} => a{i}>{s}))', '1'),
    'range map': (lambda s, i: f'sum(map([0, 1], a{i} => a{i}+{s}))', '1'),
    'closure call': (lambda s, i: f'ap(n, a{i} => a{i}+{s})', '1'),
    'closure block': (lambda s, i: f'ap(n, a{i} => {{\nlet q{i} = {s}\nreturn a{i}+q{i}\n}})', '1'),
    'generic': (lambda s, i: f'id({s})', '1'),
    'generic array': (lambda s, i: f'len(id([{s}]))', '1'),
    'call two': (lambda s, i: f'two({s}, {i})', '1'),
    'choice': (lambda s, i: f'(n>{i} ? {s} : {i})', '1'),
    'choice cond': (lambda s, i: f'({s}>{i} ? 1 : 2)', '1'),
    'choice else': (lambda s, i: f'(n>{i} ? {i} : {s})', '1'),
    'or default': (lambda s, i: f'(may({s}) ?? {i})', '1'),
    'or default right': (lambda s, i: f'(may({i}) ?? {s})', '1'),
    'option field': (lambda s, i: f'P {{ x: {i}, next: {s}, all: [] }}', 'none'),
    'array of structs': (lambda s, i: f'P {{ x: {i}, next: none, all: [{s}] }}', 'P { x: 1, next: none, all: [] }'),
    'value struct': (lambda s, i: f'V {{ a: {s}, b: {i} }}.a', '1'),
    'array item': (lambda s, i: f'[{s}, {i}][0]', '1'),
    'array in array': (lambda s, i: f'[{s}]', '1'),
    'map literal': (lambda s, i: f'{{"k": {s}}}["k"]', '1'),
    'interpolation': (lambda s, i: f'len($"{{{s}}}")', '1'),
    'str': (lambda s, i: f'len(str({s}))', '1'),
    'text append': (lambda s, i: f'({s}+"x")', '"a"'),
    'join map': (lambda s, i: f'len(join(map(xs, a{i} => str(a{i}+{s})), ","))', '1'),
    'sum parens': (lambda s, i: f'(1+{s}*2)', 'n'),
    'and or': (lambda s, i: f'(n>{i} && (n<{i} || {s}))', 'n>5'),
    'not': (lambda s, i: f'!({s})', 'n>5'),
    'unchecked': (lambda s, i: f'unchecked(n*{s})', '1'),
    'min max': (lambda s, i: f'min({s}, max(n, {i}))', '1'),
    'slice': (lambda s, i: f'{s}[0..2]', 'xs'),
    'tuple-like fn': (lambda s, i: f'ap({s}, a{i} => a{i})', '1'),
    'vector': (lambda s, i: f'(vec3(1.0, 2.0, 3.0)*dot({s}, vec3(1.0, 0.0, 0.0)))', 'vec3(1.0, 1.0, 1.0)'),
    'sort by': (lambda s, i: f'filter({s}, a{i} => a{i}>0)', 'xs'),
    'index': (lambda s, i: f'xs[{s}%3]', '1'),
}
STMT = {
    'if': (lambda s, i: f'if n>{i} {{\n{s}\n}} else {{ n += {i} }}', 'n += 1'),
    'else': (lambda s, i: f'if n>{i} {{ n += 1 }} else {{\n{s}\n}}', 'n += 1'),
    'for': (lambda s, i: f'for a{i} in 0..1 {{\n{s}\n}}', 'n += 1'),
    'for push': (lambda s, i: f'for a{i} in 0..1 {{\nlet l{i} = [n]\npush(l{i}, a{i})\n{s}\nn += len(l{i})\n}}', 'n += 1'),
    'for text': (lambda s, i: f'for a{i} in 0..1 {{\nvar t{i} = ""\nt{i} += str(a{i})\n{s}\nn += len(t{i})\n}}', 'n += 1'),
    'for struct': (lambda s, i: f'for a{i} in 0..1 {{\nlet p{i} = P {{ x: a{i}, next: none, all: [] }}\n{s}\np{i}.next = P {{ x: n, next: none, all: [p{i}] }}\n}}', 'n += 1'),
    'while': (lambda s, i: f'var w{i} = 0\nwhile w{i}<1 {{\nw{i}++\n{s}\n}}', 'n += 1'),
    'if let': (lambda s, i: f'if let b{i} = may(n) {{\n{s}\n}} else c{i} {{ print(c{i}) }}', 'n += 1'),
    'match': (lambda s, i: f'match n {{\n{i} => n += 1\n_ => {{\n{s}\n}}\n}}', 'n += 1'),
    'closure': (lambda s, i: f'let f{i} = a{i} => {{\n{s}\nreturn a{i}+1\n}}\nn = ap(n, f{i})', 'print(1)'),
    'each closure': (lambda s, i: f'let f{i}: fn(int) -> int = a{i} => {{\n{s}\nreturn a{i}+1\n}}\nprint(f{i}(1))', 'print(1)'),
    'parallel for': (lambda s, i: f'for a{i} in 0..1 {{\nlet o{i} = array(2, 0)\nparallel for b{i} in 0..2 {{ o{i}[b{i}] = b{i} }}\n{s}\n}}', 'n += 1'),
}


def took(args, d):
    t = time.time()
    try:
        p = subprocess.run([C, *args], cwd=d, capture_output=True, text=True, timeout=60)
        return time.time() - t, p.returncode, (p.stdout + p.stderr)[:400]
    except subprocess.TimeoutExpired:
        return 60.0, 'slow', ''


with tempfile.TemporaryDirectory() as d:
    for kind, forms in (('expr', EXPR), ('stmt', STMT)):
        for name, (f, base) in forms.items():
            if len(sys.argv) > 3 and sys.argv[3] not in name: continue
            rows, note = {}, ''
            for what, args in (('check', ['check', 'p.fdg']), ('run', ['run', 'p.fdg']), ('release', ['build', '--release', '--emit-c', 'p.c', 'p.fdg', '-o', 'p'])):
                ts = []
                for n in D:
                    s = nest(n, f, base)
                    text = PRE + (f'let r = {s}\nprint(1)\n' if kind == 'expr' else s + '\nprint(n)\n') + 'if n<0 { print(len(xs), len(ws)) }\n}\n'
                    open(d + '/p.fdg', 'w').write(text)
                    t, code, out = took(args, d)
                    ts.append(round(t, 2))
                    if code not in (0, 'slow') and 'FDG0' in out: note = out; break
                    if t > 20: break
                rows[what] = ts
                if note: break
            flag = any(len(t) > 1 and t[-1] > .3 and t[-1] > 2.5 * t[-2] or t and t[-1] > 5 for t in rows.values())
            print('SLOW' if flag else 'ok  ', name, rows, note[90:300], flush=True)
