"""Statements of SPEC.md as small programs in three modes. Prints those that do not hold, differ between modes, or (?)
have no expected answer here, most of which spec/numbers.md gives. Usage: python3 spec_probe.py FLEDGE"""
import subprocess, os, re, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
F = os.path.abspath(sys.argv[1])
os.chdir(tempfile.mkdtemp())
# (claim or question, statements, expected output or None when the spec was not found to say)
V=[
('int / towards zero','print(-7/2)\nprint(-7%2)','-3 -1'),
('shift low bits','var n = 33\nprint(1<<n)\nvar m: long = 1\nprint(m<<65)','2 2'),
('long wraps','var a: long = 9223372036854775807\na += 1\nprint(a)','-9223372036854775808'),
('u64(-1)','print(u64(-1))','18446744073709551615'),
('i128 not in unique etc','print(i128(5)*i128(7))','35'),
('int(f64) limited','print(int(1e20))\nprint(int(-1e20))\nprint(int(-2.9))','2147483647 -2147483648 -2'),
('int(NaN)','let z = 0.0\nprint(int(z/z))',None),
('long(1e30)','print(long(1e30))',None),
('u64(-1.5)','print(u64(-1.5))',None),
('split empty','print(len(split("", ",")))\nprint(len(split(",", ",")))','1 2'),
('is_int','for s in ["5", " 5 ", "+5", "-5", "5_0", "", "-", "0x1", "2147483648", "5.", "\\t5\\n"] { print(is_int(s)) }','true true true true false false false false false false true'),
('is_f64','for s in [".5", "1e3", "nan", "inf", "Infinity", "5.", "1e", "0x1p3", "1e999", "."] { print(is_f64(s)) }',None),
('find empty','print(find("abc", ""))\nprint(find("", ""))\nprint(contains("abc", ""))',None),
('starts empty','print(starts_with("a", ""))\nprint(ends_with("", ""))',None),
('unique order','for x in unique([3, 1, 3, 2, 1]) { print(x) }',None),
('sort -0','let a = [0.0, -0.0, -1.0, 0.0/0.0*1.0]\nsort(a)\nfor x in a { print(x) }',None),
('keys order','let m = {"b": 1, "a": 2}\nm["c"] = 3\nremove(m, "b")\nm["b"] = 4\nprint(join(keys(m), ""))','acb'),
('remove missing key','let m = {"b": 1}\nremove(m, "zz")\nprint(len(m))','1'),
('get does not add','let m = {"b": 1}\nprint(get(m, "q", 7))\nprint(len(m))','7 1'),
('for visits appends','let a = [1, 2]\nfor x in a { if len(a)<5 { push(a, x+10) } }\nprint(len(a))','5'),
('range backwards','print(len(range(5, 1)))\nfor i in 5..1 { print(i) }\nprint("end")',None),
('slice empty at end','let a = [1, 2]\nprint(len(a[2..]))\nprint(len(a[1..1]))\nprint("abc"[..0]=="")','0 0 true'),
('chr','print(chr(65))\nprint(len(chr(200)))','A 1'),
('str of floats','print(1.0)\nprint(0.1+0.2)\nprint(1e21)\nprint(1e-7)\nprint(1.0/0.0)\nprint(-0.0)\nprint(100000000000000000.0)',None),
('str f32','let x: f32 = 0.1\nprint(x)\nprint(f64(x))',None),
('trim','print(len(trim(" \\t\\r\\n x \\0 ")))',None),
('upper non-ascii','print(upper("aé")=="Aé")','true'),
('str compare bytes','print("Z"<"a")\nprint("a"<"é")\nprint("ab"<"abc")','true true true'),
('?? and ?: precedence','let a: int? = none\nprint((a??1)+2)\nprint(true ? 1 : false ? 2 : 3)',None),
('?? looser than +','let a: int? = none\nprint(a??1+2)','3'),
('bit ops looser than +','print(1|2+4)\nprint(6&3==2)',None),
('interpolation','let n = 3\nprint($"n = {n}, next {n+1} {{x}}")','n = 3, next 4 {x}'),
('verbatim','print(@"C:\\d ""q""")','C:\\d "q"'),
('array fresh','let g = array(2, array(2, 0))\ng[0][0] = 5\nprint(g[1][0])','0'),
('count sum map','print(count([1, 2, 3], x => x>1))\nprint(sum([2147483647, 1]))\nprint(sum([1, 2], x => x*2))','2 2147483648 6'),
('any all empty','let a: [int] = []\nprint(any(a, x => true))\nprint(all(a, x => false))\nprint(sum(a))',None),
('sort_by stable','let a = ["bb", "a", "cc", "d"]\nsort_by(a, s => len(s))\nprint(join(a, " "))','a d bb cc'),
('sort_by two','let a = [3, 1, 2]\nsort_by(a, (x, y) => x>y)\nfor x in a { print(x) }','3 2 1'),
('str of [u8]','let b: [u8] = [104, 105]\nprint(str(b))','hi'),
('compact reads','let b: [u32] = [4294967295]\nprint(b[0]+1)','4294967296'),
('insert at len','let a = [1]\ninsert(a, 1, 2)\ninsert(a, 0, 0)\nfor x in a { print(x) }','0 1 2'),
('hash equal','print(hash("a")==hash("a"))\nprint(hash(1)==hash(long(1)))',None),
('min max nan','let z = 0.0\nprint(min(z/z, 1.0))\nprint(max(1.0, z/z))\nprint(max([1.0, z/z, 2.0]))',None),
('floor sqrt','print(floor(-1.5))\nprint(sqrt(-1.0))',None),
('str escapes','print(len("\\0a"))\nprint("é"[0])','2 195'),
('match str','let r = match "x" { "y" => 1, "x" => 2, _ => 3 }\nprint(r)','2'),
('bool to int','print(int(true)+int(false))','1'),
('replace overlap','print(replace("aaa", "aa", "b"))\nprint(replace("ab", "b", "bb"))',None),
('split sep longer','print(len(split("a--b---c", "--")))\nprint(split("a--b---c", "--")[2])',None),
('replaced key loop','let m = {1: 1, 2: 2}\nfor k in keys(m) { remove(m, k) }\nprint(len(m))','0'),
('copy shallow','let a = [[1]]\nlet b = copy(a)\npush(b[0], 2)\npush(b, [3])\nprint(len(a))\nprint(len(a[0]))','1 2'),
('int literal limits','print(-2147483648)\nprint(9223372036854775807)',None),
('compound order','let a = [1, 2]\nvar i = 0\na[i] += 5\ni++\na[i]--\nprint(a[0]+a[1])','7'),
('i8 store','let a: [i8] = [0]\na[0] = -128\nprint(a[0])','-128'),
('int to long mult','let a = 100000\nlet x: long = a*a\nprint(x)','10000000000'),
('int to long in +','let a = 2147483647\nlet b: long = 1\nprint(a+1+b)',None),
]
E=[
('int overflow','var a = 2147483647\na += 1\nprint(a)','FDG1017'),
('div 0','var z = 0\nprint(1/z)',None),('mod 0','var z = 0\nprint(1%z)',None),
('min/-1','var a = -2147483648\nvar b = -1\nprint(a/b)',None),('min%-1','var a = -2147483648\nvar b = -1\nprint(a%b)',None),
('long min/-1','var a: long = 1\na = a<<63\nvar b: long = -1\nprint(a/b)',None),('long / 0','var a: long = 1\nvar b: long = 0\nprint(a/b)',None),
('abs min','var a = -2147483648\nprint(abs(a))',None),('neg min','var a = -2147483648\nprint(-a)',None),
('index','let a = array(int("2"), 1)\nprint(a[int("2")])','FDG1001'),('index -1','let a = array(int("2"), 1)\nprint(a[int("-1")])','FDG1001'),
('slice a>b','let a = array(int("5"), 1)\nprint(len(a[int("3")..int("2")]))','FDG1006'),
('str slice','let s = str(int("123"))\nprint(s[int("1")..int("9")])','FDG1006'),
('pop empty','let a: [int] = []\nif len(args())==0 { print(pop(a)) }',None),
('insert out','let a = [1]\ninsert(a, int("3"), 1)',None),('remove out','let a = [1]\nremove(a, int("3"))',None),
('array -1','print(len(array(int("-1"), 0)))',None),('int("")','print(int(trim(" ")))',None),('int("x")','print(int("x"+str(1)))',None),
('int("99999999999")','print(int("9999999"+"9999"))',None),('int(long)','var a: long = 1\nprint(int(a<<40))','FDG1017'),
('missing key','let m = {"a": 1}\nprint(m["b"+str(1)])',None),('missing key +=','let m = {"a": 1}\nm["b"+str(1)] += 1',None),
('chr 256','print(len(chr(int("256"))))',None),('chr -1','print(len(chr(int("-1"))))',None),
('u8 300','let a: [u8] = [0]\na[0] = int("300")','FDG1017'),('min empty','let a: [int] = []\nif len(args())==0 { print(min(a)) }',None),
('split ""','print(len(split("abc", trim(" "))))',None),('replace ""','print(replace("abc", trim(" "), "x"))',None),
('sum overflow long','var a: long = 9223372036854775807\nlet b = [a, 1]\nprint(sum(b))',None),
('u64 sub','var a: u64 = 1\nprint(a-2)',None),('exit 300','exit(int("300"))',None),('exit -1','exit(int("-1"))',None),
('read missing','print(read_file("/nonexistent/x"))',None),('f64("x")','print(f64("x"+"y"))',None),
('modify in sort_by','let a = [3, 1, 2]\nsort_by(a, (x, y) => true)\nprint(len(a))',None),
('join/remove map in loop','let a = [1, 2, 3, 4]\nfor x in a { remove(a, 0)\nprint(x) }',None),
('shift neg','var n = -1\nprint(1<<n)',None),('range huge','print(len(range(-2147483648, 2147483647)))',None),
]
os.makedirs('p',exist_ok=True)
def run(c):
    try: r=subprocess.run(c,capture_output=True,timeout=60)
    except subprocess.TimeoutExpired: return 'timeout'
    o=r.stdout.decode('latin1')+r.stderr.decode('latin1'); m=re.search(r'"code":"(FDG\d+)","message":"([^"]*)',o)
    return (m[1]+': '+m[2]) if m else ' '.join(o.split())[:160]+(f' (exit {r.returncode})' if r.returncode else '')
def one(k):
    n,(name,body,want)=k; f=f'p/{n}.fdg'; open(f,'w').write('fn main() {\n'+''.join('\t'+l+'\n' for l in body.split('\n'))+'}\n')
    b=run([F,'build','--release',f,'-o',f'p/{n}']); 
    a=run([F,'run',f]),run([F,'run','--interpret',f]),(run([f'p/{n}']) if os.path.exists(f'p/{n}') else b)
    return name,want,a
with ThreadPoolExecutor(3) as ex: R=list(ex.map(one,enumerate(V+E)))
for name,want,a in R:
    same=len(set(a))==1; ok='?' if want is None else ('ok' if (a[0]==want or a[0].startswith(want+':')) else 'BAD')
    if ok=='ok' and same: continue
    print(f'{ok:3} {"" if same else "MODES DIFFER"} {name}: want {want!r} got',a[0] if same else a)
print(sum(1 for n,w,a in R if w is not None),'with a claim')
