#!/usr/bin/env python3
"""fledge fmt on files whose spaces were changed at random: fmt_fuzz.py FLEDGE SEED COUNT FILES...
fmt twice must give the same as once; words, strings, comments and lines must stay; indents and blanks around operators must not matter."""
import os, random, re, subprocess, sys, tempfile
fl, seed, n, files = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
TOK = re.compile(r'@"(?:""|[^"])*"|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/|[A-Za-z_][A-Za-z_0-9]*|[0-9][0-9A-Za-z_.]*|[ \t]+|\n|<<=|>>=|\.\.=?|=>|->|\?\?=?|&&=?|\|\|=?|[-+*/%&|^<>=!]=|<<|>>|.', re.S)
def shake(s, r, p):
    t = [m.group() for m in TOK.finditer(s)]; o = []
    for i, x in enumerate(t):
        if x[0] in ' \t':
            a, b = (t[i-1] if i else '\n'), (t[i+1] if i+1 < len(t) else '\n')
            if a == '\n' or b == '\n' or b.startswith('//'): o.append(x if r.random() > p else r.choice(['', ' ', '\t', '   ']) if not b.startswith('//') or a == '\n' else x)
            elif r.random() < p: o.append(r.choice([' ', '  ', '\t']))
            else: o.append(x)
        else: o.append(x)
    return ''.join(o)
def fmt(s):
    open(d+'/x.fdg', 'w').write(s); p = subprocess.run([fl, 'fmt', d+'/x.fdg'], capture_output=True, text=True)
    return (open(d+'/x.fdg').read(), None) if p.returncode == 0 else (None, p.stdout[:300])
bad = {}; r = random.Random(seed); done = 0
with tempfile.TemporaryDirectory() as d:
    for k in range(n):
        f = r.choice(files) if n < len(files) else files[k % len(files)]; s = open(f, encoding='utf-8', errors='replace').read()
        if '\r' in s: continue
        a, e = fmt(s)
        if a is None: continue
        done += 1
        def no(w, x, y=None):
            bad[w] = bad.get(w, 0)+1
            if bad[w] < 4:
                print('---', w, f, seed, k)
                if y is None: print(x)
                else:
                    for i, (p, q) in enumerate(zip(x.split('\n')+['<end>'], y.split('\n')+['<end>'])):
                        if p != q: print(f'  {i+1}: {p!r}\n  {i+1}: {q!r}'); break
        b, e = fmt(a)
        if a != b: no('twice', a, b or e)
        z = shake(s, r, r.choice([.05, .3, 1])); b, e = fmt(z)
        if b is None: no('refused', e+'\n'+'\n'.join(z.split('\n')[int(m.group(1))-1] for m in [re.search(r'"at":"(\d+)', e)] if m)); continue
        W = lambda t: [x.rstrip() if x[0] == '/' and x[1:2] == '/' else x for x in TOK.findall(t.rstrip('\n')) if x[0] not in ' \t']
        if W(z) != W(b): no('words', z, b)
        if W(s) != W(a): no('words of the file', s, a)
        L = lambda t: [re.match(r'\t*', x).group() for x in t.split('\n')]
        if L(a) != L(b): no('indent', a, b)
        c, e = fmt(b)
        if c != b: no('twice after spaces', b, c)
print(done, 'files', bad)
