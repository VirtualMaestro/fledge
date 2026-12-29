#!/usr/bin/env python3
"""Random types and texts for std/json: read, write, pretty and parse against Python's json.
usage: json_fuzz.py FLEDGE SEED ROUNDS"""
import json, math, os, random, struct, subprocess, sys

R = random.Random()
KEYS = ['a', 'b c', 'é', '"q"', 'x\\y', 'n\nl', '', 'type', 'zero\x00', '\U0001f600', '0', '12']


def text(r):
    return ''.join(r.choice(['a', 'B', ' ', '"', '\\', '/', '\n', '\t', '\r', '\b', '\f', '\x01', '\x1f', '\x7f', 'é', '\u2028', '\U0001f600', '\uffff', '0'])
                   for _ in range(r.choice([0, 1, 3, 9])))


def number(r, t):
    if t == 'f64':
        return r.choice([0.0, -0.0, 1.5, 1e300, -2.5e-300, 5e-324, 1.7976931348623157e308, 0.1, 1e21, 1e22, 123456789012345680.0, r.uniform(-1e3, 1e3), struct.unpack('d', r.randbytes(8))[0]])
    if t == 'f32':
        return struct.unpack('f', struct.pack('f', r.choice([0.0, 0.1, 1.5, 3.4e38, 1e-45, r.uniform(-1e4, 1e4)])))[0]
    lo, hi = RANGES[t]
    return r.choice([lo, hi, 0, 1, r.randint(lo, hi)]) if r.random() < .9 else max(lo, min(hi, r.randint(-99, 99)))


RANGES = {'int': (-2**31, 2**31-1), 'long': (-2**63, 2**63-1), 'u64': (0, 2**64-1), 'u8': (0, 255), 'i8': (-128, 127), 'u16': (0, 65535), 'i16': (-32768, 32767), 'u32': (0, 2**32-1)}


class G:
    def __init__(self, r):
        self.r, self.decl, self.n = r, [], 0

    def type(self, d, opt=True):
        r = self.r
        c = r.random()
        if d <= 0 or c < .35:
            t = r.choice(['int', 'long', 'f64', 'f32', 'str', 'str', 'bool', 'u64', 'u8', 'i8', 'u16', 'i16', 'u32'])
            return ('int',) if not opt and t in ('u8', 'i8', 'u16', 'i16', 'u32', 'f32') else (t,)
        if c < .5: return ('arr', self.type(d-1))
        if c < .6 and opt: return ('opt', self.type(d-1, False))
        if c < .7: return ('map', r.choice(['str', 'int', 'long']), self.type(d-1))
        self.n += 1
        n = self.n
        if c < .85:
            fs = [(f'f{i}', self.type(d-1)) for i in range(r.randint(1, 5))]
            self.decl.append(f'struct S{n} {{\n' + ''.join(f'\t{a}: {self.name(t)}\n' for a, t in fs) + '}\n')
            return ('struct', f'S{n}', fs)
        vs = [(f'V{n}_{i}', [self.type(d-1) for _ in range(r.choice([0, 0, 1, 2]))]) for i in range(r.randint(1, 4))]
        self.decl.append(f'enum E{n} {{ ' + ', '.join(a + (f'({", ".join(self.name(t) for t in ts)})' if ts else '') for a, ts in vs) + ' }\n')
        return ('enum', f'E{n}', vs)

    def name(self, t):
        k = t[0]
        if k == 'arr': return f'[{self.name(t[1])}]'
        if k == 'opt': return self.name(t[1])+'?'
        if k == 'map': return f'{{{t[1]}: {self.name(t[2])}}}'
        return t[1] if k in ('struct', 'enum') else k

    def value(self, t):
        r = self.r
        k = t[0]
        if k == 'str': return text(r)
        if k == 'bool': return r.random() < .5
        if k == 'arr': return [self.value(t[1]) for _ in range(r.choice([0, 1, 2, 5]))]
        if k == 'opt': return None if r.random() < .4 else self.value(t[1])
        if k == 'map': return {(r.choice(KEYS) if t[1] == 'str' else str(number(r, t[1]))): self.value(t[2]) for _ in range(r.choice([0, 1, 3]))}
        if k == 'struct': return {a: self.value(x) for a, x in t[2]}
        if k == 'enum':
            a, ts = r.choice(t[2])
            return {a: [self.value(x) for x in ts]} if ts else a
        x = number(r, k)
        return 0.5 if isinstance(x, float) and not math.isfinite(x) else x


def show(r, v):
    """v as JSON with random spaces and escapes"""
    sp = lambda: r.choice(['', '', '', ' ', '\n', '\t', '\r\n '])
    if isinstance(v, str):
        o = ''
        for c in v:
            x = r.random()
            if x < .2 or (c < ' ' or c in '"\\'):
                b = c.encode('utf-16-be')
                short = {'"': '\\"', '\\': '\\\\', '\n': '\\n', '\t': '\\t', '\r': '\\r', '\b': '\\b', '\f': '\\f', '/': '\\/'}.get(c)
                if short and r.random() < .6: o += short
                else: o += ''.join(('\\u%02x%02x' if r.random() < .5 else '\\u%02X%02X') % (b[i], b[i+1]) for i in range(0, len(b), 2))
            else: o += c
        return '"'+o+'"'
    if isinstance(v, list): return '['+sp()+(','+sp()).join(show(r, x)+sp() for x in v)+']'
    if isinstance(v, dict): return '{'+sp()+(','+sp()).join(show(r, a)+sp()+':'+sp()+show(r, x)+sp() for a, x in v.items())+'}'
    if isinstance(v, float) and r.random() < .3: return '%.17e' % v
    return json.dumps(v)


def same(t, a, b, g):
    k = t[0]
    if k == 'opt': return (a is None and b is None) or (a is not None and b is not None and same(t[1], a, b, g))
    if k == 'arr': return isinstance(b, list) and len(a) == len(b) and all(same(t[1], x, y, g) for x, y in zip(a, b))
    if k == 'map': return isinstance(b, dict) and list(a) == list(b) and all(same(t[2], a[x], b[x], g) for x in a)
    if k == 'struct': return isinstance(b, dict) and list(a) == list(b) and all(same(x, a[n], b[n], g) for n, x in t[2])
    if k == 'enum':
        if isinstance(a, str): return a == b
        (n, xs), = a.items()
        return isinstance(b, dict) and list(b) == [n] and all(same(x, p, q, g) for x, p, q in zip(dict(t[2])[n], xs, b[n]))
    if k == 'f32': return isinstance(b, (int, float)) and struct.pack('f', b) == struct.pack('f', a) or a == b == 0
    if k == 'f64': return isinstance(b, (int, float)) and not isinstance(b, bool) and float(b) == a
    return type(a) is type(b) and a == b


def strict(s):
    """does Python take the text, by the letter of RFC 8259?"""
    def no(x): raise ValueError(x)
    try:
        t = s.decode('utf-8')
        if t[:1] == '\ufeff': return None, False
        v = json.loads(t, parse_constant=no)
        # half a surrogate pair is written as U+FFFD, and a number above the largest f64 is refused
        json.dumps(v, ensure_ascii=False).encode()
        json.dumps(v, allow_nan=False)
        return v, True
    except (RecursionError, UnicodeError): return None, None
    except ValueError: return None, False


def broken(r, s):
    b = bytearray(s.encode('utf-8', 'surrogatepass'))
    for _ in range(r.choice([1, 1, 2])):
        i = r.randrange(len(b)+1) if b else 0
        c = r.random()
        if c < .35 and i < len(b): del b[i]
        elif c < .7: b[i:i] = r.choice([b',', b'}', b']', b'"', b'0', b'-', b'.', b'e', b'+', b' ', b'null', b'\\', b'1', b'[', b'{', b'\x0b', b'\n', b':', b'//', b"'"])
        elif i < len(b): b[i] = r.choice(b'{}[]:,"0123456789.eE+-tfn \\u')
    return bytes(b)


def program(j):
    r = random.Random(j)
    g = G(r)
    t = g.type(4)
    while t[0] not in ('struct', 'arr', 'map', 'enum'): t = g.type(4)
    vals = [g.value(t) for _ in range(6)]
    texts = [show(r, v).encode() for v in vals]
    bad = [broken(r, show(r, v)) for v in vals*3]
    src = 'use json\n\n'+'\n'.join(g.decl)+f'''
fn main() {{
	for i in 0..int(args()[0]) {{
		let s = read_file(args()[1]+"/g"+str(i))
		match json.read({g.name(t)}, s) {{
			ok(x) => {{
				print("ok "+json.write(x))
				let y = json.read({g.name(t)}, json.pretty(x))
				match y {{
					ok(z) => print(json.write(z)==json.write(x))
					err(e) => print("err "+json.quote(e))
				}}
			}}
			err(e) => print("err "+json.quote(e))
		}}
	}}
	for i in 0..int(args()[2]) {{
		let s = read_file(args()[1]+"/b"+str(i))
		match json.parse(s) {{
			ok(x) => print("ok "+json.write(x))
			err(e) => print("err "+json.quote(e))
		}}
	}}
}}
'''
    return g, t, vals, texts, bad, src


def main():
    fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    count = {}
    for j in range(n):
        g, t, vals, texts, bad, src = program(seed*1000003+j)
        d = f'jf{seed}'
        os.makedirs(d, exist_ok=True)
        open(f'{d}/p.fdg', 'w').write(src)
        for i, x in enumerate(texts): open(f'{d}/g{i}', 'wb').write(x)
        for i, x in enumerate(bad): open(f'{d}/b{i}', 'wb').write(x)
        mode = [['run'], ['run', '--interpret']][j % 5 == 0]
        p = subprocess.run([fl, *mode, f'{d}/p.fdg', str(len(texts)), d, str(len(bad))], capture_output=True, timeout=120)
        out = p.stdout.decode('utf-8', 'replace').split('\n')
        what = []
        if p.returncode or not out[0].startswith(('ok', 'err')): what.append(('RUN', p.returncode, p.stdout[:400], p.stderr[:300]))
        else:
            k = 0
            for i, v in enumerate(vals):
                if not out[k].startswith('ok '): what.append(('READ', texts[i], out[k])); k += 1; continue
                try: w = json.loads(out[k][3:])
                except ValueError as e: what.append(('WRITES', out[k], str(e))); k += 2; continue
                if not same(t, v, w, g): what.append(('VALUE', texts[i], out[k]))
                if out[k+1] != 'true': what.append(('PRETTY', out[k], out[k+1]))
                k += 2
            for i, b in enumerate(bad):
                v, ok = strict(b)
                if ok is not None and ok != out[k].startswith('ok '): what.append(('ACCEPT' if not ok else 'REFUSE', b, out[k]))
                elif ok:
                    w = json.loads(out[k][3:])
                    if json.dumps(w).replace('.0', '') != json.dumps(v).replace('.0', '') and not alike(v, w): what.append(('PARSE', b, out[k]))
                k += 1
        for w in what[:2]: print(j, [str(x)[:260] for x in w], flush=True)
        for w in what: count[w[0]] = count.get(w[0], 0)+1
        if what: open(f'{d}/fail{j}.fdg', 'w').write(src)
        count['programs'] = count.get('programs', 0)+1
    print(count)


def alike(a, b):
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None: return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)): return float(a) == float(b) or (abs(a) == math.inf)
    if type(a) is not type(b): return False
    if isinstance(a, list): return len(a) == len(b) and all(map(alike, a, b))
    if isinstance(a, dict): return a.keys() == b.keys() and all(alike(a[k], b[k]) for k in a)
    return a == b


main()
