#!/usr/bin/env python3
# par_error_fuzz.py COMPILER FROM TO: runtime errors in parallel code. "The error of the first failing item (in order) is
# reported, the same as without `parallel`" (spec/concurrency.md): the program with `parallel`, in every mode and with
# 1, 2 and 8 threads, must end with the error (code, message, place) of the same program without it in the interpreter.
import os, random, re, subprocess, sys, tempfile

F, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ERR = ['q[i%7+{d}]', '100/(i%{m}-{k})', 'm["k"+str(i%{m})]', 'depth(i, {d})', 'conv(i)', 'whole(i)']

def program(seed):
    r = random.Random(seed); c = r.choice
    n = c([3, 40, 700, 5000]); cost = c([0, 30, 300]) if n < 5000 else c([0, 30])
    def bad():
        k = r.randrange(n)
        e = c(ERR).format(d=r.randrange(1, 4), m=r.randrange(5, 60), k=r.randrange(5))
        return f'if i {c([">=", "==", ">"])} {k} {{ s += {e} }}'
    def body(ind, kind):
        t = '\t'*ind; o = [f'{t}var s = work(i, {cost})']
        for _ in range(r.randrange(1, 3)): o.append(t+bad())
        if c([0, 0, 1]): o += [f'{t}for j in 0..i%5 {{', f'{t}\tif j==4 && i>={r.randrange(n)} {{ s += q[j+i] }}', t+'}']
        o.append(t+{'slot': 'out[i] = s', 'sum': 'total += long(s)', 'item': 'es[i].n = s', 'text': 'names[i] = str(s)+"x"'}[kind])
        return o
    L = ['struct E { n: int, name: str }', 'fn work(i: int, c: int) -> int {', '\tvar s = i', f'\tfor k in 0..c {{ s = (s*31+k)%10007 }}', '\treturn s', '}',
         'fn depth(i: int, d: int) -> int {', '\tlet a = [i, i+1]', '\treturn a[d]', '}',
         'fn conv(i: int) -> int {', '\tlet b: [u8] = array(2, 0)', '\tb[1] = i+200', '\treturn b[1]', '}',
         'fn whole(i: int) -> int = i%9==4 ? i%(i-i) : 1',
         'fn part(q: [int], m: {str: int}, from: int) -> int {', '\tvar all = 0', '\tfor i in from..from+20 {'] + body(2, 'sum') + ['\t\tall += s', '\t}', '\treturn all', '}']
    L = [l.replace('total += long(s)', 'all += 0') if 'total' in l else l for l in L]
    L += ['fn main() {', '\tlet q = range(0, 9)', '\tlet m = {"k0": 1, "k1": 2, "k2": 3, "k3": 4}', f'\tlet es = map(range(0, {n}), i => E {{ n: i, name: "e" }})', '\tvar total: long = 0']
    for x in range(r.randrange(1, 3)):
        k = c(['slot', 'sum', 'item', 'text', 'block']); at = len(L)
        if k == 'block':
            L += ['\tparallel {'] + [f'\t\tlet p{x}{y} = part(q, m, {r.randrange(n)})' for y in range(r.randrange(2, 5))] + ['\t}', f'\tprint(p{x}0)']
        else:
            if k in ('slot', 'text'): L.append('\tlet out = array(%d, 0)' % n if k == 'slot' else '\tlet names = array(%d, "")' % n)
            L += [f'\tparallel for i in 0..{n} {{'] + body(2, k) + ['\t}']
            if k == 'slot': L.append('\tprint(sum(out))')
            if k == 'text': L.append('\tprint(len(join(names, "")))')
        L[at:] = [l.replace('out', f'out{x}').replace('names', f'names{x}') for l in L[at:]]
    L += ['\tprint(total)', '\tprint(sum(map(es, e => e.n)))', '}']
    return '\n'.join(L)+'\n'

def run(cmd, **env):
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env={**os.environ, **env})
    except subprocess.TimeoutExpired: return 'TIMEOUT'
    # a `parallel { }` also says which of its lines failed
    return re.sub(r' \(in line \d+, the first line of `parallel` that failed\)', '', f'{p.returncode} {p.stdout} {p.stderr}')

stat = {'error': 0, 'fine': 0, 'refused': 0, 'bad': 0}
with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
    for seed in range(A, B):
        src = program(seed); a, b = f'{d}/p.fdg', f'{d}/s.fdg'
        open(a, 'w').write(src)
        seq = src.replace('parallel for', 'for').replace('\tparallel {\n', '\t// {\n')
        out = []; block = False # `parallel { ... }` becomes its lines
        for l in seq.split('\n'):
            if l == '\t// {': block = True; out.append(l); continue
            if block and l == '\t}': block = False; out.append('\t// }'); continue
            out.append(l)
        open(b, 'w').write('\n'.join(out))
        k = subprocess.run([F, 'check', a], capture_output=True, text=True)
        if k.returncode:
            stat['refused'] += 1
            if stat['refused'] < 3: print(seed, 'refused', k.stdout[:400])
            continue
        want = run([F, 'run', '--interpret', b])
        stat['error' if not want.startswith('0 ') else 'fine'] += 1
        for x in ('', '--release'): subprocess.run([F, 'build', *([x] if x else []), a, '-o', f'{d}/b{x}'], capture_output=True)
        for t in '1', '2', '8':
            for name, cmd in ('run', [F, 'run', a]), ('interpret', [F, 'run', '--interpret', a]), ('build', [f'{d}/b']), ('release', [f'{d}/b--release']):
                got = run(cmd, FLEDGE_THREADS=t)
                if got.replace('p.fdg', 's.fdg') != want:
                    stat['bad'] += 1
                    print(f'seed {seed} {name} {t} threads\n  want {want[:300]!r}\n  got  {got[:300]!r}')
                    open(f'/dev/shm/parerr_{seed}.fdg', 'w').write(src)
print(stat)
