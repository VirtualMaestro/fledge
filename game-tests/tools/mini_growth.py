#!/usr/bin/env python3
"""mini_growth.py COMPILER SEED N : the programs of mini_fuzz.py with many rounds; prints the smallest ones whose peak memory grows"""
import mini_fuzz as mf, random, re, subprocess, sys, tempfile, os
from concurrent.futures import ThreadPoolExecutor
F, seed, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); PK = os.environ.get('PEAKBIN', '/tmp/claude-0/s/906597951745/scratchpad/at/peak')
def one(j):
    s = mf.gen(random.Random(seed*1000003+j)); s = s.replace('for i in 0..24', 'for i in 0..n').replace('fn main() {\n', 'fn main() {\n\tlet n = int(args()[0])\n')
    s = re.sub(r'\t\tprint\(str\(w.k\).*?\n(\t\tif let v = w.opt \{.*?\n\t\t\}\n)?', '', s, flags=re.S); s = s.replace('\t}\n}\n', '\t}\n\tprint(show(w.cur))\n}\n') if s.endswith('\t}\n}\n') else s
    s = re.sub(r'array\(\d+, ', 'array(60, ', s)
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg', 'w').write(s)
        if subprocess.run([F, 'build', '--release', 'x.fdg', '-o', 'x'], cwd=d, capture_output=True).returncode: return j, None, s
        p = []
        for n in ('4000', '20000'):
            try: subprocess.run([PK, './x', n], cwd=d, env={**os.environ, 'PEAK': d+'/pk'}, capture_output=True, timeout=30)
            except subprocess.TimeoutExpired: return j, None, s
            p.append(int(open(d+'/pk').read()))
        return j, (p[1]-p[0])*1024//16000, s
if __name__ == '__main__':
    with ThreadPoolExecutor(2) as ex: r = list(ex.map(one, range(N)))
    g = [x for x in r if x[1] and x[1] > 20]; print(f'{len(g)} of {len([x for x in r if x[1] is not None])} grow')
    for j, b, s in sorted(g, key=lambda x: len(x[2]))[:int(os.environ.get('SHOW', 6))]:
        i = s.index('fn show('); print(f'--- {j}: {b} bytes a round'); print(s[:s.index('struct World')] if 0 else '', s[s.index('\n}\n', i)+3:])
