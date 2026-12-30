#!/usr/bin/env python3
"""all_parallel.py COMPILER T2M FILES...: every `map`, `filter`, `any`, `sum` .. that a release build may run on several threads does so, however
short it is, and only helper threads run its items. Under ASan and UBSan the program must print what the plain build prints.
T2M: tools/tests_to_main.py of the compiler. FORM=loop|fn|deep|list runs the body of each test in rounds (rounds_of_tests.py)."""
import os, re, subprocess, sys, tempfile, concurrent.futures as cf
fl, t2m, files = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3:]
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}; E['FLEDGE_THREADS'] = '4'
FORM = os.environ.get('FORM')
if FORM:
    x = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rounds_of_tests.py')).read(); exec(x[x.index('def tests('):x.index('def run(')])
def run(c, d, **e):
    try: r = subprocess.run(c, cwd=d, capture_output=True, text=True, errors='replace', timeout=200, env={**E, **e}, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return None, '', ''
    return r.returncode, r.stdout, r.stderr
def one(f):
    f = os.path.abspath(f); d = os.path.dirname(f)
    with tempfile.TemporaryDirectory() as t:
        m = f'{d}/zp_{os.path.basename(f)}'
        try:
            if re.search(r'(?m)^test ', open(f, errors='replace').read()):
                g = f
                if FORM: g = f'{d}/zq_{os.path.basename(f)}'; open(g, 'w').write(change(open(f).read(), FORM))
                subprocess.run([sys.executable, t2m, g, m], capture_output=True)
                if FORM: os.remove(g)
            else: open(m, 'w').write(open(f, errors='replace').read())
            c, o, e = run([fl, 'build', '--release', m, '-o', t+'/r', '--emit-c', t+'/r.c'], d)
        finally:
            if os.path.exists(m): os.remove(m)
        if c != 0: return f, 'refused', o[:200]
        s = open(t+'/r.c', errors='surrogateescape').read()
        n = len(re.findall(r'if \([^\n]*tn_par\(w', s))
        if not n: return f, 'no parallel', ''
        k = s.count('const int64_t worth = 400000;')+s.count('if (!tn_pool.helpers && rest < worth * 5) return 0;')+s.count('int64_t n, int64_t cost, int64_t mode) {\n')
        if k != 3: return f, 'the runtime changed', ''
        s = s.replace('const int64_t worth = 400000;', 'const int64_t worth = 0; if (!(mode & TN_PAR_FIRST)) mode |= TN_PAR_AWAY; if (!cost) cost = 100;').replace('if (!tn_pool.helpers && rest < worth * 5) return 0;', '')
        s = s.replace('int keep = __atomic_load_n(&tn_gspare_n[k], __ATOMIC_RELAXED) < most;', 'int keep = 0; (void)most;') # else ASan does not see that a chunk is free
        s = s.replace('rest < 1e15 ? (int64_t)(rest / 200000) : INT64_MAX', 'INT64_MAX')
        open(t+'/r.c', 'w', errors='surrogateescape').write(s)
        p = subprocess.run(['clang', '-w', '-O1', '-g', '-fwrapv', '-fsanitize=address,undefined', '-fno-sanitize-recover=undefined', t+'/r.c', '-o', t+'/x', '-lm', '-ldl', '-lpthread']+os.environ.get('LIBS', '').split(), capture_output=True, text=True)
        if p.returncode: return f, 'not built by clang', p.stderr[-200:]
        a = run([t+'/r'], d); b = run([t+'/x'], d, ASAN_OPTIONS='detect_leaks=0')
        if None in (a[0], b[0]): return f, 'too slow', ''
        if 'AddressSanitizer' in b[2] or 'runtime error: ' in b[2] and '.c:' in b[2]: return f, 'BAD', b[2][:3000]
        if a[:2] != b[:2]: return f, 'other output', f'{a[0]} {b[0]} '+next((f'{x!r} {y!r}' for x, y in zip(a[1].split('\n'), b[1].split('\n')) if x != y), '')[:300]+b[2][:300]
        return f, 'ok', n
if __name__ == '__main__':
    n = {}; sites = 0
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '4'))) as px:
        for f, k, o in px.map(one, files):
            n[k] = n.get(k, 0)+1
            if k == 'ok': sites += o
            elif k != 'no parallel': print(k, os.path.relpath(f), o, flush=True)
    print(n, sites, 'places')
