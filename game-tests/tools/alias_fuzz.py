#!/usr/bin/env python3
"""Random programs that keep a node of a list or tree in a variable while the same node is cut out under another name,
in the function itself or in one that it calls. The interpreter, which frees nothing early, says what is right.
usage: alias_fuzz.py COMPILER FROM TO [--release]     prints the seeds that differ and a count; SHOW=1 prints the program
"""
import os, random, subprocess, sys, tempfile

TOP = """struct Node {
	id: int
	left: Node?
	next: Node?
}

struct World {
	a: Node?
	b: Node?
	xs: [Node]
	s: int
}

fn leaf(i: int) -> Node = Node { id: i, left: none, next: none }

fn list(i: int) -> Node = Node { id: i, left: Node { id: i+1, left: Node { id: i+2, left: leaf(i+3), next: leaf(i+4) }, next: none }, next: leaf(i+5) }

fn see(n: Node?, d: int) -> int {
	if d>12 { return 7 }
	if let x = n { return (x.id%97*31+see(x.left, d+1)*7+see(x.next, d+1)*5+3)%100003 }
	return 1
}

fn me(n: Node) -> Node = n

fn pick(a: Node, b: Node, first: bool) -> Node = first ? a : b

fn next(n: Node) -> Node? = n.left

fn all(w: World) -> int {
	var s = see(w.a, 0)*3+see(w.b, 0)
	for x in w.xs { s = (s*5+see(x, 0))%100003 }
	return s
}
"""
class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed); self.n = 0; self.calls = []
        self.F = self.r.choice([["left"], ["left"], ["left", "next"]])
    def name(self): self.n += 1; return f"v{self.n}"
    def f(self): return self.r.choice(self.F)
    def root(self): return self.r.choice(["w.a", "w.a", "w.a", "w.b"])
    def place(self, V):
        r = self.r
        return self.root() if not V or r.random() < .45 else f"{r.choice(V)}.{self.f()}"
    def new(self): return self.r.choice(["leaf(i)", "leaf(i+7)", "list(i)"])
    def stmt(self, V, d):
        r = self.r; k = r.random()
        if d > 0 and k < .34: # hold a node
            v = self.name(); return [f"if let {v} = {self.place(V)} {{", *self.ind(self.block(V+[v], d-1)), "}"]
        if d > 0 and V and k < .39: # a second name
            v, x, y = self.name(), r.choice(V), r.choice(V)
            if r.random() < .25: return [f"if let {v} = next({x}) {{", *self.ind(self.block(V+[v], d-1)), "}"]
            return [f"let {v} = "+r.choice([f"me({x})", f"pick({x}, {y}, i%2==0)", f"i%3==0 ? {x} : {y}", f"pick({x}, {y}, false)"])]+self.block(V+[v], d-1)
        if d > 0 and k < .45: # walk
            at, v, c = self.name(), self.name(), self.name()
            return [f"var {at} = {self.root()}", f"for {c} in 0..{r.randint(2, 5)} {{", f"\tif let {v} = {at} {{", *self.ind(self.ind(self.block(V+[v], d-1))), f"\t\t{at} = {v}.{self.f()}", "\t}", "}"]
        if k < .62: # cut
            p, x = self.place(V), self.name()
            return [f"if let {x} = {p} {{", *([f"\tw.s += {x}.id"] if r.random() < .3 else []), f"\t{p} = {x}.{self.f()}", *([f"\tw.s += {x}.id"] if r.random() < .3 else []), "}"]
        if k < .74 and self.calls:
            f, args = r.choice(self.calls)
            if args and not V: return ["w.s += 1"]
            return [f"{f}({', '.join(['w', 'i']+[r.choice(V) for _ in range(args)])})"]
        if k < .80: return [f"{self.place(V)} = {r.choice(['none', self.new(), self.new()])}"]
        if k < .84: # move the head
            a, b = r.sample(["w.a", "w.b"], 2); x = self.name(); l = self.F[0]
            return [f"if let {x} = {a} {{", f"\t{a} = {x}.{l}", f"\t{x}.{l} = {b}", f"\t{b} = {x}", "}"]
        if k < .87: return [f"push(w.xs, {self.new()})", "if len(w.xs)>3 { remove(w.xs, 0) }"]
        if V: return [r.choice([f"w.s += {r.choice(V)}.id", f"w.s = (w.s*3+see({r.choice(V)}.{self.f()}, 0))%100003", f"{r.choice(V)}.id += 1"])]
        return ["w.s = (w.s*3+all(w))%100003"]
    def ind(self, l): return ["\t"+x for x in l]
    def block(self, V, d): return [x for _ in range(self.r.randint(1, 3)) for x in self.stmt(V, d)]
    def program(self):
        r = self.r; out = [TOP]
        for k in range(r.randint(0, 3)):
            args = r.randint(0, 2); V = [f"p{j}" for j in range(args)]; body = self.block(V, r.randint(0, 2))
            out.append(f"fn f{k}(w: World, i: int{''.join(f', {v}: Node' for v in V)}) {{\n"+"\n".join(self.ind(body))+"\n}\n"); self.calls.append((f"f{k}", args))
        body = [x for _ in range(r.randint(2, 4)) for x in self.stmt([], 3)]
        fill = r.choice(["w.a = list(i)", "if i%3==0 { w.a = list(i) }", "let h = leaf(i)\n\t\th.left = w.a\n\t\tw.a = h"])
        out.append("fn main() {\n\tlet w = World { a: none, b: none, xs: [], s: 0 }\n\tfor i in 0..25 {\n\t\t"+fill+"\n"+"\n".join("\t\t"+x for x in body)+"\n\t\tw.s = (w.s*3+all(w))%100003\n\t\tprint(w.s)\n\t}\n}")
        return "\n".join(out)

def out(*a):
    try: p = subprocess.run(a, capture_output=True, timeout=20); return p.stdout+p.stderr[:200]
    except subprocess.TimeoutExpired: return b"T"

if __name__ == "__main__":
    F, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rel = "--release" in sys.argv
    n = {"ok": 0, "skip": 0, "WRONG": 0, "freed": 0}
    with tempfile.TemporaryDirectory() as d:
        for s in range(a, b):
            src = Gen(s).program()
            if os.environ.get("SHOW"): print(src); continue
            p = d+"/p.fdg"; open(p, "w").write(src); want = out(F, "run", "--interpret", p)
            if b'"ok":false' in want or want == b"T":
                n["skip"] += 1
                if os.environ.get("WHY"): print(s, want[:300].decode())
                continue
            os.environ["FLEDGE_LINEAR"] = "2"
            q = subprocess.run([F, "run", p], capture_output=True, timeout=30)
            n["freed"] += b"linear: Node" in q.stderr
            good = q.stdout == want
            if rel and good: out(F, "build", "--release", p, "-o", d+"/p"); good = out(d+"/p") == want
            del os.environ["FLEDGE_LINEAR"]
            n["ok" if good else "WRONG"] += 1
            if not good: print("WRONG", s, flush=True)
    if not os.environ.get("SHOW"): print(a, b, n)
