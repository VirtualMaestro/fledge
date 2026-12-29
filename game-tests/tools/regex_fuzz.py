#!/usr/bin/env python3
"""Random patterns and texts: std/regex against the regex crate of Rust.
usage: regex_fuzz.py FLEDGE REFERENCE SEED ROUNDS    (REFERENCE: tools/regex_ref built with cargo)"""
import os, random, subprocess, sys

SRC = '''use regex
use encoding

fn main() {
	let l = split(read_file(args()[0]), "\\n")
	var i = 0
	while i+1<len(l) {
		let p = encoding.from_hex(l[i])??""
		let s = encoding.from_hex(l[i+1])??""
		i += 2
		if regex.error(p)!="" {
			print("bad")
			continue
		}
		var o = ""
		let all = regex.find_all(p, s)
		for m in all {
			o += str(m.start)+","+str(m.end)
			for g in 1..len(m.groups) {
				o += ":"+encoding.hex(m.groups[g])
			}
			o += " "
		}
		let parts = join(map(regex.split(p, s), x => encoding.hex(x)), "|")
		print(o+"/"+parts+"/"+encoding.hex(regex.replace(p, s, "<$0>")))
		assert regex.count(p, s)==long(len(all))
		assert regex.is_match(p, s)==(len(all)>0)
		let f = regex.find(p, s)
		if let m = f {
			assert m.start==all[0].start&&m.end==all[0].end&&join(m.groups, "|")==join(all[0].groups, "|")
		} else {
			assert len(all)==0
		}
		var n = 0
		for m in regex.scan(p, s) {
			assert m.start==all[n].start&&m.end==all[n].end&&join(m.groups, "|")==join(all[n].groups, "|")
			n += 1
		}
		assert n==len(all)
	}
}
'''


def cls(r):
    o = '[' + ('^' if r.random() < .25 else '')
    for _ in range(r.randint(1, 3)):
        o += r.choice(['a', 'b', 'a-c', 'b-z', '0-9', '\\d', '\\w', '\\s', 'é', 'à-ü', '\\n', '.', '[:alpha:]', '[:digit:]', '\\]', 'A-Z', '\\-', '_', '\\D', '\\W', '\\S', '[:^space:]', '\U0001f600'])
    return o+']'


def pat(r, d):
    c = r.random()
    if d <= 0 or c < .35:
        return r.choice(['a', 'b', 'ab', 'c', '.', '\\d', '\\w', '\\s', '\\W', 'é', '\\b', '\\B', '^', '$', '\\n', '1', 'A', '\\.', '\\x{e9}', '\U0001f600', cls(r), cls(r), cls(r), '\\D', '_', '\\x{61}', ''])
    if c < .6: return ''.join(pat(r, d-1) for _ in range(r.randint(2, 3)))
    if c < .75: return '('+['', '?:', '?:', '', '?i:', '?s:', '?m:', '?-i:', '?P<n%d>' % r.randrange(10**6)][r.randrange(9)]+'|'.join(pat(r, d-1) for _ in range(r.randint(2, 3)))+')'
    if c < .97:
        x = pat(r, d-1)
        x = x if x in ('a', 'b', '.', '\\d', '\\w') else '('+r.choice(['', '?:'])+x+')'
        return x+r.choice(['*', '+', '?', '{2}', '{1,2}', '{0,3}', '{1,}', '{0}', '*?', '+?', '??', '{1,3}?', '{2,}?'])
    return r.choice(['(?i)', '(?m)', '(?s)', '(?im)', '(?ms)'])+pat(r, d-1)


def text(r):
    return ''.join(r.choice(['a', 'a', 'b', 'b', 'ab', 'c', 'A', 'B', '1', '7', ' ', '\n', '_', '.', '-', 'é', 'ж', '\U0001f600', 'z', '\r', '\t', '\x00', ']']) for _ in range(r.choice([0, 1, 3, 6, 12, 30]))).encode()


def ascii(q):
    """the same pattern for the crate: \\d \\w \\s \\b of std/regex know ASCII only"""
    o, i, inside = '', 0, False
    while i < len(q):
        c = q[i:i+2]
        if c[0] == '\\':
            o += {'\\d': '[0-9]', '\\D': '[^0-9]', '\\w': '[0-9A-Za-z_]', '\\W': '[^0-9A-Za-z_]', '\\s': '[\\t\\n\\f\\r ]', '\\S': '[^\\t\\n\\f\\r ]',
                  '\\b': '(?-u:\\b)', '\\B': '(?-u:\\B)'}.get(c, c); i += 2
        else: o += c[0]; i += 1
    return o


def main():
    fl, ref, seed, n = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    d = f'rf{seed}'
    os.makedirs(d, exist_ok=True)
    open(d+'/p.fdg', 'w').write(SRC)
    p = subprocess.run([fl, 'build', '--release', d+'/p.fdg', '-o', d+'/p'], capture_output=True)
    if p.returncode: print(p.stdout.decode()[:900]); return
    count = {}
    for t in range(n):
        r = random.Random(seed*1000003+t)
        cs = []
        for _ in range(500):
            q = r.choice(['', '', '', '(?i)', '(?m)', '(?s)', '^', ''])+pat(r, r.randint(1, 4))+r.choice(['', '', '', '$'])
            if r.random() < .15:
                for _ in range(r.randint(1, 3)): i = r.randrange(len(q)+1); q = q[:i]+r.choice(list('()[]{}*+?|^$\\.-:,1a<>P=!&~#')+[''])+q[i+(r.random() < .5):]
            x = text(r)
            if r.random() < .1: x = bytearray(x); x[len(x)//2:len(x)//2] = r.choice([b'\xff', b'\xc3', b'\xe2\x82', b'\x80', b'\xf0\x9f']); x = bytes(x)
            cs.append((q, x))
        s = ''.join(q.encode().hex()+'\n'+x.hex()+'\n' for q, x in cs)
        open(d+'/in', 'w').write(s)
        a = subprocess.run([ref], input=''.join(ascii(q).encode().hex()+'\n'+x.hex()+'\n' for q, x in cs).encode(), capture_output=True).stdout.decode().split('\n')
        p = subprocess.run([d+'/p', d+'/in'], capture_output=True, timeout=300)
        b = p.stdout.decode().split('\n')
        if p.returncode: print('RUN', t, p.stderr[-300:], b[-2][:200], cs[len(b)-1] if len(b)-1 < len(cs) else '')
        for (q, x), u, v in zip(cs, a, b):
            if u == 'not text': continue
            k = 'same' if u == v or '{0}' in q and u.count(':') != v.count(':') else 'valid?' if 'bad' in (u, v) else 'ends' if [m.split(':')[0] for m in u.split('/')[0].split()] != [m.split(':')[0] for m in v.split('/')[0].split()] else 'groups' if u.split('/')[0] != v.split('/')[0] else 'text'
            count[k] = count.get(k, 0)+1
            if k != 'same' and count[k] < 7 and len(q) < 40: print(k, repr(q), x, '\n   rust', u[:150], '\n   here', v[:150])
    print(count)


main()
