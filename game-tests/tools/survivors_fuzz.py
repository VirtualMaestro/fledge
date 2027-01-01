#!/usr/bin/env python3
"""survivors_fuzz.py COMPILER FROM TO [run|release|asan|msan]: lists that a loop fills with the items of another one and that go back
to its place, lists that are put into another one and emptied, and lists that change places, with what may come between: items
twice, names of them, second places, stores and calls that take items away, ways out of the loop.
The output must be that of --interpret. SHOW=1 prints the program FROM, ROUNDS its rounds, CALM=1 leaves most of what is in the way out."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else "run"
ROUNDS, CALM = int(os.environ.get("ROUNDS", 40)), bool(os.environ.get("CALM"))
HEAD = '''struct U { id: int, name: str, tags: [int] }
struct G { xs: [U], ys: [U], n: int }
struct W { a: [U], b: [U], c: [U], best: U?, cur: U, g: G, gs: [G], rows: [[U]], byname: {str: [U]}, n: int }
fn mu(i: int) -> U = U { id: i, name: $"unit {i}", tags: [i, i*3] }
fn mg(i: int) -> G = G { xs: [mu(i), mu(i+1)], ys: [], n: i }
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = (h*31+c)%1000003 }
	return h
}
fn hu(u: U) -> int {
	var h = (u.id*31+hs(u.name)*7)%1000003
	for x in u.tags { h = (h*31+x)%1000003 }
	return h
}
fn hl(q: [U]) -> int {
	var h = len(q)
	for u in q { h = (h*31+hu(u))%1000003 }
	return h
}
fn hg(g: G) -> int = (hl(g.xs)*3+hl(g.ys)*5+g.n)%1000003
fn hw(w: W) -> int {
	var h = (hl(w.a)*3+hl(w.b)*5+hl(w.c)*7+hu(w.cur)+hg(w.g))%1000003
	for g in w.gs { h = (h*31+hg(g))%1000003 }
	for r in w.rows { h = (h*31+hl(r))%1000003 }
	if let u = w.best { h = (h*31+hu(u))%1000003 }
	for k in keys(w.byname) { h = (h*31+hl(w.byname[k]))%1000003 }
	return h
}
fn cut(w: W) { w.a = filter(w.a, u => u.id%3 != 0) }
fn cutb(w: W) { w.b = [] }
fn cutg(w: W) { w.g = mg(w.n) }
fn grow(w: W, i: int) { push(w.a, mu(i)) }
fn give(u: U) -> U = u
fn cut2(g: G) { g.xs = [] }
fn dup(w: W, i: int) { if len(w.a)>0 { push(w.b, w.a[i%len(w.a)]) } }
'''
def prog(seed):
    R = random.Random(seed); n = [0]
    def v(p="v"): n[0] += 1; return f"{p}{n[0]}"
    places = ["w.a", "w.b", "w.c", "w.g.xs", "w.g.ys", "w.gs[i%3].xs", "w.gs[1].ys", "w.rows[i%2]", "w.rows[j]", "g.xs", "g.ys"]
    some = R.sample(places, 4)
    def pl(): return R.choice(some if R.random() < .8 else places)
    def cond(x): return R.choice([f"{x}.id%{R.randint(2,5)} != 0", f"{x}.id+6>i", f"len({x}.name)>6", f"{x}.tags[0]%3 == {R.randint(0,2)}", "i%3 == 0", f"{x}.id<i*2"])
    def new(): return R.choice([f"mu(i+{R.randint(0,9)})", 'U { id: i, name: $"new {i}", tags: [i] }'])
    def noise(x=None, l=None):
        "something in the way"
        p, t = pl(), v()
        o = [f"w.n = (w.n+{R.randint(1,9)})%1000", f"push({p}, {new()})", f"h = (h+hl({p}))%1000003", "h = (h+hw(w))%1000003"]
        if x: o += [f"h = (h+hu({x}))%1000003", f"h = (h+len({x}.name))%1000003"]*2
        if l: o += [f"h = (h+len({l}))%1000003", f"if len({l})>0 {{ h = (h+{l}[0].id)%1000003 }}", f"if len({l})>1 {{ h = (h+len({l}[1].name))%1000003 }}"]*2
        if not CALM or R.random() < .1:
            o += ["cut(w)", "cutb(w)", "cutg(w)", "cut2(w.g)", "dup(w, i)", "grow(w, i)", f"{p} = []", f"if len({p})>0 {{ pop({p}) }}", f"if len({p})>0 {{ remove({p}, 0) }}", f"if len({p})>0 {{ {p}[0] = {new()} }}",
                  f"w.best = {new()}", "w.best = none", f"{p} = filter({p}, q => q.id%2 == 0)", f"{p} = {pl()}", f"{p} = copy({pl()})", f"w.gs[i%3] = mg(i)", "w.cur = mu(i)", f"if len({p})>1 {{ {p}[1].tags = [i, 7] }}", f"{p} = reverse({p})" if False else "w.n = w.n+1"]
            if x: o += [f"w.best = {x}", f"w.cur = {x}", f"push({p}, {x})", f"{x}.tags = [i, {x}.id]", f"push({p}, give({x}))", f"w.byname[{x}.name] = [{x}]", f"push(hot, {x})"]
            if l: o += [f"for {t} in {l} {{ h = (h+hu({t}))%1000003 }}", f"h = (h+hl({l}))%1000003", f"if len({l})>0 {{ w.best = {l}[0] }}", f"push({l}, {new()})", f"if len({l})>2 {{ pop({l}) }}", f"{p} = {l}", f"if len({l})>0 {{ push({l}, {l}[0]) }}",
                        f"if len({l})>0 {{\n let {t} = {l}[0]\n h = (h+hu({t}))%1000003\n}}"]
        return R.choice(o)
    def maybe(p, *a): return noise(*a) if R.random() < p*(.5 if CALM else 1) else ""
    def put(x, l, to):
        "the body that puts x into the list"
        r = R.random(); c = cond(x)
        if r < .3: return f"if {c} {{ push({l}, {x}) }}"
        if r < .4: return f"push({l}, {x})"
        if r < .5: return f"if {c} {{\n push({l}, {x})\n}} else {{\n {noise(x, l)}\n}}"
        if r < .58: return f"if {c} {{\n push({l}, {x})\n continue\n}}\n{noise(x, l)}"
        if r < .64: return f"if len({l})>{R.randint(2,7)} {{ break }}\npush({l}, {x})"
        if r < .70: return f"if {c} {{\n push({l}, {x})\n}} else {{\n push({to}, {x})\n}}"
        if r < .76: return f"if {c} {{ push({l}, {x}) }}\nif {cond(x)} {{ push({l}, {new()}) }}"
        if r < .80: return f"if {c} {{ push({l}, {x}) }}\nif {cond(x)} {{ push({l}, {x}) }}"
        if r < .84: return f"for z in 0..2 {{ if z == i%3 {{ push({l}, {x}) }} }}"
        if r < .88: return f"match {x}.id%3 {{\n 0 => push({l}, {x})\n 1 => {{\n  push({l}, {x})\n  {noise(x, l)}\n }}\n _ => w.n = w.n+1\n}}"
        if r < .92: return f"if {c} {{ push({l}, {x}) }}\nif i%7 == 5 && {x}.id%2 == 0 {{ return h }}"
        if r < .96: return f"insert({l}, 0, {x})"
        return f"if {c} {{ push({l}, give({x})) }}"
    def loop(src, l, to):
        k = R.random(); x = v("u")
        if k < .6: return f"for {x} in {src} {{\n {maybe(.15, x, l)}\n {put(x, l, to)}\n {maybe(.15, x, l)}\n}}"
        y = v("k"); body = put(x if k < .85 else f"{src}[{y}]", l, to)
        m = len if k < .95 else 0
        return f"for {y} in 0..len({src}) {{\n if {y}>=len({src}) {{ break }}\n " + (f"let {x} = {src}[{y}]\n " if k < .85 else "") + f"{body}\n}}"
    def form():
        a, b = pl(), pl(); k = R.random(); l = v("l")
        if k < .5:
            return [f"{R.choice(['let','let','var'])} {l}: [U] = []", maybe(.15, None, l), loop(a, l, b), maybe(.25, None, l), f"{a if R.random()<.9 else b} = {l}", maybe(.2, None, l if R.random() < .3 else None)]
        if k < .7:
            x = v("u"); p = R.random()
            body = f"push({b}, {x})" if p < .5 else f"if {cond(x)} {{ push({b}, {x}) }}" if p < .7 else f"if {cond(x)} {{\n push({b}, {x})\n}} else {{\n push({pl()}, {x})\n}}" if p < .85 else put(x, b, pl())
            return [f"if len({a})<30 && len({b})<30 {{\n for {x} in {a} {{\n {maybe(.1, x)}\n {body}\n {maybe(.1, x)}\n }}\n {maybe(.1)}\n {a} = []\n}}"]
        if k < .8: return [f"{a} = {b}", maybe(.1), f"{b} = []"]
        if k < .9: return [f"let {l} = {a}", f"{a} = {R.choice(['[]','[]','[mu(i)]'])}", maybe(.1), f"{b} = {l}", maybe(.15, None, l)]
        x = v("u"); return [f"let {l} = {a}", f"{a} = []", f"for {x} in {l} {{\n {maybe(.3, x)}\n {put(x, b, pl())}\n}}"]
    fs = []
    for q in range(R.randint(1, 3)):
        b = ["let g = w.gs[2]", "let j = i%2", "let hot: [U] = []", "var h = 0"]
        for _ in range(R.randint(1, 3)): b += form() + [maybe(.3)]
        if R.random() < .5: b += ["for u in hot { h = (h+hu(u))%1000003 }"]
        fs.append(f"fn step{q}(w: W, i: int) -> int {{\n" + "\n".join(x for x in b if x) + "\nreturn h\n}\n")
    fill = "\n".join(f"if len({p})<{R.randint(3,9)} {{ push({p}, mu(i+{R.randint(0,5)})) }}" for p in places if not p.startswith("g."))
    lim = "\n".join(f"if len({p})>24 {{ {p} = {p}[12..] }}" for p in places if not p.startswith("g."))
    steps = "\n".join(f"h = (h*31+step{q}(w, i))%1000003" for q in range(len(fs)))
    return HEAD + "".join(fs) + f'''fn main() {{
	let w = W {{ a: [mu(1), mu(2)], b: [], c: [], best: none, cur: mu(0), g: mg(5), gs: [mg(1), mg(2), mg(3)], rows: [[mu(4)], []], byname: {{}}, n: 0 }}
	var h = 1
	for i in 0..{ROUNDS} {{
		let j = i%2
		{fill}
		{steps}
		{lim}
		w.byname = {{}}
		if len(w.gs)<3 {{ push(w.gs, mg(i)) }}
		h = (h*31+hw(w))%1000003
		if i%5 == 0 {{ print(h) }}
	}}
	print(h)
}}
'''
LIM = None if MODE in ("asan", "msan") else lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
def one(seed):
    with tempfile.TemporaryDirectory() as d:
        f = d + "/a.fdg"; open(f, "w").write(prog(seed))
        try:
            a = subprocess.run([C, "run", "--interpret", f], capture_output=True, text=True, timeout=20, preexec_fn=LIM)
            if '"errors"' in a.stdout: return seed, "nottaken " + a.stdout[:400]
            if MODE in ("asan", "msan"):
                subprocess.run([C, "build", "--release", "--emit-c", d + "/a.c", f, "-o", d + "/x"], capture_output=True, text=True)
                if MODE == "msan":
                    t = open(d + "/a.c").read().replace("#define TN_POISON(p, n) ((void)0)", "void __msan_poison(void const volatile *, size_t);\n#define TN_POISON(p, n) __msan_poison((p), (size_t)(n))")
                    open(d + "/a.c", "w").write(t)
                e = subprocess.run(["clang", "-w", "-O1", "-g", "-fsanitize=" + {"asan": "address", "msan": "memory"}[MODE], d + "/a.c", "-o", d + "/a", "-lm", "-lpthread"], capture_output=True, text=True)
                if e.returncode: return seed, "CLANG " + e.stderr[:300]
                b = subprocess.run([d + "/a"], capture_output=True, text=True, timeout=60, env={**os.environ, "ASAN_OPTIONS": "detect_leaks=0"})
                if "Sanitizer" in b.stderr: return seed, MODE.upper() + " " + b.stderr[:600]
            elif MODE == "release":
                e = subprocess.run([C, "build", "--release", f, "-o", d + "/x"], capture_output=True, text=True)
                if e.returncode: return seed, "BUILD " + e.stdout[:300]
                b = subprocess.run([d + "/x"], capture_output=True, text=True, timeout=20, preexec_fn=LIM)
            else:
                b = subprocess.run([C, "run", f], capture_output=True, text=True, timeout=20, preexec_fn=LIM)
        except subprocess.TimeoutExpired: return seed, "slow"
        if any(z.returncode in (-9, -6) or "out of memory" in z.stdout+z.stderr for z in (a, b)): return seed, "full"
        x, y = (z.stdout.split('{"ok"')[0] for z in (a, b))
        if x != y or bool(a.returncode) != bool(b.returncode): return seed, "WRONG"
        return seed, "stopped" if a.returncode else "ok"
if os.environ.get("SHOW"): print(prog(A)); sys.exit()
tot = {}
with cf.ThreadPoolExecutor(int(os.environ.get("J", 4))) as ex:
    for s, x in ex.map(one, range(A, B)):
        k = x.split(" ")[0]; tot[k] = tot.get(k, 0) + 1
        if k not in ("ok", "stopped", "slow", "full") and tot[k] < 9: print(s, x, flush=True)
print(tot)
