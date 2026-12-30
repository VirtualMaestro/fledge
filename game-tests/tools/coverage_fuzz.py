#!/usr/bin/env python3
"""coverage_fuzz.py COMPILER FROM TO: random programs in which every line of code calls `at(line)`. `fledge test --coverage` must name
exactly the lines that were never called, whatever loops, branches, errors, streams and closures lead there. SHOW=1 prints a program."""
import json, os, random, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}
class G:
    def __init__(s, r): s.r = r; s.out = []; s.want = {}; s.fns = 0; s.uid = 0
    def line(s, d, t): s.out.append('\t'*d+t); return len(s.out)
    def at(s, d, t='at(L, n)'):
        n = len(s.out)+1; s.want[n] = 1; s.line(d, t.replace('L', str(n)))
    def cond(s):
        r = s.r; n = len(s.out)+1; s.want[n] = 1
        return f'at({n}, n+{r.randint(0, 3)})%{r.randint(2, 5)}=={r.randint(0, 2)}'
    def block(s, d, depth, loop, ret):
        r = s.r
        for _ in range(r.randint(1, 3)):
            k = r.random()
            if depth <= 0 or k < .35: s.at(d, r.choice(['at(L, n)', 'n = at(L, n+1)', 'let q_L = at(L, n)\n']).strip()); continue
            if k < .55:
                s.line(d, f'if {s.cond()} {{'); s.block(d+1, depth-1, loop, ret)
                if r.random() < .5: s.line(d, '} else {'); s.block(d+1, depth-1, loop, ret)
                s.line(d, '}')
            elif k < .65: s.uid += 1; s.line(d, f'for i{s.uid} in 0..{r.randint(0, 3)} {{'); s.block(d+1, depth-1, True, ret); s.line(d, '}')
            elif k < .72:
                s.uid += 1; u = s.uid; s.line(d, f'var w{u} = 0'); s.line(d, f'while w{u}<{r.randint(0, 2)} {{'); s.line(d+1, f'w{u} += 1'); s.block(d+1, depth-1, True, ret); s.line(d, '}')
            elif k < .82:
                n = len(s.out)+1; s.want[n] = 1; s.line(d, f'match at({n}, n)%4 {{')
                for a in r.sample(range(4), r.randint(1, 3)):
                    if r.random() < .5: s.at(d+1, f'{a} => at(L, n)')
                    else: s.line(d+1, f'{a} => {{'); s.block(d+2, depth-1, loop, ret); s.line(d+1, '}')
                s.at(d+1, '_ => at(L, n)') if r.random() < .7 else s.line(d+1, '_ => {}'); s.line(d, '}')
            elif k < .87 and loop: s.line(d, f'if {s.cond()} {{'); s.line(d+1, r.choice(['break', 'continue'])); s.line(d, '}')
            elif k < .93:
                s.line(d, f'if {s.cond()} {{'); s.at(d+1, 'return at(L, n)'); s.line(d, '}')
            else:
                s.uid += 1; s.line(d, f'if let v{s.uid} = may(n+{r.randint(0, 2)}) {{'); s.block(d+1, depth-1, loop, ret); s.line(d, '} else e_ {' if 0 else '} else {'); s.block(d+1, depth-1, loop, ret); s.line(d, '}')
def make(seed):
    g = G(random.Random(seed)); r = g.r
    for t in ['var seen: {int: int} = {}', '', 'fn at(l: int, x: int) -> int {', '\tseen[l] = 1', '\treturn x', '}', '', 'fn may(x: int) -> int? {', '\treturn x%2==0 ? x : none', '}', '']: g.line(0, t)
    n = r.randint(1, 4)
    for i in range(n):
        g.line(0, f'fn f{i}(n0: int) -> int {{'); g.line(1, 'var n = n0'); g.block(1, 3, False, True)
        if i and r.random() < .6: g.at(1, f'n = f{r.randrange(i)}(at(L, n))')
        g.at(1, 'return at(L, n)'); g.line(0, '}'); g.line(0, '')
    g.line(0, 'test "a" {')
    for i in range(n):
        if r.random() < .75: g.line(1, f'f{i}({r.randint(0, 5)})')
    g.line(1, 'var t = ""'); g.line(1, 'for k in keys(seen) { t += str(k)+" " }'); g.line(1, 'print(t)'); g.line(0, '}'); g.line(0, ''); g.line(0, 'fn main() {}')
    return '\n'.join(g.out)+'\n', set(g.want)
def nums(v):
    o = set()
    for x in v:
        a, _, b = str(x).partition('-'); o |= set(range(int(a), int(b or a)+1))
    return o
bad = {}
with tempfile.TemporaryDirectory() as D:
    f = os.path.join(D, 'c.fdg')
    for seed in range(A, B):
        src, want = make(seed); open(f, 'w').write(src)
        if os.environ.get('SHOW'): print(src)
        p = subprocess.run([C, 'test', '--coverage', f], capture_output=True, text=True, env=E, cwd=D)
        try:
            js = [json.loads(l) for l in (p.stdout+p.stderr).split('\n') if l.startswith('{')]; cov = next(j for j in js if 'coverage' in j)['coverage']['files']
            hit = next((set(map(int, l.split())) for l in (p.stdout+p.stderr).split('\n') if l and not l.startswith('{')), set())
            missed = nums(next((x for x in cov if x['file'].endswith('c.fdg')), {}).get('missed', []))
        except Exception as e: k = 'no result: '+(p.stdout+p.stderr)[:300]; bad.setdefault(k, []).append(seed); continue
        wrong = (want & missed) ^ (want-hit)
        k = 'ok' if not wrong else f'line {sorted(wrong)[0]} ran={sorted(wrong)[0] in hit}: '+src.split('\n')[sorted(wrong)[0]-1].strip()[:20]
        bad.setdefault(k, []).append(seed)
for k, v in sorted(bad.items(), key=lambda x: -len(x[1]))[:12]: print(len(v), k, v[:4])
