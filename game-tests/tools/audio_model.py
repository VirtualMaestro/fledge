#!/usr/bin/env python3
"""std/audio against numpy: audio_model.py FLEDGE SEED COUNT"""
import os, random, shutil, struct, subprocess, sys
import numpy as np
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
r = random.Random(seed); g = np.random.default_rng(seed)
d = f'au{seed}'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
def wav(name, rate, ch):
    k = r.choice([0, 1, 2, 5, 100, 999]); bits = r.choice([8, 16, 16, 24, 32, 'f32', 'f64'])
    if bits == 8: a = g.integers(0, 256, k*ch); b = a.astype(np.uint8).tobytes(); x = a.astype(float)/127.5-1  # as miniaudio
    elif isinstance(bits, int): a = g.integers(-2**(bits-1), 2**(bits-1), k*ch); b = b''.join(int(v).to_bytes(bits//8, 'little', signed=True) for v in a); x = a/2.0**(bits-1)
    else: x = g.uniform(-1, 1, k*ch).astype(np.float32 if bits == 'f32' else np.float64); b = x.tobytes()
    s = {'f32': 4, 'f64': 8}.get(bits) or bits//8
    fm = struct.pack('<HHIIHH', 3 if isinstance(bits, str) else 1, ch, rate, rate*ch*s, ch*s, s*8)
    ex = b'LIST'+struct.pack('<I', 6)+b'abcdef' if r.random() < .3 else b''
    body = b'WAVEfmt '+struct.pack('<I', 16)+fm+ex+b'data'+struct.pack('<I', len(b))+b+(b'\0' if len(b) % 2 else b'')
    open(f'{d}/{name}', 'wb').write(b'RIFF'+struct.pack('<I', len(body))+body)
    return bits, rate, ch, np.asarray(x, dtype=np.float32)
Q = []
for i in range(n):
    rate = r.choice([8000, 44100, 48000, 11025])
    Q.append((wav(f'a{i}', rate, r.choice([1, 2, 1, 2, 4, 6])), wav(f'b{i}', rate, r.choice([1, 2, 1, 2, 3])), r.choice([0.0, 0.0, 0.001, 0.0125, 1.5]), round(r.uniform(-1.5, 1.5), 3)))
open(d+'/in', 'w').write('\n'.join(f'a{i} b{i} {q[2]} {q[3]}' for i, q in enumerate(Q))+'\n')
p = subprocess.run([fl, 'build', '--release', 'audio_model.fdg', '-o', d+'/bin'], capture_output=True)
if p.returncode: print(p.stdout.decode()[:800]); sys.exit()
p = subprocess.run([d+'/bin', d], capture_output=True); o = iter(p.stdout.decode().split('\n'))
if p.returncode: print('stopped', p.stderr[-300:], p.stdout[-200:])
bad = {}; F = lambda h: np.frombuffer(bytes.fromhex(h), dtype='<f4')
def no(k, *x):
    bad[k] = bad.get(k, 0)+1
    if bad[k] < 5: print(k, *x)
for i, ((ba, rate, ca, x), (bb, _, cb, y), at, ga) in enumerate(Q):
    l = next(o)
    if l.startswith('err'): no('refused', ba, ca, len(x), l[:100]); continue
    _, ra, c, h = (l+' ').split(' ')[:4]; a = F(h)
    if (int(ra), int(c)) != (rate, ca) or a.shape != x.shape or abs(a-x).max(initial=0) > 2e-7: no('read', ba, ca, a.shape, x.shape, a[:4], x[:4])
    m, w, e = F(next(o)), F(next(o)), next(o).split(' ')
    X, Y = x.reshape(-1, ca).astype(float).copy(), y.reshape(-1, cb).astype(float)
    k = round(at*rate)
    Z = np.repeat(Y.mean(1, keepdims=True), 1, 1) if ca == 1 else np.stack([Y[:, min(j, cb-1)] for j in range(ca)], 1) if len(Y) else np.zeros((0, ca))
    t = max(0, min(len(Z), len(X)-k)); X[k:k+t] += Z[:t]*ga
    if abs(m-X.flatten()).max(initial=0) > 3e-7: no('mix', i, ca, cb, at, ga, abs(m-X.flatten()).max())
    if abs(w-m.astype(float)*ga).max(initial=0) > 3e-7: no('gain', i)
    b = F(e[0])
    if b.shape != x.shape or abs(b-np.clip(x, -1, 32767/32768)).max(initial=0) > 1.6/32768: no('write', i, ba, abs(b-x).max())
    if int(e[1]) != len(x)//ca or abs(float(e[2])-len(x)/ca/rate) > 1e-9: no('length', i, e[1:])
T = np.arange(882)*441/44100; fr = T % 1
want = {'sine': np.sin(2*np.pi*T), 'square': np.where(fr < .5, 1, -1), 'saw': 2*fr-1, 'triangle': 1-4*abs(fr-.5)}
for s, w in want.items():
    v = F(next(o)); print(s, len(v), 'max', abs(v).max(), 'like the textbook' if len(v) == 882 and abs(v-w)[(fr > .01) & (abs(fr-.5) > .01)].max() < 1e-3 else ('else', v[:3], v[24:27], v[49:52]))
print(n, bad)
