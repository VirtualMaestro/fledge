#!/usr/bin/env python3
"""The tests of files as release builds (C): `fledge test` has no such mode. Every test becomes a function called from
main; one that uses `?` on a `T?` returns an `int?`, the others `!`. The program is written beside the file, for its `use`.
Usage: tests_release.py FLEDGE FILE... ; prints what fails. FLAGS: more flags for build."""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

def convert(src, opt):
    lines, out, names, i = src.split('\n'), [], [], 0
    while i < len(lines):
        m = re.match(r'^test "(.*)" \{', lines[i])
        if not m:
            out.append(lines[i]); i += 1; continue
        n = len(names); names.append(m.group(1))
        out.append(f'fn zz_t{n}() -> {"int?" if n in opt else "!"} {{' + lines[i][m.end():]); i += 1
        while i < len(lines) and lines[i] != '}':
            out.append(lines[i]); i += 1
        out.append('return 0 }' if n in opt else '}'); i += 1
    calls = [f'\tif zz_t{n}()==none {{ exit(3) }}' if n in opt else f'\tzz_t{n}()?' for n in range(len(names))]
    text = '\n'.join(out)
    text = re.sub(r'^fn main\(', 'fn zz_main(', text, flags=re.M)
    return text + '\nfn main() {\n' + '\n'.join(calls) + '\n\tprint("all done")\n}\n', names

def one(f):
    src = open(f, encoding='utf-8').read()
    if not re.search(r'^test "', src, flags=re.M): return None
    path = os.path.join(os.path.dirname(f), f'zz_{os.getpid()}_' + os.path.basename(f))
    opt, flags = set(), os.environ.get('FLAGS', '').split()
    with tempfile.TemporaryDirectory() as d:
        try:
            for _ in range(200):
                text, names = convert(src, opt)
                open(path, 'w', encoding='utf-8').write(text)
                r = subprocess.run([fledge, 'build', '--release', *flags, path, '-o', d + '/x'], capture_output=True, text=True)
                if r.returncode == 0: break
                at = text.split('\n'); more = set()
                try: errs = json.loads(r.stdout)['errors']
                except Exception: return f'{f}: {r.stdout[-400:]}{r.stderr[-400:]}'
                for e in errs:
                    if '`?` returns the none' not in e['message']: continue
                    for l in [int(str(e.get('at', '0')).split(':')[0]), *e.get('more_lines', [])]:
                        for k in range(l - 1, -1, -1):
                            m = re.match(r'fn zz_t(\d+)\(', at[k])
                            if m: more.add(int(m.group(1))); break
                if not more - opt: return f'{f}: {r.stdout[:500]}'
                opt |= more
        finally:
            if os.path.exists(path): os.remove(path)
        try: r = subprocess.run([d + '/x'], capture_output=True, text=True, timeout=600, cwd=os.path.dirname(f) or '.')
        except subprocess.TimeoutExpired: return f'{f}: more than 600 s'
        if 'all done' not in r.stdout: return f'{f}: exit {r.returncode}: {(r.stdout + r.stderr)[-500:]}'
    return f'ok {len(names)}'

fledge = sys.argv[1]; n = t = 0
with ThreadPoolExecutor(int(os.environ.get('JOBS', 3))) as ex:
    for r in ex.map(one, sys.argv[2:]):
        if r is None: continue
        if r.startswith('ok '): n += 1; t += int(r[3:])
        else: print(r, flush=True)
print(f'{n} files with {t} tests are right')
