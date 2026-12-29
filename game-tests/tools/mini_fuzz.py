#!/usr/bin/env python3
"""mini_fuzz.py COMPILER OLD SEED N [asan]: small programs around one value with two or three names: made, put into a second one, stored,
returned, read and changed through each name at any place. Output as that of OLD's interpreter in every mode."""
import os, random, sys, named_fuzz as nf
ITEMS = 'ITEMS' in os.environ  # many calls that keep an item of the array
PLAIN = 'PLAIN' in os.environ  # no change after the store, no second place
from concurrent.futures import ThreadPoolExecutor
if __name__ == "__main__": nf.F, nf.O, seed, N = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); nf.ASAN = "asan" in sys.argv; nf.seed = seed
def gen(r):
    fl = [('size', 'int')]+([('tag', 'str')] if r.random() < .6 else [])+[('tiles', '[Item]' if ITEMS else r.choice(['[int]', '[int]', '[str]', '[Item]']))]
    two = r.random() < .3; it = dict(fl)['tiles'][1:-1]; fl += [('more', f'[{it}]')] if two else []; tag = 'tag' in dict(fl); nest = r.random() < .4  # Box { room: Room }
    top = 'Box' if nest else 'Room'; opt = r.random() < .3; n = [0]
    item = lambda: {'int': r.choice(['i', '7', 'i*2']), 'str': r.choice(['"q"+str(i)', '"c"', 'str(i)']), 'Item': r.choice(['Item { id: i, name: "n"+str(i) }', 'Item { id: 3, name: "c" }'])}[it]
    def arr():
        o = ['[%s]' % item(), '[%s, %s]' % (item(), item())]
        if it != 'Item': o += ['array(%d, %s)' % (r.randint(1, 4), item())]*2
        if it == 'int': o += ['range(i, i+3)', 'map(range(0, 3), x => x+i)']
        if it == 'str': o += ['split("a,b,"+str(i), ",")', 'map(range(0, 3), x => str(x+i))']
        if it == 'Item': o += ['map(range(0, 2), x => Item { id: x, name: "m"+str(i) })']*2
        return r.choice(o+['make(i)']*2)
    rd = {'int': ['%s[0]', 'int(sum(%s))'], 'str': ['len(%s[0])'], 'Item': ['%s[0].id', 'len(%s[0].name)']}[it]
    tx = {'int': ['str(%s[0])'], 'str': ['%s[0]', 'join(%s, "+")'], 'Item': ['%s[0].name']}[it]
    A, R, B = [], [], []       # names of arrays, rooms, boxes
    def num():
        o = ['i', '1']+[('len(%s)' if r.random() < .5 else r.choice(rd)) % a for a in arrs()]
        return r.choice(o)
    def arrs(): return A+[x+'.tiles' for x in R]+[x+'.room.tiles' for x in B]
    def text(): return r.choice(['"t"', 'str(i)']+[r.choice(tx) % a for a in arrs()]+([x+'.tag' for x in R] if tag else []))
    def av(): return f'same({r.choice(A)})' if A and r.random() < .15 and not PLAIN else r.choice(A) if A and r.random() < .8 else arr()
    def room():
        if R and r.random() < .5: return r.choice(R)
        f = ['size: '+num()]+(['tag: '+text()] if tag else [])+['tiles: '+av()]+(['more: '+av()] if two else []); return 'Room { '+', '.join(f)+' }'
    def box(): return r.choice(B) if B and r.random() < .5 else 'Box { n: %s, room: %s }' % (num(), room())
    val = lambda: box() if nest else room()
    places = r.sample(['push(w.all, %s)', 'w.cur = %s', 'w.grid[0] = %s', 'w.grid[i%%2] = %s', 'w.in.cur = %s']+(['w.opt = %s'] if opt else []), r.randint(1, 2)); one = r.random() < .6; done = [0]
    def typical(T, ret):
        n[0] += 1; a = f'a{n[0]}'; q = f'r{n[0]}'; b = f'b{n[0]}'; o = [f'{T}{r.choice(["let", "var"])} {a} = {arr()}']; use = [a]
        def late(p):
            if it == 'Item' and not PLAIN and r.random() < (.7 if ITEMS else .25): o.append(T+f'w.k += {r.choice(["int(sum(%s, x => keep(w, x)))", "int(sum(%s, x => keep(w, x)))", "int(sum(%s, x => keep(w, x)))", "count(%s, x => keep(w, x)>2)"]) % r.choice(use)}'+(f'\n{T}w.held.name = "z"' if r.random() < .6 else ''))
            if r.random() < (p/4 if ITEMS else p) and not PLAIN: v = r.choice(use); o.append(T+r.choice([f'push({v}, {item()})']*3+[f'{v}[0] = {item()}', f'w.k += len({v})']))
        A.append(a); late(.3)
        if r.random() < .2: o.append(f'{T}for q in 0..3 {{\n{T}\tpush({a}, {item()})\n{T}}}')
        v = room() if r.random() < .3 else 'Room { '+', '.join(['size: '+num()]+(['tag: '+text()] if tag else [])+['tiles: '+a]+(['more: '+av()] if two else []))+' }'
        if r.random() < .75: o.append(f'{T}{r.choice(["let", "let", "var"])} {q} = {v}'); v = q; use.append(q+'.tiles'); R.append(q); late(.25)
        if nest:
            v = f'Box {{ n: {num()}, room: {v} }}'
            if r.random() < .5: o.append(f'{T}let {b} = {v}'); v = b; use.append(b+'.room.tiles'); B.append(b); late(.2)
        c = r.random()+(.4 if ITEMS else 0); st = r.choice(places) % v
        o.append(T+st if c < .5 else f'{T}if i%{r.randint(2, 3)}=={r.randint(0, 1)} {{\n{T}\t{st}\n{T}}}'+(f' else {{\n{T}\t{r.choice(places) % v}\n{T}}}' if r.random() < .3 else '')); late(.1 if ITEMS else .45)
        if ret and r.random() < .6: o.append(f'{T}return {v}')
        return o
    def body(T, d, ret):
        if d == 0 and (PLAIN or r.random() < (.9 if ITEMS else .6)): return typical(T, ret)+([T+'w.held.name = "y"'] if it == 'Item' and not ret and not PLAIN and r.random() < .6 else [])
        o = []; save = (A[:], R[:], B[:])
        for _ in range(r.randint(2, 6) if d == 0 else r.randint(1, 3)):
            x = r.random()
            if x < .3 or not (A or R): n[0] += 1; o.append(f'{T}{r.choice(["let", "let", "var"])} a{n[0]} = {arr()}'); A.append(f'a{n[0]}')
            elif x < .48: n[0] += 1; o.append(f'{T}{r.choice(["let", "let", "var"])} r{n[0]} = {room()}'); R.append(f'r{n[0]}')
            elif x < .52 and nest: n[0] += 1; o.append(f'{T}let b{n[0]} = {box()}'); B.append(f'b{n[0]}')
            elif x < .72 and not (one and done[0]): done[0] = 1; o.append(T+r.choice(places) % val())
            elif x < .86: o.append(T+r.choice([f'push({r.choice(arrs())}, {item()})']*3+[f'{r.choice(arrs())}[0] = {item()}']+([f'{r.choice(R)}.tiles = {av()}', f'{r.choice(R)}.size = {num()}'] if R else [])))
            elif x < .9: o.append(T+f'w.k += {num()}')
            elif d < 2:
                h = r.choice([f'if i%{r.randint(2, 3)}=={r.randint(0, 1)} {{', f'for q{n[0]} in 0..{r.randint(1, 3)} {{', f'if {num()}>2 {{']); n[0] += 1; o.append(T+h); o += body(T+'\t', d+1, ret); o.append(T+'}')
            if ret and d and r.random() < .2: o.append(T+f'return {val()}'); break
        A[:], R[:], B[:] = save if d else (A[:], R[:], B[:]); return o
    fs = []; calls = []
    for j in range(r.randint(0, 2)):
        ret = r.random() < .6; done[0] = 0; A.clear(), R.clear(), B.clear(); b = body('\t', 0, ret)
        if ret and not b[-1].startswith('\treturn'): b.append('\treturn '+val())
        fs.append(f'fn f{j}(w: World, i: int)'+(f' -> {top}' if ret else '')+' {\n'+'\n'.join(b)+'\n}\n'); done[0] = 0; calls.append((r.choice(places) if r.random() < .8 else 'let g%d = %%s' % j) % f'f{j}(w, i)' if ret else f'f{j}(w, i)')
    A.clear(), R.clear(), B.clear(); done[0] = 0; m = [] if fs and r.random() < .5 else body('\t\t', 0, False); m = ['\t\t'+c for c in calls]+m if r.random() < .5 else m+['\t\t'+c for c in calls]
    none = 'Room { size: 0, '+('tag: "", ' if tag else '')+'tiles: []'+(', more: []' if two else '')+' }'; z = f'Box {{ n: 0, room: {none} }}' if nest else none
    sh = {'int': 'str(x)', 'str': 'x', 'Item': 'str(x.id)+x.name'}[it]
    s = ('struct Item {\n\tid: int\n\tname: str\n}\n\n' if it == 'Item' else '')+'struct Room {\n'+''.join(f'\t{a}: {b}\n' for a, b in fl)+'}\n\n'+('struct Box {\n\tn: int\n\troom: Room\n}\n\n' if nest else '')
    s += f'struct In {{\n\tcur: {top}\n}}\n\nstruct World {{\n\tk: int\n\tcur: {top}\n\tin: In\n\tgrid: [{top}]\n\tall: [{top}]\n'.replace('in: In', 'in: In')+(f'\topt: {top}?\n' if opt else '')+('\theld: Item\n' if it == 'Item' else '')+'}\n\n'+('fn keep(w: World, x: Item) -> int {\n\tw.held = x\n\treturn x.id\n}\n\n' if it == 'Item' else '')
    mk = {'int': '[i, i+1]', 'str': '["m"+str(i)]', 'Item': '[Item { id: i, name: "k"+str(i) }]'}[it]; s += f'fn make(i: int) -> [{it}] {{\n\tvar a: [{it}] = {mk}\n\tpush(a, {item()})\n\treturn a\n}}\n\n'
    s += f'fn same(a: [{it}]) -> [{it}] {{\n\treturn a\n}}\n\n'
    s += 'fn show(v: %s) -> str {\n' % top+('\tlet r = v.room\n\treturn str(v.n)+":"+' if nest else '\tlet r = v\n\treturn ')+'str(r.size)+'+('r.tag+' if tag else '')+f'"("+join(map(r.tiles, x => {sh}), " ")'+(f'+"/"+join(map(r.more, x => {sh}), " ")' if two else '')+'+")"\n}\n\n'+'\n'.join(fs)
    s += f'\nfn main() {{\n\tlet w = World {{ k: 0, cur: {z}, in: In {{ cur: {z} }}, grid: [{z}, {z}], all: []{", opt: none" if opt else ""}{', held: Item { id: 0, name: "h" }' if it == "Item" else ""} }}\n\tfor i in 0..24 {{\n'+'\n'.join(m)+'\n'
    s += '\t\tprint(str(w.k)+'+('w.held.name+' if it == 'Item' else '')+'show(w.cur)+show(w.in.cur)+show(w.grid[0])+show(w.grid[1])+join(map(w.all, r => show(r)), ","))\n'+('\t\tif let v = w.opt {\n\t\t\tprint(show(v))\n\t\t}\n' if opt else '')+'\t\tif len(w.all)>3 {\n\t\t\tw.all = []\n\t\t}\n\t}\n}\n'
    return s.replace('in: In', 'sub: In').replace('w.in.', 'w.sub.')
class P:
    def __init__(s, r): s.r = r
    def prog(s): return gen(s.r)
nf.G = P
if __name__ == '__main__':
    cnt = {}
    with ThreadPoolExecutor(2) as ex:
        for j, k, t in ex.map(nf.one, range(N)):
            cnt[k] = cnt.get(k, 0)+1
            if t and cnt[k] <= 3: print(j, k, t[:300].strip(), flush=True)
    print(cnt)
