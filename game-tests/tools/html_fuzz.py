#!/usr/bin/env python3
"""Random templates for html.render against a model in Python. Usage: html_fuzz.py FLEDGE FROM TO"""
A `{{` or `{{{` that the plain text makes beside a tag is open to reading: such texts differ and are no fault.
import json, random, re, subprocess, sys, tempfile
SRC = '''use html
use json
fn main() {
	for l in split(read_file(args()[0]), "\\n") {
		if l=="" {
			continue
		}
		let c = json.read({str: str}, l) ?? {}
		let data: {str: str} = {}
		for k in keys(c) {
			if k!="T" {
				data[k] = c[k]
			}
		}
		match html.render(c["T"], data) {
			ok(v) => print(json.write(v))
			err(e) => print("err "+json.write(e))
		}
	}
}
'''
def esc(s):
    for a, b in ('&', '&amp;'), ('<', '&lt;'), ('>', '&gt;'), ('"', '&quot;'), ("'", '&#39;'): s = s.replace(a, b)
    return s
NAMES = ['a', 'b', 'e', 'long_name', 'x-y']
def tree(r, d=0):
    out = []
    for _ in range(r.randrange(5)):
        k = r.randrange(6)
        if k < 2: out.append(r.choice(['x', '<b>', ' ', '{', '}', '} }', '&', 'é', '\n', '{ {', '"', '} ']))
        elif k == 2: out.append(('v', r.choice(NAMES)))
        elif k == 3: out.append(('r', r.choice(NAMES)))
        elif d < 4: out.append((r.choice('#^'), r.choice(NAMES), tree(r, d + 1)))
    return out
def show(t, r):
    s = ''
    sp = lambda: r.choice(['', '', ' ', '  '])
    for x in t:
        if isinstance(x, str): s += x
        elif x[0] == 'v': s += '{{' + sp() + x[1] + sp() + '}}'
        elif x[0] == 'r': s += '{{{' + sp() + x[1] + sp() + '}}}'
        else: s += '{{' + x[0] + sp() + x[1] + sp() + '}}' + show(x[2], r) + '{{/' + sp() + x[1] + sp() + '}}'
    return s
def want(t, data):
    s = ''
    for x in t:
        if isinstance(x, str): s += x
        elif x[0] == 'v': s += esc(data[x[1]])
        elif x[0] == 'r': s += data[x[1]]
        elif (data[x[1]] != '') == (x[0] == '#'): s += want(x[2], data)
    return s
def main():
    fledge, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    cs = []
    for s in range(lo, hi):
        r = random.Random(s)
        while True:
            t = tree(r)
            text = show(t, r)
            # braces of the text beside a tag are open to reading
            if not re.search(r'(?<!\{)\{\{\{\{|\}\}\}\}|(?:^|[^{])\{\{\{(?! *[a-z_-]+ *\}\}\})|(?<!\{)\{\{\{[^{}]*\}\}(?!\})|(?<!\{)\{\{[^{}]*\}\}\}', text): break
        data = {n: r.choice(['', '', '<i>', 'a&b', '{{a}}', '"q\'', 'é', '{{/a}}', '}']) for n in NAMES}
        cs.append((s, text, data, want(t, data)))
    with tempfile.TemporaryDirectory() as d:
        open(d + '/h.fdg', 'w').write(SRC)
        open(d + '/c', 'w').write('\n'.join(json.dumps({'T': c[1], **c[2]}) for c in cs))
        p = subprocess.run([fledge, 'run', d + '/h.fdg', d + '/c'], capture_output=True, text=True)
    lines = p.stdout.split('\n')
    bad = 0
    for i, (s, text, data, w) in enumerate(cs):
        l = lines[i] if i < len(lines) else 'missing ' + (p.stderr + p.stdout)[-300:]
        if l.startswith(('err', 'missing')) or json.loads(l) != w:
            bad += 1
            if bad < 8: print(f'seed {s}: {text!r} {data}\n  fledge {l}\n  model  {json.dumps(w)}')
    print(len(cs), 'templates,', bad, 'differ')
main()
