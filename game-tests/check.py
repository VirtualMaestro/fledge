#!/usr/bin/env python3
"""Checks programs that take a number of frames: the same output from the interpreter, `run` and a release build, no
report of ASan and UBSan, and the peak memory of the release build at 100 000, 400 000 and 1 600 000 frames.

Usage: python3 check.py FLEDGE [FILE.fdg ..]   (all *.fdg next to this file when none is given; Linux and macOS)"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SMALL, FRAMES = "20000", ["100000", "400000", "1600000"]
UNIT = 1024 * 1024 if sys.platform == "darwin" else 1024


def run(*cmd):
    """exit code, output and errors of one process"""
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def peak(app, n):
    """the same with the peak in MB, through peak.c: measured from here nothing would show less than Python itself"""
    file = f"{app}.{n}.peak"
    p = subprocess.run([os.path.join(os.path.dirname(app), "peak"), app, n], capture_output=True, text=True, env=dict(os.environ, PEAK=file))
    return p.returncode, p.stdout, p.stderr, int(open(file).read()) / UNIT


def main():
    fledge = os.path.abspath(sys.argv[1])
    files = sys.argv[2:] or sorted(os.path.join(HERE, f) for f in os.listdir(HERE) if f.endswith(".fdg"))
    bad = False
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(os.cpu_count()) as pool:
        subprocess.run(["cc", "-O1", os.path.join(HERE, "peak.c"), "-o", os.path.join(d, "peak")], check=True)

        def build(f):
            app = os.path.join(d, os.path.basename(f)[:-4])
            r = run(fledge, "build", "--release", "--emit-c", app + ".c", f, "-o", app)
            if r[0]:
                return f, None, r[1] + r[2]
            a = run("clang", "-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-fwrapv", "-w", app + ".c", "-o", app + ".asan", "-lm", "-lpthread", "-ldl")
            return f, app, a[2] if a[0] else ""

        for f, app, error in list(pool.map(build, files)):
            name = os.path.basename(f)[:-4]
            if error:
                bad = True
                print(f"FAIL {name}: build: {error[:600]}")
                continue
            modes = {"release": [app], "run": [fledge, "run", f], "interpret": [fledge, "run", "--interpret", f], "asan": [app + ".asan"]}
            small = {m: pool.submit(run, *c, SMALL) for m, c in modes.items()}
            peaks = [pool.submit(peak, app, n) for n in FRAMES]
            want = small["release"].result()
            for m, r in small.items():
                r = r.result()
                if r[0] or r[1] != want[1]:
                    bad = True
                    print(f"FAIL {name}: {m}: exit {r[0]}, {r[1][:200]!r}, release gives {want[1][:200]!r}: {r[2][:1500]}")
            mb = [p.result()[3] for p in peaks]
            grows = (mb[2] - mb[1]) * 1048576 / 1200000
            print(f"{'grows' if grows > 4 else 'flat ':5} {name:18} {mb[0]:7.1f} {mb[1]:7.1f} {mb[2]:7.1f} MB {grows:6.0f} bytes a frame | " + peaks[2].result()[1].strip().replace("\n", " | ")[:150])
    sys.exit(bad)


main()
