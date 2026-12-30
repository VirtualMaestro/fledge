#!/usr/bin/env python3
"""Random compute shaders: the CPU (`fledge run`) and the GPU (SPIR-V through Vulkan, lavapipe is enough) must agree.

  shader_cpu_gpu.py FLEDGE VKRUN FIRST_SEED COUNT [KEEP_DIR]

VKRUN is tests/shaders/host/vkrun.c, built with `cc -O2 vkrun.c -lvulkan`. Integers must be equal, floats close.
JOBS=n runs n at a time. ONLY=int leaves floats out. A program that fails stays in KEEP_DIR as SEED.fdg.
"""
import concurrent.futures as cf, math, os, random, re, struct, subprocess, sys, tempfile

INTS = [0, 1, -1, 2, 3, 7, -7, 31, 32, 33, 64, 255, 1000, -1000, 65535, 65536, 2147483647, -2147483647]
UINTS = [0, 1, 2, 5, 31, 32, 255, 65535, 65536, 2147483647, 2147483648, 4294967295, 4294967292, 3000000000]
# without a type: they take the one of the other side, or are a long when they are large
BARE = [9000000000, -9000000000, 4294967296, 8000000000, -4611686018427387904, 1000000007, -100, -1, 5, 100]
N = 8  # invocations
W = 12  # values of each kind for one invocation


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.floats = os.environ.get("ONLY") != "int"
        self.wide = self.r.random() < 0.5
        self.n = 0
        self.funcs = []
        self.made = []  # helper functions: name, parameters, result
        self.busy = 0

    def pick(self, *a):
        return self.r.choice(a)

    def kinds(self):
        k = ["int", "u32", "ivec2", "ivec3", "uvec2", "uvec4", "bool", "Pair"]
        if self.floats:
            k += ["float", "vec2", "vec3", "vec4", "mat2", "mat3"]
        if self.wide:
            k += ["long", "u64", "long"]
        return k

    def lit(self, t):
        r = self.r
        if t == "int":
            return str(r.choice(INTS))
        if t == "u32":
            return f"u32({r.choice(UINTS)})"
        if t == "long":
            return f"long({r.choice(INTS)})"
        if t == "u64":
            return f"u64({r.choice(UINTS)})"
        if t == "float":
            return r.choice(["0.0", "1.0", "-1.0", "0.5", "2.0", "-0.25", "3.75", "10.0"])
        if t == "bool":
            return r.choice(["true", "false"])

    def bare(self, x):
        """A long from operands without a type."""
        r = self.r
        n = lambda: f"({r.choice(BARE)})"
        o = lambda: r.choice([n, n, lambda: f"({x(self.pick('int', 'int', 'long'))})"])()
        big = lambda: f"({r.choice(BARE[:5])})"
        k = r.randrange(7)
        if k == 0:
            return f"long({n()}>>({x('u32')}))"
        if k == 1:
            return f"{self.pick('min', 'max')}({big()}{self.pick('+', '-', '*', '&', '|', '^')}{o()}, {x('long')})"
        if k == 2:
            return f"{self.pick('min', 'max')}({x('long')}, {big()}{self.pick('<<', '>>')}{self.pick(str(r.randrange(70)), '(' + x('int') + ')')})"
        if k == 3:
            return f"select({x('long')}, {n()}, {o()}{self.pick('<', '<=', '>', '>=', '==', '!=')}{n()})"
        if k == 4:
            return f"({big()}{self.pick('+', '-', '*')}{o()}){self.pick('+', '-', '&', '^')}({x('long')})"
        if k == 5:
            return f"long({n()}{self.pick('/', '%')}(({x('u32')})|1))"
        return f"{self.pick('min', 'max')}({n()}, {x('long')})"

    def leaf(self, t):
        """A vector, matrix or struct of literals."""
        if t == "Pair":
            return f"Pair {{ a: {self.lit('int')}, b: {self.lit('u32')} }}"
        if t[:3] == "mat":
            return f"{t}_a({self.lit('float')})"
        m = re.match(r"([iu]?)vec(\d)", t)
        return f"{t}({', '.join(self.lit({'i': 'int', 'u': 'u32', '': 'float'}[m[1]]) for _ in range(int(m[2])))})"

    def var(self, t, scope):
        v = [n for n, k, _ in scope if k == t]
        return self.r.choice(v) if v else None

    def e(self, t, d, sc):
        """An expression of type t, not higher than d, with the variables sc."""
        r = self.r
        if d <= 0 or r.random() < 0.12:
            v = self.var(t, sc)
            if v and r.random() < 0.85:
                return v
            if t in ("int", "u32", "long", "u64", "float", "bool"):
                if t == "int" and r.random() < 0.4:
                    return f"xs[{self.at(0, sc)}]"
                if t == "u32" and r.random() < 0.4:
                    return f"us[{self.at(0, sc)}]"
                if t == "float" and r.random() < 0.4:
                    return f"fs[{self.at(0, sc)}]"
                return self.lit(t)
            if d <= 0:
                return self.leaf(t)
        x = lambda k: self.e(k, d - 1, sc)
        call = [f for f in self.made if f[2] == t]
        if call and r.random() < 0.12:
            n, ps, _ = r.choice(call)
            return f"{n}({', '.join(x(p) for p in ps)})"
        if t != "bool" and r.random() < 0.08:
            return f"select({x(t)}, {x(t)}, {x('bool')})" if t not in ("Pair", "mat2", "mat3") else x(t)
        c = [lambda f=f: f(x) for f in self.forms(t)]
        return r.choice(c)()

    def at(self, d, sc):
        return f"({self.e('int', d, sc)})&15"

    def forms(self, t):
        r = self.r
        if t == "int":
            f = [
                lambda x: f"(({x('int')})>>2)+(({x('int')})>>2)",
                lambda x: f"(({x('int')})>>1)-(({x('int')})>>2)",
                lambda x: f"(({x('int')})&32767)*(({x('int')})>>17)",
                lambda x: f"({x('int')}){self.pick('&', '|', '^')}({x('int')})",
                lambda x: f"({x('int')}){self.pick('<<', '>>')}({x('int')})",
                lambda x: f"({x('int')}){self.pick('<<', '>>')}{r.choice([0, 1, 5, 31, 32, 40, -1])}",
                lambda x: f"(xs[2]^({x('int')})){self.pick('<<', '>>')}({x('u32')})",
                lambda x: f"(({x('int')})>>1){self.pick('/', '%')}(({x('int')})|1)",
                lambda x: f"-(({x('int')})>>1)",
                lambda x: f"~({x('int')})",
                lambda x: f"abs(({x('int')})>>1)",
                lambda x: f"sign({x('int')})",
                lambda x: f"{self.pick('min', 'max')}({x('int')}, {x('int')})",
                lambda x: f"clamp({x('int')}, -{r.randrange(1, 100)}, {r.randrange(1, 100)})",
                lambda x: f"bitcast_int({x('u32')})",
                lambda x: f"int(({x('u32')})>>1)",
                lambda x: f"{self.pick('count_ones', 'count_leading_zeros', 'count_trailing_zeros', 'reverse_bits')}(({x('int')})^(xs[0]&0))",
                lambda x: f"({x('ivec2')}).{self.pick('x', 'y')}",
                lambda x: f"({x('ivec3')}).{self.pick('x', 'y', 'z')}",
                lambda x: f"({x('Pair')}).a",
                lambda x: f"int(({x('uvec4')}).{self.pick('x', 'y', 'z', 'w')}>>1)",
                lambda x: f"int({x('bool')})",
            ]
            if self.wide:
                f += [lambda x: f"int(({x('long')})&65535)", lambda x: f"int(({x('u64')})>>40)"]
            if self.floats:
                f += [lambda x: f"int(floor(clamp({x('float')}, -100.0, 100.0)*0.0))"]
            return f
        if t == "u32":
            f = [
                lambda x: f"({x('u32')}){self.pick('+', '-', '*', '&', '|', '^')}({x('u32')})",
                lambda x: f"({x('u32')}){self.pick('+', '-', '*', '&', '|', '^')}{r.choice([1, 7, 255, 65537, 4294967295])}",
                lambda x: f"({x('u32')}){self.pick('/', '%')}(({x('u32')})|1)",
                lambda x: f"({x('u32')}){self.pick('<<', '>>')}({x(self.pick('int', 'u32'))})",
                lambda x: f"({x('u32')}){self.pick('<<', '>>')}{r.choice([0, 3, 31, 32, 35, -1])}",
                lambda x: f"({x('u32')}){self.pick('+', '-', '*', '&', '|', '^')}({r.choice([-100, -1, -7, 5])})",
                lambda x: f"({r.choice([-100, -1, -7, 5])}){self.pick('/', '%')}(({x('u32')})|1)",
                lambda x: f"{self.pick('min', 'max')}({x('u32')}, {r.choice([-100, 5, 3000000000])})",
                lambda x: "({}){}({})".format(*(lambda a, b: (a, self.pick('+', '-', '*', '&', '|', '^'), b))(*r.sample([x('int'), x('u32')], 2))),
                lambda x: f"({x('int')}){self.pick('/', '%')}(({x('u32')})|1)",
                lambda x: f"~({x('u32')})",
                lambda x: f"-({x('u32')})",
                lambda x: f"{self.pick('min', 'max')}({x('u32')}, {x('u32')})",
                lambda x: f"clamp({x('u32')}, u32(3), u32({r.randrange(3, 5000000)}))",
                lambda x: f"u32({x('int')})",
                lambda x: f"bitcast_u32({x('int')})" if self.var('int', []) else f"bitcast_u32(xs[1]^({x('int')}))",
                lambda x: f"({x('uvec2')}).{self.pick('x', 'y')}",
                lambda x: f"({x('uvec4')}).{self.pick('x', 'y', 'z', 'w')}",
                lambda x: f"({x('Pair')}).b",
                lambda x: f"u32({x('bool')})",
                lambda x: f"{self.pick('count_ones', 'count_leading_zeros', 'count_trailing_zeros', 'reverse_bits')}(({x('u32')})^(us[0]&0))",
            ]
            if self.wide:
                f += [lambda x: f"u32(({x('u64')})&65535)", lambda x: f"u32(({x('long')})&4095)"]
            return f
        if t == "long":
            return [
                lambda x: f"({x('long')}){self.pick('+', '-', '*', '&', '|', '^')}({x('long')})",
                lambda x: f"({x('long')}){self.pick('+', '-', '*', '&', '|', '^')}({x(self.pick('int', 'u32'))})",
                lambda x: f"({x(self.pick('int', 'u32'))}){self.pick('+', '-', '*')}({x('long')})",
                lambda x: f"({x('long')}){self.pick('+', '-', '*')}{r.choice([1, 7, 4294967296, 1000000007])}",
                lambda x: f"(({x('long')})>>1){self.pick('/', '%')}(({x('long')})|1)",
                lambda x: f"({x('long')}){self.pick('<<', '>>')}({x('int')})",
                lambda x: f"({x('long')}){self.pick('<<', '>>')}{r.choice([1, 31, 32, 33, 63, 64, 70, -1])}",
                lambda x: f"-({x('long')})",
                lambda x: f"~({x('long')})",
                lambda x: f"long({x(self.pick('int', 'u32', 'u64'))})",
                self.bare,
                self.bare,
                lambda x: f"{self.pick('min', 'max')}({x('long')}, {x('long')})",
            ]
        if t == "u64":
            return [
                lambda x: f"({x('u64')}){self.pick('+', '-', '*', '&', '|', '^')}({x('u64')})",
                lambda x: f"({x('u64')}){self.pick('+', '-', '*')}{r.choice([1, 7, 4294967296, 1000000007])}",
                lambda x: f"({x('u64')}){self.pick('/', '%')}(({x('u64')})|1)",
                lambda x: f"({x('u64')}){self.pick('<<', '>>')}({x('int')})",
                lambda x: f"({x('u64')}){self.pick('<<', '>>')}{r.choice([1, 31, 32, 63, 64, 70])}",
                lambda x: f"~({x('u64')})",
                lambda x: f"({r.choice([1, 7, 9000000000])}){self.pick('+', '-', '*')}({x('u64')})",
                lambda x: f"u64({x(self.pick('int', 'u32', 'long'))})",
                lambda x: f"{self.pick('min', 'max')}({x('u64')}, {x('u64')})",
            ]
        if t == "bool":
            k = ["int", "u32", "int"] + (["long", "u64"] if self.wide else [])
            return [
                lambda x: (lambda q: f"({x(q)}){self.pick('<', '<=', '>', '>=', '==', '!=')}({x(q)})")(r.choice(k)),
                lambda x: f"({x(r.choice(['int', 'u32'] + (['long'] if self.wide else [])))}){self.pick('<', '<=', '>', '>=', '==', '!=')}({r.choice(BARE if self.wide else BARE[5:])})",
                lambda x: f"({x('int')}){self.pick('<', '<=', '>', '>=', '==', '!=')}({x('u32')})",
                lambda x: f"({x('bool')}){self.pick('&&', '||')}({x('bool')})",
                lambda x: f"!({x('bool')})",
                lambda x: f"({x('bool')}){self.pick('==', '!=')}({x('bool')})",
            ]
        if t == "Pair":
            return [lambda x: f"Pair {{ a: {x('int')}, b: {x('u32')} }}", lambda x: f"mixed({x('Pair')}, {x('int')})"]
        m = re.match(r"([iu]?)vec(\d)", t)
        if m:
            s = {"i": "int", "u": "u32", "": "float"}[m[1]]
            n = int(m[2])
            f = [
                lambda x: f"{t}({', '.join(x(s) for _ in range(n))})",
                lambda x: f"{t}({x(s)})" if s != "u32" else f"{t}({', '.join(x(s) for _ in range(n))})",
                lambda x: f"({x(t)}).{''.join(r.choice('xyzw'[:n]) for _ in range(n))}",
                lambda x: f"{self.pick('min', 'max')}({x(t)}, {x(t)})",
            ]
            if n == 3:
                f.append(lambda x: f"{t}({x(m[1] + 'vec2')}, {x(s)})")
            if n == 4 and s == "u32":
                f.append(lambda x: f"{t}({x('uvec2')}, {x('uvec2')})")
            if s == "u32":
                f += [
                    lambda x: f"({x(t)}){self.pick('+', '-', '*')}({x(t)})",
                    lambda x: f"({x(t)}){self.pick('+', '*')}({x('u32')})",
                    lambda x: f"-({x(t)})",
                    lambda x: f"({x(t)}){self.pick('/', '%')}max({x(t)}, {t}({', '.join(['u32(1)'] * n)}))",
                ]
            elif s == "int":
                f += [
                    lambda x: f"clamp({x(t)}, {t}(-9999), {t}(9999)){self.pick('+', '-', '*')}clamp({x(t)}, {t}(-9999), {t}(9999))",
                    lambda x: f"-max({x(t)}, {t}(-5))",
                    lambda x: f"max({x(t)}, {t}(-2147483647)){self.pick('/', '%')}max({x(t)}, {t}(1))",
                    lambda x: f"abs(max({x(t)}, {t}(-2147483647)))",
                    lambda x: f"sign({x(t)})",
                ]
            else:
                f += [
                    lambda x: f"({x(t)}){self.pick('+', '-', '*')}({x(t)})*0.5",
                    lambda x: f"({x(t)})*({x('float')})*0.25",
                    lambda x: f"clamp({x(t)}, {t}(-2.0), {t}(2.0))",
                    lambda x: f"abs({x(t)})",
                    lambda x: f"-({x(t)})",
                    lambda x: f"mix({x(t)}, {x(t)}, 0.25)",
                ]
                if n in (2, 3):
                    f.append(lambda x: f"clamp((mat{n}_{self.pick('a', 'b')}(clamp({x('float')}, -2.0, 2.0)))*({x(t)}), {t}(-50.0), {t}(50.0))")
                if n == 3:
                    f.append(lambda x: f"clamp(cross({x(t)}, {x(t)}), {t}(-9.0), {t}(9.0))")
            return f
        if t in ("mat2", "mat3"):
            n = t[3]
            return [
                lambda x: f"{t}_{self.pick('a', 'b')}(clamp({x('float')}, -2.0, 2.0))",
                lambda x: f"transpose({x(t)})",
                lambda x: f"({x(t)})*0.5",
                lambda x: f"({t}_a(0.5)*{t}_b(clamp({x('float')}, -1.0, 1.0)))",
            ]
        if t == "float":
            return [
                lambda x: f"clamp(({x('float')}){self.pick('+', '-', '*')}({x('float')}), -100.0, 100.0)",
                lambda x: f"({x('float')})/(abs({x('float')})+1.0)",
                lambda x: f"float(({x('int')})&255)",
                lambda x: f"float(({x('u32')})>>20)",
                lambda x: f"{self.pick('sin', 'cos', 'atan', 'tanh')}(clamp({x('float')}, -3.0, 3.0))",
                lambda x: f"sqrt(abs({x('float')}))*0.5",
                lambda x: f"{self.pick('min', 'max')}({x('float')}, {x('float')})",
                lambda x: f"clamp(dot({(lambda v: x(v) + ', ' + x(v))(r.choice(['vec2', 'vec3', 'vec4']))}), -100.0, 100.0)",
                lambda x: f"min(length({x(r.choice(['vec2', 'vec3', 'vec4']))}), 100.0)",
                lambda x: f"({x('vec3')}).{self.pick('x', 'y', 'z')}",
                lambda x: f"({x('vec4')}).{self.pick('x', 'y', 'z', 'w')}",
                lambda x: f"clamp(({x('mat3')})[{r.randrange(3)}].{self.pick('x', 'y', 'z')}, -100.0, 100.0)",
                lambda x: f"clamp(({x('mat2')})[{r.randrange(2)}].{self.pick('x', 'y')}, -100.0, 100.0)",
                lambda x: f"-({x('float')})",
            ]

    def name(self, c="v"):
        self.n += 1
        return f"{c}{self.n}"

    def block(self, d, sc, ind, budget):
        """Statements; sc has (name, type, may be written)."""
        r = self.r
        out = []
        sc = list(sc)
        t = "\t" * ind
        for _ in range(budget):
            k = r.random()
            vs = [v for v in sc if v[2]]
            if k < 0.35 or not vs:
                ty = r.choice(self.kinds())
                n = self.name()
                mut = r.random() < 0.6
                note = f": {ty}" if ty in ("int", "u32", "long", "u64", "float") else ""
                val = self.e(ty, d, sc)
                if self.wide and ty == "long" and r.random() < 0.4:
                    val = self.e(r.choice(["int", "u32"]), d, sc)
                out.append(f"{t}{'var' if mut else 'let'} {n}{note} = {val}")
                sc.append((n, ty, mut))
            elif k < 0.62:
                n, ty, _ = r.choice(vs)
                m = re.match(r"([iu]?)vec(\d)", ty)
                s = {"i": "int", "u": "u32", "": "float"}[m[1]] if m else None
                q = r.random()
                if m and q < 0.3:
                    out.append(f"{t}{n}.{r.choice('xyzw'[:int(m[2])])} = {self.e(s, d - 1, sc)}")
                elif m and q < 0.5:
                    i = f"({self.e('int', d - 2, sc)})&1"
                    out.append(f"{t}{n}[{i}] = {self.e(s, d - 1, sc)}")
                elif m and q < 0.6 and s != "int":
                    out.append(f"{t}{n}.{self.pick('xy', 'yx')} = {self.e(m[1] + 'vec2', d - 1, sc)}")
                elif m and s == "u32" and q < 0.75:
                    out.append(f"{t}{n}[({self.e('int', d - 2, sc)})&1] {self.pick('+', '*', '-', '<<', '>>')}= {self.e(s, d - 1, sc)}")
                elif ty == "Pair" and q < 0.7:
                    out.append(f"{t}{n}.b {self.pick('+', '-', '*', '^', '|', '&', '')}= {self.e('u32', d - 1, sc)}")
                elif ty in ("u32", "u64", "long") and q < 0.7:
                    o = self.pick("+", "-", "*", "&", "|", "^", "<<", ">>")
                    a = r.choice(["int", "u32"]) if ty == "long" and q < 0.4 or o in ("<<", ">>") else ty
                    out.append(f"{t}{n} {o}= {self.e(a if a != 'u32' or ty == 'u32' or ty == 'long' and o not in ('<<', '>>') else 'int', d - 1, sc)}")
                elif ty == "int" and q < 0.5:
                    o = self.pick("&", "|", "^", "<<", ">>")
                    out.append(f"{t}{n} {o}= {self.e('int', d - 1, sc)}")
                else:
                    out.append(f"{t}{n} = {self.e(ty, d, sc)}")
            elif k < 0.76 and ind < 4:
                out.append(f"{t}if {self.e('bool', d - 1, sc)} {{")
                out += self.block(d - 1, sc, ind + 1, r.randrange(1, 3))
                if r.random() < 0.5:
                    out.append(f"{t}}} else {{")
                    out += self.block(d - 1, sc, ind + 1, r.randrange(1, 3))
                out.append(f"{t}}}")
            elif k < 0.88 and ind < 3:
                i = self.name("i")
                self.busy += 1
                out.append(f"{t}for {i} in {r.choice(['0', '1', '-2'])}..{r.randrange(1, 5)} {{")
                sc2 = sc + [(i, "int", False)]
                body = self.block(d - 1, sc2, ind + 1, r.randrange(1, 3))
                if r.random() < 0.35:
                    body.append(f"{t}\tif {self.e('bool', d - 2, sc2)} {{ {self.pick('break', 'continue')} }}")
                    body += self.block(d - 1, sc2, ind + 1, 1)
                out += body + [f"{t}}}"]
                self.busy -= 1
            elif self.arr and r.random() < 0.8:
                kind, a = self.pick(("int", "ta"), ("u32", "tb"))
                op = "" if kind == "int" else self.pick("", "+", "-", "*", "^")
                out.append(f"{t}{a}[({self.e('int', d - 1, sc)})&7] {op}= {self.e(kind, d - 1, sc)}")
            else:
                out.append(f"{t}{r.choice(vs)[0]} = {r.choice(vs)[0]}" if False else f"{t}us[16+i] = us[16+i]{self.pick('+', '^', '*')}({self.e('u32', d - 1, sc)})")
        self.last = sc
        return out

    def program(self):
        r = self.r
        o = ["value struct Pair {\n\ta: int\n\tb: u32\n}\n", "fn mixed(p: Pair, k: int) -> Pair = Pair { a: p.a^k, b: p.b+u32(k) }\n"]
        if self.floats:
            o += ["fn mat2_a(f: float) -> mat2 = mat2(vec2(f, 1.0), vec2(0.5, -f))\n", "fn mat2_b(f: float) -> mat2 = mat2(vec2(1.0, f), vec2(f*0.5, 0.25))\n"]
            o += ["fn mat3_a(f: float) -> mat3 = mat3(vec3(f, 1.0, 0.0), vec3(0.5, -f, 1.0), vec3(0.0, 0.25, f))\n", "fn mat3_b(f: float) -> mat3 = mat3(vec3(1.0, f, 0.5), vec3(0.0, 0.5, f), vec3(-f, 0.0, 1.0))\n"]
        self.arr = False
        scalar = [k for k in self.kinds() if k not in ("mat2", "mat3")]
        for _ in range(r.randrange(0, 4)):
            ps = [r.choice(scalar) for _ in range(r.randrange(1, 4))]
            res = r.choice(scalar)
            n = self.name("f")
            sc = [(f"p{i}", t, False) for i, t in enumerate(ps)]
            # xs and us are buffers of the entry point: a helper has them not
            body = "\n".join(self.block(2, sc, 1, r.randrange(1, 4)) + [f"\treturn {self.e(res, 2, self.last)}"])
            body = re.sub(r"\b(us\[16\+i\] = .*)", "", body)
            o.append(f"fn {n}({', '.join(f'p{i}: {t}' for i, t in enumerate(ps))}{', ' if ps else ''}xs: [int], us: [u32], fs: [float]) -> {res} {{\n{body}\n}}\n")
            self.funcs.append(n)
            self.made.append((n, ps, res))
        self.arr = True
        sc = [("i", "int", False), ("k", "int", False), ("u", "u32", False)] + ([("g", "float", False)] if self.floats else [])
        body = self.block(3, sc, 1, r.randrange(4, 10))
        sc = self.last
        put = []
        for j in range(W):
            put.append(f"\tout[at+{j}] = {self.e('int', 3, sc) if j >= 4 else f'ta[{j}]'}")
            put.append(f"\tuo[at+{j}] = {self.e('u32', 3, sc) if j >= 4 else f'tb[{j}]'}")
            if self.floats:
                put.append(f"\tfo[at+{j}] = {self.e('float', 3, sc)}")
            if self.wide:
                put.append(f"\tlo[at+{j}] = {self.e('long', 3, sc)}")
                put.append(f"\tqo[at+{j}] = {self.e('u64', 3, sc)}")
        for n, ps, res in self.made:
            put.append(f"\tlet z{n} = {n}({', '.join(self.leaf(p) if p == 'Pair' or 'vec' in p else self.lit(p) for p in ps)})")
        text = "\n".join(body + put)
        # the helpers get the buffers as their last arguments
        def fix(s):
            for n in self.funcs:
                s = add_args(s, n)
            return s
        bufs = "xs: [int], us: [u32], fs: [float], out: [int], uo: [u32]" + (", fo: [float]" if self.floats else "") + (", lo: [long], qo: [u64]" if self.wide else "")
        names = ["xs", "us", "fs", "out", "uo"] + (["fo"] if self.floats else []) + (["lo", "qo"] if self.wide else [])
        o = [fix(x) for x in o]
        head = f"\tlet i = int(id.x)\n\tlet at = i*{W}\n\tlet k = xs[i]\n\tlet u = us[i]\n" + ("\tlet g = fs[i]\n" if self.floats else "") + "\tvar ta = array(8, 0)\n\tvar tb = array(8, u32(0))\n"
        o.append(f"@compute(1)\nfn cs(@builtin(global_invocation_id) id: uvec3, {bufs}) {{\n{head}{fix(text)}\n}}\n")
        self.xs = [r.choice(INTS + [r.randrange(-2**31 + 1, 2**31)]) for _ in range(32)]
        self.us = [r.choice(UINTS + [r.randrange(2**32)]) for _ in range(32)]
        self.fs = [r.choice([0.0, 1.0, -1.0, 0.5, 2.5, -3.25, 7.0, 0.125]) for _ in range(32)]
        size = N * W
        m = ["fn main() {", f"\tlet xs: [int] = {self.xs}", f"\tlet us: [u32] = {self.us}", f"\tlet fs: [float] = {self.fs}",
             f"\tlet out: [int] = array({size}, 0)", f"\tlet uo: [u32] = array({size}, 0)"]
        if self.floats:
            m.append(f"\tlet fo: [float] = array({size}, 0.0)")
        if self.wide:
            m += [f"\tlet lo: [long] = array({size}, 0)", f"\tlet qo: [u64] = array({size}, u64(0))"]
        m += [f"\tfor n in 0..{N} {{", f"\t\tcs(uvec3(u32(n), 0, 0), {', '.join(names)})", "\t}"]
        for n in names[1:2] + names[3:]:
            m.append(f"\tfor x in {n} {{ print(x) }}")
        o.append("\n".join(m) + "\n}\n")
        return "\n".join(o), names


def add_args(s, n):
    """Adds the buffers to the calls of n."""
    out, i = [], 0
    pat = re.compile(r"(?<!fn )\b" + n + r"\(")
    while True:
        m = pat.search(s, i)
        if not m:
            return "".join(out) + s[i:]
        out.append(s[i:m.end()])
        d, j = 1, m.end()
        while d:
            d += {"(": 1, ")": -1}.get(s[j], 0)
            j += 1
        out.append(add_args(s[m.end():j - 1], n) + ", xs, us, fs)")
        i = j


def one(seed):
    fledge, vkrun, keep = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[5] if len(sys.argv) > 5 else None
    g = Gen(seed)
    text, names = g.program()
    with tempfile.TemporaryDirectory() as d:
        p = f"{d}/a.fdg"
        open(p, "w").write(text)

        def bad(kind, m):
            if keep:
                os.makedirs(keep, exist_ok=True)
                open(f"{keep}/{seed}.fdg", "w").write(text)
            return seed, kind, m.replace("\n", " ")[:300]

        def run(*a, t=60):
            try:
                x = subprocess.run(a, capture_output=True, text=True, errors="replace", timeout=t, cwd=d)
                return x.returncode, x.stdout + x.stderr
            except subprocess.TimeoutExpired:
                return -99, "TIMEOUT"
        c, o = run(fledge, "check", p)
        if c:
            return bad("CRASH check" if c < 0 or "panicked" in o else "refused", o[o.find('"message"') + 10:])
        for t in ("wgsl",) if not g.wide else ("hlsl",):
            c, o = run(fledge, "shader", "--target", t, p)
            if c and "has no value in WGSL" in o:
                return seed, "ok (constant without a value)", ""
            if c:
                return bad(f"{t}", o[o.find('"message"') + 10:])
        c, o = run(fledge, "shader", "--target", "spirv", p, "-o", f"{d}/a.spv")
        if c:
            return bad("spirv", o[o.find('"message"') + 10:])
        c, cpu = run(fledge, "run", p)
        if c:
            return bad("cpu stops" if c == 101 else "CRASH cpu", cpu[-300:])
        if seed % 8 == 0:
            c, o = run(fledge, "run", "--interpret", p)
            if o != cpu:
                return bad("interpret differs", o[:200])
        size = N * W
        data = {"xs": struct.pack("<32i", *g.xs), "us": struct.pack("<32I", *g.us), "fs": struct.pack("<32f", *g.fs)}
        for n in names[3:]:
            data[n] = bytes(size * (8 if n in ("lo", "qo") else 4))
        for n, b in data.items():
            open(f"{d}/{n}", "wb").write(b)
        def gpu(spv):
            # `cs` in SPIR-V has the bindings of all parameters, used or not
            c, o = run(vkrun, spv, "cs", str(N), "1", "1", *[f"buf:{d}/{n}" for n in names])
            if c:
                return "vulkan", f"{c} {o}"
            lines = cpu.split()
            at = 0
            for n in names[1:2] + names[3:]:
                f = {"us": "I", "out": "i", "uo": "I", "fo": "f", "lo": "q", "qo": "Q"}[n]
                b = open(f"{d}/{n}.out", "rb").read()
                v = struct.unpack(f"<{len(b) // struct.calcsize(f)}{f}", b)
                w = lines[at:at + len(v)]
                at += len(v)
                for j, (x, y) in enumerate(zip(v, w)):
                    if f == "f":
                        y = float(y)
                        same = x == y or abs(x - y) <= 1e-3 * max(1.0, abs(x), abs(y)) or math.isnan(x) and math.isnan(y)
                    else:
                        same = x == int(y)
                    if not same:
                        return "DIFFERS", f"{n}[{j}] (invocation {j // W}, {j % W}): GPU {x} CPU {y}"

        found = gpu(f"{d}/a.spv")
        if found:
            # spirv-opt computes the constants before the driver does: when that is right, the driver was wrong
            if found[0] == "DIFFERS" and run("spirv-opt", "-O", "--target-env=vulkan1.3", f"{d}/a.spv", "-o", f"{d}/b.spv")[0] == 0 and not gpu(f"{d}/b.spv"):
                return seed, "ok (after spirv-opt: the driver)", ""
            return bad(*found)
        return seed, "ok", ""


if __name__ == "__main__":
    first, count = int(sys.argv[3]), int(sys.argv[4])
    total = {}
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as ex:
        for seed, kind, m in ex.map(one, range(first, first + count)):
            total[kind] = total.get(kind, 0) + 1
            if kind[:2] != "ok":
                print(seed, kind, m, flush=True)
    print(total)
