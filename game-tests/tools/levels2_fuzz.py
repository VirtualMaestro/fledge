#!/usr/bin/env python3
"""levels_fuzz.py COMPILER FROM TO [run|release|asan]: a loop over levels with a loop over frames in it. Functions called in the
frames take items out, replace and add some; a value of the level (`let first = w.us[k]`) is used after the frames. The
programs give few values a second place, so that the loops may free. Output as --interpret. SHOW=1 prints FROM."""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else 'run'
HEAD = '''struct U {
	id: int
	name: str
}
struct W {
	us: [U]
	ts: [str]
	gs: [[int]]
	mu: {int: U}
	mt: {str: int}
	grid: [int]
	title: str
	boss: U
}
struct Box {
	u: U
	n: int
}
fn unit(i: int) -> U = U { id: i, name: $"unit {i}" }
'''
TAKE = [
    'for k in 0..len(w.us) {\n\t\tif w.us[k].id==i {\n\t\t\tremove(w.us, k)\n\t\t\treturn\n\t\t}\n\t}',
    'if len(w.us)>2 { remove(w.us, 0) }', 'if len(w.us)>3 { pop(w.us) }', 'while len(w.us)>4 { remove(w.us, i%len(w.us)) }',
    'if len(w.ts)>2 { remove(w.ts, 0) }', 'if len(w.gs)>2 { pop(w.gs) }', 'remove(w.gs, 0)\n\tpush(w.gs, [i, 7])', 'remove(w.mu, i-2)', 'remove(w.mt, $"key {i-3}")',
    'for k in keys(w.mu) { if k<i-3 { remove(w.mu, k) } }', 'let u = remove(w.us, 0)\n\tw.boss.id += u.id\n\tpush(w.us, unit(i))',
]
PUT = ['push(w.us, unit(i))', 'push(w.us, unit(i+1))', 'push(w.ts, $"text {i}")', 'push(w.gs, [i, i*2, 5])', 'w.mu[i] = unit(i)', 'w.mt[$"key {i}"] = i', 'w.grid = [i, i+1, i+2]', 'w.grid = [i, i+1, i+2]',
    'w.title = $"title {i}"', 'w.boss = unit(i*2)', 'w.gs[0] = [i]', 'w.us[len(w.us)-1] = unit(i+3)', 'w.boss.name = $"boss {i}"', 'w.ts[0] = $"first {i}"']
HOLD = [
    ('let {h} = w.us[len(w.us)-1]', '{h}.name'), ('let {h} = w.us[0]', '{h}.name'), ('var {h} = w.us[len(w.us)-1]', '{h}.name'), ('let {h} = w.boss', '{h}.name'), ('let {h} = w.boss.name', '{h}'),
    ('let {h} = w.ts[len(w.ts)-1]', '{h}'), ('let {h} = w.gs[0]', '{h}[0]'), ('let {h} = w.grid', '{h}[0]'), ('let {h} = w.title', '{h}'), ('let {h} = Box { u: w.us[len(w.us)-1], n: 1 }', '{h}.u.name'),
    ('let {h} = [w.us[0], w.us[len(w.us)-1]]', '{h}[1].name'), ('let {h} = keys(w.mt)', 'join({h}, "")'), ('let {h}: U? = w.us[len(w.us)-1]', '({h} ?? w.boss).name'),
    ('let {h}: fn() -> str = () => w.us[0].name', 'len({h}())>0'), ('let {h} = w.us', '{h}[0].name'), ('let {h} = slice(w.gs, 0, 1)', '{h}[0][0]'), ('let {h} = copy(w.us)', '{h}[0].name'), ('let {h} = w.boss.name+"!"', '{h}'),
]


DIRECT = [t for t in TAKE if 'return' not in t and 'let u' not in t] + ['push(w.us, unit(i))', 'if len(w.us)>2 { remove(w.us, 0) }\n\tpush(w.us, unit(i))', 'if len(w.gs)>2 { remove(w.gs, 0) }\n\tpush(w.gs, [i])', 'if len(w.us)>2 { w.boss.id += remove(w.us, 0).id }\n\tpush(w.us, unit(i))', 'if len(w.us)>2 {\n\t\tlet t = remove(w.us, 0)\n\t\tif i%2==0 { push(w.us, t) }\n\t}\n\tpush(w.us, unit(i))', 'if len(w.ts)>2 { remove(w.ts, 0) }\n\tpush(w.ts, $"q {i}")', 'remove(w.mu, i-2)\n\tw.mu[i] = unit(i)', 'remove(w.mt, $"key {i-1}")\n\tw.mt[$"key {i}"] = i']


def prog(seed):
    r = random.Random(seed)
    fns, names = [], []
    kinds = r.sample(range(len(TAKE)), r.randint(1, 3))
    for n, k in enumerate(kinds):
        body = [TAKE[k]]
        q = r.random()
        if q < .3: body.insert(0, r.choice(PUT))
        elif q < .4 and 'return' not in TAKE[k]: body.append(r.choice(PUT))
        if names and r.random() < .5: body.insert(r.choice([0, 0, len(body)]) if 'return' not in TAKE[k] else 0, f'{r.choice(names)}(w, i)')
        fns.append(f'fn f{n}(w: W, i: int) {{\n\t' + '\n\t'.join(body) + '\n}\n')
        names.append(f'f{n}')
    put = r.sample(PUT, r.randint(0, 2)) + [r.choice(DIRECT).replace('\n\t', '\n\t\t\t') for _ in range(r.randint(1, 2))]
    frame = [f'{g}(w, i)' for g in r.sample(names, r.randint(1, len(names)))] + put
    r.shuffle(frame)
    frame = [f'if i%{r.randint(2, 4)}==0 {{ {x} }}' if r.random() < .25 else x for x in frame]
    if r.random() < .3: frame.append('w.boss.id += len(map(range(0, 9), k => [k, i]))')
    fill = ['if len(w.us)<3 { push(w.us, unit(i+50)) }', 'if len(w.gs)<2 { push(w.gs, [i]) }', 'if len(w.ts)<2 { push(w.ts, "t"+str(i)) }', 'if len(w.us)>12 { pop(w.us) }', 'if len(w.gs)>12 { pop(w.gs) }', 'if len(w.ts)>12 { pop(w.ts) }']
    holds = [(a.replace('{h}', f'h{k}'), b.replace('{h}', f'h{k}')) for k, (a, b) in enumerate(r.sample(HOLD, r.choice([0, 1, 1, 1, 2])))]
    n = r.choice([5, 9, 14])
    around, close, deep = [], [], 0
    q = r.random()
    if q < .12: around, close = ['for x in w.us {'], ['\tprint(x.name)', '\tif x.id%3!=1 { break }', '}']
    elif q < .2: around, close = ['if let x = first(w) {'], ['\tprint(x.name)', '}']
    elif q < .27: around, close = ['for x in w.gs {'], ['\tprint(x[0])', '\tif x[0]%2==0 { break }', '}']
    deep = 1 if around else 0
    loop = r.choice([f'for i in lv*{n}..lv*{n}+{n} {{', f'for i in lv*{n}..lv*{n}+{n} {{', None])
    lines = [r.choice(['push(w.us, unit(lv))', 'push(w.us, unit(lv*10))', 'w.boss = unit(lv+100)', 'push(w.ts, $"level {lv}")', 'w.gs[0] = [lv, 1]', 'w.grid = [lv]'])] if r.random() < .8 else []
    lines += [a for a, _ in holds] + around
    t = '\t' * deep
    lines += [t + loop] if loop else [t + f'var i = lv*{n}', t + f'while i<lv*{n}+{n} {{']
    lines += [t + '\t' + x for x in frame + fill] + ([t + '\ti += 1'] if not loop else []) + [t + '}'] + close
    lines += [f'print({b})' for _, b in holds]
    show = 'print(sum(map(w.us, u => u.id)), join(map(w.us, u => u.name), ","), join(w.ts, ","), len(w.mu), len(w.mt), sum(map(w.gs, g => sum(g))), sum(w.grid), w.title, w.boss.name, w.boss.id)'
    ind = lambda ls, k: ''.join('\t' * k + l + '\n' for l in ls)
    new = 'W { us: [unit(1), unit(2), unit(3)], ts: ["a"+str(0), "b"], gs: [[1], [2]], mu: {}, mt: {}, grid: [0], title: "", boss: unit(0) }'
    q = r.random()*.5+.5
    main = f'\tlet w = {new}\n'
    if q < .4: main += '\tfor lv in 0..4 {\n' + ind(lines + [show], 2) + '\t}\n'
    elif q < .7:
        fns.append('fn play(w: W, lv: int) {\n' + ind(lines, 1) + '}\n')
        main += '\tfor lv in 0..4 {\n\t\tplay(w, lv)\n\t\t' + show + '\n\t}\n' if r.random() < .6 else ''.join(f'\tplay(w, {k})\n\t{show}\n' for k in range(3))
    else:
        fns.append('fn play(w: W, from: int) {\n\tfor lv in from..from+3 {\n' + ind(lines + [show], 2) + '\t}\n}\n')
        main += '\tfor k in 0..3 { play(w, k*3) }\n'
    return HEAD + 'fn first(w: W) -> U? = w.us[0]\n' + ''.join(fns) + 'fn main() {\n' + main + '}\n'


def run(c, d, t=30):
    try:
        r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=dict(os.environ, ASAN_OPTIONS='detect_leaks=0'))
        return r.returncode, r.stdout, r.stderr[-800:]
    except subprocess.TimeoutExpired:
        return 'slow', '', ''


def one(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/x.fdg', 'w').write(prog(seed))
        w = run([C, 'run', '--interpret', 'x.fdg'], d)
        if '"errors"' in w[1]: return seed, 'refused ' + w[1][:300]
        if MODE == 'run': g = run([C, 'run', 'x.fdg'], d)
        else:
            b = run([C, 'build', '--release', 'x.fdg', '-o', 'x', '--emit-c', 'x.c'], d, 90)
            if b[0]: return seed, 'WRONG build ' + b[1][:200]
            if MODE == 'asan': run(['clang', '-O0', '-fwrapv', '-fsanitize=address', '-w', 'x.c', '-o', 'x', '-lm', '-pthread'], d, 90)
            g = run([d + '/x'], d)
        if g[:2] == w[:2]: return seed, 'ok' if w[0] == 0 else 'stops'
        o = run([os.path.dirname(C)+'/p214', 'run', 'x.fdg'], d)
        return seed, ('BOTH ' if o[:2] != w[:2] else 'WRONG ') + g[2][:200].replace('\n', ' ')


if os.environ.get('SHOW'):
    print(prog(A))
    sys.exit()
n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as x:
    for seed, r in x.map(one, range(A, B)):
        k = r.split()[0]
        n[k] = n.get(k, 0) + 1
        if k not in ('ok', 'stops') and n[k] < 6: print(seed, r)
print(n)
