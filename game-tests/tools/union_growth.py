#!/usr/bin/env python3
"""union_growth.py UNION FROM TO GENERATOR FLEDGE..: a compiler with several memory changes in it must not need more memory for a
program than one that has only some of them. Takes the programs of a generator (SHOW=1) with ROUNDS rounds (default 40000) in the first loop of main, builds each as a
release with all compilers and compares the peaks. Prints seeds where UNION needs 1.5 times the least one and 3 MB more. J jobs."""
import concurrent.futures as cf, os, re, resource, subprocess, sys, tempfile
if len(sys.argv) < 6: sys.exit(__doc__)
H = os.path.dirname(os.path.abspath(__file__)); U, A, B, G = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
N = os.environ.get("ROUNDS", "40000")
CS = [U]+[os.path.abspath(c) for c in sys.argv[5:]]
E = {k: v for k, v in os.environ.items() if not k.endswith("_BASE_URL")}
PEAK = "import resource,subprocess,sys\nr=subprocess.run(sys.argv[1:],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=40)\nprint(r.returncode,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)"
def cmd(c, t=90, **e):
    try: return subprocess.run(c, capture_output=True, text=True, timeout=t, env={**E, **e})
    except subprocess.TimeoutExpired: return None
def one(s):
    with tempfile.TemporaryDirectory() as d:
        p = cmd([sys.executable, f"{H}/{G}_fuzz.py", U, str(s), str(s+1)], SHOW="1")
        head, main, body = (p.stdout if p else "").partition("\nfn main() {")
        open(d+"/a.fdg", "w").write(head+main+re.sub(r"(for \w+ in 0\.\.)\d+ \{", lambda m: m[1]+N+" {", body, count=1))
        got = []
        for i, c in enumerate(CS):
            r = cmd([c, "build", "--release", d+"/a.fdg", "-o", f"{d}/a{i}"])
            if not r or r.returncode: return s, None
            r = cmd([sys.executable, "-c", PEAK, f"{d}/a{i}"])
            if not r or not r.stdout.startswith("0 "): return s, None
            got.append(int(r.stdout.split()[1])//1024)
        return s, got
n = bad = grow = 0
with cf.ThreadPoolExecutor(int(os.environ.get("J", "3"))) as ex:
    for s, got in ex.map(one, range(A, B)):
        if not got: continue
        n += 1; grow += got[0] > 30; least = min(got)
        if got[0] > least*1.5 and got[0] > least+3: bad += 1; print(s, got, flush=True)
print(f"{G}: {n} compared, {grow} over 30 MB, {bad} where the union needs more")
