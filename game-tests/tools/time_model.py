#!/usr/bin/env python3
"""std/time against Python: time_model.py BINARY SEED COUNT ZONE"""
import os, random, subprocess, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
b, seed, n, zone = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
r = random.Random(seed); E = datetime(1970, 1, 1, tzinfo=timezone.utc); Z = ZoneInfo(zone)
D, M = 'Mon Tue Wed Thu Fri Sat Sun'.split(), 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
LO, HI = -62135596800000, 253402300799999
q = []
for _ in range(n):
    c = r.random()
    if c < .3: q.append(('t', r.choice([LO, HI, r.randint(LO, HI), r.randint(-10**12, 4*10**12)]), 'u'))
    elif c < .6: q.append(('t', r.randint(-10**12, 2*10**12) if r.random() < .5 else r.randint(0, 2100)*31536000000//40+r.randint(-9, 9)*1800000, 'l'))
    else:
        y, m, d = r.choice([1, 4, 100, 400, 1900, 1970, 2000, 2023, 2024, 2100, 9999, r.randint(1, 9999)]), r.randint(0, 13), r.randint(0, 32)
        H, I, S = r.randint(0, 25), r.randint(0, 61), r.randint(0, 61)
        if r.random() < .7: m, d, H, I, S = max(1, min(m, 12)), max(1, min(d, 31)), min(H, 23), min(I, 59), min(S, 59)
        z = r.choice(['', '', 'Z', '+0200', '-05:30', '+14:00', '+2400', '+0260', '+02'])
        s = f'{y:04}-{m:02}-{d:02}T{H:02}:{I:02}:{S:02}'+z
        q.append(('p', s, '%Y-%m-%dT%H:%M:%S'+('%z' if z else ''), y, m, d, H, I, S, z))
open(f't{seed}.in', 'w').write('\n'.join('|'.join(map(str, x[:3])) for x in q)+'\n')
p = subprocess.run([b, f't{seed}.in'], capture_output=True, env={**os.environ, 'TZ': zone})
o = iter(p.stdout.decode().split('\n')); bad = {}
if p.returncode: print(p.stderr[-300:], p.stdout[-300:])
def no(k, *x):
    bad[k] = bad.get(k, 0)+1
    if bad[k] < 6: print(k, *x)
for x in q:
    if x[0] == 't':
        a, f, w = next(o).split(), next(o), next(o)
        t = E+timedelta(milliseconds=x[1])
        if x[2] == 'l': t = t.astimezone(Z)
        off = t.utcoffset(); mi = int(off.total_seconds()//60)
        e = [t.year, t.month, t.day, t.hour, t.minute, t.second, t.microsecond//1000, t.weekday(), t.timetuple().tm_yday, mi]
        if list(map(int, a)) != e and off.total_seconds() % 60 == 0: no('date', x, a, e)
        g = f'{t.year:04}-{t.month:02}-{t.day:02} {t.hour:02}:{t.minute:02}:{t.second:02}.{t.microsecond:06} {e[8]:03} {D[e[7]]} {M[t.month-1]} % {"-" if mi < 0 else "+"}{abs(mi)//60:02}{abs(mi)%60:02}'
        if f != g and off.total_seconds() % 60 == 0: no('format', x, f, g)
        if w != 'true true' and off.total_seconds() % 60 == 0: no('back', x, w, f)
    else:
        g = next(o)
        z = x[9].replace(':', '')
        try:
            t = datetime(*x[3:9], tzinfo=timezone.utc)
            w = (t-E)//timedelta(milliseconds=1)
            if z and z != 'Z':
                h, m = int(z[1:3]), int(z[3:5] or 0)
                if len(z) != 5 or m > 59 or h > 23: raise ValueError
                w -= (h*60+m)*60000*(-1 if z[0] == '-' else 1)
        except ValueError: w = None
        if (w is None) != g.startswith('err') or w is not None and g != f'ok {w}': no('parse', x[1], g, w)
print(n, zone, bad)
