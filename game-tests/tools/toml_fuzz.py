#!/usr/bin/env python3
"""Random TOML texts, right and damaged, for config.parse_toml against Python's tomllib.
Usage: toml_fuzz.py FLEDGE FROM TO"""
import datetime, json, math, os, random, re, subprocess, sys, tempfile, tomllib
SRC = '''use config
use json
fn main() {
	let n = int(args()[1])
	for i in 0..n {
		match config.parse_toml(read_file(args()[0]+"/"+str(i)+".toml")) {
			ok(v) => print("ok "+json.write(v))
			err(e) => print("err "+json.write(json.Str(e)))
		}
	}
}
'''
def key(r):
    k = r.choice(['a', 'b', 'c', 'key', 'x-y', 'z_1', '12', '"q r"', "'l.t'", '"\\u00e9"', '""', "''", '"a"', '3', '1e5', 'true', 'inf', '-1'])
    return k
def dotted(r): return r.choice(['.', '.', ' . ', '. ']).join(key(r) for _ in range(r.choice([1, 1, 1, 2, 3])))
def basic(r):
    return ''.join(r.choice(['a', 'b c', '\\n', '\\t', '\\"', '\\\\', '\\u00e9', '\\U0001F600', 'é', '#', "'", '=', '\\b', '\\f', '\\r', '{', '[', '\t', '\\e' if r.random() < .03 else 'z', '\\x41' if r.random() < .03 else 'y', '\x7f' if r.random() < .02 else 'w', '\\uD800' if r.random() < .02 else '-']) for _ in range(r.randrange(6)))
def string(r):
    k = r.randrange(5)
    if k < 2: return '"' + basic(r) + '"'
    if k == 2: return "'" + ''.join(r.choice(['a', '\\', '"', 'é', '#', 'x y', '\\n', '\t']) for _ in range(r.randrange(5))) + "'"
    nl = r.choice(['\n', '\n', '\r\n'])
    if k == 3: return '"""' + r.choice(['', nl]) + ''.join(r.choice(['a', nl, '"', '""', '\\' + nl + '  ', '\\  ' + nl + nl + ' ', "'", '\\n', 'b', '\\"""' if r.random() < .3 else 'c']) + r.choice(['x', '', 'k']) for _ in range(r.randrange(6))) + 'e' + r.choice(['', '"', '""']) + '"""'
    return "'''" + r.choice(['', nl]) + ''.join(r.choice(['a', nl, "'", "''", '\\', '"', 'b']) + 'x' for _ in range(r.randrange(6))) + r.choice(['', "'", "''"]) + "'''"
def number(r):
    return r.choice([lambda: str(r.randrange(-10**r.randrange(1, 15), 10**9)), lambda: '+' + str(r.randrange(99)), lambda: '1_000', lambda: '0', lambda: '-0', lambda: '+0', lambda: hex(r.randrange(2**40)), lambda: '0xDEAD_beef', lambda: oct(r.randrange(999)), lambda: bin(r.randrange(99)),
        lambda: repr(r.uniform(-1e3, 1e3)), lambda: '%.3e' % r.uniform(-1e9, 1e9), lambda: '5e+22', lambda: '1e06', lambda: '-2E-2', lambda: '6.626e-34', lambda: '224_617.445_991_228', lambda: 'inf', lambda: '-inf', lambda: '+inf', lambda: 'nan', lambda: '-nan', lambda: '0.0', lambda: '-0.0', lambda: '9007199254740993', lambda: '0e0',
        lambda: r.choice(['01', '1__0', '_1', '1_', '.5', '5.', '1.e5', '0x', '0xg', '+0x1', '1e', '1e_5', '0b2', '0o8', '1_.0', '1._0', '--1', '+-1', '0_0', '00', '-01', '0X1', 'Inf', '1e5.0', '1.2.3', '+nan'])])()
def date(r): return r.choice(['1979-05-27T07:32:00Z', '1979-05-27 07:32:00', '1979-05-27', '07:32:00', '1979-05-27T00:32:00.999999-07:00', '00:32:00.5'])
def value(r, d=0):
    k = r.random()
    if k < .3: return string(r)
    if k < .6: return number(r)
    if k < .68: return r.choice(['true', 'false'])
    if k < .73: return date(r)
    if d > 3: return '1'
    ws = lambda: r.choice(['', ' ', '', '\n', ' # c ]\n', '\t', '\r\n'])
    if k < .87:
        n = r.randrange(4)
        return '[' + ws() + ''.join(value(r, d + 1) + ws() + (',' + ws() if i < n - 1 or r.random() < .3 else '') for i in range(n)) + ']'
    n = r.randrange(3)
    s = lambda: r.choice(['', ' ', ' '])
    return '{' + s() + ','.join(s() + dotted(r) + s() + '=' + s() + value(r, d + 1) + s() for i in range(n)) + (',' if r.random() < .04 else '') + '}'
def text(r):
    out = []
    for _ in range(r.randrange(1, 9)):
        k = r.random()
        if k < .55: l = dotted(r) + r.choice([' = ', '=', '  =\t']) + value(r)
        elif k < .7: l = '[' + r.choice(['', ' ']) + dotted(r) + r.choice(['', ' ']) + ']'
        elif k < .82: l = '[[' + dotted(r) + ']]'
        elif k < .9: l = '# ' + r.choice(['x', 'é "', '= ['])
        else: l = ''
        out.append(r.choice(['', '', '  ', '\t']) + l + r.choice(['', '', ' ', ' # c', '\t#']))
    t = r.choice(['\n', '\n', '\n', '\r\n']).join(out) + r.choice(['', '\n'])
    if r.random() < .25 and t:
        for _ in range(r.randrange(1, 3)):
            i = r.randrange(len(t) or 1)
            t = t[:i] + r.choice(['', '"', '=', '\n', '[', ']', '{', '}', "'", '.', ',', '#', '\\', '\r', '\0', ' ', '1']) + t[i + r.randrange(2):]
    return t
def plain(v, src=None):
    if isinstance(v, bool): return v
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list): return [plain(x) for x in v]
    if isinstance(v, (datetime.date, datetime.time, datetime.datetime)): return '<date>'
    if isinstance(v, (int, float)): return 'nan' if v != v else float(v) if abs(v) < 1e400 else v
    return v.replace('\r\n', '\n') if isinstance(v, str) else v # TOML leaves it open
def same(a, b):
    a = plain(a)
    if b == '<date>': return isinstance(a, str) and re.match(r'^[0-9]', a) is not None
    if isinstance(b, dict): return isinstance(a, dict) and list(a) == list(b) and all(same(a[k], b[k]) for k in b) or isinstance(a, dict) and sorted(a) == sorted(b) and all(same(a[k], b[k]) for k in b)
    if isinstance(b, list): return isinstance(a, list) and len(a) == len(b) and all(map(same, a, b))
    if isinstance(b, bool) or isinstance(a, bool): return a is b
    if b == 'nan' or isinstance(b, float) and math.isinf(b): return a is None or a == b
    return type(a) in (int, float) and float(a) == b if isinstance(b, float) else a == b
def main():
    fledge, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with tempfile.TemporaryDirectory() as d:
        open(d + '/t.fdg', 'w').write(SRC)
        ts = [text(random.Random(s)) for s in range(lo, hi)]
        for i, t in enumerate(ts): open(f'{d}/{i}.toml', 'w', encoding='utf-8', newline='', errors='surrogatepass').write(t)
        p = subprocess.run([fledge, 'run', d + '/t.fdg', d, str(len(ts))], capture_output=True, text=True)
        lines = p.stdout.split('\n')
        good = bad = 0
        for i, t in enumerate(ts):
            try: want = plain(tomllib.loads(t))
            except (tomllib.TOMLDecodeError, RecursionError) as e: want = e
            l = lines[i] if i < len(lines) else 'missing ' + p.stderr[-300:]
            if isinstance(want, Exception): ok = l.startswith('err ')
            else: ok = l.startswith('ok ') and same(json.loads(l[3:]), want)
            if 'LAX' in os.environ and isinstance(want, Exception): ok = True
            good += ok and not isinstance(want, Exception)
            if not ok:
                bad += 1
                print(f'seed {lo + i}: {t!r}\n   fledge: {l[:300]}\n   python: {want!r}'[:900])
        print(f'{len(ts)} texts, {good} right ones read, {bad} differ')
main()
