#!/usr/bin/env python3
"""given_loops_fuzz.py COMPILER FROM TO [run|asan]: functions with loops, early returns and two arguments that store what they
get at times; small arrays and some over 4 KB. SHOW=1 prints program FROM."""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile, re
C = os.path.abspath(sys.argv[1])
PRE = '''struct Item { id: int, count: int, name: str, data: [int] }
struct Bag { items: [Item], slots: [Item?], olds: [Item], best: Item, cap: int, sum: int, m: {str: Item}, mi: {int: Item}, rows: [[Item]] }
fn item(i: int) -> Item = Item { id: i, count: 1, name: $"item {i}", data: map(range(0, SIZE+i%3), k => k+i) }
fn bag() -> Bag = Bag { items: [], slots: [none, none, none], olds: [], best: item(0), cap: 4, sum: 0, m: {}, mi: {}, rows: [[], []] }
fn waste(b: Bag, i: int) {
	let rows = map(range(0, 40), k => [k, i, k+i])
	b.sum = (b.sum+rows[3][1]%7+len(rows))%1000003
}
fn show(x: Item) -> str = $"{x.id}/{x.count}/{x.name}/{len(x.data)}/{sum(x.data)%9973}"
fn shows(a: [Item]) -> str = "["+join(map(a, x => show(x)), " ")+"]"
fn dump(b: Bag) -> str {
	var s = shows(b.items)+" s"
	for o in b.slots {
		if let y = o { s += " "+show(y) } else { s += " -" }
	}
	s += " o"+shows(b.olds)+" b "+show(b.best)+" m"
	for k in keys(b.m) { s += " "+k+"="+show(b.m[k]) }
	for k in keys(b.mi) { s += " "+str(k)+"="+show(b.mi[k]) }
	for r in b.rows { s += " r"+shows(r) }
	return s+" "+str(b.sum)
}
'''
TOUCH = '''		for y in b.items {
			y.count += 1
			push(y.data, i)
		}
		for o in b.slots {
			if let y = o {
				y.count += 10
				y.data[0] += 1
			}
		}
		for y in b.olds { y.count += 100 }
		b.best.count += 1000
		for k in keys(b.m) { b.m[k].count += 5 }
		for k in keys(b.mi) { b.mi[k].count += 7 }
		for r in b.rows {
			for y in r { y.count += 3 }
		}
		if len(b.items)>6 { b.items = b.items[3..] }
		if len(b.olds)>5 { b.olds = [] }
		if i%9==4 { b.slots[i%3] = none }
		if len(b.m)>4 { b.m = {} }
		if len(b.mi)>4 { b.mi = {} }
		if len(b.rows[0])>5 { b.rows[0] = [] }
		if len(b.rows[1])>5 { b.rows = [[], []] }
'''
A, B = int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
RET = {'': [''], 'bool': ['true', 'false', 'x.id%2==0'], 'int': ['k', 'len(b.items)', '-1', 'x.count'], 'str': ['"s"', '$"r{k}"', 'x.name'], 'Item': ['item(k)', 'item(k+1)'], 'Item?': ['none', 'item(k)'], 'int!': ['k', '1'], '[int]': ['[k]', 'range(0, k%5)']}
class G:
    def __init__(s, seed):
        s.r = random.Random(seed); s.n = 0
    def cond(s, vars='xk'):
        c = ['k%3==1', 'len(b.items)>=b.cap', 'b.sum%2==0', 'len(b.olds)>2', 'k%4==0']
        if 'x' in vars: c += ['x.id%3==0', 'x.count>1', 'len(x.name)>6', 'x.id%2==1']
        if 'j' in vars: c += ['j==1', 'b.slots[j]==none', 'j==x.id%3', 'j>0']
        return s.r.choice(c)
    def store(s, v, inloop):
        o = [f'push(b.items, {v})', f'b.best = {v}', f'if len(b.items)>0 {{ b.items[{v}.id%len(b.items)] = {v} }} else {{ push(b.items, {v}) }}', f'b.m["k"] = {v}', f'b.mi[k%4] = {v}', f'push(b.rows[{v}.id%2], {v})', f'b.rows[0] = [{v}]', f'b.olds = [{v}, item(k)]', f'insert(b.items, 0, {v})', f'b.slots[{v}.id%3] = {v}', f'b.slots[k%3] = {v}', f'push(b.olds, {v})']
        if inloop: o += [f'b.slots[j] = {v}'] * 4
        return s.r.choice(o)
    def ret(s, t):
        v = s.r.choice(RET[t])
        if t == 'int!' and s.r.random() < .3: return 'fail("no")'
        return ('return ' + v).rstrip()
    def read(s, v):
        return s.r.choice([f'b.sum = (b.sum+{v}.count)%1000003', f'b.sum = (b.sum+len({v}.name)+{v}.data[0])%1000003', f'{v}.count += 1', f'sort({v}.data)', f'b.sum = (b.sum+len({v}.data))%1000003'])
    def func(s, name):
        r = s.r
        t = r.choice(list(RET))
        two = r.random() < .3
        L = []
        if r.random() < .6: L.append(f'if {s.cond()} {{ {s.ret(t)} }}')
        if r.random() < .4: L.append(s.read('x'))
        if two and r.random() < .5: L.append(s.read('y'))
        q = r.random()
        if q < .2: L.append(s.store('x', False))
        elif q < .4: L += [f'if {s.cond()} {{', '\t' + s.store('x', False), '} else {', '\t' + r.choice([s.store('x', False), 'b.sum += 1', s.ret(t)]), '}']
        else:
            head = r.choice(['for j in 0..len(b.slots) {', 'for j in 0..len(b.slots) {', 'var j = -1\nwhile j<2 {\n\tj += 1'])
            L += head.split('\n')
            if r.random() < .5: L.append('\tlet tmp = map(range(0, 20), q => [q, j])\n\tb.sum = (b.sum+len(tmp))%1000003')
            if r.random() < .5: L.append(f'\tif {s.cond("xkj")} {{ {r.choice(["continue", "continue", "break"])} }}')
            inner = [s.store('x', True)]
            if r.random() < .3: inner.append('b.sum += 1')
            if r.random() < .3: inner.append(f'if {s.cond("kj")} {{ {r.choice(["continue", "break"])} }}')
            inner.append(s.ret(t))
            if r.random() < .7: L += [f'\tif {s.cond("xkj")} {{'] + ['\t\t' + l for l in inner] + ['\t}']
            else: L += ['\t' + l for l in inner]
            L.append('}')
            if r.random() < .5: L.append(r.choice([s.store('x', False), f'if {s.cond()} {{ {s.store("x", False)} }}']))
        if two:
            L.append(r.choice([f'if {s.cond("k")} {{ {s.store("y", False)} }}', s.read('y'), s.store('y', False), f'if y.id%2==0 {{ {s.ret(t)} }}\n{s.store("y", False)}']))
        if two and t == 'Item' and r.random() < .5: L.append('return y')
        if t and not L[-1].startswith(('return', 'fail')): L.append(s.ret(t))
        if t == 'Item?' and r.random() < .3: L[-1] = 'return none'
        body = '\n'.join('\t' + l for x in L for l in x.split('\n'))
        return (name, t, two), f'fn {name}(b: Bag, x: Item, {"y: Item, " if two else ""}k: int)' + (f' -> {t}' if t else '') + ' {\n' + body + '\n}\n'
    def call(s, f):
        r = s.r
        name, t, two = f
        out = []
        def arg():
            q = r.random()
            if q < .5: return r.choice(['item(i)', 'item(i+1)', 'item(i*3%7)', 'Item { id: i, count: 2, name: "lit", data: [i, 1, 2] }'])
            if q < .85:
                s.n += 1; v = f'v{s.n}'
                out.append(f'let {v} = item(i+{s.n})')
                for _ in range(r.choice([0, 1])): out.append(r.choice([f'{v}.count = i%5', f'push({v}.data, i)', f'b.sum = (b.sum+len({v}.name))%1000003', f'{v}.data[0] = 3']))
                return v
            return r.choice(['b.best', 'b.items[0]'])
        a = arg()
        c = f'{name}(b, {a}, {arg() + ", " if two else ""}{r.choice(["i", "i+1", "i*2"])})'
        s.n += 1; rv = f'r{s.n}'
        use = {'': [c], 'bool': [c, f'if {c} {{ b.sum += 1 }}', f'if !{c} {{ b.items = [] }}', f'let {rv} = {c}'], 'int': [c, f'b.sum = (b.sum+{c})%1000003', f'let {rv} = {c}'], 'str': [f'b.sum = (b.sum+len({c}))%1000003', f'b.best.name = {c}'],
               'Item': [f'let {rv} = {c}\npush(b.olds, {rv})', f'b.best = {c}', f'let {rv} = {c}\nb.sum = (b.sum+{rv}.count)%1000003', c], 'Item?': [f'if let {rv} = {c} {{ push(b.rows[1], {rv}) }}', f'b.slots[i%3] = {c}', c],
               'int!': [f'b.sum = (b.sum+({c}??3))%1000003', f'if let {rv} = {c} {{ b.sum += {rv}%7 }} else e {{ b.sum += len(e) }}'], '[int]': [f'b.best.data = {c}', f'let {rv} = {c}\nb.sum = (b.sum+len({rv}))%1000003']}[t]
        c = r.choice(use)
        q = r.random()
        if q < .12: c = f'if i%3!=1 {{\n' + '\n'.join('\t' + l for l in c.split('\n')) + '\n}'
        elif q < .22 and not any(a == o.split()[1] for o in out if o.startswith('let')): c = 'for j in 0..2 {\n' + '\n'.join('\t' + l for l in c.split('\n')) + '\n}'
        elif q < .35 and t in ('bool', 'int') and '\n' not in c: c = f'let m{s.n} = map(range(0, 2), q => {name}(b, {a}, {arg() + ", " if two else ""}q))'
        out += c.split('\n')
        if a.startswith('v') and r.random() < .2: out.append(r.choice([f'b.sum = (b.sum+{a}.count)%1000003', f'push(b.olds, {a})']))
        return out
    def prog(s, rounds, size):
        r = s.r
        fns, text, body = [], '', []
        for n in range(r.randint(1, 3)):
            f, c = s.func(f'f{n}'); fns.append(f); text += c
        for _ in range(r.randint(1, 3)): body += s.call(r.choice(fns))
        if r.random() < .25:
            text += 'fn act(b: Bag, i: int) {\n' + '\n'.join('\t' + l for l in s.call(r.choice(fns))) + '\n}\n'
            body.append('act(b, i)')
        body.insert(0, 'if len(b.items)==0 { push(b.items, item(i+20)) }')
        if r.random() < .2: body.append(r.choice(['let q_ = item(i+9)\nlet w_ = q_\nb.best = w_', 'push(b.olds, b.best)', 'b.slots[i%3] = b.items[0]', 'let h_ = b.best\nb.sum = (b.sum+h_.count)%1000003']))
        body = '\n'.join('\t\t' + l for x in body for l in x.split('\n'))
        return (PRE + text + f'fn main() {{\n\tlet b = bag()\n\tfor i in 0..{rounds} {{\n\t\twaste(b, i)\n{body}\n{TOUCH}\t\twaste(b, i)\n\t\tprint(dump(b))\n\t}}\n}}\n').replace('SIZE', str(size))
def make(seed):
    return G(seed).prog(int(os.environ.get('ROUNDS', '25')), (1500 if seed % 4 == 1 else 6000) if seed % 2 else 3)
if os.environ.get('SHOW'):
    print(make(A)); sys.exit()
env = dict(os.environ, ASAN_OPTIONS='detect_leaks=0', FLEDGE_THREADS='1')
env.pop('ANTHROPIC_BASE_URL', None); env.pop('OPENAI_BASE_URL', None)
def run(c, d, t=60):
    try:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=env)
        return r.returncode, r.stdout[-4000:], r.stderr[-800:]
    except subprocess.TimeoutExpired:
        return 'slow', '', ''
def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(make(seed))
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if w[0] == 'slow': return seed, 'slow', ''
        if '"errors"' in w[1]: return seed, 'refused', w[1][:300]
        if MODE == 'run':
            g = run([C, 'run', 'x.fdg'], d)
            cp = ''
        else:
            b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 120)
            if b[0]: return seed, 'WRONG', 'build ' + b[1][:200]
            cp = ','.join(sorted(set(re.findall(r'static [^;(]*\b(f_f\d_\d+)\(', open(d + '/x.c').read()))))
            b = run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'x', '-lm', '-pthread'], d, 120)
            if b[0]: return seed, 'refused', 'clang ' + b[2][:200]
            g = run([d + '/x'], d)
        if g[0] == 'slow': return seed, 'slow', ''
        if (g[0] == 0) != (w[0] == 0) or g[1] != w[1]: return seed, 'WRONG', f'{w[0]} {g[0]} {g[2][:300]}'
        return seed, ('ok' if w[0] == 0 else 'stopped') + ('+copy' if cp else ''), w[1][-150:] if w[0] else ''
n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '2'))) as x:
    for seed, k, more in x.map(one, range(A, B)):
        n[k] = n.get(k, 0) + 1
        if k == 'WRONG' or k not in ('ok', 'ok+copy', 'slow', 'stopped', 'stopped+copy') and n[k] < 6: print(seed, k, more.replace('\n', ' ')[:300], flush=True)
        if k.startswith('stopped') and n[k] < 4: print(seed, k, more.replace('\n', ' ')[-200:], flush=True)
print(n)
