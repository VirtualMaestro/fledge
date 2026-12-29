#!/usr/bin/env python3
"""Programs that delete structs, arrays and maps of a changing graph, against a model in Python that knows what is deleted:
delete_model.py FLEDGE SEED COUNT [asan]. A use of a deleted object must stop `run` and `--interpret` with FDG1035 after the
same output; a program without one must print the same in release too (with `asan`: under ASan)."""
import os, random, re, subprocess, sys, tempfile
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); asan = 'asan' in sys.argv
class Dead(Exception): pass
class Stop(Exception): pass
class N:
    def __init__(s, k): s.__dict__.update(dead=False, f=dict(id=k, name=f'n{k}', next=None, prev=None, kids=A(), tags=M(), x=k/2, val=k*3))
    def __getattr__(s, a):
        if s.__dict__['dead']: raise Dead
        return s.f[a]
    def __setattr__(s, a, v):
        if s.__dict__['dead']: raise Dead
        s.f[a] = v
class A:
    def __init__(s, l=()): s.l = list(l); s.dead = False
    def push(s, x):
        if s.dead: raise Dead
        s.l.append(x)
class M:
    def __init__(s): s.d = {}; s.dead = False
    def set(s, k, x):
        if s.dead: raise Dead
        s.d[k] = x
def delete(o):
    if o is None: return
    if o.dead: raise Dead
    if isinstance(o, N): o.__dict__['dead'] = True
    else: o.dead = True; (o.l if isinstance(o, A) else o.d).clear()
HEAD = '''value struct V {
	v: int
}

struct Node {
	id: int
	name: str
	next: Node?
	prev: Node?
	kids: [Node]
	tags: {str: int}
	at: vec2
	val: V
}

fn mk(k: int) -> Node {
	return Node { id: k, name: $"n{k}", next: none, prev: none, kids: [], tags: {}, at: vec2(float(k)*0.5), val: V { v: k*3 } }
}

fn show(n: Node) {
	print(n.id, n.name, len(n.kids), n.at.x, n.val.v, get(n.tags, "a", -1))
}

fn walk(n: Node, most: int) -> int {
	var c: Node? = n
	var s = 0
	for i in 0..most {
		if let x = c {
			s = (s*7+x.id)%100003
			c = x.next
		}
	}
	return s
}

'''
OUT = []
def show(n): OUT.append(f'{n.id} {n.name} {len(n.kids.l)} {n.x} {n.val} {n.tags.d.get("a", -1)}')
def walk(n, most):
    c, s = n, 0
    for _ in range(most):
        if c is not None: s = (s*7+c.id) % 100003; c = c.next
    return s
class G:
    """Lines of Fledge and of Python, side by side."""
    def __init__(s, r): s.r = r; s.f = []; s.p = []; s.n = 0
    def new(s): s.n += 1; return f'v{s.n}'
    def add(s, d, f, p):
        for x in f.split('\n'): s.f.append('\t'*d+x)
        for x in p.split('\n'): s.p.append('    '*d+x)
    def body(s, d, depth, live):
        """live: names of Node variables of this block"""
        r = s.r
        for _ in range(r.randint(2, 5)):
            c = r.randrange(26); v = s.new(); k = r.randint(0, 9); e = r.choice([str(k), f'i+{k}', f'i*{k}'])
            x = r.choice(live) if live else None
            if c < 4 or x is None and c < 14:
                s.add(d, f'let {v} = mk({e})', f'{v} = N({e})'); live.append(v)
                if r.random() < .7: s.add(d, f'push(pool, {v})', f'pool.push({v})')
            elif c == 4: s.add(d, f'{x}.name = $"{{{x}.id}}-{{i}}"', f'{x}.name = f"{{{x}.id}}-{{i}}"')
            elif c == 5: s.add(d, f'if len(pool)>0 {{ {x}.next = pool[({e})%len(pool)] }}', f'if len(pool.l) > 0: {x}.next = pool.l[({e}) % len(pool.l)]')
            elif c == 6: s.add(d, f'if len(pool)>0 {{ push({x}.kids, pool[({e})%len(pool)]) }}', f'if len(pool.l) > 0: {x}.kids.push(pool.l[({e}) % len(pool.l)])')
            elif c == 7: s.add(d, f'{x}.tags["a"] = {e}', f'{x}.tags.set("a", {e})')
            elif c == 8: s.add(d, f'show({x})', f'show({x})')
            elif c == 9: s.add(d, f'print(walk({x}, 5))', f'OUT.append(str(walk({x}, 5)))')
            elif c == 10: s.add(d, f'let {v} = {x}.next\n{x}.next = none\ndelete {v}', f'{v} = {x}.next\n{x}.next = None\ndelete({v})')
            elif c == 11: s.add(d, f'delete {x}.kids\n{x}.kids = []', f'delete({x}.kids)\n{x}.kids = A()')
            elif c == 12: s.add(d, f'let {v} = {x}.tags\n{x}.tags = {{"a": {e}}}\ndelete {v}', f'{v} = {x}.tags\n{x}.tags = M(); {x}.tags.d["a"] = {e}\ndelete({v})')
            elif c == 13 and r.random() < .4: s.add(d, f'delete {x}', f'delete({x})'); live.remove(x)
            elif c == 14: s.add(d, f'if len(pool)>3 {{\n\tlet {v} = remove(pool, ({e})%len(pool))\n\tdelete {v}\n}}', f'if len(pool.l) > 3:\n    {v} = pool.l.pop(({e}) % len(pool.l))\n    delete({v})')
            elif c == 15: s.add(d, f'if len(pool)>0 {{\n\tlet {v} = ({e})%len(pool)\n\tlet o{v} = pool[{v}]\n\tpool[{v}] = mk({e})\n\tdelete o{v}\n}}', f'if len(pool.l) > 0:\n    {v} = ({e}) % len(pool.l)\n    o{v} = pool.l[{v}]\n    pool.l[{v}] = N({e})\n    delete(o{v})')
            elif c == 16: s.add(d, f'if len(pool)>0 {{ m[({e})%4] = pool[({e})%len(pool)] }}', f'if len(pool.l) > 0: m.set(({e}) % 4, pool.l[({e}) % len(pool.l)])')
            elif c == 17: s.add(d, f'if has(m, ({e})%4) {{\n\tlet {v} = m[({e})%4]\n\tremove(m, ({e})%4)\n\tdelete {v}\n}}', f'if ({e}) % 4 in m.d:\n    {v} = m.d.pop(({e}) % 4)\n    delete({v})')
            elif c == 18: s.add(d, f'if let {v} = get(m, ({e})%4) {{ show({v}) }}' if False else f'if has(m, ({e})%4) {{ show(m[({e})%4]) }}', f'if ({e}) % 4 in m.d: show(m.d[({e}) % 4])')
            elif c == 19: s.add(d, f'let {v} = mk({e})\nif len(pool)>0 {{\n\tlet p{v} = pool[len(pool)-1]\n\tp{v}.next = {v}\n\t{v}.prev = p{v}\n}}\npush(pool, {v})', f'{v} = N({e})\nif len(pool.l) > 0:\n    p{v} = pool.l[-1]\n    p{v}.next = {v}\n    {v}.prev = p{v}\npool.push({v})'); live.append(v)
            elif c == 20 and depth > 0:
                w = r.choice([1, 2, 3, 12])
                s.add(d, f'for j{v} in 0..{w} {{', f'for j{v} in range({w}):'); s.body(d+1, depth-1, list(live)); s.add(d, '}', '    pass')
            elif c == 21 and depth > 0:
                s.add(d, f'if ({e})%3==0 {{', f'if ({e}) % 3 == 0:'); s.body(d+1, depth-1, list(live)); s.add(d, '}', '    pass')
            elif c == 22:
                # an owner that throws all out, inner ones first
                s.add(d, f'let {v} = [mk({e}), mk({e}+1)]\npush({v}[0].kids, mk(5))\nshow({v}[0])\nfor q in {v} {{\n\tfor z in q.kids {{ delete z }}\n\tdelete q.kids\n\tdelete q\n}}\ndelete {v}', f'{v} = A([N({e}), N({e}+1)])\n{v}.l[0].kids.push(N(5))\nshow({v}.l[0])\nfor q in {v}.l:\n    for z in q.kids.l: delete(z)\n    delete(q.kids)\n    delete(q)\ndelete({v})')
            elif c == 23: s.add(d, f'if len(pool)>6 {{\n\tpool = filter(pool, q => q.id%2==0)\n}}', f'if len(pool.l) > 6: pool = A([q for q in pool.l if q.id % 2 == 0])')
            elif c == 24: s.add(d, f'if len(pool)>4 {{\n\tlet {v} = pop(pool)\n\tshow({v})\n\tif let p{v} = {v}.prev {{ p{v}.next = none }}\n\tdelete {v}\n}}', f'if len(pool.l) > 4:\n    {v} = pool.l.pop()\n    show({v})\n    p{v} = {v}.prev\n    if p{v} is not None: p{v}.next = None\n    delete({v})')
            elif c == 25: s.add(d, f'let {v} = new_one(pool, m, {e})\nshow({v})', f'{v} = new_one(pool, m, {e})\nshow({v})'); live.append(v)
def prog(r):
    g = G(r)
    g.add(0, 'fn new_one(pool: [Node], m: {int: Node}, i: int) -> Node {\n\tlet w = mk(i+20)', 'def new_one(pool, m, i):\n    w = N(i+20)')
    k = r.randrange(4)
    if k > 0: g.add(1, 'if len(pool)>0 { w.next = pool[i%len(pool)] }', 'if len(pool.l) > 0: w.next = pool.l[i % len(pool.l)]')
    if k > 1: g.add(1, 'push(pool, w)', 'pool.push(w)')
    if k > 2: g.add(1, 'let t = mk(3)\nt.name = "gone"\ndelete t', 't = N(3)\nt.name = "gone"\ndelete(t)')
    g.add(1, 'return w', 'return w'); g.add(0, '}\n', '')
    g.add(0, 'fn main() {\n\tvar pool: [Node] = []\n\tlet m: {int: Node} = {}', 'def main():\n    pool, m = A(), M()')
    for _ in range(r.randint(1, 3)):
        g.add(1, f'for i in 0..{(w := r.choice([1, 3, 6, 20]))} {{', f'for i in range({w}):'); g.body(2, 2, []); g.add(1, '}', '    pass')
    g.add(1, 'print("end", len(pool))\nfor q in pool { show(q) }', 'OUT.append(f"end {len(pool.l)}")\nfor q in pool.l: show(q)')
    g.add(0, '}', '')
    return HEAD+'\n'.join(g.f)+'\n', '\n'.join(g.p)
def norm(t): return [re.sub(r'(-?\d+)\.0\b', r'\1.0', x) for x in t.split('\n') if x]
d = tempfile.mkdtemp(); st = dict(ok=0, dead=0, refused=0, bad=0)
def sh(c, **k): return subprocess.run(c, capture_output=True, text=True, timeout=300, **k)
for k in range(seed, seed+n):
    f, p = prog(random.Random(k)); OUT.clear(); dead = False; env = dict(globals())
    try: exec(p, env); env['main']()
    except Dead: dead = True
    want = [x for x in OUT]; path = f'{d}/d{k}.fdg'; open(path, 'w').write(f); why = None
    c = sh([fl, 'check', path])
    if '"ok":false' in c.stdout:
        if 'FDG0036' in c.stdout and all(x in ('FDG0036',) for x in re.findall(r'"code":"(FDG[01]\d+)"', c.stdout)): st['refused'] += 1; os.remove(path); continue
        print(k, 'refused', c.stdout[:300]); st['bad'] += 1; continue
    for m in ['run', 'interpret']:
        x = sh([fl, 'run']+(['--interpret'] if m == 'interpret' else [])+[path]); got = [y for y in x.stdout.split('\n') if y and not y.startswith('{"ok"')]
        if got != want or ('FDG1035' in x.stdout+x.stderr) != dead or (x.returncode == 0) == dead: why = f'{m}: exit {x.returncode}, {len(got)} lines of {len(want)}, model dead {dead}: {(x.stdout+x.stderr)[-250:]}'; break
    if not why:
        b = sh([fl, 'build', '--release', path, '-o', f'{d}/p'] + (['--emit-c', f'{d}/p.c'] if asan else []))
        if b.returncode: why = 'release build: '+(b.stdout+b.stderr)[:300]
        else:
            if asan:
                b = sh(['clang', '-g', '-O1', '-w', '-fsanitize=address,undefined', '-fno-sanitize=alignment', f'{d}/p.c', '-o', f'{d}/p', '-lm', '-lpthread', '-ldl'])
                if b.returncode: why = 'asan build: '+b.stderr[:300]
            x = sh([f'{d}/p'], env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'})
            if not why and (not dead and (x.returncode or [y for y in x.stdout.split('\n') if y] != want) or 'Sanitizer' in x.stderr or x.returncode < 0): why = f'release: exit {x.returncode} {(x.stdout+x.stderr)[-600:]}'
    if why: st['bad'] += 1; print(k, path, why)
    else: st['dead' if dead else 'ok'] += 1; os.remove(path)
print(st)
