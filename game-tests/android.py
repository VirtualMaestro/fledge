#!/usr/bin/env python3
"""Runs the programs of tests/semantics on an Android phone and compares what they print with their .out files: the same
bits are wanted on every system. Then the game programs next to this file, against `fledge run` on this computer.

Usage: python3 android.py [FLEDGE] [--serial ID] [--api N] [--threads 1,8] [--frames 20000] [--only NAME]

Needs macOS or Linux (Fledge builds for phones only there), the Android NDK (ANDROID_NDK_HOME, or the one that Android
Studio installed), and one phone or emulator that `adb devices` shows as "device" (on the phone: developer options, USB
debugging). Everything goes to one new folder below /data/local/tmp of the phone, which is removed at the end; nothing is installed.
Without the argument FLEDGE it takes ../target/release/fledge, or the `fledge` of the PATH."""
import argparse, difflib, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SEMANTICS = os.path.join(ROOT, "tests", "semantics")
LIMIT = 300  # seconds for one program

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("fledge", nargs="?")
a.add_argument("--serial", help="which device, when adb sees several")
a.add_argument("--api", default="", help="Android API level to build for (default: that of Fledge)")
a.add_argument("--threads", default="1,8")
a.add_argument("--frames", default="20000")
a.add_argument("--only", default="", help="only programs with this in their name")
a = a.parse_args()


def text(b):
    return b.decode("utf-8", "replace").replace("\r\n", "\n")


def adb(*args, check=True):
    p = subprocess.run(["adb", *(["-s", a.serial] if a.serial else []), *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMIT)
    if check and p.returncode:
        sys.exit(f"adb {' '.join(args)}: {text(p.stdout)}")
    return text(p.stdout)


def on_phone(app, threads, *args):
    """what the program prints there, errors too, and its exit code (None: adb gave none, so the connection broke)"""
    line = f"cd {folder} && FLEDGE_THREADS={threads} ./{app} {' '.join(args)} 2>&1; c=$?; echo; echo EXIT:$c"
    try:
        out = adb("shell", line, check=False)
    except subprocess.TimeoutExpired:
        return f"no end after {LIMIT} s\n", None
    m = re.search(r"\nEXIT:(\d+)\s*$", out)
    return (out[:m.start()], int(m[1])) if m else (out, None)


def case_line(case, out):
    """as tests/semantics.sh writes one case of errors.fdg: what it printed, or the code and line of its error"""
    first = out.split("\n")[0]
    return f"{case}: " + re.sub(r'.*"code":"(FDG[0-9]+)".*"(at|line)":"?([0-9]+).*', r"\1 line \3", first)


def fledge_of(given):
    for f in [given] if given else [os.path.join(ROOT, "target", "release", "fledge"), shutil.which("fledge")]:
        if f and os.path.exists(f):
            return os.path.abspath(f)
    sys.exit("no fledge found: give its path as the first argument")


for name in ["ANTHROPIC_BASE_URL", "OPENAI_BASE_URL"]:
    os.environ.pop(name, None)
fledge = fledge_of(a.fledge)
if not shutil.which("adb"):
    sys.exit("no adb in the PATH: it is in platform-tools of the Android SDK")
state = adb("get-state", check=False).strip()
if state != "device":
    sys.exit(f"no phone is ready: `adb get-state` says {state!r}. With several, choose one of `adb devices` with --serial")
prop = lambda n: adb("shell", f"getprop {n}").strip()
abi = prop("ro.product.cpu.abi")
arch = {"arm64-v8a": "aarch64", "x86_64": "x86_64"}.get(abi)
if not arch:
    sys.exit(f"the phone is {abi}; Fledge builds for arm64-v8a and x86_64")
target = f"{arch}-linux-android{a.api}"
version = subprocess.run([fledge, "--version"], capture_output=True, text=True).stdout.strip()
print(f"{prop('ro.product.manufacturer')} {prop('ro.product.model')}, Android {prop('ro.build.version.release')} (API {prop('ro.build.version.sdk')}), {abi}")
print(f"{version or fledge}, --target {target}\n", flush=True)

semantics = sorted(f[:-4] for f in os.listdir(SEMANTICS) if f.endswith(".fdg") and a.only in f)
games = sorted(f[:-4] for f in os.listdir(HERE) if f.endswith(".fdg") and a.only in f)
tmp = tempfile.mkdtemp()
folder = adb("shell", "mktemp -d /data/local/tmp/fledge-XXXXXX").strip()
if not re.fullmatch(r"/data/local/tmp/fledge-\w+", folder):
    sys.exit(f"mktemp on the phone: {folder}")
bad = []


def build(job):
    file, name, release = job
    app = os.path.join(tmp, name)
    p = subprocess.run([fledge, "build", *(["--release"] if release else []), "--target", target, file, "-o", app], capture_output=True, text=True)
    return name, "" if p.returncode == 0 else (p.stdout + p.stderr)[:1500]


def compare(what, want, got, code, codes=(0,)):
    if got == want and code in codes:
        print(f"ok    {what}", flush=True)
        return
    bad.append(what)
    print(f"WRONG {what}, exit {code} (- wanted, + from the phone)")
    d = [x for x in difflib.unified_diff(want.split("\n"), got.split("\n"), lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))]
    print("\n".join("      " + x[:300] for x in d[:12]) + (f"\n      and {len(d)-12} more lines" if len(d) > 12 else ""), flush=True)


try:
    jobs = [(os.path.join(SEMANTICS, n + ".fdg"), f"s_{n}", True) for n in semantics] + [(os.path.join(HERE, n + ".fdg"), f"g_{n}", True) for n in games]
    built = dict(ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)).map(build, jobs))
    for name, error in built.items():
        if "no Android NDK found" in error:
            sys.exit(error)
        if error:
            bad.append(f"build {name}")
            print(f"WRONG build {name}: {error}")
        else:
            adb("push", os.path.join(tmp, name), f"{folder}/{name}")
    adb("shell", f"chmod 755 {folder}/*")
    for n in semantics:
        if built[f"s_{n}"]:
            continue
        with open(os.path.join(SEMANTICS, n + ".out"), encoding="utf-8", newline="") as f:
            want = f.read().replace("\r\n", "\n")
        for threads in a.threads.split(","):
            if n == "errors":
                with open(os.path.join(SEMANTICS, "errors.cases"), encoding="utf-8") as f:
                    runs = [(c, *on_phone("s_errors", threads, c)) for c in f.read().split()]
                got, code = "".join(case_line(c, out) + "\n" for c, out, _ in runs), None if any(x[2] is None for x in runs) else 0
            else:
                got, code = on_phone(f"s_{n}", threads)
            compare(f"{n}, {threads} threads", want, got, code)
    for n in games:
        if built[f"g_{n}"]:
            continue
        p = subprocess.run([fledge, "run", os.path.join(HERE, n + ".fdg"), a.frames], capture_output=True, text=True)
        if p.returncode:
            sys.exit(f"{n} on this computer: {p.stdout}{p.stderr}")
        got, code = on_phone(f"g_{n}", 8, a.frames)
        compare(f"{n}, {a.frames} frames", p.stdout, got, code)
finally:
    adb("shell", f"rm -rf {folder}", check=False)
    shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{len(bad)} wrong: {', '.join(bad)}" if bad else "\nall the same as on this computer and in the .out files")
sys.exit(bool(bad))
