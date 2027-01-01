#!/usr/bin/env python3
"""std/collections: random operations on each kind against a model in Python. Usage: collections_fuzz.py FLEDGE SEED N [run|interpret|release]"""
import json, os, random, subprocess, sys, tempfile
from collections import OrderedDict
C, seed, N = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else "run"
SRC = """use collections
use json

struct Op { k: int, a: int, b: int }

fn o(x: int?) -> str = x==none ? "-" : str(x??0)

fn os(x: str?) -> str = x??"-"

fn run(ops: [Op]) -> [str] {
	let out: [str] = []
	let s = collections.set[int]()
	let q = collections.deque[str]()
	let h = collections.heap[int]()
	let g = collections.max_heap[int]()
	let m = collections.sorted_map[int, str]()
	let c = collections.counter[str]()
	let l = collections.lru[int, str](5)
	for p in ops {
		let t = "k"+str(p.a)
		match p.k {
			0 => { add(s, p.a) }
			1 => { remove(s, p.a) }
			2 => { push(out, str(has(s, p.a))+str(len(s))) }
			3 => { push(out, join(map(sort_of(items(s)), x => str(x)), ",")) }
			4 => { push_back(q, t) }
			5 => { push_front(q, t) }
			6 => { push(out, os(pop_back(q))) }
			7 => { push(out, os(pop_front(q))+os(front(q))+os(back(q))+str(len(q))) }
			8 => { if len(q)>0 { push(out, get(q, p.a%len(q))) } }
			9 => { if p.a==3 { clear(q) } }
			10 => { push(h, p.a) }
			11 => { push(g, p.a) }
			12 => { push(out, o(pop(h))+o(peek(h))+str(len(h))) }
			13 => { push(out, o(pop(g))+o(peek(g))+str(len(g))) }
			14 => { push(out, join(map(sorted(h), x => str(x)), ",")) }
			15 => { set(m, p.a, str(p.b)) }
			16 => { remove(m, p.a) }
			17 => { push(out, os(get(m, p.a))+str(has(m, p.b))+str(len(m))) }
			18 => { push(out, o(first(m))+o(last(m))+o(floor(m, p.a))+o(ceil(m, p.a))) }
			19 => { push(out, join(map(range(m, p.a, p.b), x => str(x)), ",")+"/"+join(map(keys(m), x => str(x)), ",")+"/"+join(values(m), ",")) }
			20 => { add(c, t) }
			21 => { add_n(c, t, p.b) }
			22 => { push(out, str(get(c, t))+" "+str(len(c))+" "+str(total(c))+str(has(c, t))) }
			23 => { remove(c, t) }
			24 => { put(l, p.a, str(p.b)) }
			25 => { push(out, os(get(l, p.a))) }
			26 => { push(out, os(peek(l, p.a))+str(has(l, p.a))+str(len(l))) }
			_ => { push(out, join(map(sort_of(keys(l)), x => str(x)), ",")) }
		}
	}
	return out
}

fn sort_of(a: [int]) -> [int] {
	let b = copy(a)
	sort(b)
	return b
}

fn main() {
	let all = json.read([[Op]], read_file(args()[0]))??[]
	for ops in all { print(json.write(run(ops))) }
}
"""
B = lambda x: "true" if x else "false"
O = lambda x: "-" if x is None else str(x)


def model(ops):
    s, q, h, g, m, c, l, out = set(), [], [], [], {}, {}, OrderedDict(), []
    for k, a, b in ops:
        t = "k%d" % a
        if k == 0: s.add(a)
        elif k == 1: s.discard(a)
        elif k == 2: out.append(B(a in s) + str(len(s)))
        elif k == 3: out.append(",".join(map(str, sorted(s))))
        elif k == 4: q.append(t)
        elif k == 5: q.insert(0, t)
        elif k == 6: out.append(q.pop() if q else "-")
        elif k == 7:
            x = q.pop(0) if q else "-"; out.append(x + (q[0] + q[-1] if q else "--") + str(len(q)))
        elif k == 8: q and out.append(q[a % len(q)])
        elif k == 9: a == 3 and q.clear()
        elif k == 10: h.append(a); h.sort()
        elif k == 11: g.append(a); g.sort()
        elif k == 12: x = h.pop(0) if h else None; out.append(O(x) + O(h[0] if h else None) + str(len(h)))
        elif k == 13: x = g.pop() if g else None; out.append(O(x) + O(g[-1] if g else None) + str(len(g)))
        elif k == 14: out.append(",".join(map(str, h)))
        elif k == 15: m[a] = str(b)
        elif k == 16: m.pop(a, None)
        elif k == 17: out.append(m.get(a, "-") + B(b in m) + str(len(m)))
        elif k == 18:
            K = sorted(m); out.append(O(K[0] if K else None) + O(K[-1] if K else None) + O(max([x for x in K if x <= a], default=None)) + O(min([x for x in K if x >= a], default=None)))
        elif k == 19:
            K = sorted(m); out.append(",".join(str(x) for x in K if a <= x < b) + "/" + ",".join(map(str, K)) + "/" + ",".join(m[x] for x in K))
        elif k == 20: c[t] = c.get(t, 0) + 1
        elif k == 21: c[t] = c.get(t, 0) + b
        elif k == 22: out.append(f"{c.get(t, 0)} {len(c)} {sum(c.values())}{B(t in c)}")
        elif k == 23: c.pop(t, None)
        elif k == 24:
            l[a] = str(b); l.move_to_end(a)
            if len(l) > 5: l.popitem(False)
        elif k == 25:
            if a in l: l.move_to_end(a)
            out.append(l.get(a, "-"))
        elif k == 26: out.append(l.get(a, "-") + B(a in l) + str(len(l)))
        else: out.append(",".join(map(str, sorted(l))))
    return out


r = random.Random(seed)
allops = []
for _ in range(N):
    ks = r.sample(range(28), r.randrange(4, 28)); w = r.choice([4, 12, 60])
    allops.append([[r.choice(ks), r.randrange(w), r.randrange(w)] for _ in range(r.randrange(1, 400))])
with tempfile.TemporaryDirectory() as d:
    open(d + "/a.fdg", "w").write(SRC); json.dump([[{"k": k, "a": a, "b": b} for k, a, b in x] for x in allops], open(d + "/o.json", "w"))
    if MODE == "release":
        p = subprocess.run([C, "build", "--release", d + "/a.fdg", "-o", d + "/a"], capture_output=True, text=True); cmd = [d + "/a"]
    else: cmd = [C, "run"] + (["--interpret"] if MODE == "interpret" else []) + [d + "/a.fdg"]
    o = subprocess.run(cmd + [d + "/o.json"], capture_output=True, text=True)
L = o.stdout.split("\n")
if len(L) <= N: print(o.stdout[-900:], o.stderr[-900:])
bad = 0
for x, l in zip(allops, L):
    w = model(x)
    try: g = json.loads(l)
    except Exception: break
    if g != w:
        bad += 1
        if bad < 4:
            i = next((i for i, (p, q) in enumerate(zip(g, w)) if p != q), -1); print("got", g[i], "want", w[i], "at", i, x[:12])
print(N, "runs,", bad, "differ")
