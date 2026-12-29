#!/usr/bin/env python3
"""flowfuzz.py COMPILER SEED N : random loops with return, break and continue, through real FXC and asmrun.py"""
import os, random, subprocess, sys
import asmrun
F, seed, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); H = os.path.dirname(os.path.abspath(__file__)); D = f'{H}/t/f{seed}'; os.makedirs(D, exist_ok=True)
CONST = float(os.environ.get('CONST', '0.15'))
def gen(r):
    n = [0]; NAT = os.environ.get('NAT')
    def new(p): n[0] += 1; return f'{p}{n[0]}'
    def val(vs): return r.choice(vs + ['k', 't', str(r.randint(0, 9)), f'xs[({r.choice(vs+["k"])})&7]'])
    def cond(vs):
        if r.random() < CONST: return r.choice(['true', 'false', '1<2', f'{r.choice(vs)}=={r.choice(vs)}'if vs else 'true'])
        a, c = val(vs), val(vs); return r.choice([f'{a}<{c}', f'{a}=={c}', f'({a}+{c})&1==0', f'{a}>{r.randint(0,6)}', f'{a}%3=={r.randint(0,2)}'])
    def block(d, vs, loop, ind, iff=False):
        o = []; T = '\t'*ind
        for _ in range(r.randint(1, 3)):
            q = r.random()
            if q < .3 and d < 3:
                if r.random() < .6:
                    v = new('a'); lo = r.randint(-1, 2); o += [f'{T}for {v} in {lo}..{lo+r.randint(1,4)} {{'] + block(d+1, vs+[v], True, ind+1) + [T+'}']
                else:
                    v = new('w'); o += [f'{T}var {v} = 0', f'{T}while {v}<{r.randint(1,4)}' + r.choice(['', f'&&{cond(vs)}']) + ' {', f'{T}\t{v} += 1'] + block(d+1, vs+[v], True, ind+1) + [T+'}']
            elif q < .6 and d < 5:
                o += [f'{T}if {cond(vs)} {{'] + block(d+1, vs, loop, ind+1, True)
                if r.random() < .3 and not NAT: o += [T+'} else {'] + block(d+1, vs, loop, ind+1, True)
                o += [T+'}']
            elif q < .72 and (loop or d) and (not NAT or iff): o += [f'{T}return {val(vs)}+{r.randint(10,99)}']; break
            elif q < .8 and loop and (not NAT or iff): o += [T+r.choice(['break', 'continue'])]; break
            else: o += [f'{T}t = (t*3+{val(vs)})&65535']
        if NAT and not iff: o += [f'{T}t = (t*3+{val(vs)})&65535']
        return o
    return '\n'.join(block(0, [], False, 1))
def flags(body):
    out = []; st = []; deep = int(os.environ['FLAG'])
    def loops(): return sum(x == 'L' for x in st)
    for l in body.split('\n'):
        t = l.strip(); T = l[:len(l)-len(l.lstrip('\t'))]
        if t.startswith('return') and loops() >= deep:
            out += [f'{T}ret = {t[7:]}', f'{T}done = true', f'{T}break']; continue
        if t == '} else {': out.append(l); continue
        if t == '}':
            k = st.pop(); out.append(l)
            if k == 'L' and loops()+1 >= deep: out.append(f'{T}if done {{ break }}' if loops() else f'{T}if done {{ return ret }}')
            continue
        out.append(l)
        if t.endswith('{'): st.append('L' if t.startswith(('for', 'while')) else 'I')
    return '\tvar ret = 0\n\tvar done = false\n'+'\n'.join(out)
def sh(*a):
    p = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100); return p.returncode, p.stdout.decode('latin1')
def text(body): return f'''fn f(k: int, xs: [int]) -> int {{
	var t = 1
{body}
	return t
}}

@compute(1)
fn go(@builtin(global_invocation_id) id: uvec3, xs: [int], out: [int]) {{
	let i = int(id.x)
	out[i] = f(i, xs)
}}

fn main() {{
	let xs = [3, 1, 4, 0, 5, 2, 6, 7]
	let out = array(8, 0)
	for i in 0..8 {{ go(uvec3(u32(i), 0, 0), xs, out) }}
	for x in out {{ print(x) }}
}}
'''
def test(body, k):
    p = f'{D}/{k}'; open(p+'.fdg', 'w').write(text(flags(body) if os.environ.get('FLAG') else body))
    c, o = sh('timeout', '3', F, 'run', p+'.fdg')
    if c: return 'cpu', o[:300]
    want = [int(x) for x in o.split()]
    c, o = sh(F, 'shader', p+'.fdg', '--target', os.environ.get('T', 'hlsl50'), '-o', p+'.hlsl')
    if c: return 'gen', o[:300]
    sh('bash', '-c', f'cd {D}; timeout 60 {H}/dis.sh {k}.hlsl cs_5_0 go {os.environ.get("FLAGS","0")} > {k}.asm 2> {k}.err')
    a = open(p+'.asm', 'rb').read().decode('latin1').replace('\0', '')
    if 'cs_5_0' not in a: return 'fxc', ' '.join(l for l in open(p+'.err', encoding='latin1').read().split('\n') if 'error' in l)[-300:]
    b = {'t0': [3, 1, 4, 0, 5, 2, 6, 7], 'u0': [0]*8}
    try: e = asmrun.run(a, b, 8)
    except Exception as x: return 'asm', repr(x)
    got = [asmrun.s(x) for x in b['u0']]
    return ('ok', '') if got == want and not e else ('diff', f'cpu {want} fxc {got} {e or ""}')
def small(body, k):
    ls = body.split('\n'); i = 0; tries = 0
    while i < len(ls) and tries < 120:
        # a line, or a block from its line to the closing brace; or only the wrapping lines of it
        t = ls[i]; ind = len(t)-len(t.lstrip('\t')); j = i
        if t.rstrip().endswith('{'):
            j = i+1
            while not (len(ls[j])-len(ls[j].lstrip('\t')) == ind and ls[j].strip() == '}'): j += 1
        done = False
        for cand in ([ls[:i]+ls[j+1:]] + ([ls[:i]+[x[1:] for x in ls[i+1:j]]+ls[j+1:]] if j > i and not any(x.strip() == '} else {' and len(x)-len(x.lstrip('\t')) == ind for x in ls[i:j]) else [])):
            tries += 1
            if test('\n'.join(cand), k)[0] == 'diff': ls = cand; done = True; break
        if not done: i += 1
    return '\n'.join(ls)
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor; import collections
    def one(k): b = gen(random.Random(seed*100000+k)); return k, b, *test(b, k)
    n = collections.Counter(); bad = []
    with ThreadPoolExecutor(3) as ex:
        for k, body, w, o in ex.map(one, range(N)):
            n[w] += 1
            if w not in ('ok', 'cpu'): bad.append((k, body, w, o))
    print(dict(n))
    for k, body, w, o in bad[:int(os.environ.get('SHOW', '6'))]:
        if w == 'diff': body = small(body, f'm{k}'); o = test(body, f'm{k}')[1]
        print(f'--- {k} {w}: {o}\n{body if w == "diff" else ""}')
