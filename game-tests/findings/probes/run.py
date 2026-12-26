"""Statements of the spec as small programs in three modes. A case: `### name | expected`, then the lines of main; lines before
`---` stand outside of main. Expected: the output with blanks for line ends, FDGnnnn, or ? (only the modes are compared).
Usage: python3 run.py FLEDGE FILE.txt .."""
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
F = os.path.abspath(sys.argv[1]); L = []
for p in sys.argv[2:]:
    for c in re.split(r"^### ", open(p).read(), flags=re.M)[1:]:
        head, body = c.split("\n", 1); name, want = head.rsplit(" | ", 1)
        top, main = body.split("\n---\n", 1) if "\n---\n" in body else ("", body)
        L.append((name, want.strip(), body if "fn main" in body else top + "\nfn main() {\n" + "".join("\t" + l + "\n" for l in main.rstrip().split("\n")) + "}\n"))
os.chdir(tempfile.mkdtemp()); [os.makedirs(x) for x in ('d','dx','my data')]
def run(*c):
    try: r = subprocess.run(c, capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return "timeout"
    o = (r.stdout + r.stderr).decode("utf8", "backslashreplace"); m = re.search(r'"code":"(FDG[01]\d+)","message":"((?:[^"\\]|\\.)*)', o)
    if not m: o = "\n".join(l for l in o.split("\n") if not l.startswith('{"ok":true,"warnings"'))
    return m[1] + ": " + m[2] if m else " ".join(o.split())[:400] + (f" (exit {r.returncode})" if r.returncode else "")
def one(k):
    i, (n, w, src) = k; f = f"{i}.fdg"; open(f, "w").write(src)
    a = [run(F, "run", f), run(F, "run", "--interpret", f)]; b = run(F, "build", "--release", f, "-o", f"{i}x")
    a.append(run(f"./{i}x") if os.path.exists(f"{i}x") else b); return n, w, a, src
bad = 0
with ThreadPoolExecutor(4) as ex:
    for n, w, a, src in ex.map(one, enumerate(L)):
        ok = "?" if w == "?" else "ok" if (a[0].startswith(w) if w.startswith("FDG") else a[0] == w) else "BAD"
        same = len({x.split(":")[0] if x.startswith("FDG1") else x for x in a}) == 1
        if ok != "ok" or not same: print(ok, "" if same else "MODES DIFFER", n, "| want", w, "| got", a[0][:230] if same else [x[:200] for x in a])
print(len(L), "cases,", sum(w != "?" for _, w, _ in L), "with a claim")
