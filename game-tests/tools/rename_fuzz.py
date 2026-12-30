#!/usr/bin/env python3
"""rename_fuzz.py COMPILER SEED COUNT FILE...: takes a program (one file, or all .fdg files of a folder), renames one thing with
`fledge rename --write`, to a new name or to one that the program or the language uses already. What rename writes must check, and
print the same as before (words that are the old or the new name count as equal). A refusal is fine for a used name only."""
import os, random, re, shutil, subprocess, sys, tempfile, collections, glob
C, seed, count, files = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
WORDS = 'len push str sort keys sum map filter any count print min max abs int f64 bool vec3 x y i n xs array join lock wait Some none str sin values'.split()


def run(args, d):
    try:
        p = subprocess.run([C, *args], cwd=d, capture_output=True, text=True, errors='replace', timeout=60, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return 'slow', ''


def behave(main, d):
    r = run(['run', '--interpret', main], d), run(['test', main], d)
    return r


def names(text):
    out = re.findall(r'^(?:@\w+(?:\([^)]*\))? )*(?:value )?(?:fn|struct|enum|interface|const|let|var) (?:\([^)]*\) ?)?([A-Za-z_]\w*)', text, re.M)
    # fields and variants with their type in front
    for m in re.finditer(r'^(?:@\w+ )*(?:value )?(struct|enum) (\w+)[^{\n]*\{(.*?)^\}', text, re.M | re.S):
        for line in m[3].split('\n'):
            f = re.match(r'\s*(?:@\w+(?:\([^)]*\))? )*(\w+)', line)
            if f: out.append(m[2] + '.' + f[1])
    return [n for n in out if n != 'main']


def main():
    stat, bad = collections.Counter(), 0
    for s in range(seed, seed + count):
        r = random.Random(s)
        f = r.choice(files)
        with tempfile.TemporaryDirectory() as d:
            if os.path.isdir(f):
                shutil.copytree(f, d, dirs_exist_ok=True); main_ = 'main.fdg'
            else:
                main_ = os.path.basename(f); shutil.copy(f, d)
            text = '\n'.join(open(p, errors='replace').read() for p in glob.glob(d + '/**/*.fdg', recursive=True))
            all_ = names(text)
            if not all_: stat['no names'] += 1; continue
            old = r.choice(all_)
            last = old.split('.')[-1]
            fresh = r.random() < .3
            if fresh: new = 'Zq9' if last[0].isupper() else 'zq9'
            else: new = r.choice([w for w in re.findall(r'\b[A-Za-z_]\w*\b', text) if w != last] + WORDS)
            before = behave(main_, d)
            if before[0][0] == 'slow' or 'unused' in before[0][1] or before[1][0] == 'slow': stat['slow'] += 1; continue
            if before != behave(main_, d): stat['changes by itself'] += 1; continue
            a = run(['rename', old, new, '.', '--write'], d)
            if a[0] != 0:
                stat['refused' + (' fresh' if fresh else '')] += 1
                if fresh: print(s, os.path.basename(f), old, new, 'REFUSED', a[1][:300].replace('\n', ' '), flush=True)
                if '"code"' not in a[1]: bad += 1; print(s, f, old, new, 'NO JSON', a[1][:300], flush=True)
                continue
            after = behave(main_, d)
            def plain(x):
                return [(c, re.sub(r'\b(?:%s|%s)\b' % (re.escape(last), re.escape(new)), '#', re.sub(r'"at":"[^"]*"', '', t))) for c, t in x]
            if plain(before) == plain(after): stat['same'] += 1; continue
            bad += 1
            i = 0 if plain(before)[0] != plain(after)[0] else 1
            x, y = plain(before)[i][1], plain(after)[i][1]
            at = next((k for k in range(min(len(x), len(y))) if x[k] != y[k]), min(len(x), len(y)))
            print(s, os.path.basename(f), old, new, 'DIFFERS', repr(x[max(0, at-60):at+120]), '||', repr(y[max(0, at-60):at+200]), flush=True)
    print(dict(stat), bad, 'bad')


main()
