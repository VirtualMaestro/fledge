# random structs in uniform and storage buffers: every field is read and written on each target and must stand where
# "Buffer layout" of spec/shaders.md says. shader_layout.py COMPILER SEED N [WIDE=1: also long and u64, without GLSL and WGSL]
import os, random, re, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
F, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); H = os.path.dirname(os.path.abspath(__file__)); W = H+'/w'
WIDE = bool(os.environ.get('WIDE')); NAGA = os.environ.get('NAGA', 'naga')
env = dict(os.environ, VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json', LP_NUM_THREADS='1')
def sh(*a):
    p = subprocess.run(a, capture_output=True, text=True, errors='replace', timeout=120, env=env); return p.returncode, p.stdout+p.stderr
SC = {'float': ('f', 4, 4), 'int': ('i', 4, 4), 'u32': ('u', 4, 4)}
def info(t, st):
    'size, alignment, [(offset, accessor, kind)]'
    if t in SC: return SC[t][1], SC[t][2], [(0, '', SC[t][0])]
    if t in ('long', 'u64'): return 8, 8, [(0, '', 'l' if t == 'long' else 'q')]
    m = re.fullmatch(r'([iu]?)vec(\d)', t)
    if m: k = int(m[2]); return 4*k, {2: 8, 3: 16, 4: 16}[k], [(4*j, '.'+'xyzw'[j], m[1] or 'f') for j in range(k)]
    m = re.fullmatch(r'mat(\d)', t)
    if m: k = int(m[1]); return 16*k, 16, [(16*c+4*r, f'[{c}].{"xyzw"[r]}', 'f') for c in range(k) for r in range(k)]
    if t[0] == '[':
        it, c = t[1:-1].split('; '); s, a, l = info(it, st); return s*int(c), a, [(s*q+o, f'[{q}]{x}', k) for q in range(int(c)) for o, x, k in l]
    return st[t][0], 16, st[t][1]
def make(r, name, st, types, inner):
    fs, o, lv, big, pads = [], 0, [], 4, 0
    def pad(to):
        nonlocal o, pads
        while o % to: fs.append((f'_pad{pads}', 'float')); pads += 1; o += 4
    for j in range(r.randint(1, 6)):
        t = r.choice(types); s, a, l = info(t, st); pad(a); big = max(big, a)
        f = f'f{j}'; fs.append((f, t)); lv += [(o+q, '.'+f+x, k) for q, x, k in l]; o += s
    pad(16 if inner else big)
    st[name] = (o, lv, fs)
def gen(k):
    r = random.Random(f'{seed} {k}'); st = {}
    base = ['float', 'int', 'u32', 'vec2', 'vec3', 'vec4', 'ivec2', 'ivec3', 'ivec4', 'uvec2', 'uvec3', 'uvec4', 'mat3', 'mat4']+(['long', 'u64', 'long'] if WIDE else [])
    arr16 = ['vec4', 'ivec4', 'uvec4', 'mat3', 'mat4']; arrs = arr16+['int', 'float', 'u32', 'vec2', 'ivec2']
    A = lambda ts: [f'[{r.choice(ts)}; {r.randint(1, 5)}]' for _ in range(4)]
    make(r, 'In', st, base, True); make(r, 'Mid', st, base+['In', 'In'], True)
    make(r, 'Un', st, base+['In', 'Mid', 'In', '[In; 2]', f'[Mid; {r.randint(1, 3)}]']+A(arr16), False)
    make(r, 'Sto', st, base+['In', 'Mid', 'In', '[In; 2]', f'[Mid; {r.randint(1, 3)}]']+A(arrs), False)
    rd = lambda x, k: {'i': x, 'f': f'bitcast_int({x})', 'u': f'bitcast_int({x})'}[k] if k in 'ifu' else None
    b = ['	let i = int(id.x)']; exp = []; UN, INV = st['Un'], 3; sto = st['Sto']
    def out(x, k, w):
        if k in 'lq': b.append(f'	out[at+{len(w)}] = int({x})'); w.append('i'); b.append(f'	out[at+{len(w)}] = int({x}>>32)'); w.append('h')
        else: b.append(f'	out[at+{len(w)}] = {rd(x, k)}'); w.append(k)
    total = sum(2 if k in 'lq' else 1 for _, _, k in UN[1]+sto[1]); b.append(f'	let at = i*{total}'); w = []; src = []
    for name, s, size in (('u', UN, 0), ('ss[i]', sto, sto[0])):
        for o, x, k in s[1]: out(name+x, k, w); src.append((name[0], o, k))
    arr = any('[' in t for _, t in sto[2])
    def copy(l, x, t):
        if t[0] == '[': [copy(l, f'{x}[{q}]', t[1:-1].split('; ')[0]) for q in range(int(t[1:-1].split('; ')[1]))]; return
        if r.random() < 0.5 or t in SC or t in ('long', 'u64'): l.append(f'	os[i]{x} = ss[i]{x}'); return
        if t in st: [copy(l, f'{x}.{f}', ft) for f, ft in st[t][2] if f[0] != '_']; return
        if t[:3] == 'mat': l.append(f'	os[i]{x} = ss[i]{x}'); return
        if not os.environ.get('NOSWIZ') and t[-1] in '34' and r.random() < 0.4: l.append(f'	os[i]{x}.zx = ss[i]{x}.zx'); l.append(f'	os[i]{x}.y = ss[i]{x}.y'); l += [f'	os[i]{x}.w = ss[i]{x}.w']*(t[-1] == '4'); return
        for q in range(int(t[-1])): l.append(f'	os[i]{x}.{"xyzw"[q]} = ss[i]{x}.{"xyzw"[q]}')
    if arr or r.random() < 0.7:
        for f, t in sto[2]:
            if f[0] != '_': copy(b, '.'+f, t)
    else: b.append('	os[i] = ss[i]')
    text = ''.join(f'struct {s} {{\n'+''.join(f'	{f}: {t}\n' for f, t in st[s][2])+'}\n\n' for s in ('In', 'Mid', 'Un', 'Sto'))
    text += '@compute(1)\nfn go(@builtin(global_invocation_id) id: uvec3, u: Un, ss: [Sto], out: [int], os: [Sto]) {\n'+'\n'.join(b)+'\n}\n\nfn main() {\n}\n'
    return text, UN, sto, src, total, INV
def data(s, count):
    d = bytearray(b'\xee')*(s[0]*count); d = bytearray(d)
    for e in range(count):
        for o, x, k in s[1]:
            v = e*5000+o//4+1; at = e*s[0]+o
            d[at:at+(8 if k in 'lq' else 4)] = struct.pack({'f': '<f', 'i': '<i', 'u': '<I', 'l': '<q', 'q': '<Q'}[k], v if k not in 'lq' else (v+500 << 32)+v)
    return bytes(d)
def one(k):
    text, un, sto, src, total, INV = gen(k); b = f'{W}/l{seed}_{k}'; p = b+'.fdg'; open(p, 'w').write(text); keep = True
    try:
        c, o = sh(F, 'check', p)
        if c or '"ok":false' in o: return k, 'CHECK '+o[:500]
        ud, sd = data(un, 1), data(sto, INV)
        want = []
        for i in range(INV):
            for nm, o, kd in src:
                raw = ud[o:o+8] if nm == 'u' else sd[i*sto[0]+o:i*sto[0]+o+8]; want += struct.unpack('<i', raw[:4])
                if kd in 'lq': want += struct.unpack('<i', raw[4:8])
        if os.environ.get('PACK'):
            import json; P = os.environ['PACK']; os.makedirs(P, exist_ok=True); err = ''
            for tg in ('msl', 'hlsl', 'hlsl50'):
                if WIDE and tg == 'hlsl50': continue
                c, o = sh(F, 'shader', p, '--target', tg, '-o', f'{P}/{seed}_{k}.{tg}')
                if c: err = f'GEN {tg} {o[:300]}'
            os_ = [(q0*sto[0]+o, sd[q0*sto[0]+o:q0*sto[0]+o+(8 if kd in 'lq' else 4)].hex()) for q0 in range(INV) for o, x, kd in sto[1]]
            json.dump({'name': f'layout {seed} {k}', 'inv': INV, 'res': {'u': ud.hex(), 'ss': sd.hex(), 'out': '00'*(4*total*INV), 'os': 'dd'*len(sd)}, 'out': want, 'os': os_}, open(f'{P}/{seed}_{k}.json', 'w'))
            return k, err or 'ok'
        for tg in os.environ.get('TARGETS', 'spirv,msl,hlsl' if WIDE else 'spirv,hlsl,hlsl50,glsl,wgsl,msl').split(','):
            f = f'{b}.{tg}'; spv = f+'.spv'
            c, o = sh(F, 'shader', p, '--target', tg, '-o', f)
            if c: return k, f'GEN {tg} {o[:500]}'
            t = open(f).read() if tg != 'spirv' else ''; entry = 'go'
            if tg == 'spirv':
                os.replace(f, spv); c, o = sh('spirv-val', '--scalar-block-layout', spv)
            elif tg == 'msl':
                at = t.index('kernel void'); open(b+'.cpp', 'w').write(t+LAYOUT_HOST); c, o = sh('clang++', '-std=c++20', '-O1', '-fwrapv', '-w', '-I'+H+'/shim', b+'.cpp', '-o', f+'.exe')
            elif tg == 'wgsl': c, o = sh(NAGA, f, spv)
            elif tg == 'glsl': entry = 'main'; c, o = sh('glslangValidator', '-S', 'comp', '-V', '--target-env', 'vulkan1.1', '-o', spv, f)
            else:
                num = {'u': 0, 'ss': 1, 'out': 2, 'os': 3}
                for a, x, q in re.findall(r'^// go: go_(\w+) is ([tub])(\d+)$', t, re.M): t = re.sub(rf'(\bgo_{a}(?:_\w*)?\b[^;{{]*register\(){x}{q}\)', lambda m: f'{m[1]}{x}{num[a]})', t)
                open(f, 'w').write(t); c, o = sh('glslangValidator', '-D', '--hlsl-offsets', '-S', 'comp', '-e', 'go', '-V', '--target-env', 'vulkan1.1', '-o', spv, f)
            if c: return k, f'COMPILE {tg} {o[:700]}'
            fill = b'\xdd'*len(sd)
            for x, d in (('u', ud), ('ss', sd), ('out', bytes(4*total*INV)), ('os', fill)): open(f'{b}.{x}', 'wb').write(d)
            names = [f'{b}.{x}' for x in ('u', 'ss', 'out', 'os')]
            c, o = sh(f+'.exe', str(INV), *names) if tg == 'msl' else sh(H+'/vkrun2', spv, entry, str(INV), '1', '1', *['buf:'+x for x in names])
            if c: return k, f'RUN {tg} {c} {o[:400]}'
            got = struct.unpack(f'<{total*INV}i', open(names[2]+'.out', 'rb').read()[:4*total*INV]); od = open(names[3]+'.out', 'rb').read()
            for j, (a, g) in enumerate(zip(want, got)):
                if a != g: return k, f'READ {tg} value {j} (of {src[min(j%total, len(src)-1)]}) want {a} got {g}'
            for i in range(INV):
                for o, x, kd in sto[1]:
                    q = i*sto[0]+o; z = 8 if kd in 'lq' else 4
                    if sd[q:q+z] != od[q:q+z]: return k, f'WRITE {tg} os[{i}]{x} offset {o} want {sd[q:q+z].hex()} got {od[q:q+z].hex()}'
        keep = False; return k, 'ok'
    finally:
        for x in os.listdir(W):
            if x.startswith(f'l{seed}_{k}.') and not (keep and x.endswith(('.fdg', '.msl', '.hlsl', '.hlsl50', '.glsl', '.wgsl'))): os.remove(f'{W}/{x}')
LAYOUT_HOST = '''
#undef uint3
#undef abs
#include <cstdio>
#include <cstdlib>
#include <string>
static void *rd(const char *p, size_t *n) { FILE *f = fopen(p, "rb"); fseek(f, 0, SEEK_END); *n = ftell(f); rewind(f); void *b = aligned_alloc(256, (*n + 511) & ~255); if (fread(b, 1, *n, f) != *n) exit(2); fclose(f); return b; }
int main(int c, char **v) {
	size_t n[4]; void *b[4];
	for (int i = 0; i < 4; i++) b[i] = rd(v[2 + i], &n[i]);
	for (uint i = 0; i < (uint)atoi(v[1]); i++) { uint3 id = {i, 0, 0}; go(id, *(Un *)b[0], (Sto *)b[1], (int *)b[2], (Sto *)b[3]); }
	for (int i = 0; i < 4; i++) { FILE *f = fopen((std::string(v[2 + i]) + ".out").c_str(), "wb"); fwrite(b[i], 1, n[i], f); fclose(f); }
}
'''
if __name__ == '__main__':
    cnt = {}
    with ThreadPoolExecutor(2) as ex:
        for k, x in ex.map(one, range(n)):
            w = ' '.join(x.split()[:2]) if x != 'ok' else x; cnt[w] = cnt.get(w, 0)+1
            if w != 'ok' and cnt[w] <= 4: print(k, x, flush=True)
    print(cnt)
