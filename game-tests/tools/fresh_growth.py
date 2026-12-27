# fresh_growth.py COMPILER SEED [KEEP..]: a loop that stores only new values, each into one place, so nothing may grow.
# Prints bytes a round and the statements. KEEP: numbers of the statements to keep, to reduce a find by hand.
# SOLO=n runs statement n alone. Needs `peak` (peak.c) next to it or in $PEAK.
import os, random, re, subprocess, sys, tempfile
HEAD = '''struct Src { at: int, end: int }
struct Leaf { n: int, xs: [int], t: str }
struct Node { n: int, leaf: Leaf }
enum Slot { Empty, One(Node), Many([Node]) }
struct Box { item: Node, list: [Node], opt: Node?, slot: Slot, k: int }
struct V2 { x: f64, y: f64 }
struct W { cur: Node, box: Box, list: [Node], m: {int: Node}, ms: {str: [int]}, grid: [[int]], boxes: [Box], names: [str], t: str, pos: [V2], lists: [[Node]], mm: {int: {str: int}}, f: fn(int) -> int, bytes: [bool], pair: [Two], deep: [[[int]]], arr2: [f64], big: [int] }
struct Two { a: str, b: [int] }
fn next(s: Src) -> int? {
	if s.at>=s.end { return none }
	s.at += 1
	return s.at
}
fn src(n: int) -> Src = Src { at: 0, end: n }
fn leaf(i: int) -> Leaf = Leaf { n: i, xs: [i, i+1, i+2], t: "leaf"+str(i) }
fn node(i: int) -> Node = Node { n: i, leaf: leaf(i) }
fn box(i: int) -> Box = Box { item: node(i), list: [node(i+1)], opt: node(i), slot: One(node(i)), k: i }
fn nodes(n: int) -> [Node] {
	let a: [Node] = []
	for k in 0..n { push(a, node(k)) }
	return a
}
fn total(a: [Node]) -> int {
	var s = 0
	for x in a { s += x.leaf.xs[1]%7 }
	return s
}
fn setcur(w: W, x: Node) { w.cur = x }
fn upd(w: W, i: int) {
	w.cur = node(i)
	w.list[0] = node(i+1)
	w.t = "u"+str(i)
}
fn updbox(b: Box, i: int) {
	b.item = node(i)
	b.list = [node(i), node(i+1)]
	b.k += 1
}
fn renew(w: W, i: int) -> int {
	w.boxes[i%2] = box(i)
	return i%3
}
fn grow(w: W, i: int) {
	push(w.names, "n"+str(i))
	if len(w.names)>8 { remove(w.names, 0) }
}
fn main() {
	let w = W { cur: node(1), box: box(2), list: nodes(3), m: {1: node(4)}, ms: {}, grid: [[1], [2]], boxes: [box(1), box(2)], names: ["a"], t: "", pos: [], lists: [nodes(1), nodes(2)], mm: {}, f: q => q, bytes: [], pair: [Two { a: "", b: [] }], deep: [[[1], [2]], [[3]]], arr2: [], big: [] }
	var s = 0
	for i in 0..ROUNDS {
'''
TAIL = '''	}
	print(w.cur.n%2+len(w.list)+s%2+total(w.list)+total(w.box.list)+len(w.names)+len(w.pos))
}
'''
ST = [
 'w.cur = node(i)', 'w.cur = Node { n: i, leaf: leaf(i) }', 'w.cur.leaf = leaf(i)', 'w.cur.leaf.xs = range(0, i%9)', 'w.cur.leaf.xs = [i, i]; push(w.cur.leaf.xs, 3)',
 'w.cur.leaf.t = "t"+str(i)', 'w.t = "x"; w.t += str(i)', 'w.t = upper(str(i)+"abc")', 'w.t = join(["a", str(i)], "-")', 'w.names = split("a,b,"+str(i), ",")',
 'w.names[0] = "n"+str(i)', 'w.box = box(i)', 'w.box.opt = node(i)', 'w.box.opt = none', 'w.box.slot = One(node(i))', 'w.box.slot = Many([node(i), node(i+1)])',
 'w.box.list = [node(i), node(i+1)]', 'w.box.list = nodes(i%4)', 'w.box.list = map([i, 2], q => node(q))', 'w.box.list = map(src(3), q => node(q))', 'w.boxes[i%2] = box(i)',
 'w.boxes[i%2].item = node(i)', 'w.boxes = [box(i), box(i+1)]', 'w.list[i%len(w.list)] = node(i)', 'push(w.list, node(i)); if len(w.list)>7 { remove(w.list, 0) }',
 'push(w.list, node(i)); if len(w.list)>5 { pop(w.list) }', 'insert(w.list, 0, node(i)); if len(w.list)>5 { pop(w.list) }', 'w.m[i%5] = node(i)', 'w.m[i%5] = node(i); remove(w.m, i%3)',
 'w.ms["k"+str(i%5)] = [i, 1]', 'w.ms = {"a": [i], "b": [1, 2]}', 'w.grid[i%2] = array(i%6, i)', 'w.grid = [[i], [1, 2], range(0, 3)]', 'w.grid[0] = copy(w.grid[1])',
 'w.pos = [V2 { x: 1.0, y: f64(i) }]; push(w.pos, V2 { x: 2.0, y: 3.0 })', 'w.lists[i%2] = nodes(3)', 'w.lists[i%2] = []; push(w.lists[i%2], node(i))', 'setcur(w, node(i))', 'upd(w, i)',
 'updbox(w.box, i)', 'updbox(w.boxes[i%2], i)', 's += renew(w, i)', 'grow(w, i)', 'let A = nodes(3); s += total(A)', 'let A = node(i); A.leaf = leaf(i+1); s += A.leaf.n%2',
 'let A = box(i); updbox(A, i); s += A.k%2', 'let A = "q"+str(i); s += len(A)', 'let A = map(src(3), q => q*i%5); s += A[1]', 'let A = [i, 4]; push(A, i); w.grid[1] = A',
 'let A: [Node] = []; push(A, node(i)); w.lists[0] = A', 'let A = nodes(2); w.lists[1] = A', 'var A = w.cur; A = w.list[0]; s += A.n%2', 'if let q = w.box.opt { s += q.n%2 }',
 'match w.box.slot { One(q) => { s += q.n%2 } _ => { s += 1 } }', 'for q in w.list { s += q.leaf.n%2 }', 'for q in w.list { q.leaf = leaf(i) }', 'for q in w.boxes { q.item = node(i) }',
 'w.m = {}; for q in 0..4 { w.m[q] = node(i) }', 'w.ms["a"] = range(0, 4); sort(w.ms["a"])', 'let A = keys(w.m); s += len(A)', 'w.t = "k"+str(i); w.t = w.t[0..1]+str(i)', 'w.t = $"v {i} {s}"', 's += len(str(i%9))',
 # more kinds
 'w.names = ["a", "b"+str(i)]; w.names = w.names[1..]', 'push(w.names, "c"+str(i)); w.names = w.names[len(w.names)/2..]', 'w.names = unique(["a", "b", str(i)])',
 'w.names = map([i, 2], q => "n"+str(q))', 'sort_by(w.list, q => q.n%5)', 'reverse(w.list)', 'w.list = filter(w.list, q => q.n>=0)', 'w.list = map(w.list, q => node(q.n%9))',
 'w.mm = {1: {"a": i}}; w.mm[2] = {"b": i, "c": 1}', 'w.mm[i%4] = {}; w.mm[i%4]["x"+str(i%3)] = i', 'if !has(w.mm, i%4) { w.mm[i%4] = {} }; w.mm[i%4]["y"] = i',
 'push(w.lists[0], node(i)); let A = remove(w.lists[0], 0); push(w.lists[1], A); if len(w.lists[1])>3 { remove(w.lists[1], 0) }',
 'let A = pop(w.boxes); push(w.boxes, A); s += A.k%2', 'let A = w.boxes[0]; w.boxes[0] = w.boxes[1]; w.boxes[1] = A', 'w.f = q => q+i', 's += w.f(3)%5', 'let A = i; let B = [i, 2]; w.f = q => q+B[1]+A',
 'w.t = replace("a-b-"+str(i), "-", "+")', 'w.t = ""; for q in 0..5 { w.t += str(q) }', 'let A = split("x y "+str(i), " "); w.t = A[2]', 'let A = split("x y "+str(i), " "); w.names = A',
 'w.bytes = array(8, false); w.bytes[i%8] = true', 'push(w.bytes, true); if len(w.bytes)>20 { w.bytes = [] }', 'w.pair = [Two { a: "a"+str(i), b: [i] }]', 'w.pair[0].a = "z"+str(i)', 'w.pair[0].b = [i, 1]; push(w.pair[0].b, i)',
 'w.box.slot = Empty', 'w.box.slot = i%2==0 ? One(node(i)) : Empty', 'w.cur = i%3==0 ? node(i) : node(i+1)', 'w.deep = [[[i], [1]], [[2, i]]]', 'w.deep[0][1] = [i, 5]', 'w.deep[1] = [[i], [i, i]]; push(w.deep[1], [7])',
 'while len(w.list)<4 { push(w.list, node(i)) }; pop(w.list)', 'let A: [Box] = []; for q in 0..2 { push(A, box(q)) }; w.boxes = A', 'let A = Node { n: i, leaf: leaf(i) }; A.leaf.xs = [i]; w.cur = A',
 'let A: {int: Node} = {}; A[1] = node(i); A[2] = node(1); w.m = A', 'if i%4==0 { let B = [node(i)]; push(B, node(2)); w.lists[1] = B }', 'if i%2==0 { w.names = ["e"] } else { w.names = ["o", str(i)] }',
 'for q in 0..3 { if q==i%3 { w.m[q] = node(i) } }', 'let A = $"{i}:{s%7}"; w.t = A; push(w.names, A); if len(w.names)>6 { remove(w.names, 0) }', 'let A = node(i); w.box.opt = A',
 'let A = "k"+str(i%7); w.ms[A] = [i, 2]; if len(w.ms)>5 { w.ms = {} }', 'w.arr2 = array(4, 0.0); w.arr2[i%4] = f64(i)', 'w.big = array(900+i%200, i)', 'w.big = array(3000, 1); push(w.big, 2)',
]
def body(ids, r):
    out, pad, n = [], '\t\t', 0
    for j in ids:
        n += 1; t = re.sub(r'\bB\b', f'u{n}', re.sub(r'\bA\b', f'v{n}', ST[j])); pre = post = ''
        k = r.random()
        if r.random() < .3: t = re.sub(r'^let (v\d+)', r'var \1', t)
        if k < .12: pre, post = f'if i%{r.randint(2,4)}==0 {{', '}'
        elif k < .22: pre, post = f'for z{n} in 0..{r.randint(1,3)} {{', '}'
        p = pad+('\t' if pre else '')
        out += ([pad+pre] if pre else [])+[p+x for x in t.split('; ')]+([pad+post] if post else [])
    return '\n'.join(out)+'\n'
C, seed = sys.argv[1], int(sys.argv[2]); r = random.Random(seed)
if 'SOLO' in os.environ: ids = [int(os.environ['SOLO'])]; seed = 'solo'; b = '\t\t'+'\n\t\t'.join(re.sub(r'\bB\b', 'u', re.sub(r'\bA\b', 'v', ST[ids[0]])).split('; '))+'\n'
else:
    # known limits (spec/memory.md): a value that a function put together with pushes, and a function that stores next to
    # a store in the loop, a stored closure, `filter` of a list whose items stay,
    # and values that move from one older place to another
    known = () if 'ALL' in os.environ else [i for i, t in enumerate(ST) if re.search(r'= nodes\((i|3|2)|^(upd|updbox|grow|setcur)\(|renew|updbox|w\.f = |filter\(w\.list|w\.boxes\[1\] = A|pop\(w\.boxes|remove\(w\.lists\[0\], 0\); push', t)]
    ids = [r.choice([i for i in range(len(ST)) if i not in known]) for _ in range(r.randint(2, 7))]; b = body(ids, r)
    if len(sys.argv) > 3: b = body([ids[int(x)] for x in sys.argv[3:]], random.Random(0))
if os.environ.get('SHOW'): print((HEAD+b+TAIL).replace('ROUNDS', os.environ['SHOW'])); sys.exit()
d = tempfile.mkdtemp(); peak = os.environ.get('PEAK', os.path.dirname(os.path.abspath(__file__))+'/peak'); m = []
for n in (30000, 150000):
    open(d+'/a.fdg', 'w').write((HEAD+b+TAIL).replace('ROUNDS', str(n)))
    x = subprocess.run([C, 'build', '--release', d+'/a.fdg', '-o', d+'/a'], capture_output=True, text=True)
    if x.returncode: print(seed, ids, 'BUILD', x.stdout[:260]); sys.exit()
    m.append(subprocess.run([peak, d+'/a'], capture_output=True, text=True).stdout.split()[0])
    if not m[-1].isdigit(): print(seed, ids, 'RUN', m); sys.exit()
subprocess.run(['rm', '-rf', d])
print(seed, (int(m[1])-int(m[0]))*1024//120000, ids, '; '.join(ST[i] for i in ids) if len(ids) < 2 else '')
