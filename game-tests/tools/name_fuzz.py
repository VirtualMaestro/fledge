#!/usr/bin/env python3
"""name_fuzz.py COMPILER SEED COUNT [SRC]: one program with every kind of named thing, whose names are replaced by words that C, the
runtime, the compiler or the standard library use. `run`, `run --interpret` and `build --release` must print what the program prints
with plain names. A refusal with a normal error is fine; it is listed once for each code. SRC: src/ of the compiler, for more words."""
import os, random, re, subprocess, sys, tempfile, collections, glob
C, seed, count = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
SRC = sys.argv[4] if len(sys.argv) > 4 else None

MAIN = '''use MODA

struct SA {
	FA: int
	FB: str
	FC: [int]
}

struct SB {
	FA: SA
	FB: f64
	FD: SA?
}

value struct SC {
	FE: f32
	FF: int
}

enum EA { VA, VB, VC }

enum EB {
	VD(int)
	VE(str, SC)
	VF
}

const CA = 7
const CB = "text"

let GA: [int] = [1, 2, 3]

interface IA {
	fn FNI(PA: Self) -> int
}

impl IA for SA {
	fn FNI(PA: SA) -> int = PA.FA+1
}

fn FNA(PA: int, PB: str) -> int {
	var LA = PA*CA
	let LB = [PA, len(PB)]
	for LC in LB { LA += LC }
	return LA
}

fn FNB(PA: SA) -> SB = SB { FA: PA, FB: 1.5, FD: none }

fn FNC(PA: SC, PB: int) -> SC = SC { FE: PA.FE+1.0, FF: PA.FF*PB }

fn FND[TA](PA: [TA], PB: fn(TA) -> int) -> int {
	var LA = 0
	for LC in PA { LA += PB(LC) }
	return LA
}

fn FNE(PA: EB) -> str {
	return match PA {
		VD(LA) => str(LA)
		VE(LA, LB) => LA+str(LB.FF)
		VF => "none"
	}
}

fn FNF(PA: int) -> int! {
	if PA>5 { fail("too large") }
	return PA+GA[1]
}

fn FNG(PA: SA, PB: SC) {
	PA.FA += PB.FF
	push(PA.FC, PA.FA)
}

fn FNJ[TA: IA](PA: TA) -> int = FNI(PA)*2

fn FNH(PA: vec3, PB: f32) -> vec3 = PA*PB

fn main() {
	let LA = SA { FA: 3, FB: CB, FC: [4, 5] }
	let LB = FNB(LA)
	print(FNA(LA.FA, LA.FB), LB.FA.FA, LB.FB, LB.FD==none)
	var LC = SC { FE: 0.5, FF: 2 }
	LC.FF = 6
	LC = FNC(LC, 2)
	print(LC.FE, LC.FF, FNC(LC, 1).FF)
	print(FND(LA.FC, LD => LD*LA.FA), FND(["a", "bc"], LD => len(LD)))
	print(FNE(VD(4)), FNE(VE("x", LC)), FNE(VF), str(EA.VB)==str(VC))
	FNG(LA, LC)
	print(LA.FA, len(LA.FC), FNI(LA), FNJ(LA))
	if let LD = FNF(3) { print(LD) } else LE { print(LE) }
	if let LD = FNF(9) { print(LD) } else LE { print(LE) }
	let LF: {str: SA} = {}
	LF["k"] = LA
	for LG in keys(LF) { print(LG, LF[LG].FA) }
	let LH = FNH(vec3(1.0, 2.0, 3.0), 2.0)
	print(LH.x, LH.y+LH.z)
	let LI = array(4, 0)
	parallel for LJ in 0..4 { LI[LJ] = FNA(LJ, "ab") }
	print(sum(LI))
	print(MODA.FNA(2), MODA.CA, MODA.FNB(MODA.SA { FA: 8 }))
	let LK = MODA.SA { FA: 1 }
	print(LK.FA, FNA(1, "abc"))
}
'''
MOD = '''struct SA {
	FA: int
}

const CA = 11

fn FNA(PA: int) -> int = PA*CA

fn FNB(PA: SA) -> int = PA.FA+FNA(1)
'''
KIND = {'S': 'type', 'E': 'type', 'I': 'type', 'V': 'type', 'T': 'type', 'F': 'low', 'C': 'any', 'G': 'low', 'P': 'low', 'L': 'low', 'M': 'mod'}
SLOTS = sorted(set(re.findall(r'\b(?:MODA|FN[A-J]|[SEIVTFCGPL][A-K])\b', MAIN)), key=lambda x: -len(x))

LOW = '''auto break case char const continue default do double else enum extern float for goto if inline int long register restrict return short signed sizeof static
struct switch typedef union unsigned void volatile while asm typeof bool true false nullptr alignas alignof constexpr thread_local and or not xor bitand compl
class delete new operator private protected public template this throw try catch using virtual friend namespace export import module concept requires
malloc free calloc realloc printf puts exit abort memcpy memset memmove strlen strcmp sin cos tan sqrt pow floor ceil fabs abs min max log exp read write open close
signal stdin stdout stderr errno environ time clock select poll send accept listen connect index rindex y0 y1 j0 j1 yn jn gamma signgam main_ argc argv args
self it value values data len push pop str array map filter sort any all count sum keys has remove insert join split some ok err error fail print assert
x y z w r g b a n i s p t v e f m ptr u8 i8 u16 i16 u32 i32 i64 u64 f32 f64 usize string type fn let var match parallel spawn lock test use link target feature
tn_new tn_str tn_push tn_free tn_main f_main f_x v0 v1 t0 t1 s0 s1 o0 l0 k0 x_main fdg_x fl_str fl_arr globals tests more lane env ctx arena region side keep
vec3 vec mat4 float3 half dot cross normalize shader shader_set shader_new_x shader_at_x shader_copy_sa shader_fill_a linux unix __linux__ i386 NULL EOF INFINITY NAN BUFSIZ M_PI
complex I imaginary near far interface small hyper windows DrawText GetObject CreateFile copy size type_name name id hash to_str set get items next init start stop run'''.split()
TYPE = '''Str Arr Map Fn Opt Option Result Some None Ok Err Error String Vec Box Self Type Int Long Bool Float Ptr FILE DIR I NULL TRUE FALSE BOOL INT CHAR ERROR IN OUT
Tn TnStr S0 S1 E0 E1 T0 T1 Struct Enum Union Class Object Value Data Node List Handle HANDLE Window Point Rect RECT POINT SIZE HWND Lane Vec3 Mat4 Atomic Mutex Chan Task
Known Generic Global Globals Main Test Shader Prelude Tuple Array Iter Stream Channel Thread Lock Region Arena Env Ctx K V A B X Y Z U Shape_Ball Token Lexer'''.split()
if SRC:
    text = ' '.join(open(f, errors='replace').read() for f in glob.glob(SRC + '/runtime.c') + glob.glob(SRC + '/cgen.rs') + glob.glob(SRC + '/check.rs') + glob.glob(SRC + '/modules.rs') + glob.glob(SRC + '/shader/*.rs'))
    LOW += sorted(set(re.findall(r'\b[a-z][a-z0-9_]{1,24}\b', text)))
    TYPE += sorted(set(re.findall(r'\b[A-Z][A-Za-z0-9_]{1,20}\b', text)))


def names(r):
    out, used = {}, set()
    share = r.random() < .3  # things of different kinds may have one name
    for s in SLOTS:
        kind = 'fn' if s.startswith('FN') else 'mod' if s == 'MODA' else KIND[s[0]]
        if r.random() < .5:
            out[s] = 'q_' + s.lower() if kind in ('fn', 'low', 'mod') else 'Q' + s.lower()
            continue
        for _ in range(50):
            n = r.choice(TYPE if kind == 'type' or kind == 'any' and r.random() < .5 else LOW)
            if s == 'MODA' and not re.fullmatch('[a-z][a-z0-9_]*', n): continue
            if n not in used or share and r.random() < .5: break
        used.add(n)
        out[s] = n
    return out


def put(t, m):
    return re.sub(r'\b(?:MODA|FN[A-J]|[SEIVTFCGPL][A-K])\b', lambda x: m[x[0]], t)


def run(cmd, d):
    try:
        p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors='replace', timeout=60)
        return p.returncode, p.stdout + ('' if 'FDG2001' in p.stderr else p.stderr)
    except subprocess.TimeoutExpired:
        return 'slow', ''


def main():
    plain = {s: ('q_' if s[0] in 'FCGPLM' else 'Q') + s.lower() for s in SLOTS}
    codes, bad, good = collections.Counter(), 0, 0
    seen = {}
    with tempfile.TemporaryDirectory() as d:
        def write(m):
            open(f'{d}/main.fdg', 'w').write(put(MAIN, m))
            open(f'{d}/{m["MODA"]}.fdg', 'w').write(put(MOD, m))
        write(plain)
        want = run([C, 'run', '--interpret', 'main.fdg'], d)
        if want[0] != 0: sys.exit(want[1][:1500])
        def check(m):
            write(m)
            r = run([C, 'check', 'main.fdg'], d)
            if r[0] != 0: return 'refused' if '"code"' in r[1] and 'FDG0000' not in r[1] else 'check', r[1]
            a, b = run([C, 'run', '--interpret', 'main.fdg'], d), run([C, 'run', 'main.fdg'], d)
            c = run([C, 'build', '--release', 'main.fdg', '-o', 'p'], d)
            if c[0] == 0: c = run(['./p'], d)
            for n, x in (('interpret', a), ('run', b), ('release', c)):
                if x[0] != 0 or x[1] != want[1]: return n, x[1]
            return 'ok', ''
        for s in range(seed, seed + count):
            m = names(random.Random(s))
            how, text = check(m)
            # a refused name goes back to its plain one, until the program is taken
            tries = 0
            while how == 'refused' and tries < 40:
                tries += 1
                msgs = re.findall(r'"code":"(FDG\d+)","message":"((?:[^"\\]|\\.)*)"', text)
                src = re.findall(r'"source":"((?:[^"\\]|\\.)*)"', text)
                hit = [k for k in m if m[k] != plain[k] and any(re.search(r'`[^`]*\b' + re.escape(m[k]) + r'\b', t[1]) for t in msgs)] or [k for k in m if m[k] != plain[k] and any(re.search(r'\b' + re.escape(m[k]) + r'\b', t) for t in src)]
                key = (msgs[0][0], re.sub(r'`[^`]*`', '`..`', msgs[0][1])) if msgs else ('?', text[:80])
                codes[key] += 1
                seen.setdefault(key, (s, {k: m[k] for k in hit[:3]}, msgs[0][1][:160] if msgs else ''))
                if not hit: hit = [k for k in m if m[k] != plain[k]][:4]
                if not hit: break
                m[hit[0]] = plain[hit[0]]
                how, text = check(m)
            if how == 'ok': good += 1; continue
            bad += 1
            # which names does it need?
            for k in list(m):
                if m[k] != plain[k]:
                    old, m[k] = m[k], plain[k]
                    if check(m)[0] != how: m[k] = old
            how, text = check(m)
            print(s, how, {k: m[k] for k in m if m[k] != plain[k]}, text[:300].replace('\n', ' '), flush=True)
    print(good, 'good', bad, 'bad')
    if '--codes' in sys.argv or os.environ.get('CODES'):
        for k, n in codes.most_common(): print(n, k, seen[k])


main()
