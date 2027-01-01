#!/usr/bin/env python3
"""pool_fuzz.py COMPILER FROM TO [run|release|asan]: new values that are stored in an inner loop and then left with `break` or
`return`, in the loop itself and in functions with `return`s in their loops that give nothing, a number or a bool. The value may also
be used after that, stored twice, or stored in the next round. The output must be that of --interpret. SHOW=1 prints program FROM."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
MODE = sys.argv[4] if len(sys.argv) > 4 else "run"
HEAD = """struct U { id: int, name: str, tags: [int], hp: int }

struct W { us: [U], old: [U], best: U?, g: [[int]], m: {int: U}, log: str, n: int }

fn mk(i: int) -> U = U { id: i, name: $"unit {i}", tags: [i, i*3], hp: i%4 }

fn show(u: U) -> str = $"{u.id}/{u.name}/{len(u.tags)}:{u.tags[0]}/{u.hp}"

fn all(w: W) -> str {
	var s = ""
	for u in w.us { s += show(u)+" " }
	s += "| "
	for u in w.old { s += show(u)+" " }
	if let b = w.best { s += "best "+show(b) }
	for g in w.g { s += $"g{len(g)}:{g[0]} " }
	for k in 0..8 { if has(w.m, k) { s += $"m{k}="+show(w.m[k])+" " } }
	return s+$" {w.n}"
}
"""


class G:
    def __init__(s, seed):
        s.r = random.Random(seed); s.k = 0; s.flags = []; s.clean = s.r.random() < .5

    def store(s, u, g, i):
        r = s.r
        if s.clean: return r.choice([f"w.us[{i}%len(w.us)] = u"] * 3 + ["push(w.us, u)", f"w.us[{i}%len(w.us)] = U {{ id: 7, name: \"in\", tags: {g}, hp: 1 }}", f"w.g[{i}%2] = g"])
        return r.choice([f"w.us[{i}%len(w.us)] = {u}"] * 4 + [f"push(w.us, {u})"] * 2 + [f"w.old = [{u}]", f"w.best = {u}", f"w.m[{i}%8] = {u}", f"w.old[0] = {u}",
                         f"w.g[{i}%2] = {g}", f"w.g[{i}%2] = {g}", f"push(w.g, {g})", f"w.us[{i}%len(w.us)] = U {{ id: 7, name: \"in\", tags: {g}, hp: 1 }}", f"insert(w.us, 0, {u})"])

    def cond(s, i):
        return s.r.choice([f"w.us[{i}%len(w.us)].hp=={s.r.randrange(4)}", f"w.us[{i}%len(w.us)].hp=={s.r.randrange(4)}", f"{i}%3=={s.r.randrange(3)}", f"(w.n+{i})%4=={s.r.randrange(4)}", "len(w.us)>6", f"u.id%5=={s.r.randrange(5)}"])

    def use(s, u, g, i):
        if s.clean: return s.r.choice(["w.n += 1", f"w.us[{i}%len(w.us)].hp = {i}%4", "if len(w.us)>8 { pop(w.us) }", "w.us[0].name += \"!\"", f"u.hp = {i}%4"])
        return s.r.choice([f"w.n += {u}.id%7", f"w.n += len({g})", f"{u}.hp = {i}%4", f"{u}.name += \"+\"", f"push({g}, {i})", f"w.us[0].name += \"!\"", f"w.us[{i}%len(w.us)].hp = {i}%4", "w.n += 1",
                            f"if len(w.us)>8 {{ pop(w.us) }}", f"if len(w.old)>4 {{ remove(w.old, 0) }}", f"w.log = {u}.name", f"w.old[0].tags = [{i}, 2]", f"w.us[1].tags = copy({g})"])

    def leave(s, loop, ret):
        r = s.r; o = []
        if ret is not None: o += ["return" + (" " + ret() if ret() else "")] * 4
        if loop: o += ["break"] * 3 + ["continue"]
        return r.choice(o) if o else "w.n += 2"

    def body(s, ind, d, loop, ret, i, n=None):
        r = s.r; out = []
        for _ in range(n or r.randrange(1, 4)):
            p = r.random()
            if p < .25: out.append(ind + s.use("u", "g", i))
            elif p < .5:
                out.append(ind + s.store("u", "g", i))
                if r.random() < .2: out.append(ind + s.use("u", "g", i))
                if s.flags and r.random() < .7: out.append(ind + s.flags[-1] + r.choice([" = true"] * 4 + [" = i%2==0"]))
                if s.flags and r.random() < .15: out.append(ind + s.flags[-1] + " = false")
                if r.random() < .75 and (loop or ret): out.append(ind + s.leave(loop, ret)); return out
            elif p < .7 and d:
                out += [ind + f"if {s.cond(i)} {{"] + s.body(ind + "\t", d - 1, loop, ret, i)
                if r.random() < .3: out += [ind + "} else {"] + s.body(ind + "\t", d - 1, loop, ret, i)
                out.append(ind + "}")
            elif d:
                s.k += 1; v = f"i{s.k}"
                w = r.randrange(3); fl = r.random() < .4
                if fl: out.append(ind + f"var d{v} = false"); s.flags.append("d" + v)
                if w == 0: out += [ind + f"for {v} in 0..{r.choice(['2', '3', 'len(w.us)'])} {{"] + s.body(ind + "\t", d - 1, True, ret, v) + [ind + "}"]
                elif w == 1: out += [ind + f"for x{s.k} in copy(w.us) {{", ind + f"\tlet {v} = x{s.k}.id%9+9"] + s.body(ind + "\t", d - 1, True, ret, v) + [ind + "}"]
                else: out += [ind + f"var {v} = 0", ind + f"while {v}<3 {{", ind + f"\t{v} += 1"] + s.body(ind + "\t", d - 1, True, ret, v) + [ind + "}"]
                if fl:
                    x = s.flags.pop()
                    if r.random() < .25: out.append(ind + r.choice([f"{x} = false", f"{x} = i%2==0", f"if i%3==0 {{ {x} = false }}"]))
                    out += [ind + f"if !{x} {{", ind + "\t" + s.store("u", "g", i), ind + "}"]
        return out

    def prog(s):
        r = s.r; o = [HEAD]; fs = []
        for k in range(r.randrange(1, 4)):
            t = r.choice(["", "int", "bool", "int"])
            ret = {"": lambda: "", "int": lambda: r.choice(["i", "u.id%5", "len(w.us)", "3"]), "bool": lambda: r.choice(["true", "false", "len(g)>2"])}[t]
            s.k += 1; v = f"j{s.k}"
            b = s.body("\t", 1, False, None, "i", 1) if r.random() < .4 else []
            b += [f"\tfor {v} in 0..{r.choice(['3', 'len(w.us)'])} {{"] + s.body("\t\t", 2, True, ret, v, r.randrange(1, 3)) + ["\t}"]
            b += s.body("\t", 2, False, ret, "i")
            if t and not b[-1].strip().startswith("return"): b.append("\treturn " + ret())
            b = [x for x in b]
            o.append(f"fn f{k}(w: W, u: U, g: [int], i: int)" + (f" -> {t}" if t else "") + " {\n" + "\n".join(b) + "\n}\n"); fs.append(t)
        m = []
        for _ in range(r.randrange(2, 5)):
            s.k += 1; q = s.k; p = r.random()
            k = r.randrange(len(fs)); t = fs[k]
            a = r.choice([f"w, mk(i), [i, {q}], i", f"w, U {{ id: i, name: $\"own {{i}}\", tags: [i], hp: {q % 4} }}, [i], i", "w, mk(i), [i, 1], i"] + ([] if s.clean else ["w, u, g, i", "w, u, [i, 1], i", "w, mk(i), g, i"]))
            if p < .6:
                m.append("\t\t" + {"": f"f{k}({a})", "int": r.choice([f"w.n += f{k}({a})", f"let r{q} = f{k}({a})\n\t\tw.n += r{q}", f"n = f{k}({a})"]), "bool": r.choice([f"let r{q} = f{k}({a})\n\t\tif r{q} {{ w.n += 3 }}", f"if f{k}({a}) {{ w.n += 5 }}"])}[t])
            elif p < .9:
                m += [f"\t\tfor k{q} in 0..{r.choice(['3', 'len(w.us)'])} {{"] + s.body("\t\t\t", 2, True, None, f"k{q}") + ["\t\t}"]
            else: m.append("\t\t" + s.use("u", "g", "i"))
        o.append("fn main() {\n\tlet w = W { us: map(range(0, 5), i => mk(i)), old: [mk(50)], best: none, g: [[1], [2, 3]], m: {}, log: \"\", n: 0 }\n\tvar n = 0\n\tfor i in 0..60 {\n\t\tlet u = mk(i+100)\n\t\tlet g = [i, i+1]\n" + "\n".join(m)
                 + "\n\t\tif len(w.us)>12 { w.us = w.us[..6] }\n\t\tif len(w.g)>6 { w.g = w.g[4..] }\n\t\tif i%7==0 { print(all(w)) }\n\t\tw.n = (w.n+n)%10007\n\t}\n\tprint(all(w), w.log)\n}\n")
        return "\n".join(o)


LIM = None if MODE == 'asan' else lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))


def one(seed):
    src = G(seed).prog()
    with tempfile.TemporaryDirectory() as d:
        f = d + "/a.fdg"; open(f, "w").write(src)
        try:
            a = subprocess.run([C, "run", "--interpret", f], capture_output=True, text=True, timeout=10, preexec_fn=LIM)
            if '"code":"FDG0' in a.stdout: return seed, "not taken " + a.stdout[:300]
            if MODE == "run": b = subprocess.run([C, "run", f], capture_output=True, text=True, timeout=20, preexec_fn=LIM)
            else:
                e = dict(os.environ)
                x = subprocess.run([C, "build", "--release", f, "-o", d + "/a"] + (["--emit-c", d + "/a.c"] if MODE == "asan" else []), capture_output=True, text=True, env=e)
                if x.returncode: return seed, "BUILD " + x.stdout[:300]
                if MODE == "asan":
                    x = subprocess.run(["clang", "-fsanitize=address", "-DTN_ASAN", "-w", "-O1", d + "/a.c", "-o", d + "/a", "-lm", "-lpthread"], capture_output=True, text=True)
                    if x.returncode: return seed, "CLANG " + x.stderr[:300]
                b = subprocess.run([d + "/a"], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired: return seed, "slow"
        if "out of memory" in a.stdout + b.stdout + a.stderr + b.stderr: return seed, "full"
        if a.stdout.split('"ok":false')[0].split("{")[0] != b.stdout.split('"ok":false')[0].split("{")[0] or a.returncode != b.returncode: return seed, "WRONG"
        return seed, "ok" if a.returncode == 0 else "stopped"


if os.environ.get("SHOW"): print(G(A).prog()); sys.exit()
res = {}
with cf.ThreadPoolExecutor(3) as ex:
    for s, x in ex.map(one, range(A, B)):
        k = x.split(" ")[0]; res[k] = res.get(k, 0) + 1
        if k not in ("ok", "stopped", "slow", "full") and res[k] < 5: print(s, x)
print(res)
