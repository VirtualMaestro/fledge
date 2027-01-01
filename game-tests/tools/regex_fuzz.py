#!/usr/bin/env python3
"""Random patterns and texts: std/regex against the crate `regex` of Rust, whose rules spec/modules/regex.md names.
Usage: regex_fuzz.py FLEDGE FROM TO ORACLE [run|interpret]. Prints the cases that differ and a count.
ORACLE is the program of regex_oracle/: cargo build --release there."""
import json, os, random, re, subprocess, sys, tempfile
C, A, B = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
O = os.path.abspath(sys.argv[4])
MODE = sys.argv[5] if len(sys.argv) > 5 else "run"
CH = ["a", "b", "c", "A", "0", "1", "_", "-", " ", "\n", "é", "日", "."]


def esc(c):
    return {"\n": "\\n", ".": "\\.", "-": "\\-", "_": "_"}.get(c, c)


def atom(r, d):
    k = r.randrange(16)
    if k < 6: return esc(r.choice(CH))
    if k == 6: return "."
    if k == 7: return r.choice(["\\d", "\\w", "\\s", "\\D", "\\W", "\\S"])
    if k in (8, 9):
        items = r.sample(["a-c", "b", "0-9", "_", "\\-", "é", "日", "\\d", "\\w", "\\s", "A-Z", "\\n", "\\.", " "], r.randrange(1, 4))
        return "[" + r.choice(["", "", "^"]) + "".join(items) + "]"
    if k == 10: return r.choice(["\\b", "\\B"])
    if k == 11: return r.choice(["^", "$", "(?m:^)", "(?m:$)", "(?s:.)", "(?i:a)", "(?i:[b-c])"])
    if d > 2: return esc(r.choice(CH[:3]))
    x = alt(r, d + 1)
    return r.choice(["(%s)", "(?:%s)", "(%s)", "(?i:%s)"]) % x


def piece(r, d):
    a = atom(r, d)
    if re.match(r"^(\\[bB]|\^|\$|\(\?m:[\^$]\))$", a): return a
    k = r.randrange(12)
    q = {0: "*", 1: "+", 2: "?", 3: "{2}", 4: "{1,2}", 5: "{0,3}", 6: "{2,}"}.get(k, "")
    if q and r.random() < .3: q += "?"
    return a + q


def alt(r, d=0):
    return "|".join("".join(piece(r, d) for _ in range(r.randrange(0 if r.random() < .15 else 1, 4))) for _ in range(r.choice([1, 1, 1, 2, 3])))


def text(r):
    return "".join(r.choice(CH) for _ in range(r.randrange(0, 14)))


def lit(s): return json.dumps(s, ensure_ascii=False).replace("$", "$")


def rust(p):
    """the same pattern with ASCII classes"""
    out, i, cls = "", 0, False
    while i < len(p):
        c = p[i]
        if c == "\\":
            e = p[i + 1]; i += 2
            base = {"d": "0-9", "w": "0-9A-Za-z_", "s": "\\t\\n\\r\\x0b\\x0c "}
            if e in base: out += base[e] if cls else "[" + base[e] + "]"
            elif e.lower() in base and e.isupper(): out += "[^" + base[e.lower()] + "]"
            elif e in "bB": out += "(?-u:\\b)" if e == "b" else "(?-u:\\B)"
            else: out += c + e
            continue
        if c == "[": cls = True
        if c == "]": cls = False
        out += c; i += 1
    return out


def main():
    cases = []
    for seed in range(A, B):
        r = random.Random(seed)
        p = alt(r)
        try: re.compile(p, re.ASCII)
        except Exception: continue
        for _ in range(4): cases.append((seed, p, text(r)))
    bad = n = 0
    for i in range(0, len(cases), 400):
        part = cases[i:i + 400]
        src = "use regex\nuse json\n\nstruct M { s: int, e: int, g: [str] }\n\nstruct Case { p: str, s: str }\n\nstruct Out { m: [M], n: long, is: bool, f: int, parts: [str], r: str, again: int }\n\n" \
            "fn main() {\n\tlet all = json.read([Case], read_file(args()[0]))??[]\n\tfor c in all {\n\t\tif regex.error(c.p)!=\"\" {\n\t\t\tprint(\"E \"+regex.error(c.p))\n\t\t\tcontinue\n\t\t}\n" \
            "\t\tlet o = Out { m: [], n: regex.count(c.p, c.s), is: regex.is_match(c.p, c.s), f: -1, parts: regex.split(c.p, c.s), r: regex.replace(c.p, c.s, \"<$0>\"), again: 0 }\n" \
            "\t\tfor m in regex.find_all(c.p, c.s) { push(o.m, M { s: m.start, e: m.end, g: m.groups[1..] }) }\n\t\tif let m = regex.find(c.p, c.s) { o.f = m.start }\n\t\tfor m in regex.scan(c.p, c.s) { o.again += 1 }\n\t\tprint(json.write(o))\n\t}\n}\n"
        with tempfile.TemporaryDirectory() as d:
            open(d + "/a.fdg", "w").write(src)
            open(d + "/c.json", "w").write(json.dumps([{"p": p, "s": s} for _, p, s in part], ensure_ascii=False))
            open(d + "/r.json", "w").write(json.dumps([{"p": rust(p), "s": s} for _, p, s in part], ensure_ascii=False))
            ws = subprocess.run([O, d + "/r.json"], capture_output=True, text=True).stdout.split("\n")
            o = subprocess.run([C, "run"] + (["--interpret"] if MODE == "interpret" else []) + [d + "/a.fdg", d + "/c.json"], capture_output=True, text=True)
        lines = o.stdout.split("\n")
        if len(lines) < len(part):
            print("SHORT", len(lines), o.stdout[-300:], o.stderr[-600:], part[len(lines) - 1] if lines else "")
        for (seed, p, s), l, w in zip(part, lines, ws):
            n += 1
            w = json.loads(w)
            if "e" in w:
                if not l.startswith("E "): bad += 1; print("TAKEN", seed, lit(p), w["e"][-80:])
                continue
            if l.startswith("E "):
                bad += 1; print("REFUSED", seed, lit(p), l); continue
            try: g = json.loads(l)
            except Exception: print("LINE", seed, lit(p), lit(s), l[:200]); bad += 1; continue
            got = [[m["s"], m["e"]] + m["g"] for m in g["m"]]
            diff = []
            if got != w["m"]: diff.append(f"all {got} want {w['m']}")
            if g["n"] != len(got) or g["again"] != len(got) or g["is"] != bool(got) or g["f"] != (got[0][0] if got else -1): diff.append(f"count {g}")
            if g["r"] != w["r"]: diff.append(f"replace {lit(g['r'])} want {lit(w['r'])}")
            if g["parts"] != w["parts"]: diff.append(f"split {g['parts']} want {w['parts']}")
            if diff: bad += 1; print("DIFF", seed, lit(p), lit(s), "; ".join(diff))
    print(f"{n} cases, {bad} differ")


main()
