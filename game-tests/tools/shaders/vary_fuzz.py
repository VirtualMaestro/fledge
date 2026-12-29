#!/usr/bin/env python3
"""vary_fuzz.py COMPILER SEED N : random vertex attributes, values between the stages and color outputs, on OpenGL ES (TARGET=webgl2|glsl) against the CPU"""
import os, random, subprocess, sys, ctypes as C
import es
from es import gl, I, V
F, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); T = os.environ.get('TARGET', 'webgl2'); D = os.path.dirname(os.path.abspath(__file__))+'/v'; os.makedirs(D, exist_ok=True)
TY = ['float', 'vec2', 'vec3', 'vec4', 'int', 'ivec2', 'ivec3', 'ivec4', 'u32', 'uvec2', 'uvec3', 'uvec4']
def lanes(t): return int(t[-1]) if 'vec' in t else 1
def kind(t): return 'i' if t[0] == 'i' else 'u' if t[0] == 'u' else 'f'
def lit(t, vs):
    one = [str(float(v)) if kind(t) == 'f' else str(v) if kind(t) == 'i' else f'u32({v})' for v in vs]
    return one[0] if lanes(t) == 1 else f'{t}('+', '.join(one)+')'
def gen(r):
    A = [(f'a{i}', r.choice(TY), l) for i, l in enumerate(r.sample(range(16), r.randint(1, 7)))]
    M = [(f'm{i}', r.choice(TY), l) for i, l in enumerate(r.sample(range(12), r.randint(1, 8)))]
    val = {a: [r.randint(-9, 9) if kind(t) != 'u' else r.randint(0, 9) for _ in range(lanes(t))] for a, t, _ in A}
    def scalar(k, src):
        a, t, *_ = r.choice(src); x = a if lanes(t) == 1 else a+'.'+r.choice('xyzw'[:lanes(t)]); c = {'f': 'float', 'i': 'int', 'u': 'u32'}
        if k == 'u' and kind(t) != 'u': return f'u32(abs(int({x})))'
        return x if kind(t) == k else f'{c[k]}({x})'
    def make(t, src):
        same = [a for a, u, *_ in src if u == t]
        if same and r.random() < .5: return r.choice(same)
        p = [scalar(kind(t), src) for _ in range(lanes(t))]; return p[0] if lanes(t) == 1 else f'{t}('+', '.join(p)+')'
    ps = ', '.join(f'@location({l}) {a}: {t}' for a, t, l in A)
    fields = [f'\t@location({l}) {m}: {t}' for m, t, l in M]; fields.insert(r.randint(0, len(fields)), '\t@builtin(position) pos: vec4')
    s = 'struct Vary {\n'+'\n'.join(fields)+'\n}\n\n'
    k = r.randint(1, 4); mrt = r.random() < .5
    if mrt: s += 'struct Out {\n'+''.join(f'\t@location({i}) c{i}: vec4\n' for i in range(k))+'}\n\n'
    else: k = 1
    s += f'@vertex\nfn vs(@builtin(vertex_index) i: int, {ps}) -> Vary {{\n\treturn Vary {{ pos: vec4(select(-1.0, 3.0, i==1), select(-1.0, 3.0, i==2), 0.0, 1.0), '+', '.join(f'{m}: {make(t, A)}' for m, t, _ in M)+' }\n}\n\n'
    whole = r.random() < .6
    use = M if whole else r.sample(M, r.randint(1, len(M))); src = [('v.'+m if whole else m, t) for m, t, _ in use]
    head = 'v: Vary' if whole else ', '.join(f'@location({l}) {m}: {t}' for m, t, l in use)
    # every lane that arrives counts
    all_ = [f'float({m}{"" if lanes(t) == 1 else "."+"xyzw"[q]})' for m, t in src for q in range(lanes(t))]; r.shuffle(all_)
    outs = [[('+' if False else ' + ').join(f'{x}*{w}.0' for w, x in enumerate(all_[4*c+q::4*k], 1)) or '0.5' for q in range(4)] for c in range(k)]
    outs = [f'vec4({", ".join(o)})' for o in outs]
    s += f'@fragment\nfn fs({head}) -> {"Out" if mrt else "vec4"} {{\n\treturn '+(f'Out {{ '+', '.join(f'c{i}: {o}' for i, o in enumerate(outs))+' }' if mrt else outs[0])+'\n}\n\n'
    call = 'fs(v)' if whole else 'fs('+', '.join(f'v.{m}' for m, _, _ in use)+')'
    s += 'fn main() {\n\tlet v = vs(0, '+', '.join(lit(t, val[a]) for a, t, _ in A)+f')\n\tlet o = {call}\n'
    for c in range(k):
        for q in 'xyzw': s += f'\tprint(o{f".c{c}" if mrt else ""}.{q})\n'
    return s+'}\n', A, val, k
texs = []
for i in range(4): t = es.one('glGenTextures'); gl('glBindTexture', 0xDE1, t); gl('glTexStorage2D', 0xDE1, 1, 0x8814, 1, 1); texs.append(t)
fb = es.one('glGenFramebuffers')
def draw(vs, fs, A, val, k):
    gl('glBindFramebuffer', 0x8D40, fb)
    for i in range(4): gl('glFramebufferTexture2D', 0x8D40, 0x8CE0+i, 0xDE1, texs[i] if i < k else 0, 0)
    gl('glDrawBuffers', k, C.cast((C.c_uint*4)(*[0x8CE0+i for i in range(4)]), V))
    p = gl('glCreateProgram'); a, b = es.shader(0x8B31, vs), es.shader(0x8B30, fs); gl('glAttachShader', p, a); gl('glAttachShader', p, b); gl('glLinkProgram', p); ok = I(); gl('glGetProgramiv', p, 0x8B82, C.cast(C.byref(ok), V))
    if not ok.value: t = C.create_string_buffer(4000); gl('glGetProgramInfoLog', p, 4000, None, C.cast(t, V)); raise Exception('link '+t.value.decode())
    gl('glUseProgram', p)
    for x, t, l in A:
        v = (val[x]+[0, 0, 0, 1])[:4]; ty, f = {'f': (C.c_float, 'glVertexAttrib4fv'), 'i': (C.c_int, 'glVertexAttribI4iv'), 'u': (C.c_uint, 'glVertexAttribI4uiv')}[kind(t)]
        gl(f, l, C.cast((ty*4)(*v), V))
    gl('glDrawArrays', 4, 0, 3); res = []
    for i in range(k): o = (C.c_float*4)(); gl('glReadBuffer', 0x8CE0+i); gl('glReadPixels', 0, 0, 1, 1, 0x1908, 0x1406, C.cast(o, V)); res += list(o)
    e = gl('glGetError'); gl('glDeleteProgram', p); gl('glDeleteShader', a); gl('glDeleteShader', b)
    if e: raise Exception(f'error {e:x}')
    return res
cnt = {}
for j in range(n):
    s, A, val, k = gen(random.Random(seed*100000+j)); q = f'{D}/{seed}_{j}'; open(q+'.fdg', 'w').write(s); r = ''
    w = subprocess.run([F, 'run', q+'.fdg'], capture_output=True, text=True).stdout
    try: want = [float(x) for x in w.split()]
    except ValueError: r = 'cpu '+w[:300]
    if not r:
        t = []
        for e in ('vs', 'fs'):
            p = subprocess.run([F, 'shader', q+'.fdg', '--target', T, '--entry', e, '-o', f'{q}.{e}'], capture_output=True, text=True)
            if '"ok":true' not in p.stdout: r = 'refused '+p.stdout[:400]; break
            t.append(open(f'{q}.{e}').read())
    if not r:
        try:
            got = draw(*t, A, val, k)
            if any(abs(x-y) > 1e-3*max(1, abs(y)) for x, y in zip(got, want)) or len(got) != len(want): r = f'WRONG {got} {want}'
        except Exception as x: r = f'gles {x}'
    c = r.split(' ')[0]; cnt[c] = cnt.get(c, 0)+1
    if r and cnt[c] <= 3: print(j, r[:600], flush=True)
print(cnt)
