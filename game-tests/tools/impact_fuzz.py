#!/usr/bin/env python3
"""impact_fuzz.py COMPILER SEED COUNT FILE|FOLDER...: changes one number, sign or comparison of a program and runs its tests. Every test
whose result is another one now must be in the answer of `fledge impact FILE:LINE`, asked before the change (spec/agents.md)."""
import glob, json, os, random, re, shutil, subprocess, sys, tempfile, collections
C, seed, count, files = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
SWAP = {'+': '-', '-': '+', '*': '+', '<': '>=', '>': '<=', '==': '!=', '!=': '==', '&&': '||', '||': '&&', '<=': '>', '>=': '<', 'true': 'false', 'false': 'true'}


def run(args, d):
    try:
        p = subprocess.run([C, *args], cwd=d, capture_output=True, text=True, errors='replace', timeout=60, stdin=subprocess.DEVNULL)
        return p.stdout
    except subprocess.TimeoutExpired:
        return ''


def results(d, f):
    out = run(['test', '--all', f], d)
    try: a = json.loads(out.strip().split('\n')[-1])
    except Exception: return None
    if 'tests' not in a: return None
    return {(t['name'], t.get('file', f)): json.dumps({k: v for k, v in t.items() if k not in ('ms', 'at')}, sort_keys=True) for t in a['tests']}


stat, bad = collections.Counter(), 0
for s in range(seed, seed + count):
    r = random.Random(s)
    f = r.choice(files)
    with tempfile.TemporaryDirectory() as d:
        if os.path.isdir(f): shutil.copytree(f, d, dirs_exist_ok=True)
        else: shutil.copy(f, d)
        all_ = [os.path.relpath(p, d) for p in glob.glob(d + '/**/*.fdg', recursive=True)]
        tested = [p for p in all_ if re.search('^test ', open(f'{d}/{p}').read(), re.M)]
        if not tested: stat['no tests'] += 1; continue
        t = r.choice(tested)
        before = results(d, t)
        if not before or before != results(d, t): stat['not steady'] += 1; continue
        p = t if r.random() < .5 or len(all_) == 1 else r.choice(all_)
        lines = open(f'{d}/{p}').read().split('\n')
        inside, spots = False, []
        for i, l in enumerate(lines):
            if re.match(r'test |fn main', l): inside = True
            if not inside and not l.lstrip().startswith('//'):
                code = re.sub(r'"(?:[^"\\]|\\.)*"', lambda m: ' ' * len(m[0]), l).split('//')[0]
                spots += [(i, m.start(), m[0]) for m in re.finditer(r'(?<![\w.])\d+(?![\w.])|(?<=[\w)\]] )(?:[-+*<>]|==|!=|&&|\|\||<=|>=)(?= )|(?<=[\w)\]])(?:[-+*]|==|&&|\|\|)(?=[\w(])|\btrue\b|\bfalse\b', code)]
            if l.startswith('}') or inside and re.match(r'test .*\}$', l): inside = False
        if not spots: stat['no place'] += 1; continue
        i, at, w = r.choice(spots)
        try: imp = json.loads(run(['impact', f'{p}:{i+1}', '--in', '.', '--max', '1000000'], d))
        except Exception: stat['no json'] += 1; bad += 1; print(s, f, p, i + 1, 'NO JSON'); continue
        if not imp['ok']: stat['refused ' + str(imp['errors'][0]['message'])[:40]] += 1; continue
        known = {(x['name'], x['file']) for x in imp['tests']}
        lines[i] = lines[i][:at] + (SWAP[w] if w in SWAP else str(int(w) + 1)) + lines[i][at + len(w):]
        open(f'{d}/{p}', 'w').write('\n'.join(lines))
        after = results(d, t)
        if after is None: stat['does not compile'] += 1; continue
        other = [k for k in before if before[k] != after.get(k)]
        if not other: stat['nothing fails'] += 1; continue
        stat['tests fail'] += 1
        missed = [k for k in other if k not in known]
        if missed:
            bad += 1
            print(s, os.path.basename(f), f'{p}:{i+1}', lines[i].strip()[:100], 'MISSED', missed[:3], 'named', len(known), after[missed[0]][:200] if missed[0] in after else '', flush=True)
print(dict(stat), bad, 'bad')
