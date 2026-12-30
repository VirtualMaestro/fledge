#!/usr/bin/env python3
"""stack_fuzz.py COMPILER FIRST COUNT [KEEP_DIR]: random programs that pass small arrays between variables, functions, loops and
older data. Every way of building must print what `run --interpret` prints. An array that the compiler puts on the stack of a
function, or frees with a round, must not be seen after that."""
import os, random, subprocess, sys, tempfile

C, first, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
KEEP = sys.argv[4] if len(sys.argv) > 4 else None
N = 6  # arrays have at least this many items, so that every index is good

HEAD = """struct Box {
	a: [int]
	n: int
}

struct World {
	keep: [int]
	rows: [[int]]
	boxes: [Box]
	names: {str: [int]}
	log: [int]
	may: [int]?
}

enum Pick {
	Nothing
	One([int])
	Two([int], [int])
}

var held: [int] = [0, 0, 0, 0, 0, 0]

fn mix(a: [int]) -> int {
	var s = 7
	for x in a { s = (s*31+x)%1000003 }
	return s
}

fn same(a: [int]) -> [int] {
	return a
}

fn first(a: [int], _b: [int]) -> [int] {
	return a
}

fn either(a: [int], b: [int], c: bool) -> [int] {
	return c ? a : b
}

fn bump(a: [int], i: int, x: int) -> int {
	a[i] = (a[i]*3+x)%1000003
	return a[i]
}

fn grow(a: [int], x: int) {
	push(a, x)
}

fn hold(w: World, a: [int]) {
	w.keep = a
}

fn box(a: [int], n: int) -> Box {
	return Box { a, n }
}

fn call(f: fn(int) -> int, n: int) -> int {
	return f(n)
}

fn give(f: fn(int) -> [int], n: int) -> [int] {
	return f(n)
}

fn dirty(n: int) -> int {
	let a = array(40, n)
	let b = [n, n+1, n+2, n+3, n+4, n+5, n+6, n+7]
	for i in 0..40 { a[i] += b[i%8] }
	return mix(a)%7
}
"""

class G:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.n = 0
        self.fns = []

    def name(self, p):
        self.n += 1
        return f"{p}{self.n}"

    def num(self):
        r = self.r
        return r.choice([str(r.randint(0, 50)), "n", "n%7", "w.log[0]"] + self.ints[-3:])

    def new(self):
        r = self.r
        if r.random() < 0.5:
            return f"array({r.choice([6, 7, 8, 16, 60] + ([1500, 2500, 4000] if os.environ.get("BIG") else []))}, {self.num()})"
        return "[" + ", ".join(self.num() for _ in range(r.randint(N, 9))) + "]"

    def arr(self):
        """an array that is there already, or a new one"""
        r = self.r
        k = r.random()
        v = self.arrs
        if not v or k < 0.12:
            return self.new()
        a = r.choice(v)
        if k < 0.62:
            return a
        b = r.choice(v)
        return r.choice([
            f"same({a})", f"first({a}, {b})", f"either({a}, {b}, {self.num()}%2==0)", f"({self.num()}%2==0 ? {a} : {b})", f"copy({a})", "w.keep", "held",
            "w.rows[0]", "w.boxes[0].a", f"box({a}, 1).a", f"[{a}, {b}][{self.num()}%2]", f"map({a}, x => x+1)", "w.names[\"k\"]", "(w.may ?? w.keep)", f"give(x => first({a}, {b}), 1)",
        ] + [f"{f}(w, {a}, {self.num()})" for f in self.fns])

    def stmt(self, d, t, out, loop):
        r = self.r
        v = self.arrs
        tab = "\t" * t
        k = r.randint(0, 21)
        if k <= 4 or not v:
            x = self.name("a")
            out.append(f"{tab}{r.choice(['let', 'var'])} {x}: [int] = {self.new() if r.random() < 0.7 else self.arr()}")
            if "var " in out[-1]:
                self.vars.append(x)
            v.append(x)
        elif k == 5 and self.vars:
            out.append(f"{tab}{r.choice(self.vars)} = {self.arr()}")
        elif k == 6:
            out.append(f"{tab}{r.choice(v)}[{self.num()}%{N}] = {self.num()}")
        elif k == 7:
            out.append(f"{tab}s = (s*31+mix({self.arr()}))%1000003")
        elif k == 8:
            out.append(f"{tab}s += bump({r.choice(v)}, {self.num()}%{N}, {self.num()})")
        elif k == 9:
            a = r.choice(v)
            out.append(tab + r.choice([f"push({a}, {self.num()})", f"grow({a}, {self.num()})", f"if len({a})>{N} {{ s += pop({a}) }}", f"if len({a})>{N} {{ s += remove({a}, 0) }}", f"insert({a}, 0, {self.num()})", f"sort({a})", f"reverse({a})"]))
        elif k == 10:
            a = self.arr()
            out.append(tab + r.choice([f"w.keep = {a}", f"held = {a}", f"hold(w, {a})", f"w.rows[0] = {a}", f"w.boxes[0] = box({a}, n)", f"w.boxes[0].a = {a}", f"w.names[\"k\"] = {a}", f"w.may = {a}"]))
        elif k == 11:
            out.append(f"{tab}push(w.log, {self.num()})")
        elif k in (12, 13) and d < 3:
            i = self.name("i")
            out.append(f"{tab}for {i} in 0..{r.randint(2, 4)} {{")
            self.block(d + 1, t + 1, out, i, True)
            out.append(tab + "}")
        elif k == 14 and d < 3:
            out.append(f"{tab}if {self.num()}%2==0 {{")
            self.block(d + 1, t + 1, out, None, loop)
            if r.random() < 0.5:
                out.append(tab + "} else {")
                self.block(d + 1, t + 1, out, None, loop)
            out.append(tab + "}")
        elif k == 15 and len(self.vars) > 1:
            a, b = r.sample(self.vars, 2)
            x = self.name("t")
            out += [f"{tab}let {x} = {a}", f"{tab}{a} = {b}", f"{tab}{b} = {x}"]
        elif k == 16:
            a = r.choice(v)
            out.append(f"{tab}s += call(x => bump({a}, x%{N}, {self.num()}), {self.num()})")
        elif k == 17:
            out.append(f"{tab}s += dirty({self.num()})")
        elif k == 18:
            p, a, b = self.name("p"), r.choice(v), r.choice(v)
            x, y, z = self.name("x"), self.name("x"), self.name("x")
            out.append(f"{tab}let {p} = {r.choice([f'Two({a}, {b})', f'One({a})', f'{self.num()}%2==0 ? One({a}) : Two({b}, {a})', f'{self.num()}%2==0 ? Nothing : One({b})'])}")
            out += [f"{tab}match {p} {{", f"{tab}\tNothing => s += 1", f"{tab}\tOne({x}) => s += mix({x})", f"{tab}\tTwo({y}, {z}) => s += mix({y})*2+mix({z})", tab + "}"]
        elif k == 19:
            x = self.name("q")
            out += [f"{tab}var {x}: [int]? = none", f"{tab}if {self.num()}%2==0 {{ {x} = {r.choice(v)} }}", f"{tab}if let y = {x} {{ s += mix(y) }}"]
        elif k == 20:
            x = self.name("m")
            out += [f"{tab}let {x} = [{r.choice(v)}, {r.choice(v)}]", f"{tab}for y in {x} {{ s = (s*3+mix(y))%1000003 }}"]
        elif loop and r.random() < 0.5:
            out.append(f"{tab}if {self.num()}%5==0 {{ {r.choice(['break', 'continue'])} }}")
        else:
            out.append(f"{tab}s = (s*31+mix({r.choice(v)}))%1000003")

    def block(self, d, t, out, i, loop):
        a, v, n = len(self.arrs), len(self.vars), len(self.ints)
        if i:
            self.ints.append(i)
        for _ in range(self.r.randint(2, 6)):
            self.stmt(d, t, out, loop)
        del self.arrs[a:], self.vars[v:], self.ints[n:]

    def fn(self):
        r = self.r
        x = self.name("f")
        self.arrs, self.vars, self.ints = ["p"], [], []
        out = [f"fn {x}(w: World, p: [int], n: int) -> [int] {{", "\tvar s = 0"]
        for _ in range(r.randint(4, 12)):
            self.stmt(0, 1, out, False)
        out += ["\tw.log[0] = s%1000", f"\treturn {self.arr()}", "}", ""]
        self.fns.append(x)
        return "\n".join(out)

    def program(self):
        fs = [self.fn() for _ in range(self.r.randint(2, 4))]
        out = [HEAD] + fs + ["fn main() {", "\tlet w = World { keep: array(6, 1), rows: [array(6, 2)], boxes: [box(array(6, 3), 3)], names: { \"k\": array(6, 4) }, log: [0], may: none }", "\tfor n in 0..40 {"]
        for f in self.fns:
            out += [f"\t\tlet {f}_ = {f}(w, [n, 1, 2, 3, 4, 5], n)", f"\t\tlet {f}_d = dirty(n)", f"\t\tprint($\"{{mix({f}_)}} {{{f}_d}} {{mix(w.keep)}} {{mix(held)}} {{mix(w.rows[0])}} {{mix(w.boxes[0].a)}} {{mix(w.names[\"k\"])}} {{mix(w.may ?? held)}} {{w.log[0]}}\")"]
        return "\n".join(out + ["\t}", "}", ""])

def run(cmd, env=None):
    p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(env or {})}, timeout=120)
    return p.returncode, p.stdout, p.stderr

bad = refused = stack = 0
for seed in range(first, first + count):
    src = G(seed).program()
    with tempfile.TemporaryDirectory() as d:
        f = d + "/p.fdg"
        open(f, "w").write(src)
        try:
            want = run([C, "run", "--interpret", f])
            if '"code":"FDG0' in want[1] + want[2]:
                refused += 1
                if KEEP and refused < 4:
                    print("refused", seed, (want[1] + want[2])[:300])
                continue
            got = {"run": run([C, "run", f]), "splice": run([C, "run", f], {"FLEDGE_SPLICE": "all"})}
            b = run([C, "build", "--release", f, "-o", d + "/x", "--emit-c", d + "/x.c"])
            got["release"] = run([d + "/x"]) if b[0] == 0 else b
            if b[0] == 0:
                stack += open(d + "/x.c").read().count("struct { tn_arr a;")
                if seed % 4 == 0:
                    a = run(["clang", "-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-fsanitize-address-use-after-return=always", "-fwrapv", "-w", d + "/x.c", "-o", d + "/y", "-lm", "-pthread", "-ldl"])
                    got["asan"] = run([d + "/y"], {"ASAN_OPTIONS": "detect_leaks=0:detect_stack_use_after_return=1"}) if a[0] == 0 else a
        except subprocess.TimeoutExpired as e:
            print("timeout", seed, e.cmd[:3])
            continue
        wrong = [k for k, g in got.items() if g[:2] != want[:2]]
        if wrong:
            bad += 1
            print("BAD", seed, wrong, got[wrong[0]][0], want[0], (got[wrong[0]][2] or "")[:200], flush=True)
            if KEEP:
                os.makedirs(KEEP, exist_ok=True)
                open(f"{KEEP}/{seed}.fdg", "w").write(src)
print(f"{count} programs, {refused} refused, {bad} bad, {stack} arrays on a stack")
