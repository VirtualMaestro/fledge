#!/usr/bin/env python3
"""same_choice.py FLEDGE SEED COUNT FILES...: in a program that passes, one argument, item or value x becomes `(yes_() ? x : x)`, or the
result of `same_(x)`, `(x)`, `[x][0]`, `Box_ { v: x }.v` or a `match` (FORMS=choice,same,paren,item,field,match): it must still pass `check`, and `test` must give the same. Prints what differs, one of each message.
ASAN=1: the changed program is built for release with ASan and its tests must pass there (needs tools/tests_to_main.py in T2M)."""
import collections, os, random, re, subprocess, sys, tempfile, concurrent.futures as cf
fl = os.path.abspath(sys.argv[1]); seed, n = int(sys.argv[2]), int(sys.argv[3]); files = sys.argv[4:]
TOK = re.compile(r'//[^\n]*|"(?:\\.|[^"\\])*"|\$"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_]\w*|\d[\w.]*|=>|->|&&|\|\||\?\?|\.\.|==|!=|<=|>=|\s+|.', re.S)
def spots(src):
    """(start, end, name of the call) of each argument in ( ) of a call, and of each value after `let x =`"""
    out = []; st = []; at = 0; prev = ''; line = ''
    toks = [(m.start(), m.end(), m[0]) for m in TOK.finditer(src)]
    for i, (a, b, t) in enumerate(toks):
        if t[0].isspace() or t[:2] == '//': 
            continue
        if t in '([{':
            call = t == '(' and prev and (prev[0].isalpha() or prev[0] == '_') and prev not in ('if', 'while', 'for', 'match', 'return', 'in', 'fn')
            head = src.rfind('\n', 0, a); decl = re.match(r'\s*(@\w+(\([^)]*\))?\s*)*(fn|extern|struct|enum|value|interface|type|test|const|@)', src[head+1:a+1])
            st.append([t, prev if call and not decl else None, b])
        elif t in ')]}' and st:
            o, name, s = st.pop()
            if name and src[s:a].strip(): out.append((s, a, name))
        elif t == ',' and st and st[-1][1]:
            out.append((st[-1][2], a, st[-1][1])); st[-1][2] = b
        prev = t
    for m in re.finditer(r'^\t+(?:let|var) \w+ = ([^\n]+)$', src, re.M):
        if '{' not in m[1] or m[1].count('{') == m[1].count('}'): out.append((m.start(1), m.end(1), 'let'))
    return [x for x in out if '=>' not in src[x[0]:x[1]] and '\n' not in src[x[0]:x[1]] and src[x[0]:x[1]].count('(') == src[x[0]:x[1]].count(')')]
def run(c, cwd): 
    try: r = subprocess.run(c, cwd=cwd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired: return 'slow'
    return r.stdout
base = {}
def one(k):
    r = random.Random(k); f = os.path.abspath(r.choice(files)); src = open(f).read(); sp = spots(src)
    if not sp: return None
    a, b, name = r.choice(sp); x = src[a:b].strip(); how = r.choice(os.environ.get('FORMS', 'choice,choice,same,paren,item,field,match').split(','))
    if how == 'match' and name != 'let': how = 'paren'
    new = {'choice': f'(yes_() ? {x} : {x})', 'same': f'same_({x})', 'paren': f'({x})', 'item': f'[{x}][0]', 'field': f'Box_ {{ v: {x} }}.v', 'match': f'match len("a") {{ 1 => {x}, _ => {x} }}'}[how]
    out = src[:a]+(' ' if src[a:a+1] == ' ' else '')+new+src[b:]+'\n\nfn yes_() -> bool = len("a")==1\n\nfn same_[T](x: T) -> T = x\n\nstruct Box_[T] {\n\tv: T\n}\n'
    d = os.path.dirname(f); p = tempfile.mktemp('.fdg', 'zz_same_', d); open(p, 'w').write(out)
    try:
        g = run([fl, 'check', p], d)
        if '"ok":true' not in g:
            m = re.search(r'"code":"(\w+)","message":"(.*?)","at"', g); return ('check', name, how, m[1] if m else '?', re.sub(r'`[^`]*`', '`X`', m[2] if m else g[:200])[:110], os.path.basename(f), x[:80])
        if 'test "' not in src: return None
        if 'ASAN' in os.environ:
            with tempfile.TemporaryDirectory() as t:
                m = p[:-4]+'_m.fdg'; subprocess.run([sys.executable, os.environ['T2M'], p, m], capture_output=True)
                try: b = subprocess.run([fl, 'build', '--release', m, '-o', t+'/r', '--emit-c', t+'/r.c'], cwd=d, capture_output=True, text=True, timeout=300)
                finally: os.path.exists(m) and os.remove(m)
                if b.returncode: return ('build', name, how, '', (b.stdout+b.stderr)[:300], os.path.basename(f), x[:80])
                b = subprocess.run(['clang', '-w', '-O0', '-fwrapv', '-fsanitize=address,undefined', '-fno-sanitize-recover=undefined', t+'/r.c', '-o', t+'/x', '-lm', '-ldl', '-lpthread'], capture_output=True, text=True)
                y = subprocess.run([t+'/x'], cwd=d, capture_output=True, text=True, timeout=300, env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'})
                if y.returncode: return ('asan', name, how, '', re.sub(r'0x\w+|==\d+==', '', (y.stderr or y.stdout)[:400]), os.path.basename(f), x[:80]+f' seed {k}')
            return None
        t = run([fl, 'test', p], d); w = base.get(f) or run([fl, 'test', f], d); base[f] = w
        strip = lambda s: re.sub(r'"(at|ms|file|seconds|time)":("[^"]*"|[\d.]+),?', '', s.split('\n')[-2] if '\n' in s else s)
        if t != 'slow' and strip(t) != strip(w): return ('test', name, how, '', strip(t)[:300], os.path.basename(f), x[:80])
    finally: os.remove(p)
if __name__ == '__main__':
    seen = collections.Counter(); ex = {}
    with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as px:
        for q in px.map(one, range(seed, seed+n)):
            if q: seen[q[:5]] += 1; ex.setdefault(q[:5], q[5:])
    for k, c in sorted(seen.items(), key=lambda z: (z[0][0], z[0][3], z[0][4])): print(c, *k, '|', *ex[k])
    print(n, 'tried', sum(seen.values()), 'differ')
