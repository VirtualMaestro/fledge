#!/usr/bin/env python3
"""reduce_rounds.py COMPILER PEAK FILE OUT SECONDS LEAST [ROUNDS]: the smallest program whose peak memory still grows by LEAST bytes a round;
its first argument is the number of rounds (`int(args()[0])`). Takes away lines, blocks and the brackets around blocks."""
import os, re, subprocess, sys, tempfile, time
C, PEAK, f, out, secs, least = [os.path.abspath(x) for x in sys.argv[1:5]]+[float(sys.argv[5]), int(sys.argv[6])]; N = int(sys.argv[7]) if len(sys.argv) > 7 else 10
d = tempfile.mkdtemp(); t0 = time.time(); seen = {}
def grow(L):
    s = '\n'.join(L)+'\n'
    if s in seen: return seen[s]
    seen[s] = 0; open(d+'/z.fdg', 'w').write(s)
    if subprocess.run([C, 'build', '--release', d+'/z.fdg', '-o', d+'/z'], capture_output=True, cwd=d).returncode: return 0
    v = []
    for n in (N, 4*N):
        try: q = subprocess.run([PEAK, d+'/z', str(n)], capture_output=True, text=True, timeout=20).stdout.split()
        except subprocess.TimeoutExpired: return 0
        if not q or not q[0].isdigit(): return 0
        v.append(int(q[0]))
    seen[s] = (v[1]-v[0])*1024/(3*N); return seen[s]
def block(L, i):
    n = 0
    for j in range(i, len(L)):
        n += L[j].count('{')-L[j].count('}')
        if n <= 0: return j
    return i
L = [l for l in open(f).read().split('\n') if l.strip()]; print('start', grow(L), len(L)); more = True
while more and time.time()-t0 < secs:
    more = False; i = 0
    while i < len(L) and time.time()-t0 < secs:
        j = block(L, i); tries = []
        if j > i: tries += [L[:i]+L[j+1:], L[:i]+L[i+1:j]+L[j+1:]]
        else: tries += [L[:i]+L[i+1:]]
        for size in (16, 8, 4, 2): tries.append(L[:i]+L[i+size:]) if size > 1 and j == i else None
        for t in tries:
            if len(t) < len(L) and grow(t) >= least: L = t; more = True; open(out, 'w').write('\n'.join(L)+'\n'); break
        else: i += 1
print('end', grow(L), len(L)); open(out, 'w').write('\n'.join(L)+'\n')
