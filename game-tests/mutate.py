#!/usr/bin/env python3
"""Mutation testing of a part of the compiler: changes one place of a function at a time, builds the compiler, and runs the
tests of keep loops (tests/ok/keep_*, links*, replaced*, memory) as release builds under ASan and UBSan. A mutant that no
test sees is printed as MISSED: a gap in the tests, code that does nothing, or a change that only costs memory.

Usage: python3 mutate.py WORKTREE FILE FUNCTION[,FUNCTION ..] [REGEX of names] [FOLDER]
e.g.   python3 mutate.py ../../fledge-mut src/own.rs aliases
WORKTREE is a git worktree of its own (`git worktree add --detach ../fledge-mut`): its FILE is changed and put back.
FOLDER: more programs (.fdg), which must print the same as under --interpret of the compiler without a change; with it only
they run, and only mutants whose line `MISSED` is on standard input, if that is a file.
Needs `cargo install cargo-mutants` for the list, and clang. First build about 3 minutes on 4 cores, then 20 to 40 s for
each mutant. If it is stopped in the middle, remove target/release/incremental of the worktree."""
import glob, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

tree, path, names = os.path.abspath(sys.argv[1]), sys.argv[2], set(sys.argv[3].split(","))
pick = sys.argv[4] if len(sys.argv) > 4 else ""
fledge, source = tree + "/target/release/fledge", os.path.join(tree, path)
env = dict(os.environ, CARGO_INCREMENTAL="1", CARGO_PROFILE_RELEASE_OPT_LEVEL="1", ASAN_OPTIONS="detect_leaks=0")
more = sys.argv[5] if len(sys.argv) > 5 else None
want = {}
CC = ["clang", "-O0", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-fwrapv", "-w"]


def build():
    return subprocess.run(["cargo", "build", "--release", "--locked", "--bin", "fledge"], cwd=tree, env=env, capture_output=True).returncode == 0


def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=30, env=env)
    except subprocess.TimeoutExpired:
        return None


def one(f):
    """what is wrong with the program, or None"""
    app = f[:-4]
    for what, cmd in (("build", [fledge, "build", "--release", f, "-o", app, "--emit-c", app + ".c"]),
                      ("cc", CC + [app + ".c", "-o", app + ".asan", "-lm", "-pthread", "-ldl"]), ("run", [app + ".asan"])):
        r = run(*cmd)
        if r is None or r.returncode:
            why = r and re.search(r"AddressSanitizer: \S+|FDG\d+", r.stderr + r.stdout)
            return f"{os.path.basename(f)}: {what} {why[0] if why else 'timeout' if r is None else r.returncode}"
    if f in want and r.stdout != want[f]:
        return f"{os.path.basename(f)}: output"


def main():
    listed = subprocess.run(["cargo", "mutants", "--list", "--json", "--diff", "-f", path], cwd=tree, capture_output=True, text=True, check=True)
    mutants = [m for m in json.loads(listed.stdout) if m["function"] and m["function"]["function_name"] in names and re.search(pick, m["name"])]
    if more and not sys.stdin.isatty():
        missed = {re.search(r"MISSED +(.*?) \[", x)[1] for x in sys.stdin if x.startswith("MISSED")}
        mutants = [m for m in mutants if not missed or m["name"] in missed]
    text = open(source).read()
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(os.cpu_count()) as pool:
        tests = []
        for g in ("keep_*", "links*", "replaced*", "memory"):
            for f in sorted(glob.glob(f"{tree}/tests/ok/{g}.fdg")):
                if not re.search(r"^link |extern fn", open(f).read(), re.M):
                    tests.append(os.path.join(d, os.path.basename(f)))
                    subprocess.run(["python3", tree + "/tools/tests_to_main.py", f, tests[-1]], check=True)
        if more:
            if not build():
                sys.exit("the compiler does not build")
            tests = []
            for f in sorted(glob.glob(more + "/*.fdg")):
                tests.append(os.path.join(d, os.path.basename(f)))
                shutil.copy(f, tests[-1])
                want[tests[-1]] = run(fledge, "run", "--interpret", f).stdout
        if not build() or any(pool.map(one, tests)):
            sys.exit("the compiler does not build or fails the tests without a change")
        print(f"{len(mutants)} mutants, {len(tests)} tests", flush=True)
        for m in mutants:
            start = time.time()
            try:
                subprocess.run(["patch", "--no-backup-if-mismatch", source], input=m["diff"], text=True, check=True, capture_output=True)
                bad = [x for x in pool.map(one, tests) if x] if build() else None
            finally:
                open(source, "w").write(text)
            print("no build" if bad is None else "caught  " if bad else "MISSED  ", m["name"], (bad or [])[:2], f"{time.time() - start:.0f} s", flush=True)


main()
