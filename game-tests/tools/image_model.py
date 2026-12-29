#!/usr/bin/env python3
"""std/image against Pillow and numpy: image_model.py FLEDGE SEED COUNT"""
import io, os, random, shutil, subprocess, sys
import numpy as np
from PIL import Image
fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
r = random.Random(seed); g = np.random.default_rng(seed)
d = f'im{seed}'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
p = subprocess.run([fl, 'build', '--release', 'image_model.fdg', '-o', d+'/bin'], capture_output=True)
if p.returncode: print(p.stdout.decode()[:900]); sys.exit()
want = []
for i in range(n):
    w, h = r.choice([1, 2, 3, 7, 16, 33, 100, 257]), r.choice([1, 2, 5, 8, 31, 64, 130])
    c = r.random()
    a = g.integers(0, 256, (h, w, 4), dtype=np.uint8) if c < .3 else np.stack([np.add.outer(np.arange(h)*k, np.arange(w)*(k+1)).astype(np.uint8) for k in range(4)], -1) if c < .6 else np.tile(g.integers(0, 256, (1, 1, 4), dtype=np.uint8), (h, w, 1)) if c < .7 else (g.integers(0, 3, (h, w, 4))*127).astype(np.uint8)
    m = r.choice(['RGBA', 'RGB', 'L', 'LA', 'P', '1', 'I;16', 'PT'])
    im = Image.fromarray(a, 'RGBA')
    kw = {}
    f = r.choice(['PNG'] * 6+['BMP', 'TGA', 'PPM', 'GIF'])
    if f != 'PNG': m = {'BMP': r.choice(['RGB', 'L', 'P', '1']), 'TGA': r.choice(['RGB', 'RGBA', 'L']), 'PPM': r.choice(['RGB', 'L']), 'GIF': 'P'}[f]
    if m == 'I;16': im = Image.fromarray((a[:, :, 0].astype(np.uint16) << 8 | a[:, :, 1]).astype('<u2'))
    elif m == 'PT': im = im.convert('RGB').quantize(r.choice([2, 5, 16, 200])); kw['transparency'] = bytes(r.randrange(256) for _ in range(len(im.getpalette())//3 or 1))
    else: im = im.convert('RGB').quantize(r.choice([2, 4, 16, 256])) if m == 'P' else im.convert('RGB').convert('L') if m == 'L' else im.convert(m)
    if f == 'PNG': kw.update(compress_level=r.randint(0, 9), optimize=r.random() < .2)
    b = io.BytesIO(); im.save(b, f, **kw); b = b.getvalue()
    if m == 'I;16': x = np.array(im) >> 8; ref = np.stack([x, x, x, np.full_like(x, 255)], -1).astype(np.uint8)
    else: ref = np.array(Image.open(io.BytesIO(b)).convert('RGBA'))
    bad = r.random() < .15
    if bad:
        b = bytearray(b)
        for _ in range(r.randint(1, 4)): b[r.randrange(len(b))] ^= 1 << r.randrange(8)
        if r.random() < .4: b = b[:r.randrange(len(b))]
    open(f'{d}/{i}', 'wb').write(b); want.append((None if bad else ref, f, m))
p = subprocess.run([d+'/bin', d, str(n)], capture_output=True)
if p.returncode: print('stopped', p.returncode, p.stderr[-300:], p.stdout[-300:])
c = {}
def no(k, *x):
    c[k] = c.get(k, 0)+1
    if c[k] < 4: print(k, *x)
def raw(f):
    b = open(f, 'rb').read()
    if b[:3] == b'err': return b
    s, b = b.split(b'\n', 1); w, h = map(int, s.split()); return np.frombuffer(b, np.uint8).reshape(h, w, 4)
for i, (ref, f, m) in enumerate(want):
    if ref is None: continue
    x = raw(f'{d}/{i}.raw')
    if isinstance(x, bytes): no('refused', i, f, m, ref.shape, x[:80]); continue
    if x.shape != ref.shape or (x != ref).any(): no('read', i, f, m, ref.shape, x.shape, x.reshape(-1, 4)[:2], ref.reshape(-1, 4)[:2]); continue
    for e in ('e.png', 's.png', 'e.tga', 'e.bmp'):
        if os.path.getsize(f'{d}/{i}.{e}') < 27: continue  # Pillow stops at a tiny TGA
        y = np.array(Image.open(f'{d}/{i}.{e}').convert('RGBA'))
        if e == 'e.bmp' and y.shape == x.shape: y, z = y[:, :, :3], x[:, :, :3]
        else: z = x
        if y.shape != z.shape or (y != z).any(): no('write '+e, i, f, m, x.shape)
    if x.shape[0] and True:
        h, w = x.shape[:2]
        x0, y0, cw, ch = int(w/3)-1, int(h/4)-2, w//2+1, h
        k = x[max(y0, 0):max(0, min(h, y0+ch)), max(x0, 0):max(0, min(w, x0+cw))]
        y = raw(f'{d}/{i}.crop')
        if y.shape != k.shape and k.size or y.size and k.size and (y != k).any(): no('crop', i, (h, w), y.shape, k.shape)
        y = raw(f'{d}/{i}.size')
        if y.shape[:2] != (h*2//3+1, w//2+1): no('size', y.shape)
        if (x == x[0, 0]).all() and x[0, 0, 3] and abs(y.astype(int)-x[0, 0]).max() > 1: no('resize of one colour', i, y[0, 0], x[0, 0])
        if x[:, :, 3].min() == 255 and (y[:, :, 3] != 255).any(): no('resize alpha', i)
        pf = np.array(Image.fromarray(x, 'RGBA').resize((y.shape[1], y.shape[0]), Image.BILINEAR)); op = pf[..., 3] > 40
        if op.any() and (abs(pf[op].astype(int)-y[op])> 8).any(): no('resize against Pillow', i, abs(pf[op].astype(int)-y[op]).max(), x.shape)
        for q in range(3):
            if x[:, :, 3].min() == 255 and (int(y[:, :, q].min()) < int(x[:, :, q].min())-1 or int(y[:, :, q].max()) > int(x[:, :, q].max())+1): no('resize range', i, q)
        y = raw(f'{d}/{i}.paste')
        t = np.zeros((h+2, w+3, 4)); t[:] = [0x20, 0x40, 0x60, 0x80]
        s = np.zeros_like(t); part = x[1:, :w+3-5] if w+3-5 > 0 else x[:0, :0]; s[0:part.shape[0], 5:5+part.shape[1]] = part
        sa, ta = s[..., 3:]/255, t[..., 3:]/255; oa = sa+ta*(1-sa)
        rgb = np.where(oa > 0, (s[..., :3]*sa+t[..., :3]*ta*(1-sa))/np.maximum(oa, 1e-9), 0)
        dif = max(abs(y[..., 3:]-oa*255).max(), abs(y[..., :3]-rgb).max())
        if dif > 2.01: no('paste', i, dif)
print(n, c)
