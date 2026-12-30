#!/usr/bin/env python3
"""Random programs with texts that are built, measured and changed: text_fuzz.py COMPILER SEED COUNT
Compares run and --interpret; ASAN=1 also a release build under ASan, REL=1 a release build."""
import os, random, subprocess, sys, tempfile

HEAD = '''struct Doc {
	text: str
	lines: [str]
	at: {str: str}
}

fn twice(s: str) -> str = s+s

fn same(s: str) -> str = s

fn cut(s: str) -> str = trim(s)

fn part(s: str) -> str = len(s)<3 ? s : slice(s, 1, min(len(s), 40))

fn put(d: Doc, s: str) {
	d.text = s
	push(d.lines, s)
}

fn sum_of(s: str) -> int {
	var h = 7
	for i in 0..len(s) { h = (h*31+s[i])%1000003 }
	return h
}

'''


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.n = 0
        self.out = []

    def lit(self):
        return self.r.choice(['""', '"  ab  "', '"Ab"', '" x,y ; z "', '"a"', '"bb "', '"\\n q\\n"', '"%s"' % ('long text ' * 8)])

    def text(self, d=0):
        r = self.r
        if d > 2 or r.random() < .35:
            return r.choice(self.vars) if self.vars and r.random() < .8 else self.lit()
        t = lambda: self.text(d + 1)
        return r.choice([
            lambda: f'trim({t()})', lambda: f'upper({t()})', lambda: f'lower({t()})',
            lambda: f'replace({t()}, {r.choice(["\"a\"", "\" \"", "\"b\"", "\"ab\""])}, {r.choice(["\"\"", "\"xx\"", "\"a\"", "\"-\""])})',
            lambda: f'{t()}+{t()}', lambda: f'cut({t()})', lambda: f'same({t()})', lambda: f'twice({t()})',
            lambda: f'part({t()})', lambda: f'(len({r.choice(self.vars)})%{r.randint(2, 5)}==0 ? {t()} : {t()})',
            lambda: f'join(split({t()}, {r.choice(["\" \"", "\",\"", "\"b\""])}), {r.choice(["\"\"", "\"+\"", "\" \""])})',
            lambda: f'join(map(split({t()}, " "), w => trim(w)), "_")',
            lambda: f'd.text', lambda: f'(len(d.lines)>0 ? d.lines[len(d.lines)-1] : {t()})', lambda: f'(has(d.at, "k") ? d.at["k"] : {t()})',
            lambda: f'"<{{len({r.choice(self.vars)})}}>"+{t()}',
        ])()

    def number(self):
        r = self.r
        v = r.choice(self.vars)
        return r.choice([f'len({v})', f'len({self.text(1)})', f'sum_of({v})', f'sum_of({self.text(1)})', f'len({v})-len(trim({v}))',
                         f'len(split({self.text(1)}, " "))', f'find({v}, "b")', f'len(d.text)', f'int(sum(d.lines, l => len(l)))',
                         f'int(sum([1, 2, 3], x => len({self.text(1)})*x))'])

    def note(self, ind):
        self.out.append(f'{ind}h = (h*17+{self.number()})%1000003')

    def block(self, ind, d, n):
        r = self.r
        keep = list(self.vars)
        for _ in range(n):
            k = r.random()
            if k < .2:
                self.n += 1
                v = f't{self.n}'
                self.out.append(f'{ind}var {v} = {r.choice([chr(34) * 2, self.lit(), self.text()])}')
                if r.random() < .8:
                    self.out.append(f'{ind}for i in 0..{r.choice([3, 40, 300])} {{ {v} += {self.lit()} }}')
                self.vars.append(v)
            elif k < .3:
                self.n += 1
                v = f't{self.n}'
                self.out.append(f'{ind}let {v} = {self.text()}')
                self.lets.add(v)
                self.vars.append(v)
            elif k < .5:
                can = [v for v in self.vars if v not in self.lets]
                if can:
                    v = r.choice(can)
                    self.out.append(f'{ind}{v} {r.choice(["=", "=", "+="])} {self.text(1)}')
                    self.out.append(f'{ind}if len({v})>5000 {{ {v} = slice({v}, 0, 50) }}')
            elif k < .6:
                self.out.append(f'{ind}' + r.choice([f'put(d, {self.text()})', f'd.text = {self.text()}', f'd.text += {self.text(1)}', f'push(d.lines, {self.text()})',
                                                    f'd.at["k"] = {self.text()}', f'if len(d.lines)>3 {{ d.lines[1] = {self.text()} }}']))
                self.out.append(f'{ind}if len(d.text)>5000 {{ d.text = slice(d.text, 0, 60) }}')
                self.out.append(f'{ind}if len(d.lines)>12 {{ d.lines = [] }}')
            elif k < .7 and d < 2:
                self.out.append(f'{ind}for k{self.n}_{d} in 0..{r.randint(2, 4)} {{')
                self.block(ind + '\t', d + 1, r.randint(1, 4))
                self.out.append(f'{ind}}}')
            elif k < .78 and d < 2:
                self.out.append(f'{ind}if {self.number()}%2==0 {{')
                self.block(ind + '\t', d + 1, r.randint(1, 3))
                if r.random() < .5:
                    self.out.append(f'{ind}}} else {{')
                    self.block(ind + '\t', d + 1, r.randint(1, 3))
                self.out.append(f'{ind}}}')
            elif k < .84 and d < 2:
                self.n += 1
                v = f'w{self.n}'
                self.out.append(f'{ind}for {v} in split({self.text(1)}, " ") {{')
                self.vars.append(v)
                self.lets.add(v)
                self.out.append(f'{ind}\tif h%7==3 {{ break }}')
                self.block(ind + '\t', d + 1, r.randint(1, 2))
                self.out.append(f'{ind}}}')
                self.vars.remove(v)
            else:
                self.note(ind)
        self.vars = keep

    def short(self, name):
        """One text with few uses: the last one may work in its buffer"""
        r = self.r
        if r.random() < .5:
            return self.last(name)
        call = lambda: r.choice(['trim(a)', 'upper(a)', 'lower(a)', 'replace(a, "a", "xx")', 'replace(a, " ", "")', 'trim(upper(a))',
                                 'join(split(a, " "), "")', 'a+"!"', 'same(a)', 'cut(a)', '(trim(a)+"q")', 'part(a)'])
        num = lambda: r.choice(['len(a)', 'len(a)', f'len({call()})', f'sum_of({call()})', f'len(a)-len({call()})', f'len({call()})*3+len(a)',
                                f'int(sum([1, 2], x => len({call()})*x))', f'(len(a)>9 ? len({call()}) : 2)', f'min(len({call()}), len(a))'])
        def one(ind, d):
            n = num()
            forms = [f'{ind}h = (h*17+{n})%1000003', f'{ind}let t{self.n} = {call()}\n{ind}h = (h*5+sum_of(t{self.n}))%1000003',
                     f'{ind}b = {call()}', f'{ind}push(d.lines, {call()})', f'{ind}d.text = {call()}', f'{ind}a += "x y "', f'{ind}h += len(b)', f'{ind}a = {call()}',
                     f'{ind}print({n})', f'{ind}for w in split({call()}, " ") {{ h = (h*3+len(w)+len(a))%1000003 }}']
            self.n += 1
            if d < 2 and r.random() < .3:
                body = '\n'.join(one(ind + '\t', d + 1) for _ in range(r.randint(1, 2)))
                head = r.choice([f'for k{self.n} in 0..3', f'if {num()}%2==0', f'if len(a)>{r.choice([1, 5000])}'])
                self.n += 1
                return f'{ind}{head} {{\n{body}\n{ind}}}'
            return r.choice(forms)
        body = '\n'.join(one('\t', 0) for _ in range(r.randint(1, 4)))
        return f'fn {name}(d: Doc, i: int) -> int {{\n\tvar h = i\n\tvar b = ""\n\tvar a = {r.choice([chr(34) * 2, self.lit()])}\n\tfor k in 0..{r.choice([5, 60, 900])} {{ a += {self.lit()} }}\n{body}\n\treturn (h+len(b))%1000003\n}}\n'

    def last(self, name):
        """One call that may be the last use, and lengths around it"""
        r = self.r
        c = r.choice(['trim(a)', 'upper(a)', 'lower(a)', 'replace(a, "a", "xx")', 'replace(a, " ", "")', 'replace(a, "b", "c")'])
        c = r.choice([c, c, f'trim({c})', f'split({c}, " ")[0]', f'({c}+"q")'])
        n = r.choice([f'len(a)-len({c})', f'len({c})', f'sum_of({c})+len(a)', f'int(sum([1, 2], x => len({c})*x))', f'(len(a)>9 ? len({c}) : 2)'])
        use = r.choice([f'h = (h*17+{n})%1000003', f'let t = {c}\n\th = (h*5+sum_of(t))%1000003', f'd.text = {c}', f'push(d.lines, {c})', f'b = {c}',
                        f'for w in split({c}, " ") {{ h = (h*3+len(w)+len(a))%1000003 }}', f'while h%3!=0&&{n}>0 {{ h += 1 }}'])
        use = r.choice([use, use, f'for k in 0..2 {{\n\t{use}\n\t}}', f'if len(a)>{r.choice([1, 5000])} {{\n\t{use}\n\t}}'])
        num = lambda: r.choice(['h = (h*3+len(a))%1000003', 'print(len(a))', 'h += len(b)', 'if len(a)>20 { h += 1 }', 'a += "x a"'])
        body = [num() for _ in range(r.randint(0, 2))] + [use] + [num() for _ in range(r.randint(0, 2))]
        return f'fn {name}(d: Doc, i: int) -> int {{\n\tvar h = i\n\tvar b = ""\n\tvar a = {r.choice([chr(34) * 2, self.lit()])}\n\tfor k in 0..{r.choice([5, 60, 900])} {{ a += {self.lit()} }}\n\t' + '\n\t'.join(body) + '\n\treturn (h+len(b))%1000003\n}\n'

    def program(self):
        r = self.r
        self.lets = set()
        fs = []
        for f in range(2):
            self.vars, self.out = ['p'], []
            self.lets.add('p')
            self.block('\t', 0, r.randint(4, 9))
            fs.append(f'fn f{f}(d: Doc, p: str) -> int {{\n\tvar h = {f}\n' + '\n'.join(self.out) + '\n\tprint(h)\n\treturn h\n}\n')
        fs += [self.short(f'g{i}') for i in range(12)]
        calls = '\n'.join(f'\tfor i in 0..3 {{ print(g{i}(d, i), sum_of(d.text)) }}' for i in range(12))
        return HEAD + '\n'.join(fs) + '''
fn main() {
	let d = Doc { text: "", lines: [], at: {} }
	var h = 0
	for i in 0..6 {
		h = (h*3+f0(d, h%2==0 ? "  p"+str(i) : d.text)+f1(d, "q "+d.text))%1000003
		if len(d.text)>3000 { d.text = "" }
	}
	print(h, sum_of(d.text), len(d.lines))
''' + calls + '''
	print(int(sum(d.lines, l => sum_of(l))))
}
'''


def run(cmd, env=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors='replace', timeout=60, env=env)
        return p.stdout + (p.stderr[:600] if p.returncode else '') + f'exit {p.returncode}'
    except subprocess.TimeoutExpired:
        return 'timeout'


def main():
    c, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    bad = 0
    with tempfile.TemporaryDirectory() as t:
        for s in range(seed, seed + count):
            f = f'{t}/p.fdg'
            open(f, 'w').write(Gen(s).program())
            a, b = run([c, 'run', '--interpret', f]), run([c, 'run', f])
            why = '' if a == b else 'run'
            if not a.endswith('exit 0') and '--loud' in sys.argv:
                print(s, a[:300])
            if not why and (os.environ.get('ASAN') or os.environ.get('REL')) and a.endswith('exit 0'):
                run([c, 'build', '--release', '--emit-c', f'{t}/p.c', f, '-o', f'{t}/p'])
                if os.environ.get('ASAN'):
                    r = run(['clang', '-O1', '-g', '-w', '-fsanitize=address', f'{t}/p.c', '-o', f'{t}/p', '-lm', '-lpthread'])
                    if not r.endswith('exit 0'): why = 'clang ' + r[:200]
                r = run([f'{t}/p'], {**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'})
                why = why or ('' if r == a else 'release ' + r[-500:])
            if why:
                bad += 1
                os.makedirs('text_bad', exist_ok=True)
                open(f'text_bad/{s}.fdg', 'w').write(open(f).read())
                print(s, why, '|', a[-100:].replace('\n', ' '), '|', b[-200:].replace('\n', ' '), flush=True)
    print(f'{count} programs, {bad} bad')


main()
