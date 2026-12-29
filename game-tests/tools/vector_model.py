#!/usr/bin/env python3
"""std/vector against numpy: vector_model.py FLEDGE SEED COUNT"""
import os, random, subprocess, sys
import numpy as np
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
r = random.Random(seed); L = []
for _ in range(n):
    x = [round(r.uniform(-5, 5), 3) for _ in range(9)]
    if r.random() < .15: x[0:3] = r.choice([[1, 0, 0], [0, 1, 0], [0, 0, -1], [3, 0, 0]])
    if r.random() < .1: x[3:6] = x[0:3] if r.random() < .5 else [-y for y in x[0:3]]
    L.append(x+[round(r.uniform(-6.5, 6.5), 3), round(r.uniform(-6.5, 6.5), 3)])
f = f've{seed}'
open(f+'.in', 'w').write('\n'.join(' '.join(map(str, x)) for x in L)+'\n')
p = subprocess.run([fl, 'build', '--release', 'vector_model.fdg', '-o', f+'.bin'], capture_output=True)
if p.returncode: print(p.stdout.decode()[:800]); sys.exit()
o = subprocess.run(['./'+f+'.bin', f+'.in'], capture_output=True).stdout.decode()
o2 = subprocess.run([fl, 'run', '--interpret', 'vector_model.fdg', f+'.in'], capture_output=True).stdout.decode()
if o != o2: print('modes differ')
o = iter(o.split('\n')); bad = {}
N = lambda v: v/np.linalg.norm(v)
def quat(a, s): return np.append(N(a)*np.sin(s/2), np.cos(s/2))
def mul(a, b): return np.append(a[3]*b[:3]+b[3]*a[:3]+np.cross(a[:3], b[:3]), a[3]*b[3]-a[:3]@b[:3])
def mat(q):
    m = np.eye(4)
    for i in range(3): e = np.eye(3)[i]; u = q[:3]; m[:3, i] = e+2*np.cross(u, np.cross(u, e)+q[3]*e)
    return m
def T(v): m = np.eye(4); m[:3, 3] = v; return m
def check(k, want, x, tol=2e-4):
    g = np.array([float(y) for y in next(o).split()]); w = np.asarray(want).T.flatten() if np.ndim(want) == 2 else np.asarray(want)
    if not np.isfinite(w).all(): return
    if g.shape != w.shape or not np.allclose(g, w, rtol=tol, atol=tol*max(1, abs(w).max())):
        bad[k] = bad.get(k, 0)+1
        if bad[k] < 4: print(k, x, g.round(4), w.round(4))
np.seterr(all='ignore')
for x in L:
    a, b, c, s, t = np.array(x[:3], float), np.array(x[3:6], float), np.array(x[6:9], float), x[9], x[10]
    qa, qb = quat(a, s), quat(b, t)
    check('axis_angle', qa, x); check('mul', mul(qa, qb), x); check('inverse', np.append(-qa[:3], qa[3]), x)
    check('rotate', mat(qa)[:3, :3]@c, x)
    d = qa@qb; e = qb if d >= 0 else -qb; h = np.arccos(min(abs(d), 1)); u = abs(t)/7
    if abs(d) < 1e-3: next(o)
    else: check('slerp', N((np.sin((1-u)*h)*qa+np.sin(u*h)*e)/np.sin(h)) if h > 1e-3 else N((1-u)*qa+u*e), x, 1e-3)
    check('rotation', mat(qa), x)
    fo, z = 1/np.tan((abs(s)/3+.1)/2), abs(t)+.1; m = np.zeros((4, 4)); m[0, 0] = fo/z; m[1, 1] = fo; m[2, 2] = 100.1/-99.9; m[2, 3] = -20/99.9; m[3, 2] = -1
    check('perspective', m, x, 1e-3)
    l, ri, bo, to = a[0], a[0]+abs(s)+.5, b[1], b[1]+abs(t)+.5
    m = np.diag([2/(ri-l), 2/(to-bo), -2/49.9, 1]); m[:3, 3] = [-(ri+l)/(ri-l), -(to+bo)/(to-bo), -50.1/49.9]; check('ortho', m, x, 1e-3)
    fw = b-a
    if np.linalg.norm(fw) < 1e-3 or np.linalg.norm(np.cross(N(fw), N(c))) < 1e-2: next(o)
    else:
        fw = N(fw); si = N(np.cross(fw, N(c))); up = np.cross(si, fw); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = si, up, -fw; check('look_at', m@T(-a), x, 2e-3)
    k = T(a)@mat(qb)@np.diag([1.5, abs(s)+.2, 2, 1]); check('model', k, x); check('inverse mat', np.linalg.inv(k), x, 2e-3)
    check('point', (k@np.append(c, 1))[:3], x); check('dir', (k@np.append(c, 0))[:3], x)
print(n, bad)
