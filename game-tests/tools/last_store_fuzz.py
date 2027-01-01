#!/usr/bin/env python3
"""cf.py BIN LO HI [run|release|asan] : control flow after stores. SHOW=1 prints program LO"""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile, resource
C, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else "run"
NOALIAS = os.environ.get("NOALIAS")
HEAD = """struct P { hp: int, name: str }
struct U { name: str, hp: int, ps: [P] }
struct B { us: [U], g: [[P]], n: int }
struct W { us: [U], old: [U], g: [[P]], best: U?, b: B, n: int }
var gl = 0
fn mk(i: int) -> U = U { name: $"u{i}", hp: i%4, ps: [P { hp: i, name: $"p{i}" }, P { hp: i+1, name: $"q{i}" }] }
fn show(u: U) -> str {
	var s = $"{u.name}/{u.hp}["
	for p in u.ps { s += $"{p.name}:{p.hp} " }
	return s+"]"
}
fn all(w: W) -> str {
	var s = ""
	for u in w.us { s += show(u) }
	s += "| "
	for u in w.old { s += show(u) }
	if let b = w.best { s += "best "+show(b) }
	for g in w.g { s += $"g{len(g)}:{g[0].name}:{g[0].hp} " }
	for u in w.b.us { s += show(u) }
	for g in w.b.g { s += $"bg{len(g)}:{g[0].name}:{g[0].hp} " }
	return s+$" {w.n} {w.b.n}"
}
fn opt(w: W, k: int) -> U? {
	if k%2==0 { return none }
	return w.us[k%len(w.us)]
}
fn maybe(k: int) -> int? {
	if k%2==0 { return none }
	return k
}
"""
class G:
    def __init__(s, seed):
        s.r = random.Random(seed); s.k = 0; s.flags = []; s.stores = 0; s.al = []
    def id(s, p):
        s.k += 1; return f"{p}{s.k}"
    def cond(s, i):
        r = s.r
        c = [f"{i}%2=={r.randrange(2)}", f"{i}=={r.randrange(4)}", f"{i}<{r.randrange(1,4)}", f"(W.n+{i})%3=={r.randrange(3)}", f"W.n%2=={r.randrange(2)}", f"i%3=={r.randrange(3)}", f"W.us[{i}%len(W.us)].hp=={r.randrange(4)}"]
        if r.random() < .1: c = ["len(u.ps)>1", "u.hp>1"]
        x = r.choice(c)
        if s.flags and r.random() < .15: x = r.choice([f"{s.flags[-1]}", f"!{s.flags[-1]}", f"!{s.flags[-1]}&&{x}", f"{s.flags[-1]}||{x}"])
        return x
    def store(s, i):
        r = s.r; s.stores += 1
        if s.plain: return r.choice([f"W.us[{i}%3] = u"] * 3 + ["W.us[0] = u", f"W.us[{i}%2] = u", "push(W.us, u)"])
        return r.choice([f"W.us[{i}%len(W.us)] = u"] * 5 + ["W.us[0] = u", "push(W.us, u)", f"W.g[{i}%len(W.g)] = u.ps" if False else f"W.us[{i}%2] = u",
             f"insert(W.us, {i}%2, u)", f"W.g[{i}%2] = g", f"W.us[{i}%2] = U {{ name: \"in\", hp: 1, ps: g }}"] + ([] if s.inb else ["W.best = u", "W.old = [u]"]))
    def small(s, i):
        r = s.r
        c = ["W.n += 1", "W.n += 2", f"W.us[{i}%2].hp = {i}%4", f"W.us[{i}%2].name += \"!\"", f"W.us[0].ps[0].hp += 1", "if len(W.us)>6 { pop(W.us) }"]
        if s.plain: c = ["W.n += 1", f"W.us[{i}%2].hp = {i}%4", f"W.us[{i}%2].name += \"!\""]
        if r.random() < (.03 if s.plain else .15): c = ["u.hp = 2", "W.n += u.hp", "u.ps[0].hp += 3", "push(g, P { hp: 1, name: \"n\" })", "W.n += len(g)", "u.name += \"+\""]
        if s.al and r.random() < .5: c = [f"{s.al[-1]}.hp += 7", f"{s.al[-1]}.name += \"~\"", f"W.n += {s.al[-1]}.hp"]
        return r.choice(c)
    def leave(s, loop):
        r = s.r; o = []
        if s.ret is not None: o += ["return" + (" " + s.ret() if s.ret() else "")] * (3 if loop else 1)
        if loop: o += ["break"] * 4 + ["continue"] * 2
        return r.choice(o) if o else None
    def body(s, t, d, loop, i, n):
        r = s.r; o = []
        for _ in range(n):
            p = r.random()
            if p < .12: o.append(t + s.small(i))
            elif p < .32 and (s.stores < 3):
                o.append(t + s.store(i))
                if s.flags and r.random() < .5: o.append(t + s.flags[-1] + " = " + r.choice(["true"] * 5 + ["false", "W.n%2==0"]))
                q = r.random()
                if q < .15: o += s.body(t, max(d - 1, 0), loop, i, 1)
                l = s.leave(loop)
                if l and r.random() < .6: o.append(t + l); return o
            elif p < .38 and s.flags: o.append(t + r.choice(s.flags) + " = " + r.choice(["true", "true", "false", "W.n%2==0"]))
            elif p < .48:
                l = s.leave(loop)
                if not l: continue
                q = r.random()
                if q < .5: o.append(t + f"if {s.cond(i)} {{ {l} }}")
                elif q < .55:
                    x = s.id("x"); o += [t + f"let {x} = match {i}%3 {{ {r.randrange(3)} => {l}, _ => 2 }}", t + f"W.n += {x}"]
                elif q < .8:
                    o.append(t + l); return o
                else: o += [t + f"match {i}%3 {{", t + f"\t{r.randrange(3)} => {l}", t + "\t_ => {}", t + "}"]
            elif p < .72 and d:
                q = r.random()
                if q < .75:
                    o += [t + f"if {s.cond(i)} {{"] + s.body(t + "\t", d - 1, loop, i, r.randrange(1, 4))
                    if r.random() < .4: o += [t + "} else {"] + s.body(t + "\t", d - 1, loop, i, r.randrange(1, 3))
                    o.append(t + "}")
                elif q < .9:
                    o += [t + f"match {i}%3 {{", t + f"\t{r.randrange(3)} => {{"] + s.body(t + "\t\t", d - 1, loop, i, r.randrange(1, 3)) + [t + "\t}", t + "\t_ => {"] + s.body(t + "\t\t", d - 1, loop, i, r.randrange(1, 3)) + [t + "\t}", t + "}"]
                else:
                    x = s.id("o"); o += [t + f"if let {x} = maybe({i}) {{"] + s.body(t + "\t", d - 1, loop, x, r.randrange(1, 3)) + [t + "} else {"] + s.body(t + "\t", d - 1, loop, i, r.randrange(1, 3)) + [t + "}"]
            elif d:
                fl = r.random() < .5
                if fl:
                    f = s.id("f"); o.append(t + f"var {f} = {r.choice(['false']*5+['true'])}"); s.flags.append(f)
                v = s.id("k"); q = r.random(); nb = r.randrange(1, 4)
                if q < .4: o += [t + f"for {v} in 0..{r.choice([1,2,3,4])} {{"] + s.body(t + "\t", d - 1, True, v, nb) + [t + "}"]
                elif q < .6: o += [t + f"var {v} = 0", t + f"while {v}<3{r.choice(['', '', f'&&!{s.flags[-1]}' if s.flags else ''])} {{", t + f"\t{v} += 1"] + s.body(t + "\t", d - 1, True, v, nb) + [t + "}"]
                elif q < .7: o += [t + f"var {v} = 0", t + "while true {", t + f"\t{v} += 1", t + f"\tif {v}>3 {{ break }}"] + s.body(t + "\t", d - 1, True, v, nb) + [t + "}"]
                elif q < .85 or NOALIAS: o += [t + f"for {v} in 0..len(W.us) {{"] + s.body(t + "\t", d - 1, True, v, nb) + [t + "}"]
                else:
                    a = s.id("a"); s.al.append(a)
                    o += [t + f"for {a} in {r.choice(['u.ps','u.ps','g'])} {{", t + f"\tlet {v} = {a}.hp"] + s.body(t + "\t", d - 1, True, v, nb) + [t + "}"]; s.al.pop()
                if fl:
                    if r.random() < .15: o.append(t + f"{f} = {r.choice(['false', 'W.n%2==0', 'true'])}")
                    q = r.random()
                    if q < .6: o += [t + f"if !{f} {{", t + "\t" + s.store(i)] + (s.body(t + "\t", 0, loop, i, 1) if r.random() < .3 else []) + [t + "}"]
                    elif q < .7: o += [t + f"if {f} {{", t + "\t" + s.small(i), t + "} else {", t + "\t" + s.store(i), t + "}"]
                    elif q < .8: o += [t + f"if {f} {{ {s.store(i)} }}"]
                    s.flags.pop()
                l = s.leave(loop)
                if l and r.random() < .4: o.append(t + l); return o
        return o
    def seq(s, t, d, loop, i):
        r = s.r; o = []
        for _ in range(r.choice([1, 1, 2, 2, 3])):
            q = r.random()
            if q < .35 and s.stores < 2:
                o.append(t + s.store(i))
                if s.fl and r.random() < .15: o.append(t + f"if {s.cond(i)} {{ {s.leave(loop) or 'W.n += 1'} }}")
                if s.fl and r.random() < .55: o.append(t + r.choice(s.fl) + " = true")
                if s.fl and r.random() < .1: o.append(t + f"if {s.cond(i)} {{ {r.choice(s.fl)} = {r.choice(['true', 'false'])} }}")
                if r.random() < .4 and s.leave(loop): o.append(t + s.leave(loop)); return o
            elif q < .42 and s.fl: o.append(t + r.choice(s.fl) + r.choice([" = true"] * 3 + [" = false"]))
            elif q < .55 and s.leave(loop): o.append(t + f"if {s.cond(i)} {{ {s.leave(loop)} }}")
            elif q < .57: o.append(t + s.small(i))
            elif q < .63 and s.leave(loop):
                x = s.id("x"); o += [t + f"let {x} = match {i}%3 {{ {r.randrange(3)} => {s.leave(loop)}, _ => 2 }}", t + f"W.n += {x}"]
            elif q < .73 and s.fl:
                f = r.choice(s.fl); n = r.choice(["", "!"]); o.append(t + f"if {n}{f} {{")
                yes, no = (s.seq(t + "\t", max(d - 1, 0), loop, i) for _ in "ab")
                z = r.random(); lv = s.leave(loop)
                if z < .35 and lv: yes = [t + "\t" + lv]
                elif z < .5 and lv: no = [t + "\t" + lv]
                elif z < .6: yes.append(t + "\t" + f + " = " + r.choice(["true", "false"]))
                o += yes + ([t + "} else {"] + no if r.random() < .6 else []) + [t + "}"]
            elif q < .76 and s.fl and len(s.fl) > 1: o.append(t + s.fl[0] + " = " + r.choice(["true", "true", s.fl[1], "!" + s.fl[1]]))
            elif q < .8 and d:
                o += [t + f"if {s.cond(i)} {{"] + s.seq(t + "\t", d - 1, loop, i)
                if r.random() < .3: o += [t + "} else {"] + s.seq(t + "\t", d - 1, loop, i)
                o.append(t + "}")
            elif q < .85 and d:
                o += [t + f"match {i}%3 {{", t + f"\t{r.randrange(3)} => {{"] + s.seq(t + "\t\t", d - 1, loop, i) + [t + "\t}", t + "\t_ => {"] + s.seq(t + "\t\t", d - 1, loop, i) + [t + "\t}", t + "}"]
            elif d: o += s.loop(t, d, loop, i)
        if s.leave(loop) and r.random() < .4: o.append(t + s.leave(loop))
        return o
    def loop(s, t, d, loop, i):
        r = s.r; o = []; f = None; v = s.id("k")
        if r.random() < .6: f = s.id("f"); o.append(t + f"var {f} = false"); s.fl.append(f)
        q = r.random()
        if q < .6: o += [t + f"for {v} in 0..{r.choice([1,2,3,4])} {{"] + s.seq(t + "\t", d - 1, True, v) + [t + "}"]
        elif q < .8 or NOALIAS: o += [t + f"var {v} = 0", t + f"while {v}<3 {{", t + f"\t{v} += 1"] + s.seq(t + "\t", d - 1, True, v) + [t + "}"]
        else:
            a = s.id("a"); s.al.append(a)
            o += [t + f"for {a} in u.ps {{", t + f"\tlet {v} = {a}.hp"] + s.seq(t + "\t", d - 1, True, v) + [t + "}"]; s.al.pop()
        if f:
            z = r.random()
            if r.random() < .08: o.append(t + f + r.choice([" = false", " = true", " = W.n%2==0"]))
            if z < .15 and s.leave(loop): o.append(t + f"if {f} {{ {s.leave(loop)} }}")
            elif z < .3: o += [t + f"if {f} {{"] + s.seq(t + "\t", max(d - 2, 0), loop, i) + [t + "} else {", t + "\t" + s.store(i), t + "}"]
            elif z < .4: o += [t + f"if !{f} {{", t + "\t" + s.store(i), t + "} else {"] + s.seq(t + "\t", max(d - 2, 0), loop, i) + [t + "}"]
            elif z < .8:
                o += [t + f"if !{f} {{", t + "\t" + s.store(i)] + ([t + "\t" + s.leave(loop)] if s.leave(loop) and r.random() < .3 else []) + [t + "}"]
            s.fl.pop()
        return o
    def unit(s):
        while s.r.random() < .8:
            s.stores = 0; s.flags = []; s.fl = []; s.al = []; s.plain = True
            b = s.seq("\t", 3, False, "i") if s.r.random() < .5 else s.loop("\t", 4, False, "i")
            if s.r.random() < .3: b += s.seq("\t", 2, False, "i")
            if s.stores and s.stores < 5 and len(b) < 45: return b
        return s.unit0()
    def unit0(s):
        """a body with one new value, tries until it stores it"""
        while True:
            s.stores = 0; s.flags = []; s.al = []; s.plain = s.r.random() < .7
            b = s.body("\t", s.r.choice([2, 3, 3, 4]), False, "i", s.r.randrange(1, 4))
            if s.stores and s.stores < 4 and len(b) < 40: return b
    def prog(s):
        r = s.r; o = [HEAD]; ms = []
        for k in range(10):
            m = []; ms.append(m)
            kind = r.choice(["loop", "fn", "fn", "make"]); g = r.choice(["[P { hp: i, name: \"g\" }]", "[P { hp: i, name: $\"g{i}\" }, P { hp: 3, name: \"h\" }]"])
            s.inb = kind == "make"; s.ret = None
            if kind == "loop":
                b = s.unit(); m += ["\t\tif i>=0 {", f"\t\t\tlet u = mk(i+{k})", f"\t\t\tlet g = {g}"] + ["\t\t" + x.replace("W.", "w.") for x in b] + ["\t\t}"]
            elif kind == "fn":
                t = r.choice(["", "int", "long", "bool"])
                s.ret = {"": lambda: "", "int": lambda: r.choice(["i", "3", "W.n", "len(W.us)", "u.hp" if r.random() < .2 else "7"]), "long": lambda: r.choice(["i", "long(i)*3000000000", "W.n"]), "bool": lambda: r.choice(["true", "false", "W.n%2==0"])}[t]
                own = r.random() < .3
                b = s.unit()
                b = [x.replace("W.", "w.") for x in b]
                last = ["\treturn " + s.ret().replace("W.", "w.")] if t else []
                if b[-1].startswith("\treturn"): last = []
                o.append(f"fn f{k}(w: W, {'j: int' if own else 'u: U'}, i: int, g: [P])" + (f" -> {t}" if t else "") + " {\n" + ("\tlet u = mk(j)\n" if own else "") + "\n".join(b + last) + "\n}\n")
                a = f"w, {f'i+{k}' if own else r.choice([f'mk(i+{k})', f'mk(i+{k})', 'v'])}, {r.choice(['i', 'i%5', 'w.n%3'])}, {r.choice([g, 'h'] if r.random() < .3 else [g])}"
                c = f"f{k}({a})"; q = s.id("q")
                if "v," in a: m.append(f"\t\tlet v = mk(i+{k})") if "let v" not in "\n".join(m) else None
                if ", h)" in c: m.append("\t\tlet h = [P { hp: i, name: \"h\" }]") if "let h" not in "\n".join(m) else None
                m.append("\t\t" + {"": c, "int": r.choice([f"n += {c}", f"n = {c}", f"let {q} = {c}\n\t\tw.n += {q}", f"n -= {c}", f"n ^= {c}", f"w.n += {c}"]), "long": r.choice([f"l += {c}", f"l = {c}", f"let {q} = {c}\n\t\tl ^= {q}"]), "bool": r.choice([f"let {q} = {c}\n\t\tif {q} {{ n += 3 }}", f"b = {c}", f"if {c} {{ n += 5 }}"])}[t])
            else:
                s.ret = lambda: "W"
                b = s.unit()
                b = [x.replace("W.", "w.").replace("return W", "return w") for x in b]
                if not b[-1].startswith("\treturn"): b.append("\treturn w")
                o.append(f"fn f{k}(i: int) -> B {{\n\tlet w = B {{ us: [mk(1), mk(2), mk(3)], g: [[P {{ hp: 0, name: \"z\" }}], [P {{ hp: 0, name: \"y\" }}]], n: i }}\n\tlet u = mk(i+{k})\n\tlet g = {g}\n" + "\n".join(b) + "\n}\n")
                m.append(f"\t\tw.b = f{k}(i)")
            m.append("\t\t" + r.choice(["w.us[i%len(w.us)].name += \"!\"", "w.us[0].ps[0].hp += 1", "w.b.us[0].name += \"?\"", "w.us[i%2].hp = i%4", "w.g[0][0].hp += 1", "w.b.us[1].ps[0].name += \".\"\n\t\tw.b.g[0][0].hp += 2"]))
        o.append("fn main() {\n\tlet w = W { us: [mk(1), mk(2), mk(3)], old: [mk(50)], best: none, g: [[P { hp: 1, name: \"a\" }], [P { hp: 2, name: \"b\" }]], b: B { us: [mk(5), mk(6), mk(7)], g: [[P { hp: 1, name: \"a\" }]], n: 0 }, n: 0 }\n\tvar n = 0\n\tvar l: long = 0\n\tvar b = false\n" + "\n".join("\tfor i in 0..8 {\n" + "\n".join(x)
                 + "\n\t\twhile len(w.us)>6 { pop(w.us) }\n\t\tw.us[1].name += \"1\"\n\t\tw.us[0].ps[0].hp += 1\n\t\tprint(all(w), n, l, b)\n\t\tw.n = (w.n+n%100)%10007\n\t\tn = n%1000\n\t}" for x in ms) + "\n}\n")
        return "\n".join(o)
LIM = None if MODE == 'asan' else lambda: resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
ASE = dict(os.environ, ASAN_OPTIONS="detect_leaks=0")
def one(seed):
    src = G(seed).prog()
    with tempfile.TemporaryDirectory(dir="/tmp/claude-0/s/906597951745/scratchpad/rvp/out") as d:
        f = d + "/a.fdg"; open(f, "w").write(src)
        try:
            a = subprocess.run([C, "run", "--interpret", f], capture_output=True, text=True, timeout=10, preexec_fn=LIM)
            if '"code":"FDG0' in a.stdout: return seed, "nottaken " + a.stdout[:400]
            if MODE == "run": b = subprocess.run([C, "run", f], capture_output=True, text=True, timeout=20, preexec_fn=LIM)
            else:
                x = subprocess.run([C, "build", "--release", f, "-o", d + "/a"] + (["--emit-c", d + "/a.c"] if MODE == "asan" else []), capture_output=True, text=True)
                if x.returncode: return seed, "BUILD " + x.stdout[:300]
                if MODE == "asan":
                    x = subprocess.run(["clang", "-fsanitize=address", "-DTN_ASAN", "-w", "-O1", d + "/a.c", "-o", d + "/a", "-lm", "-lpthread"], capture_output=True, text=True)
                    if x.returncode: return seed, "CLANG " + x.stderr[:300]
                b = subprocess.run([d + "/a"], capture_output=True, text=True, timeout=60, env=ASE)
        except subprocess.TimeoutExpired: return seed, "slow"
        if a.stdout != b.stdout or a.returncode != b.returncode:
            n = next((i for i, (x, y) in enumerate(zip(a.stdout.split("\n"), b.stdout.split("\n"))) if x != y), -1)
            return seed, f"WRONG line {n} rc {a.returncode} {b.returncode} {(b.stderr or '')[:200]}"
        return seed, "ok" if a.returncode == 0 else "stopped"
if os.environ.get("SHOW"): print(G(A).prog()); sys.exit()
res = {}; lim = int(os.environ.get("MANY", "6"))
with cf.ThreadPoolExecutor(3) as ex:
    for s, x in ex.map(one, range(A, B)):
        k = x.split(" ")[0]; res[k] = res.get(k, 0) + 1
        if k not in ("ok", "stopped", "slow") and res[k] <= lim: print(s, x, flush=True)
print(res)
