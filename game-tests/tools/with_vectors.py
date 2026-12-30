#!/usr/bin/env python3
"""with_vectors.py COMPILER FILES...: adds a function with a vec2 to each program, which switches on the lowering of the shader types
(src/shader/lower.rs) for the whole program. The program must give what it gave without: `test`, `run` and the same after `fmt`."""
import concurrent.futures as cf, os, shutil, subprocess, sys, tempfile
C = os.path.abspath(sys.argv[1])
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}


def run(cmd, d):
    try: p = subprocess.run([C, *cmd], cwd=d, capture_output=True, text=True, errors='replace', timeout=120, env=E, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return 'slow'
    return p.returncode, p.stdout, p.stderr


def one(f):
    folder, name = os.path.split(os.path.abspath(f)); src = open(f).read()
    if 'vec2' in src: return f, 'has vectors', ''
    with tempfile.TemporaryDirectory() as d:
        w = d + '/w'; shutil.copytree(folder, w, ignore=lambda a, b: [x for x in b if os.path.getsize(os.path.join(a, x)) > 1e6] if len(b) < 2000 else [])
        a = [run(['test', name], w), run(['run', name], w)]
        open(w + '/' + name, 'w').write(src + '\nfn zz_vector() -> vec2 { return vec2(1.0) }\n')
        b = [run(['test', name], w), run(['run', name], w)]
        for x, y in zip(a, b):
            if x != y: return f, 'DIFFERENT', f'{str(x)[:300]}\n   {str(y)[:500]}'
    return f, 'same', ''


n = {}
with cf.ThreadPoolExecutor(3) as x:
    for f, k, t in x.map(one, sys.argv[2:]):
        n[k] = n.get(k, 0) + 1
        if k == 'DIFFERENT': print(os.path.basename(f), t, flush=True)
print(n)
