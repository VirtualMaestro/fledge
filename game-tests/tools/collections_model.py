#!/usr/bin/env python3
"""std/collections against Python: random calls on each kind, with small and large sizes. collections_model.py FLEDGE SEED OPS"""
import bisect, os, random, subprocess, sys
from collections import Counter, OrderedDict, deque

SRC = '''use collections

fn o(x: int?) -> str = match x {
	some(v) => str(v)
	none => "-"
}

fn t(x: str?) -> str = x??"-"

fn l(a: [int]) -> str = "["+join(map(a, x => str(x)), " ")+"]"

fn ls(a: [int]) -> str {
	let b = copy(a)
	sort(b)
	return l(b)
}

fn w(a: [str]) -> str = "["+join(a, " ")+"]"

fn main() {
	var s = collections.set[int]()
	var s2 = collections.set[str]()
	var d = collections.deque[int]()
	let h = collections.heap[int]()
	let g = collections.max_heap[str]()
	let m = collections.sorted_map[int, str]()
	let c = collections.counter[str]()
	let u = collections.lru[int, int](int(args()[1]))
	for line in split(read_file(args()[0]), "\\n") {
		if line=="" { continue }
		let p = split(line, " ")
		let a = int(p[1])
		let b = int(p[2])
		let k = p[2]
		print(match p[0] {
			_ => run(s, s2, d, h, g, m, c, u, p[0], a, b, k)
		})
	}
}
'''
OPS = {
    # name: Fledge expression or statements ending in return
    'sadd': 'add(s, a)\n\t\treturn str(len(s))', 'srem': 'remove(s, a)\n\t\treturn str(len(s))', 'shas': 'return str(has(s, a))', 'sitems': 'return ls(items(s))',
    'scopy': 'let z = copy(s)\n\t\tadd(z, a)\n\t\tremove(z, b)\n\t\tlet q = collections.set_of([a, b, a+1])\n\t\treturn ls(items(z))+ls(items(collections.set_union(s, q)))+ls(items(collections.set_intersect(s, q)))+ls(items(collections.set_diff(s, q)))+str(is_subset(q, s))+str(is_subset(collections.set_intersect(s, q), s))+str(len(s))',
    'sfor': 'var n = 0\n\t\tfor x in s { n += x }\n\t\treturn str(n)',
    'tadd': 'add(s2, k)\n\t\treturn str(len(s2))', 'trem': 'remove(s2, k)\n\t\treturn str(len(s2))', 'thas': 'return str(has(s2, k))',
    'dpb': 'push_back(d, a)\n\t\treturn str(len(d))', 'dpf': 'push_front(d, a)\n\t\treturn str(len(d))', 'dob': 'return o(pop_back(d))', 'dof': 'return o(pop_front(d))',
    'dfr': 'return o(front(d))+o(back(d))+str(len(d))', 'dget': 'return len(d)==0 ? "-" : str(get(d, a%len(d)))', 'dfor': 'var z: [int] = []\n\t\tfor x in d { push(z, x) }\n\t\treturn l(z)', 'dclr': 'clear(d)\n\t\treturn str(len(d))',
    'hpush': 'push(h, a)\n\t\treturn str(len(h))', 'hpop': 'return o(pop(h))', 'hpeek': 'return o(peek(h))', 'hsort': 'return l(sorted(h))+str(len(h))',
    'gpush': 'push(g, k)\n\t\treturn str(len(g))', 'gpop': 'return t(pop(g))', 'gpeek': 'return t(peek(g))', 'gsort': 'return w(sorted(g))',
    'mset': 'set(m, a, k)\n\t\treturn str(len(m))', 'mget': 'return t(get(m, a))+str(has(m, a))', 'mrem': 'remove(m, a)\n\t\treturn str(len(m))', 'mends': 'return o(first(m))+" "+o(last(m))',
    'mfl': 'return o(floor(m, a))+" "+o(ceil(m, a))', 'mrng': 'return l(range(m, a, b))', 'mall': 'return l(keys(m))+w(values(m))',
    'cadd': 'add(c, k)\n\t\treturn str(get(c, k))', 'cadn': 'add_n(c, k, a%5)\n\t\treturn str(get(c, k))', 'ctot': 'return str(len(c))+" "+str(total(c))', 'crem': 'remove(c, k)\n\t\treturn str(has(c, k))', 'cmost': 'return w(most_common(c, a%4))',
    'uput': 'put(u, a, b)\n\t\treturn str(len(u))', 'uget': 'return o(get(u, a))', 'upeek': 'return o(peek(u, a))+str(has(u, a))', 'ukeys': 'return l(keys(u))',
    'arr': 'let z = map(range(0, a%40), x => (x*x+b)%17)\n\t\tlet y = copy(z)\n\t\tsort(y)\n\t\treturn str(collections.lower_bound(y, b%19))+" "+str(collections.upper_bound(y, b%19))+" "+str(collections.binary_search(y, b%19)>=0)+join(map(collections.chunks(z, b%7+1), x => l(x)), "")+join(map(collections.windows(z, b%7+1), x => l(x)), "")+join(map(collections.zip(z, slice(y, 0, len(y)/2)), x => str(x.a)+":"+str(x.b)), " ")',
}


def main():
    fl, seed, n = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    src = SRC.replace('''		print(match p[0] {
			_ => run(s, s2, d, h, g, m, c, u, p[0], a, b, k)
		})
''', '		print(run(s, s2, d, h, g, m, c, u, p[0], a, b, k))\n')
    src += '\nfn run(s: collections.Set[int], s2: collections.Set[str], d: collections.Deque[int], h: collections.Heap[int], g: collections.Heap[str], m: collections.SortedMap[int, str], c: collections.Counter[str], u: collections.LRU[int, int], op: str, a: int, b: int, k: str) -> str {\n'
    src += ''.join(f'\tif op=="{x}" {{\n\t\t{y}\n\t}}\n' for x, y in OPS.items())+'\treturn "?"\n}\n'
    f = f'cm{seed}'
    open(f+'.fdg', 'w').write(src)
    p = subprocess.run([fl, 'build', '--release', f+'.fdg', '-o', f+'.bin'], capture_output=True)
    if p.returncode: print(p.stdout.decode()[:1500]); return
    r = random.Random(seed)
    cap = r.choice([1, 2, 5, 30])
    q, w = [], []
    S, S2, D, H, GG, M, C, U = set(), set(), deque(), [], [], {}, Counter(), OrderedDict()
    li = lambda a: '['+' '.join(map(str, a))+']'
    tf = lambda x: str(bool(x)).lower()
    big = [x for x in OPS if x in ('sitems', 'scopy', 'dfor', 'hsort', 'gsort', 'mall', 'ukeys', 'arr', 'dclr', 'sfor')]
    span, bias = 20, .5
    for i in range(n):
        if i % 700 == 0: span, bias = r.choice([5, 20, 200, 5000, 10**9]), r.choice([.2, .5, .8])
        op = r.choice(big) if r.random() < .02 else r.choice([x for x in OPS if x not in big])
        if op[1:] in ('rem', 'pop', 'ob', 'of') and r.random() < bias: op = {'srem': 'sadd', 'trem': 'tadd', 'dob': 'dpb', 'dof': 'dpf', 'hpop': 'hpush', 'gpop': 'gpush', 'mrem': 'mset', 'crem': 'cadd'}.get(op, op)
        a, b = r.randint(0, span), r.randint(0, span)
        if op[0] in 'sm' and op != 'sfor' and r.random() < .1 and span < 10**9: a = -a
        k = str(b); q.append(f'{op} {a} {b}'); e = None
        if op == 'sadd': S.add(a); e = len(S)
        elif op == 'srem': S.discard(a); e = len(S)
        elif op == 'shas': e = tf(a in S)
        elif op == 'sitems': e = li(sorted(S))
        elif op == 'scopy': Q = {a, b, a+1}; e = li(sorted((S | {a})-{b}))+li(sorted(S | Q))+li(sorted(S & Q))+li(sorted(S-Q))+tf(Q <= S)+'true'+str(len(S))
        elif op == 'sfor': 
            z = sum(S); e = z if abs(z) < 2**31 and span < 10**9 else None
            if max(S, default=0) > 10**6: q.pop(); continue
        elif op == 'tadd': S2.add(k); e = len(S2)
        elif op == 'trem': S2.discard(k); e = len(S2)
        elif op == 'thas': e = tf(k in S2)
        elif op == 'dpb': D.append(a); e = len(D)
        elif op == 'dpf': D.appendleft(a); e = len(D)
        elif op == 'dob': e = D.pop() if D else '-'
        elif op == 'dof': e = D.popleft() if D else '-'
        elif op == 'dfr': e = f'{D[0]}{D[-1]}{len(D)}' if D else '--0'
        elif op == 'dget': e = D[a % len(D)] if D else '-'
        elif op == 'dfor': e = li(D)
        elif op == 'dclr': D.clear(); e = 0
        elif op == 'hpush': bisect.insort(H, a); e = len(H)
        elif op == 'hpop': e = H.pop(0) if H else '-'
        elif op == 'hpeek': e = H[0] if H else '-'
        elif op == 'hsort': e = li(H)+str(len(H))
        elif op == 'gpush': bisect.insort(GG, k); e = len(GG)
        elif op == 'gpop': e = GG.pop() if GG else '-'
        elif op == 'gpeek': e = GG[-1] if GG else '-'
        elif op == 'gsort': e = li(GG[::-1])
        elif op == 'mset': M[a] = k; e = len(M)
        elif op == 'mget': e = M.get(a, '-')+tf(a in M)
        elif op == 'mrem': M.pop(a, None); e = len(M)
        elif op == 'mends': e = f'{min(M)} {max(M)}' if M else '- -'
        elif op == 'mfl': e = f'{max((x for x in M if x <= a), default="-")} {min((x for x in M if x >= a), default="-")}'
        elif op == 'mrng': e = ('RANGE', a, b, sorted(M))
        elif op == 'mall': e = li(sorted(M))+li(M[x] for x in sorted(M))
        elif op == 'cadd': C[k] += 1; e = C[k]
        elif op == 'cadn': C[k] += a % 5; e = C[k]
        elif op == 'ctot': e = ('TOTAL', len(C), len([x for x in C if C[x]]), sum(C.values()))
        elif op == 'crem': C.pop(k, None); e = 'false'
        elif op == 'cmost': e = ('MOST', a % 4, dict(C))
        elif op == 'uput':
            U[a] = b; U.move_to_end(a)
            if len(U) > cap: U.popitem(last=False)
            e = len(U)
        elif op == 'uget':
            e = U.get(a, '-')
            if a in U: U.move_to_end(a)
        elif op == 'upeek': e = str(U.get(a, '-'))+tf(a in U)
        elif op == 'ukeys': e = li(list(U)[::-1])
        elif op == 'arr':
            if b > 10**6: q.pop(); continue
            z = [(x*x+b) % 17 for x in range(a % 40)]; y = sorted(z); v = b % 7+1; t = b % 19
            e = f'{bisect.bisect_left(y, t)} {bisect.bisect_right(y, t)} {tf(t in y)}'+''.join(li(z[j:j+v]) for j in range(0, len(z), v))+''.join(li(z[j:j+v]) for j in range(len(z)-v+1))+' '.join(f'{p}:{o}' for p, o in zip(z, y[:len(y)//2]))
        w.append(e)
    open(f+'.in', 'w').write('\n'.join(q)+'\n')
    bad = {}
    for mode in (['./'+f+'.bin'], [fl, 'run', '--interpret', f+'.fdg']):
        p = subprocess.run([*mode, f+'.in', str(cap)], capture_output=True)
        if p.returncode: print('stopped', p.stderr[-300:], p.stdout[-200:])
        for j, (x, e, g) in enumerate(zip(q, w, p.stdout.decode().split('\n'))):
            if isinstance(e, tuple):
                if e[0] == 'RANGE': ok = g in (li(y for y in e[3] if e[1] <= y < e[2]), li(y for y in e[3] if e[1] <= y <= e[2]))
                elif e[0] == 'TOTAL': ok = g in (f'{e[1]} {e[3]}', f'{e[2]} {e[3]}')
                else:
                    t = g[1:-1].split(); c = e[2]
                    ok = len(t) == min(e[1], len(c)) and [c.get(y, 0) for y in t] == sorted(c.values(), reverse=True)[:e[1]] and len(set(t)) == len(t)
            else: ok = str(e) == g
            if not ok:
                o = x.split()[0]; bad[o] = bad.get(o, 0)+1
                if bad[o] < 3: print(mode[-1][-6:], j, x, 'got', g[:150], 'want', str(e)[:150])
    print(len(q), bad)


main()
