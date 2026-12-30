#!/usr/bin/env python3
"""scale_ops.py COMPILER [NAME]: work on n and on 4n items, for operations that should cost about the same for each item. Prints
those whose time grows more than 8 times (n log n gives 4 to 5): a hidden copy, a bad hash or a scan."""
import os, subprocess, sys, tempfile, re
C = os.path.abspath(sys.argv[1])
P = {}
def p(name, body, n=100000, top=''): P[name] = (body, n, top)
KEYS = {'i': 'i', 'i*1024': 'i*1024', 'i*4096': 'i*4096', 'i*65536': '(i%30000)*65536+i/30000', '-i': '-i', 'i*i': 'i%40000*(i%40000)+i', 'squares grid': 'i%1000*65536+i/1000'}
for k, e in KEYS.items():
    p('map int ' + k, f'let m: {{int: int}} = {{}}\nfor i in 0..n {{ m[{e}] = i }}\nfor i in 0..n {{ h += m[{e}] }}', 200000)
for k, e in {'i<<32': 'long(i)*4294967296', 'i<<20': 'long(i)*1048576', 'i*2^40': 'long(i)*1099511627776', 'i*3': 'long(i)*3', 'pair': 'long(i%1000)*4294967296+i/1000'}.items():
    p('map long ' + k, f'let m: {{long: int}} = {{}}\nfor i in 0..n {{ m[{e}] = i }}\nfor i in 0..n {{ h += m[{e}] }}', 200000)
for k, e in {'number': 'str(i)', 'prefix': '"some/long/folder/name/that/is/equal/for/all/"+str(i)', 'suffix': 'str(i)+"/some/long/file/name/that/is/equal.txt"', 'zeros': 'repeat("0", 9)+str(i)', 'float': 'str(f64(i)*0.5)'}.items():
    p('map str ' + k, f'let m: {{str: int}} = {{}}\nfor i in 0..n {{ m[{e}] = i }}\nfor i in 0..n {{ h += m[{e}] }}')
p('map remove from the front', 'let m: {int: int} = {}\nfor i in 0..n { m[i] = i }\nfor i in 0..n { remove(m, i) }\nh = len(m)')
p('map as a queue', 'let m: {int: int} = {}\nfor i in 0..n { m[i] = i\nif i>100 { remove(m, i-100) } }\nh = len(m)')
p('map first key of a queue', 'let m: {int: int} = {}\nfor i in 0..n { m[i] = i }\nfor i in 0..n { let k = keys(m)[0]\nh += k%7 }')
p('map remove and add', 'let m: {int: int} = {}\nfor i in 0..n { m[i] = i }\nfor i in 0..n { remove(m, i)\nm[i+n] = i }\nh = len(m)')
p('map get with default', 'let m: {int: int} = {}\nfor i in 0..n { m[i%1000] = get(m, i%1000, 0)+1 }\nh = m[1]')
p('text append', 'var s = ""\nfor i in 0..n { s += "x" }\nh = len(s)', 400000)
p('text append long form', 'var s = ""\nfor i in 0..n { s = s+"x" }\nh = len(s)', 400000)
p('text append three', 'var s = ""\nfor i in 0..n { s = s+"x"+str(i) }\nh = len(s)', 200000)
p('text append interpolated', 'var s = ""\nfor i in 0..n { s = $"{s}{i}," }\nh = len(s)', 200000)
p('text append in a field', 'let b = B { s: "", xs: [] }\nfor i in 0..n { b.s += "x" }\nh = len(b.s)', 400000, 'struct B { s: str, xs: [int] }')
p('text append in a field long form', 'let b = B { s: "", xs: [] }\nfor i in 0..n { b.s = b.s+"x" }\nh = len(b.s)', 200000, 'struct B { s: str, xs: [int] }')
p('text append in an item', 'let b = ["", ""]\nfor i in 0..n { b[i%2] += "x" }\nh = len(b[0])', 400000)
p('text append in a map', 'let b: {str: str} = {"a": ""}\nfor i in 0..n { b["a"] += "x" }\nh = len(b["a"])', 200000)
p('text append in a function', 'let b = B { s: "", xs: [] }\nfor i in 0..n { add(b, i) }\nh = len(b.s)', 200000, 'struct B { s: str, xs: [int] }\nfn add(b: B, i: int) { b.s += str(i%10) }')
p('text append and read its length', 'var s = ""\nfor i in 0..n { s += "x"\nh += len(s)%7 }', 400000)
p('text append and read a byte', 'var s = ""\nfor i in 0..n { s += "x"\nh += s[i] }', 400000)
p('text cut at the front', 'var s = repeat("ab,", n)\nwhile len(s)>0 { s = s[3..]\nh++ }')
p('text split', 'let s = repeat("ab,", n)\nfor w in split(s, ",") { h += len(w) }', 400000)
p('text replace', 'let s = repeat("ab,", n)\nh = len(replace(s, ",", "--"))', 400000)
p('text lines', 'let s = repeat("ab\\n", n)\nfor w in lines(s) { h += len(w) }', 400000)
p('text find not there', 'let s = repeat("a", n)\nh = find(s, repeat("a", n/2)+"b")', 40000)
p('text compare', 'let xs = map(range(0, n), i => repeat("p", 20)+str((i*7919)%n))\nsort(xs)\nh = len(xs)')
p('join', 'h = len(join(map(range(0, n), i => str(i)), ","))', 400000)
p('array of rows', 'let a: [[int]] = []\nfor i in 0..n { push(a, [i]) }\nfor r in a { h += r[0] }', 400000)
p('array pop front', 'let a = array(n, 1)\nwhile len(a)>0 { h += remove(a, 0) }')
p('array cut front', 'var a = array(n, 1)\nwhile len(a)>0 { a = a[1..]\nh++ }')
p('array insert front', 'let a: [int] = []\nfor i in 0..n { insert(a, 0, i) }\nh = len(a)')
for k, e in {'sorted': 'i', 'reversed': 'n-i', 'equal': '7', 'two': 'i%2', 'organ pipe': 'min(i, n-i)', 'saw': 'i%1000', 'random': '(i*7919)%n'}.items():
    p('sort ' + k, f'let a = map(range(0, n), i => {e})\nsort(a)\nh = a[n/2]', 400000)
    p('sort by ' + k, f'let a = map(range(0, n), i => {e})\nsort_by(a, x => -x)\nh = a[n/2]', 200000)
p('filter in place', 'var a = map(range(0, n), i => i)\nfor k in 0..20 { a = filter(a, x => x%20!=k) }\nh = len(a)', 200000)
p('list', 'var l: L? = none\nfor i in 0..n { l = L { v: i, next: l } }\nvar at = l\nwhile true { if let x = at { h += x.v\nat = x.next } else { break } }', 400000, 'struct L { v: int, next: L? }')
p('array of values', 'let a = array(n, V { x: 1, y: 2 })\nfor i in 0..n { a[i].x += i }\nfor v in a { h += v.x%3 }', 1000000, 'value struct V { x: int, y: int }')
p('fixed array in a value', 'let a = array(n, 0)\nlet g = G { a: a }\nfor i in 0..n { bump(g, i) }\nh = g.a[5]', 1000000, 'struct G { a: [int] }\nfn bump(g: G, i: int) { g.a[i] += 1 }')
p('reverse', 'let a = map(range(0, n), i => i)\nreverse(a)\nh = a[0]', 1000000)
p('print', 'for i in 0..n { print(i) }', 200000)
only = sys.argv[2] if len(sys.argv) > 2 else ''
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['cc', '-O1', '-w', os.path.dirname(os.path.abspath(__file__)) + '/peak.c', '-o', d + '/peak'], check=True)
    for name, (body, n, top) in P.items():
        if only not in name: continue
        text = f'use time\n{top}\nfn main() {{\nlet n = int(args()[0])\nvar h = 0\nlet t0 = time.now()\n{body}\nprint("")\nprint($"T {{time.now()-t0}} {{h%1000}}")\n}}\n'
        open(d + '/p.fdg', 'w').write(text)
        b = subprocess.run([C, 'build', 'p.fdg', '-o', 'p'], cwd=d, capture_output=True, text=True)
        if b.returncode: print('REFUSED', name, re.findall(r'"message":"(.*?)","at"(.*?),', b.stdout)[:2]); continue
        t = []
        for k in (n, 4 * n):
            try: r = subprocess.run(['./p', str(k)], cwd=d, capture_output=True, text=True, timeout=30)
            except subprocess.TimeoutExpired: t.append(30.0); break
            m = re.search(r'^T (\S+)', r.stdout, re.M)
            if not m: print('ERROR', name, r.stderr[:200]); break
            t.append(float(m[1]))
        if len(t) == 2:
            slow = t[1] > .02 and t[1] > 8 * max(t[0], .001)
            if slow or only: print('GROWS' if slow else 'ok', name, 'n', n, [round(x, 4) for x in t], 'times', round(t[1] / max(t[0], 1e-6), 1), flush=True)
        else: print('SLOW', name, 'n', n, t)
print(len(P), 'operations')
