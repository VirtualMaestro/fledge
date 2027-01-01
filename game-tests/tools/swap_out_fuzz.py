#!/usr/bin/env python3
"""swap_out_fuzz.py COMPILER FROM TO [asan]: items that `pop` and `remove` take out and a branch stores (`let x = pop(a)`, then
`if k<len(a) { a[k] = x }`), and the last item put in the place of another one. `run` (or release with ASan) must print what
`--interpret` prints. SHOW=1 prints program FROM. FN=1: most of it stands in functions with loops that call each other, the store
may be unconditional, and variables hold items over the loops. CALM=1: few second places, so most programs free."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
CALM = bool(os.environ.get("CALM"))
FN = bool(os.environ.get("FN"))
MODE = sys.argv[4] if len(sys.argv) > 4 else "run"
HEAD = '''struct U { id: int, name: str, tags: [int], hp: int }
struct W { us: [U], old: [U], best: U, sel: U?, rows: [[U]], m: {int: U}, grid: [float], n: int }
fn mk(i: int) -> U = U { id: i, name: $"unit {i}", tags: [i, i+1], hp: i%4 }
fn show(u: U) -> str = $"{u.id}/{u.name}/{len(u.tags)}:{u.tags[len(u.tags)-1]}/{u.hp}"
fn all(w: W) -> str {
	var s = show(w.best)+" "
	if let u = w.sel { s += "sel "+show(u)+" " }
	for u in w.us { s += show(u)+" " }
	s += "| "
	for u in w.old { s += show(u)+" " }
	for r in w.rows {
		for u in r { s += show(u)+" " }
		s += "; "
	}
	for k in 0..30 { if has(w.m, k) { s += $"{k}="+show(w.m[k])+" " } }
	return s+str(w.n)
}
'''
class G:
    def __init__(s, r): s.r = r; s.v = 0; s.fns = []
    def new(s): s.v += 1; return f"v{s.v}"
    def arr(s):
        if FN and s.r.random() < .1: return s.r.choice(["w.rows[w.rows[0][0].hp%2]", "w.rows[i%2]", "w.rows[w.rows[i%2][len(w.rows[i%2])-1].hp%2]"])
        return s.r.choice(["w.us", "w.us", "w.us", "w.old", "w.rows[0]", "w.rows[1]", "a"])
    def cond(s, a, k):
        r = s.r
        return r.choice([f"{k}<len({a})", f"{k}<len({a})", f"{k}!=len({a})&&{k}<len({a})", f"i%3==0&&{k}<len({a})", f"{k}<len({a})&&{a}[{k}].hp<2", f"less(w, {k}, len({a}))"])
    def side(s, x=None):
        r = s.r
        o = ["w.n += 1", "if len(w.us[i%len(w.us)].name)<20 { w.us[i%len(w.us)].name += \"!\" }", "w.best = mk(i+50)", "if len(w.us)<12 { push(w.us, mk(i+70)) }", "w.us[0].hp = i%4", "if w.n>90 { w.n = 0 }", "w.us[i%len(w.us)] = mk(i+30)"]
        if x: o += [f"w.n += {x}.hp", f"{x}.hp = 3", f"if len({x}.name)<20 {{ {x}.name += \"?\" }}", f"push({x}.tags, i)"] + ([] if CALM else [f"w.best = {x}", f"push(w.old, {x})"])
        return r.choice(o)
    def leave(s, loop): return s.r.choice([["w.n += 2"], ["if w.n%5==0 { continue }"], ["if w.n%7==0 { break }"]]) if loop else ["w.n += 3"]
    def take(s, loop):
        r = s.r; a = s.arr(); k = s.new(); x = s.new(); t = "\t"
        L = [f"if len({a})<3 {{ push({a}, mk(i+9)) }}", f"let {k} = (i*{r.randrange(1, 9)}+{r.randrange(5)})%len({a})"]
        form = r.randrange(6)
        if form == 0: # the last in the place of k
            last = s.new(); w = r.randrange(3 if CALM else 4)
            if w == 0: L += [f"{a}[{k}] = {a}[len({a})-1]"]
            elif w == 1: L += [f"let {last} = len({a})-1", f"{a}[{k}] = {a}[{last}]"]
            elif w == 2: L += [f"if {k}<len({a})-1 {{ {a}[{k}] = {a}[len({a})-1] }}"]
            else: L += [f"let {last} = {a}[len({a})-1]", f"{a}[{k}] = {last}"]
            if r.random() < .2: L += [s.side()]
            return L + [f"pop({a})"]
        L += [f"let {x} = " + r.choice([f"pop({a})", f"pop({a})", f"remove({a}, {k})"])]
        if FN and r.random() < .1: return L + [f"if i>{r.choice([20, 90])} {{ push(w.old, {x}) }}", f"push({a}, mk({k}+90))"]
        if r.random() < .12: L += [s.side(x)]
        b = r.choice([a, a, a, s.arr()])
        if FN and r.random() < .4:
            L += [r.choice([f"push({b}, {x})", f"push({b}, {x})", f"{b}[{k}%len({b})] = {x}", f"w.best = {x}", f"w.sel = {x}", f"insert({b}, 0, {x})", f"w.m[{k}] = {x}"])]
            if r.random() < .25: L += [r.choice([f"w.n += {x}.hp", f"{x}.hp = 3", f"push({x}.tags, i)", s.side(x)])]
            return L
        put = r.choice([f"{b}[{k}] = {x}"] * 4 + [f"push({b}, {x})", f"w.best = {x}", f"w.sel = {x}", f"insert({b}, 0, {x})", f"w.m[{k}] = {x}"])
        yes = ([s.side()] if r.random() < .25 else []) + (s.leave(loop) if r.random() < .15 else []) + [put] + ([s.side(x if r.random() < .3 else None)] if r.random() < .25 else []) + (s.leave(loop) if r.random() < .1 else [])
        no = [] if r.random() < .6 else [s.side(x if r.random() < .25 else None)] + (s.leave(loop) if r.random() < .2 else [])
        if FN and r.random() < .25: L += [r.choice([f"let n{x} = len({b})", "w.n += 1", f"if len({x}.tags)>3 {{ w.n += 1 }}", f"{x}.hp = {k}%3"])]
        if FN and r.random() < .25: yes = [f"if {s.cond(b, k)} {{"] + [t + y for y in yes] + (["} else {", t + s.side(), "}"] if r.random() < .4 else ["}"]) + ([s.side()] if r.random() < .3 else [])
        if FN and r.random() < .3:
            no = no or [s.side()]
            L += [f"if {r.choice(['i%3==0', f'{k}>=len({b})', f'{x}.hp==2', f'!({s.cond(b, k)})'])} {{"] + [t + y for y in no] + r.choice([["} else {"], [f"}} else if {s.cond(b, k)} {{"]]) + [t + y for y in yes] + ["}"]
            return L
        L += [f"if {s.cond(b, k)} {{"] + [t + y for y in yes] + (["} else {"] + [t + y for y in no] if no else []) + ["}"]
        if r.random() < .1: L += [s.side(x)]
        return L
    def func(s, depth):
        r = s.r; k = len(s.fns); s.fns.append(None); body = []
        if CALM and r.random() < .3: # a level with frames: only the item that a branch does not store is freed
            A = r.choice(["w.us", "w.old", "w.rows[0]", "a"]); B = r.choice([A, "w.old", "w.us"]); T = r.choice(["pop", "remove"])
            take = [f"let x = {T}({A}" + (f", {r.choice(['0', 'z%2', f'len({A})-1'])})" if T == "remove" else ")"),
                    f"if {r.choice(['i>90', 'z%3==0', f'z<len({B})', 'i%2==0'])} {{ " + r.choice([f"push({B}, x)", f"{B}[z%len({B})] = x", f"insert({B}, 0, x)"]) + " }"]
            if r.random() < .3: take = [take[0], take[1].split("{ ")[1][:-2]]
            put = [f"push({A}, mk(z+i))"]; frame = [r.choice(["w.grid = [float(z), 1.0]", "w.n += 1"]), "w.n += len($\"garbage {z}\")"]
            if r.random() < .5: take = [f"if len({A})>{r.randrange(3, 6)} {{"] + ["\t" + x for x in take] + ["}"]
            else: frame += [f"if len({A})<4 {{ push({A}, mk(z+60)) }}"]
            frame += r.choice([take + put, put + take]) + [f"if len({B})>8 {{ remove({B}, 0) }}"] * r.choice([0, 1])
            hold = r.choice([f"{A}[len({A})-1]", f"{A}[0]", f"{B}[0]", "mk(z)", f"{A}[len({A})-1].name"])
            use = "w.n += len(first)" if hold.endswith("name") else r.choice(["w.n += len(first.name)+first.tags[0]", "first.name = first.name[..4]+\"+\"\n\t\tw.best = mk(len(first.name))"])
            s.fns[k] = f"fn f{k}(w: W, a: [U], i: int) {{\n\tfor level in 0..{r.randrange(1, 4)} {{\n\t\tlet z = level\n" + (f"\t\tpush({A}, mk(i+level))\n" if r.random() < .7 else "") + f"\t\tlet first = {hold}\n\t\tfor z in 0..{r.choice([3, 20, 40])} {{\n" + "\n".join("\t\t\t" + x for x in frame) + f"\n\t\t}}\n\t\t{use}\n\t}}\n\twhile len(w.us)>9 {{ pop(w.us) }}\n}}\n"
            return [f"f{k}(w, a, i)"]
        for _ in range(r.randint(1, 2)):
            j = s.new(); q = r.random(); hold = s.new() if r.random() < .3 else None
            if hold: body += [f"let {hold} = " + r.choice(["w.us[i%len(w.us)]", "w.best", "w.old[len(w.old)-1]", "a[0]", "mk(i)"])]
            inner = s.block(2, r.randint(1, 2), True)
            if depth < 2 and r.random() < .4: inner += s.func(depth + 1)
            if r.random() < .5:
                z = s.new(); g = r.choice([[f"w.grid = [float({z}), 1.0]"], ["w.best = mk(i+80)"], []]) + [f"w.n += len($\"garbage {{{z}}}\")"]
                inner = [f"for {z} in 0..{r.choice([3, 20, 40])} {{"] + ["\t" + x for x in g + inner] + ["}"]
            if r.random() < .4:
                h = s.new(); inner = [f"let {h} = " + r.choice(["w.us[i%len(w.us)]", "w.us[len(w.us)-1]", "w.best", "w.old[len(w.old)-1]", "a[0]"])] + [x for x in inner] + [f"w.n += len({h}.name)+{h}.tags[0]"]
            if q < .45: body += [f"for {j} in 0..{r.randrange(1, 5)} {{"] + ["\t" + x for x in inner] + ["}"]
            elif q < .6: body += [f"var {j} = 0", f"while {j}<{r.randrange(1, 5)} {{", f"\t{j} += 1"] + ["\t" + x for x in inner] + ["}"]
            elif q < .7: body += [f"for {j} in w.rows {{"] + ["\t" + x for x in inner] + ["}"]
            else: body += s.block(2, 1, False)
            if hold: body += [f"w.n += len({hold}.name)+{hold}.tags[0]"]
        s.fns[k] = f"fn f{k}(w: W, a: [U], i: int) {{\n\t" + "\n\t".join(body) + "\n}\n"
        return [f"f{k}(w, a, i)"]
    def block(s, d, n, loop):
        r = s.r; out = []
        for _ in range(n):
            q = r.random()
            if FN and d == 0 and r.random() < .8: out += s.func(0)
            elif q < .6 or d > 2: out += s.take(loop)
            elif q < .7:
                j = s.new(); out += [f"for {j} in 0..{r.randrange(1, 4)} {{"] + ["\t" + x for x in s.block(d + 1, r.randint(1, 2), True)] + ["}"]
            elif q < .8:
                out += [f"if i%{r.randrange(2, 4)}==0 {{"] + ["\t" + x for x in s.block(d + 1, 1, loop)] + ["}"]
            elif q < .9 and d == 0:
                f = f"f{len(s.fns)}"; s.fns.append(None); k = len(s.fns) - 1; body = s.take(False)
                s.fns[k] = f"fn {f}(w: W, a: [U], i: int) {{\n\t" + "\n\t".join(body) + "\n}\n"; out += [f"{f}(w, a, i)"]
            else: out.append(s.side())
        return out
def prog(seed):
    g = G(random.Random(seed)); body = g.block(0, g.r.randint(1, 3), True)
    return HEAD + "fn less(w: W, a: int, b: int) -> bool {\n\tw.n += 1\n\treturn a<b\n}\n" + "".join(g.fns) + '''fn main() {
	let w = W { us: map(range(0, 5), i => mk(i)), old: [mk(8), mk(9), mk(10)], best: mk(20), sel: none, rows: [map(range(0, 4), i => mk(i+30)), [mk(40), mk(41), mk(42)]], m: {}, grid: [], n: 0 }
	let a = [mk(60), mk(61), mk(62)]
	for i in 0..40 {
''' + "\n".join("\t\t" + x for x in body) + "\n" + ('''		while len(w.us)>9 { pop(w.us) }
		while len(w.old)>9 { remove(w.old, 0) }
		while len(a)>9 { pop(a) }
''' if CALM else '''		if len(w.us)>9 { w.us = w.us[3..] }
		if len(w.old)>9 { w.old = w.old[5..] }
''') + '''		if i%3==0 { print(all(w)) }
		if i%4==0 { print(map(a, u => show(u))[len(a)-1]) }
	}
	print(all(w))
	for u in a { print(show(u)) }
}
'''
LIM = None if MODE == "asan" else lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))
def one(seed):
    with tempfile.TemporaryDirectory() as d:
        f = d + "/a.fdg"; open(f, "w").write(prog(seed))
        try:
            a = subprocess.run([C, "run", "--interpret", f], capture_output=True, text=True, timeout=20, preexec_fn=LIM)
            if '"errors"' in a.stdout: return seed, "nottaken " + a.stdout[:400]
            if MODE == "asan":
                c = subprocess.run([C, "build", "--release", "--emit-c", d + "/a.c", f, "-o", d + "/x"], capture_output=True, text=True)
                inc = []
                e = subprocess.run(["clang", "-w", "-O1", "-g", "-fsanitize=address", d + "/a.c", "-o", d + "/a", "-lm", "-lpthread"], capture_output=True, text=True)
                if e.returncode: return seed, "CLANG " + e.stderr[:300]
                b = subprocess.run([d + "/a"], capture_output=True, text=True, timeout=60, env={**os.environ, "ASAN_OPTIONS": "detect_leaks=0"})
                if "AddressSanitizer" in b.stderr: return seed, "ASAN " + b.stderr[:300]
            else:
                b = subprocess.run([C, "run", f], capture_output=True, text=True, timeout=20, preexec_fn=LIM)
        except subprocess.TimeoutExpired: return seed, "slow"
        if any(z.returncode in (-9, -6) or "out of memory" in z.stdout+z.stderr for z in (a, b)): return seed, "full"
        x, y = (z.stdout.split('{"ok"')[0] for z in (a, b))
        if x != y or bool(a.returncode) != bool(b.returncode): return seed, "WRONG"
        return seed, "stopped" if a.returncode else "ok"
if os.environ.get("SHOW"): print(prog(A)); sys.exit()
tot = {}
with cf.ThreadPoolExecutor(4) as ex:
    for s, x in ex.map(one, range(A, B)):
        k = x.split(" ")[0]; tot[k] = tot.get(k, 0) + 1
        if k not in ("ok", "stopped", "slow", "full") and tot[k] < 9: print(s, x, flush=True)
print(tot)
