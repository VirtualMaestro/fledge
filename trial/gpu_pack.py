# runs a pack of shader_fuzz.py (PACK=DIR) on the GPU of this machine and compares with the CPU's results in it
# gpu_pack.py metal METALRUN DIR | gpu_pack.py dxc D3D12RUN DIR DXC | gpu_pack.py fxc D3DOLD DIR
import json, os, re, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
mode, host, pack = sys.argv[1:4]
ext = {'metal': 'msl', 'dxc': 'hlsl', 'fxc': 'hlsl50'}[mode]
tmp = tempfile.mkdtemp()
def sh(*a):
    try:
        p = subprocess.run(a, capture_output=True, text=True, errors='replace', timeout=120)
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return 124, 'timeout'
def layout(j, b, src, text):
    inv = j['inv']; data = {k: bytes.fromhex(v) for k, v in j['res'].items()}
    for k, v in data.items(): open(f'{b}.{k}', 'wb').write(v)
    if mode == 'metal': c, o = sh(host, src, 'compute', 'go', str(inv), '1', '1', *[f'buf:{b}.{k}' for k in data])
    else:
        reg = {m[1]: (m[2], m[3]) for m in re.finditer(r'\bgo_(\w+?)_?(?:_block)? *(?:\{[^}]*\} *)?: *register\(([tub])(\d+)', text)}
        for m in re.finditer(r'^// go: go_(\w+) is ([tub])(\d+)', text, re.M): reg[m[1]] = (m[2], m[3])
        if set(reg) != set(data): return j['name'], 'REG', str(reg)
        if mode == 'dxc':
            c, o = sh(sys.argv[4], '-nologo', '-HV', '2018', '-T', 'cs_6_2' if '64' in text else 'cs_6_0', '-E', 'go', '-Fo', b + '.dxil', src)
            if c: return j['name'], 'COMPILE', o[:700]
            c, o = sh(host, 'compute', b + '.dxil', str(inv), '1', '1', *[f'{ {"u": "uav", "t": "srv", "b": "cbv"}[t]}@{i}:{b}.{k}' for k, (t, i) in reg.items()])
        else: c, o = sh(host, 'compute', src, 'go', str(inv), '1', '1', *[f'{t}{i}={b}.{k}' for k, (t, i) in reg.items()])
    if c: return j['name'], 'COMPILE' if 'error' in o.lower() else 'RUN', '\n'.join(l for l in o.splitlines() if 'warning' not in l)[:700]
    got = open(f'{b}.out.out', 'rb').read(); got = struct.unpack(f'{len(j["out"])}i', got[:4*len(j['out'])]); w = open(f'{b}.os.out', 'rb').read()
    d = [f'read {i}: want {a} got {g}' for i, (a, g) in enumerate(zip(j['out'], got)) if a != g] + [f'write at {o}: want {h} got {w[o:o+len(h)//2].hex()}' for o, h in j['os'] if w[o:o+len(h)//2].hex() != h]
    return (j['name'], 'DIFF', f'{len(d)}: ' + '; '.join(d[:4])) if d else (j['name'], 'ok', '')
def one(f):
    j = json.load(open(os.path.join(pack, f))); b = os.path.join(tmp, f[:-5]); src = os.path.join(pack, f[:-5] + '.' + ext)
    if not os.path.exists(src): return j['name'], 'none', ''
    text = open(src).read()
    if 'res' in j: return layout(j, b, src, text)
    n, inv = j['n'], j['inv']
    data = {'xs': struct.pack('16i', *j['xs']), 'fs': struct.pack('16f', *j['fs']), 'iout': bytes(4*n*inv), 'fout': bytes(4*n*inv)}
    for k, v in data.items(): open(f'{b}.{k}', 'wb').write(v)
    if mode == 'metal':
        c, o = sh(host, src, 'compute', 'go', str(inv), '1', '1', *[f'buf:{b}.{k}' for k in data])
        written = data
    else:
        reg = {m[1]: (m[2], m[3]) for m in re.finditer(r'\bgo_(\w+) : register\(([tu])(\d+)', text)}
        written = [k for k in reg if reg[k][0] == 'u']
        if mode == 'dxc':
            c, o = sh(sys.argv[4], '-nologo', '-HV', '2018', '-T', 'cs_6_0', '-E', 'go', '-Fo', b + '.dxil', src)
            if c: return j['name'], 'COMPILE', o[:500]
            c, o = sh(host, 'compute', b + '.dxil', str(inv), '1', '1', *[f'{"uav" if t == "u" else "srv"}@{i}:{b}.{k}' for k, (t, i) in reg.items()])
        else:
            c, o = sh(host, 'compute', src, 'go', str(inv), '1', '1', *[f'{t}{i}={b}.{k}' for k, (t, i) in reg.items()])
    if c: return j['name'], 'COMPILE' if 'error' in o.lower() else 'RUN', '\n'.join(l for l in o.splitlines() if 'warning' not in l)[:700]
    got = []
    for k in ('iout', 'fout'):
        d = open(f'{b}.{k}.out', 'rb').read() if k in written else data[k]
        got += struct.unpack(f'{n*inv}i', d[:4*n*inv])
    fl = lambda x: struct.unpack('f', struct.pack('i', x))[0]; d = []
    for i, (a, g) in enumerate(zip(j['want'], got)):
        if a == g: continue
        if i < n*inv:
            d.append(f'i[{i//n}][{i%n}] cpu {a} gpu {g}'); continue
        x, y = fl(a), fl(g)
        if x == y or (x != x and y != y) or abs(x-y) <= 2e-3*max(1, abs(x)): continue
        d.append(f'f[{i//n-inv}][{i%n}] cpu {x} gpu {y}')
    return (j['name'], 'DIFF', f'{len(d)}: ' + '; '.join(d[:3])) if d else (j['name'], 'ok', '')
cnt = {}
with ThreadPoolExecutor(3) as ex:
    for name, r, o in ex.map(one, sorted(f for f in os.listdir(pack) if f.endswith('.json'))):
        cnt[r] = cnt.get(r, 0) + 1
        if r not in ('ok', 'none') and cnt[r] <= 60: print(f'{r} {name}: {o.strip()}', flush=True)
print('TOTAL', mode, pack, cnt)
