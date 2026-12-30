#!/usr/bin/env python3
"""shuffle_items.py COMPILER SEED FILES...: the functions, types and tests of a file in another order must check, run and test the same.
Globals keep their order. PEAK=1: also the peak memory of `run` (needs /proc)."""
import sys, re, os, random, subprocess, json, resource
from concurrent.futures import ThreadPoolExecutor
F, seed, files = os.path.abspath(sys.argv[1]), int(sys.argv[2]), [os.path.abspath(f) for f in sys.argv[3:]]
env = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}


def items(text):
    """head, items: an item starts in column 0; its comments and attributes stand before it"""
    out, cur, depth_end = [], [], True
    lines = text.split('\n')
    start = re.compile(r'(@|(value |extern )?(fn|struct|enum|interface|impl|test|type)\b|union\b)')
    i, head, pend = 0, [], []
    while i < len(lines):
        l = lines[i]
        if l.startswith('//') or l == '':
            pend.append(l)
            i += 1
            continue
        if start.match(l):
            block = pend + [l]
            pend = []
            # attributes on their own lines
            while re.match(r'@[^{]*$', lines[i]) and not re.search(r'\b(fn|struct|enum)\b', lines[i]):
                i += 1
                block.append(lines[i])
            l = lines[i]
            if re.search(r'[{(\[]\s*(//.*)?$', l) or l.rstrip().endswith('`'):
                while True:
                    i += 1
                    if i >= len(lines):
                        return None
                    block.append(lines[i])
                    if re.match(r'[})\]]', lines[i]) and not re.search(r'[{(\[]$', lines[i]):
                        break
            out.append(block)
        else:
            out.append(('fixed', pend + [l]))
            pend = []
            if re.search(r'[{(\[]\s*(//.*)?$', l):
                while True:
                    i += 1
                    if i >= len(lines):
                        return None
                    out[-1][1].append(lines[i])
                    if re.match(r'[})\]]', lines[i]) and not re.search(r'[{(\[]$', lines[i]):
                        break
        i += 1
    return out


def run(cmd, cwd):
    try:
        p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env)
        try:
            o, e = p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            p.kill(); p.communicate()
            return 'slow'
        return p.returncode, o.decode('utf8', 'replace')
    except OSError as e:
        return str(e)


def peak(f, cwd):
    c = f'import subprocess,resource,sys; p=subprocess.run(sys.argv[1:],capture_output=True); print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)'
    r = run([sys.executable, '-c', c, F, 'run', f], cwd)
    return int(r[1]) if r != 'slow' and r[1].strip().isdigit() else 0


def one(f):
    text = open(f).read()
    it = items(text)
    if not it:
        return f, 'not read'
    loose = [x for x in it if not isinstance(x, tuple)]
    fixed = [x[1] for x in it if isinstance(x, tuple)]
    if len(loose) < 2:
        return f, 'too small'
    r = random.Random(seed)
    if seed == 0:
        loose.reverse()
    else:
        r.shuffle(loose)
    uses = [b for b in fixed if re.match(r'(use|link|allow|#!)', b[-1])]
    rest = [b for b in fixed if b not in uses]
    parts = uses + rest + loose
    d = os.path.dirname(os.path.abspath(f))
    g = os.path.join(d, f'zz_shuffled_{seed}_' + os.path.basename(f))
    if any(not re.match(r'(use|link|allow|#!|var|let|const)\b', [l for l in b if l and not l.startswith('//')][0]) for b in rest):
        return f, 'statements at the top'
    open(g, 'w').write('\n'.join('\n'.join(b) for b in parts) + '\n')
    try:
        res = 'ok'
        for how in (['test'], ['test', '--interpret'], ['run']):
            a, b = run([F, *how, f], d), run([F, *how, g], d)
            if how == ['run'] and 'fn main' not in text:
                continue
            if a == 'slow' or b == 'slow':
                res = 'ok' if a == b else f'slow {how}'
                continue
            if how[0] == 'test':
                try:
                    x, y = json.loads(a[1].strip().split('\n')[-1]), json.loads(b[1].strip().split('\n')[-1])
                except ValueError:
                    x, y = a, b
                else:
                    x, y = [(z.get('ok'), z.get('passed'), z.get('failed'), [e['code'] for e in z.get('errors', [])]) for z in (x, y)]
                if x != y:
                    # twice the same without a change?
                    res = f'{how}: {x} | {y} {b[1][:300]}'
                    break
            elif a != b and run([F, *how, f], d) == a:
                res = f'run: {a[0]} {a[1][-150:]!r} | {b[0]} {b[1][-150:]!r}'
                break
        if res == 'ok' and os.environ.get('PEAK') and 'fn main' in text:
            p, q = peak(f, d), peak(g, d)
            if max(p, q) > 1.3 * min(p, q) + 3000:
                res = f'memory: {p} | {q} KB'
        return f, res
    finally:
        os.remove(g)


count = {}
with ThreadPoolExecutor(int(os.environ.get('JOBS', 3))) as x:
    for f, res in x.map(one, files):
        k = res if res in ('ok', 'not read', 'too small', 'statements at the top') else 'DIFFERENT'
        count[k] = count.get(k, 0) + 1
        if k == 'DIFFERENT' or k == 'not read':
            print(f.split('/')[-1], res[:600], flush=True)
print(count)
