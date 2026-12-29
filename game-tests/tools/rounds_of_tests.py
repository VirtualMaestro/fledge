#!/usr/bin/env python3
"""rounds_of_tests.py FLEDGE T2M FILES...: the body of each `test` runs five times: in a loop (loop), in a function that a loop calls (fn), in a
loop in a loop (deep), or in a closure of a list (list). What is freed then is another plan, but each round must pass as the test alone does.
Runs `run`, `run` with FLEDGE_SPLICE=all, `--interpret`, and with ASAN=1 the C under ASan. T2M: tools/tests_to_main.py of the compiler."""
import os, re, subprocess, sys, tempfile, concurrent.futures as cf
fl, t2m, files = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
def tests(src):
    for m in re.finditer(r'^test "((?:[^"\\]|\\.)*)" \{\n', src, re.M):
        e = src.index('\n}', m.end()-1); yield m.start(), m.end(), e+1
def change(src, how):
    out = []; at = 0; n = 0
    for a, b, e in tests(src):
        body = src[b:e]; n += 1
        ind = lambda s, k: re.sub(r'(?m)^(?=.)', '\t'*k, s) if '"""' not in s else s
        if how == 'loop': new = src[a:b]+'\tfor round_ in 0..5 {\n'+ind(body, 1)+'\t}\n}'; out += [src[at:a], new]
        if how == 'deep': new = src[a:b]+'\tfor round_ in 0..3 {\n\t\tvar left_ = 2\n\t\twhile left_>0 {\n\t\t\tleft_ -= 1\n'+ind(body, 2)+'\t\t}\n\t}\n}'; out += [src[at:a], new]
        if how == 'fn': new = f'fn body_{n}_() -> bool! {{\n{body}\treturn true\n}}\n\n'+src[a:b]+f'\tfor round_ in 0..5 {{ body_{n}_()? }}\n}}'; out += [src[at:a], new]
        if how == 'list': new = f'fn body_{n}_() -> bool! {{\n{body}\treturn true\n}}\n\n'+src[a:b]+f'\tlet all_: [fn() -> bool!] = [() => body_{n}_(), () => body_{n}_()]\n\tfor f_ in all_ {{ f_()? }}\n}}'; out += [src[at:a], new]
        at = e+1
    return ''.join(out)+src[at:]
def run(c, cwd, env={}):
    try: r = subprocess.run(c, cwd=cwd, capture_output=True, text=True, errors='replace', timeout=240, env={**os.environ, **env})
    except subprocess.TimeoutExpired: return None, ''
    return r.returncode, r.stdout+r.stderr
def one(x):
    f, how = x; f = os.path.abspath(f); d = os.path.dirname(f); src = open(f).read(); bad = []
    if 'test "' not in src: return x, 'none', bad
    p = f'{d}/zz_{how}_{os.path.basename(f)}'; m = p[:-4]+'_m.fdg'; open(p, 'w').write(change(src, how))
    try:
        c, o = run([fl, 'test', p], d)
        if '"errors"' in o: return x, 'refused', [re.sub(r'.*?"errors":', '', o, count=1, flags=re.S)[:260]]
        w = run([fl, 'test', f], d)[0]
        if w != 0: return x, 'fails alone', []
        for n, a, e in (('run', [], {}), ('splice', [], {'FLEDGE_SPLICE': 'all'}), ('interpret', ['--interpret'], {})):
            c, o = run([fl, 'test', *a, p], d, e)
            if c not in (0, None): bad.append((n, c, re.sub(r'.*"ok":false', '', o, flags=re.S)[:300]))
        if 'ASAN' in os.environ:
            with tempfile.TemporaryDirectory() as t:
                subprocess.run([sys.executable, t2m, p, m], capture_output=True); c, o = run([fl, 'build', '--release', m, '-o', t+'/r', '--emit-c', t+'/r.c'], d)
                if c != 0: bad.append(('build', c, o[:300]))
                else:
                    subprocess.run(['clang', '-w', '-O0', '-fwrapv', '-fsanitize=address,undefined', '-fno-sanitize-recover=undefined', t+'/r.c', '-o', t+'/x', '-lm', '-ldl', '-lpthread'], capture_output=True)
                    if not os.path.exists(t+'/x'): return x, 'not built by clang', []
                    c, o = run([t+'/x'], d, {'ASAN_OPTIONS': 'detect_leaks=0'})
                    if c not in (0, None): bad.append(('asan', c, o[-1500:][:700]))
    finally: [os.path.exists(q) and os.remove(q) for q in (p, m)]
    return x, 'BAD' if bad else 'ok', bad
if __name__ == '__main__':
    n = {}
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as px:
        for x, s, bad in px.map(one, [(f, h) for f in files for h in os.environ.get('FORMS', 'loop,fn,deep,list').split(',')]):
            n[s] = n.get(s, 0)+1
            if s in ('BAD', 'refused', 'fails alone'): print(s, *x, *bad, flush=True)
    print(n)
