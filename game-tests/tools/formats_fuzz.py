#!/usr/bin/env python3
"""csv, encoding, inflate, zip and crypto of std against Python.
usage: formats_fuzz.py FLEDGE SEED ROUNDS"""
import base64, binascii, csv, gzip, hashlib, hmac, io, os, random, shutil, subprocess, sys, zipfile, zlib

SRC = '''use csv
use encoding
use inflate
use zip
use crypto

fn show(x: str!) -> str = match x {
	ok(s) => "ok "+encoding.hex(s)
	err(e) => "err "+encoding.hex(e)
}

fn table(x: [[str]]!) -> str = match x {
	ok(rows) => "ok "+encoding.hex(csv.write(rows))
	err(e) => "err "+e
}

fn file(path: str) -> str {
	let r = csv.open(path)??csv.reader("")
	var rows: [[str]] = []
	while true {
		let row = csv.next(r)
		if row==none { break }
		push(rows, row??[])
	}
	return csv.err(r)=="" ? "ok "+encoding.hex(csv.write(rows)) : "err "+csv.err(r)
}

fn pieces(s: str, f: inflate.Format, step: int) -> str! {
	let z = inflate.open(f, 0)?
	var out = ""
	var i = 0
	while true {
		let j = min(len(s), i+step)
		inflate.feed(z, slice(s, i, j), j==len(s))
		while true {
			let p = inflate.next(z)?
			if p=="" { break }
			out += p
		}
		if j==len(s) { break }
		i = j
	}
	inflate.close(z)
	return out
}

fn main() {
	let d = args()[0]+"/"
	for i in 0..int(args()[1]) {
		let s = read_file(d+str(i))
		print("csv "+table(csv.parse(s)))
		if file(d+str(i))!=table(csv.parse(s)) { print("READER differs "+str(i)+" "+file(d+str(i))) }
		print("b64 "+encoding.base64(s)+" "+encoding.base64_url(s))
		print("hex "+encoding.hex(s)+" "+str(encoding.is_utf8(s)))
		print("un64 "+show(encoding.from_base64(s)))
		print("unhex "+show(encoding.from_hex(s)))
		print("hash "+crypto.sha256(s)+" "+crypto.sha512(s)+" "+crypto.blake2b(s)+" "+crypto.hmac_sha256(slice(s, 0, len(s)/2), s))
		write_file(d+"gz"+str(i), zip.compress(s)?)
	}
	for i in 0..int(args()[2]) {
		let s = read_file(d+"z"+str(i))
		let f = [inflate.Deflate, inflate.Zlib, inflate.Gzip, inflate.Auto][int(read_file(d+"f"+str(i)))]
		print("inf "+show(inflate.all(s, f, 0)))
		print("inp "+show(pieces(s, f, 1+i*7)))
	}
}
'''


def data(r):
    c = r.random()
    n = r.choice([0, 1, 2, 3, 5, 55, 56, 63, 64, 65, 111, 112, 127, 128, 129, 1000, 70000 if r.random() < .2 else 9])
    if c < .3: return r.randbytes(n)
    if c < .36: return b''.join(r.choice([b'a'*r.randint(1, 900), b'"x\r\n""y"', b'z', b'""', b'"'+b'q""'*r.randint(1, 300)+b'"'])+r.choice([b',', b',', b'\n', b'\r\n']) for _ in range(r.randint(50, 900)))
    if c < .7: return ''.join(r.choice(['a', 'b', ',', ',', '"', '""', '\n', '\r\n', '\r', ' ', 'é', '1', '";', '",', ',"']) for _ in range(min(n, 60))).encode()
    if c < .8: return bytes(r.choice(b'ABCDwxyz0189+/=-_ \n') for _ in range(min(n, 60)))
    if c < .9: return bytes(r.choice(b'0123456789abcdefABCDEFg') for _ in range(min(n, 60)))
    return (r.randbytes(r.randint(1, 40))*(n//5+1))[:n]


def packed(r):
    x = data(r) if r.random() < .7 else r.randbytes(200)*r.randint(1, 900)
    f = r.randrange(4)
    lv, st = r.randint(0, 9), r.choice([0, 1, 2, 3, 4])
    def one(x, f):
        o = zlib.compressobj(lv, zlib.DEFLATED, {0: -15, 1: 15, 2: 31}[f], r.randint(1, 9), st)
        if r.random() < .3: return o.compress(x[:len(x)//2])+o.flush(r.choice([zlib.Z_SYNC_FLUSH, zlib.Z_FULL_FLUSH]))+o.compress(x[len(x)//2:])+o.flush()
        return o.compress(x)+o.flush()
    g = f if f < 3 else r.choice([1, 2])
    b = bytearray(one(x, g))
    if g and r.random() < .15: b += one(x[:9], g); x += x[:9]
    bad = r.random() < .35
    if bad:
        for _ in range(r.choice([1, 1, 3])):
            i = r.randrange(len(b))
            if r.random() < .3: del b[i:]
            elif r.random() < .5: b[i] ^= 1 << r.randrange(8)
            else: b[i:i] = r.randbytes(1)
            if not b: break
    return bytes(b), f, (None if bad else x), g


def truth(b, f, g):
    """what Python's zlib makes of a damaged text; None if it refuses"""
    if f == 3:
        if b[:2] == b'\x1f\x8b': g = 2
        else: g = 1
    out = b''
    try:
        while True:
            o = zlib.decompressobj({0: -15, 1: 15, 2: 31}[g])
            out += o.decompress(b)+o.flush()
            if not o.eof: return None
            b = o.unused_data
            if not b: return out
            if g == 0: return None
    except zlib.error: return None


def rows(s):
    """RFC 4180, as spec/modules/csv.md has it: lone \\r stays text; empty lines are skipped"""
    if s == b'\r': return [[b'']]
    s = s[:-1]+b'\n' if s[-1:] == b'\r' else s  # half a line end
    out, i, n = [], 0, len(s)
    while i < n:
        row, line = [], i
        while True:
            if s[i:i+1] == b'"':
                f, i = b'', i+1
                while True:
                    j = s.find(b'"', i)
                    if j < 0: return None
                    f += s[i:j]
                    i = j+1
                    if s[i:i+1] == b'"': f += b'"'; i += 1; continue
                    break
                if i < n and s[i:i+1] not in (b',', b'\n') and s[i:i+2] != b'\r\n': return None
                row.append(f)
            else:
                j = i
                while j < n and s[j:j+1] not in (b',', b'\n') and s[j:j+2] != b'\r\n': j += 1
                row.append(s[i:j]); i = j
            if s[i:i+1] == b',': i += 1; continue
            if s[i:i+2] == b'\r\n': i += 2
            elif s[i:i+1] == b'\n': i += 1
            break
        if s[line:i] not in (b'\n', b'\r\n', b''): out.append(row)
    return out


def main():
    fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    d = f'ff{seed}'
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    open(d+'/p.fdg', 'w').write(SRC)
    count = {}
    p = subprocess.run([fl, 'build', '--release', d+'/p.fdg', '-o', d+'/p'], capture_output=True)
    if p.returncode: print(p.stdout.decode()[:1500]); return
    def bad(k, *x):
        count[k] = count.get(k, 0)+1
        if count[k] < 4: print(k, [str(y)[:220] for y in x], flush=True)
    for t in range(n):
        r = random.Random(seed*1000003+t)
        xs = [data(r) for _ in range(20)]
        zs = [packed(r) for _ in range(20)]
        for i, x in enumerate(xs): open(f'{d}/{i}', 'wb').write(x)
        for i, z in enumerate(zs): open(f'{d}/z{i}', 'wb').write(z[0]); open(f'{d}/f{i}', 'w').write(str(z[1]))
        p = subprocess.run([d+'/p', d, '20', '20'], capture_output=True, timeout=300)
        o = p.stdout.decode().split('\n')
        for l in o:
            if l.startswith('READER') and 'zero byte' not in l: bad('READER', xs[int(l.split(' ')[2])], l)
        o = [l for l in o if not l.startswith('READER')]
        if p.returncode: bad('RUN', t, p.returncode, p.stderr[-300:], o[-2:]); continue
        for i, x in enumerate(xs):
            q = [l.split(' ') for l in o[i*6:i*6+6]]
            w = rows(x)
            if (w is None) != (q[0][1] == 'err'): bad('CSV', x, o[i*6])
            elif w is not None and rows(bytes.fromhex(q[0][2])) != [v for v in w]: bad('CSVW', x, w, bytes.fromhex(q[0][2]))
            if q[1][1].encode() != base64.b64encode(x) or q[1][2].encode() != base64.urlsafe_b64encode(x).rstrip(b'='): bad('B64', x)
            try: x.decode(); u = 'true'
            except UnicodeDecodeError: u = 'false'
            if q[2][1:] != [x.hex(), u]: bad('HEX', x, u)
            try: h = bytes.fromhex(x.decode('ascii')) if not any(c in b' \n\t\r\x0b\x0c' for c in x) else None
            except ValueError: h = None
            if (h is None) != (q[4][1] == 'err') or h is not None and q[4][2] != h.hex(): bad('UNHEX', x, q[4])
            y = x.rstrip(b'=')
            pad = len(x)-len(y)
            good = all(c in b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/' for c in y) and len(y) % 4 != 1 and (pad == 0 or (len(x) % 4 == 0 and pad < 3))
            if not good and q[3][1] == 'ok': bad('UN64', x, q[3])
            if good and q[3][1] == 'err': bad('UN64E', x, bytes.fromhex(q[3][2]))
            if good and q[3][1] == 'ok' and base64.b64decode(y+b'='*(-len(y) % 4)).hex() != q[3][2]: bad('UN64V', x, q[3])
            if q[5][1:] != [hashlib.sha256(x).hexdigest(), hashlib.sha512(x).hexdigest(), hashlib.blake2b(x, digest_size=32).hexdigest(), hmac.new(x[:len(x)//2], x, 'sha256').hexdigest()]: bad('HASH', x)
            if gzip.decompress(open(f'{d}/gz{i}', 'rb').read()) != x: bad('GZIP', x)
        for i, (b, f, x, g) in enumerate(zs):
            q, q2 = [l.split(' ') for l in o[120+i*2:122+i*2]]
            w = x if x is not None else truth(b, f, g)
            for m in (q, q2):
                if (w is None) != (m[1] == 'err'): bad('INFLATE '+m[0], (t, i), f, b.hex(), 'python '+('refuses' if w is None else 'takes'), bytes.fromhex(m[2])[:80])
                elif w is not None and m[2] != w.hex(): bad('INFVAL '+m[0], (t, i), f, b.hex())
        count['rounds'] = count.get('rounds', 0)+1
    print(count)


main()
