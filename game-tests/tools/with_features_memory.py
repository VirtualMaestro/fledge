#!/usr/bin/env python3
"""with_features_memory.py COMPILER PEAK FILES...: as with_features.py, for the peak memory of `run`: a feature that the program does not use
must not make it grow. PEAK: the program of peak.c."""
import concurrent.futures as cf, os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, os.environ.get('LIST', 'with_features.py'))).read()
exec(src[src.index('F = {'):src.index('only = ')])
C, P = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}


def peak(f):
    try: p = subprocess.run([P, C, 'run', f], capture_output=True, text=True, errors='replace', timeout=100, env=E, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return -1
    m = re.findall(r'^(\d+) ', p.stdout, re.M); return int(m[-1]) // 1024 if m else -2


def one(f):
    s = open(f).read(); out = []
    with tempfile.TemporaryDirectory() as d:
        x = os.path.join(d, os.path.basename(f))
        open(x, 'w').write(s); a = peak(x)
        for k, t in F.items():
            open(x, 'w').write(s + '\n' + t + '\n'); b = peak(x)
            if b < 0 or b > a * 1.5 + 15: out.append(f'{k} {b}')
    return f, a, out


with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as x:
    for f, a, out in x.map(one, sys.argv[3:]): print(os.path.basename(f), a, 'MB', '; '.join(out), flush=True)
