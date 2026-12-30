#!/usr/bin/env python3
"""tests_memory.py FLEDGE PEAK FILES...: the body of each `test` becomes a function that a loop calls N and 4N times (N=100). The peak memory
of both must be the same; prints the bytes a round keeps, largest first. Tests that change globals, files or print are run as they are.
PEAK: the program of peak.c. MODE=run|release|interpret, LEAST=bytes a round (64)."""
import os, re, subprocess, sys, json, concurrent.futures as cf
fl, peak, files = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3:]
N = int(os.environ.get('N', '100')); MODE = os.environ.get('MODE', 'release'); LEAST = int(os.environ.get('LEAST', '64'))
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}
def split(src):
    out = []; at = 0; names = []
    for m in re.finditer(r'^test "((?:[^"\\]|\\.)*)"[^\n]*\{\n', src, re.M):
        if ' for ' in m.group(0): return None, []
        e = src.index('\n}', m.end()-1); out += [src[at:m.start()], f'fn body_{len(names)}_() -> bool! {{\n{src[m.end():e+1]}\treturn true\n}}']; names.append(m.group(1)); at = e+2
    return ''.join(out)+src[at:], names
def one(f):
    f = os.path.abspath(f); d = os.path.dirname(f); src, names = split(open(f, errors='replace').read())
    if not names: return f, 'none', []
    src = re.sub(r'(?m)^fn main\(\) (\{\}\n?|\{\n(?:.*\n)*?\})', '', src)
    if re.search(r'(?m)^fn main\(', src): return f, 'main', []
    src += '\nfn main() {\n\tlet n_ = int(args()[1])\n\tvar bad_ = 0\n\tmatch args()[0] {\n'+''.join(f'\t\t"{i}" => {{ for _ in 0..n_ {{ if let _ = body_{i}_() {{}} else {{ bad_ += 1 }} }} }}\n' for i in range(len(names)))+'\t\t_ => {}\n\t}\n\tprint(bad_)\n}\n'
    p = f'{d}/zm_{os.getpid()}_{os.path.basename(f)}'; x = p[:-4]; open(p, 'w').write(src); out = []
    try:
        for _ in range(12): # `x?` of an option needs a function that gives an option
            r = subprocess.run([fl, 'check', p], capture_output=True, text=True, env=E, cwd=d)
            if r.returncode == 0: break
            t = open(p).read().split('\n'); flip = set()
            try: es = json.loads(r.stdout.strip().split('\n')[-1])['errors']
            except Exception: break
            for e in es:
                if 'returns the none' not in e['message']: continue
                for l in [int(e['at'].split(':')[0])]+e.get('more_lines', []):
                    i = next((i for i in range(l-1, -1, -1) if t[i].startswith('fn body_')), None)
                    if i is not None: flip.add(i)
            if not flip: break
            for i in flip: t[i] = t[i].replace('bool!', 'bool?')
            open(p, 'w').write('\n'.join(t))
        if MODE == 'release':
            r = subprocess.run([fl, 'build', '--release', p, '-o', x], capture_output=True, text=True, env=E, cwd=d); c = [x]
        else: r = subprocess.run([fl, 'check', p], capture_output=True, text=True, env=E, cwd=d); c = [fl, 'run']+(['--interpret'] if MODE == 'interpret' else [])+[p]
        if r.returncode: return f, 'refused', [re.sub(r'.*?"errors":', '', r.stdout, count=1, flags=re.S)[:200]]
        for i, n in enumerate(names):
            v = []
            for k in (N, 4*N):
                try: q = subprocess.run([peak]+c+[str(i), str(k)], capture_output=True, text=True, env=E, cwd=d, timeout=60)
                except subprocess.TimeoutExpired: v = None; break
                l = q.stdout.strip().split('\n')[-1].split()
                if not l or not l[0].isdigit(): v = None; break
                v.append(int(l[0])*1024); w = l[1:]
            if v and (v[1]-v[0])/(3*N) >= LEAST and v[1]-v[0] > 300000: out.append(((v[1]-v[0])//(3*N), n, w))
    finally: [os.path.exists(q) and os.remove(q) for q in (p, x)]
    return f, 'ok', out
if __name__ == '__main__':
    n = {}; all_ = []
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as px:
        for f, s, o in px.map(one, files):
            n[s] = n.get(s, 0)+1
            if s == 'refused': print('refused', os.path.relpath(f), o, flush=True)
            else: all_ += [(b, os.path.relpath(f), t, w) for b, t, w in o]
    for b, f, t, w in sorted(all_, reverse=True): print(f'{b:9} {f}: {t} {w}')
    print(n)
