#!/usr/bin/env python3
"""debug_fuzz.py COMPILER FROM TO: the programs of coverage_fuzz.py built with `-g` and run in gdb with a breakpoint on every line that
logs. gdb must stop on the lines in the order in which they run, and show the value that `n` has there."""
import os, re, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(here, 'coverage_fuzz.py')).read()
exec(src[src.index('import json'):src.index('bad = {}')])
PY = '''
import gdb
gdb.execute("set pagination off"); gdb.execute("set confirm off")
lines = %r
log = open(%r, "w")
class B(gdb.Breakpoint):
    def stop(self):
        f = gdb.selected_frame()
        if f.find_sal().line != self.l: return False # a line without code: gdb takes the next one that has some
        try: v = str(f.read_var("n"))
        except Exception as e: v = "?"+str(e)
        log.write(f"{f.find_sal().line} {v}\\n"); return False
for l in lines: b = B("c.fdg:%%d" %% l); b.l = l
gdb.execute("run > /dev/null"); log.close(); gdb.execute("quit")
'''
bad = {}
with tempfile.TemporaryDirectory() as D:
    f = os.path.join(D, 'c.fdg'); log = os.path.join(D, 'log'); out = os.path.join(D, 'out')
    for seed in range(A, B):
        s, want = make(seed)
        s = re.sub(r'(?<!fn )\bat\((\d+), ', r'at(n, \1, ', s).replace('fn at(l: int, x: int) -> int {\n\tseen[l] = 1', 'fn at(m: int, l: int, x: int) -> int {\n\tprint(l, m)')
        s = s.replace('test "a" {', 'fn main() {').replace('\nfn main() {}\n', '\n'); s = re.sub(r'\tvar t = ""\n.*\n\tprint\(t\)\n', '', s)
        open(f, 'w').write(s)
        if os.environ.get('SHOW'): print(s)
        p = subprocess.run([C, 'build', '-g', f, '-o', out], capture_output=True, text=True, env=E, cwd=D)
        if p.returncode: bad.setdefault(p.stdout[:300], []).append(seed); continue
        real = subprocess.run([out], capture_output=True, text=True).stdout.split('\n')
        open(os.path.join(D, 'g.py'), 'w').write(PY % (sorted(want), log))
        if os.path.exists(log): os.remove(log)
        g = subprocess.run(['gdb', '-q', '-batch', '-x', os.path.join(D, 'g.py'), out], capture_output=True, text=True, cwd=D, env=E)
        if not os.path.exists(log): bad.setdefault('gdb: '+g.stderr[-200:], []).append(seed); continue
        got = open(log).read().split('\n')
        if real == got: k = 'ok'
        else:
            i = next((i for i, (x, y) in enumerate(zip(real, got)) if x != y), min(len(real), len(got)))
            l = (real+[''])[i].split(' ')[0]
            k = f'ran {real[i:i+1]}, gdb {got[i:i+1]}: '+(s.split('\n')[int(l)-1].strip() if l else 'end')
            if os.environ.get('SHOW'): print(k, real[max(0, i-3):i+4], got[max(0, i-3):i+4])
            k = re.sub(r'\d+', 'N', k)
        bad.setdefault(k, []).append(seed)
for k, v in sorted(bad.items(), key=lambda x: -len(x[1]))[:14]: print(len(v), k, v[:4])
