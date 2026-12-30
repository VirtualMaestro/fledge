#!/usr/bin/env python3
"""with_features.py COMPILER FILES...: adds one feature that the program does not use (an interface, an operator, an invariant, a stream,
parallel code, delete, a global, a shader, a generic type, a vector) to each program. Many of them switch on a pass over the whole
program: `test` and `run` must give what they gave without. FEATURES=a,b: only those."""
import concurrent.futures as cf, os, shutil, subprocess, sys, tempfile
C = os.path.abspath(sys.argv[1])
E = {k: v for k, v in os.environ.items() if not k.endswith('_BASE_URL')}
F = {
    'vector': 'fn zz_vector() -> vec2 { return vec2(1.0) }',
    'shader': '@fragment\nfn zz_frag(uv: vec2) -> vec4 { return vec4(uv, 0.0, 1.0) }',
    'interface': 'interface ZzShape {\n\tfn zz_area(s: Self) -> f64\n}\n\nstruct ZzSq { s: f64 }\n\nimpl ZzShape for ZzSq {\n\tfn zz_area(s: ZzSq) -> f64 { return s.s*s.s }\n}\n\nfn zz_all(xs: [ZzShape]) -> f64 {\n\tvar t = 0.0\n\tfor x in xs { t += zz_area(x) }\n\treturn t\n}',
    'operator': 'struct ZzV { x: int }\n\nfn +(a: ZzV, b: ZzV) -> ZzV = ZzV { x: a.x+b.x }\n\nfn zz_sum(a: ZzV) -> ZzV = a+a',
    'invariant': 'struct ZzR {\n\tlo: int\n\thi: int\n\tinvariant lo<=hi\n}\n\nfn zz_grow(r: ZzR) { r.hi += 1 }',
    'requires': 'fn zz_div(a, b: int) -> int\n\trequires b!=0\n\tensures result<=a||a<0||b<0\n{\n\treturn a/b\n}',
    'stream': 'struct ZzCount { at: int, end: int }\n\nfn zz_next(q: ZzCount) -> int? {\n\tif q.at>=q.end { return none }\n\tq.at += 1\n\treturn q.at\n}\n\nfn next(q: ZzCount) -> int? = zz_next(q)\n\nfn zz_use() -> int {\n\tvar t = 0\n\tlet q = ZzCount { at: 0, end: 3 }\n\tfor x in q { t += x }\n\treturn t\n}',
    'parallel': 'fn zz_par(xs: [int]) {\n\tparallel for i in 0..len(xs) { xs[i] += 1 }\n}',
    'spawn': 'fn zz_work(n: int) -> int = n+1\n\nfn zz_spawn() -> int {\n\tlet t = spawn zz_work(1)\n\treturn wait(t)\n}',
    'delete': 'struct ZzN { next: ZzN?, v: int }\n\nfn zz_del() {\n\tlet n = ZzN { next: none, v: 1 }\n\tdelete n\n}',
    'global': 'var zz_global: [str] = []\n\nfn zz_push(s: str) { push(zz_global, s) }',
    'generic': 'struct ZzBox[T] { v: T }\n\nfn zz_get[T](b: ZzBox[T]) -> T = b.v\n\nfn zz_gen() -> int = zz_get(ZzBox { v: 3 })+len(zz_get(ZzBox { v: "a" }))',
    'closure': 'struct ZzCb { f: fn(int) -> int }\n\nfn zz_cb(k: int) -> ZzCb = ZzCb { f: x => x+k }\n\nfn zz_call() -> int {\n\tlet q = zz_cb(3)\n\treturn q.f(4)\n}',
    'value struct': 'value struct ZzP { x: f32, y: f32 }\n\nfn zz_ps(n: int) -> [ZzP] = array(n, ZzP { x: 0.0, y: 1.0 })',
    'embed': '@export\nfn zz_exported(a: int) -> int = a+1',
}
only = [x for x in os.environ.get('FEATURES', '').split(',') if x] or list(F)


def run(cmd, d):
    try: p = subprocess.run([C, *cmd], cwd=d, capture_output=True, text=True, errors='replace', timeout=120, env=E, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return 'slow'
    return p.returncode, p.stdout, p.stderr


def one(f):
    folder, name = os.path.split(os.path.abspath(f)); src = open(f).read(); out = []
    with tempfile.TemporaryDirectory() as d:
        w = d + '/w'; os.mkdir(w)
        for x in os.listdir(folder):
            p = os.path.join(folder, x)
            if x != name and not (x.endswith('.fdg') and f'use {x[:-4]}' not in src): os.symlink(p, os.path.join(w, x))
        def go(): return [run(['test', name], w), run(['run', name], w)]
        open(w + '/' + name, 'w').write(src); a = go()
        if a != go(): return f, [('unstable', '')]
        for k in only:
            open(w + '/' + name, 'w').write(src + '\n' + F[k] + '\n')
            for x, y in zip(a, go()):
                if x != y:
                    out.append((k, f'{str(x)[:260]}\n     {str(y)[:420]}')); break
    return f, out


n = {}
with cf.ThreadPoolExecutor(int(os.environ.get('J', '3'))) as x:
    for f, out in x.map(one, sys.argv[2:]):
        for k, t in out:
            n[k] = n.get(k, 0) + 1
            print(os.path.basename(f), k, t, flush=True)
print(len(sys.argv) - 2, 'files', n)
