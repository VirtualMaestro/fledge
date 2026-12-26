"""Programs that try to change data from two threads: refused by the compiler, or run under ThreadSanitizer. Usage: python3 race_probe.py"""
import subprocess,os,re,sys
from concurrent.futures import ThreadPoolExecutor
F=os.path.abspath(os.path.join(os.path.dirname(__file__),'../../target/release/fledge')); import tempfile; os.chdir(tempfile.mkdtemp()); L=[]
def T(n,top,main): L.append((n,top+'\nfn main() {\n'+''.join('\t'+l+'\n' for l in main.strip().split('\n'))+'}\n'))
E='struct E { v: int, a: [int], s: str, o: E?, m: {str: int} }\nfn mk(i: int) -> E = E { v: i, a: [i], s: str(i), o: none, m: {"a": i} }\nstruct Box { xs: [int], n: int }\n'
E+='fn busy(i: int) -> int {\n\tvar h: long = long(i)\n\tfor k in 0..3000 { h = (h*31+long(k))%1000003 }\n\treturn int(h)\n}\n'
par='parallel for i in 0..20000 {\n\tlet bz = busy(i)\n\tif bz<0 { print(bz) }\n\t%s\n}\n'
def P(n,pre,body,post='',top=''): T(n,E+top,pre+'\n'+par%body.replace('\n','\n\t')+(post or 'print("ok")'))
# doc: slot array that is not fresh
P('slot alias let','let o = array(20000, 0)\nlet b = o','o[i] = b[(i+1)%20000]')
P('slot alias write','let o = array(20000, 0)\nlet b = o','o[i] = i\nb[i] = 1')
P('slot in struct','let o = array(20000, 0)\nlet b = Box { xs: o, n: 1 }','o[i] = b.xs[(i+1)%20000]')
P('slot from call','let o = array(20000, 0)\nlet b = id(o)','o[i] = b[(i+1)%20000]','','fn id(x: [int]) -> [int] = x\n')
P('slot from closure','let o = array(20000, 0)\nlet f: fn(int) -> int = k => o[k]','o[i] = f((i+1)%20000)')
T('slot params two',E+'fn w(o: [int], b: [int]) {\n\tparallel for i in 0..20000 { o[i] = busy(i)%2+b[(i+1)%20000] }\n}','let o = array(20000, 0)\nw(o, o)\nprint("ok")')
T('slot param ok',E+'fn w(o: [int]) {\n\tparallel for i in 0..20000 { o[i] = i }\n}','let o = array(20000, 0)\nw(o)\nprint(o[7])')
T('slot param and struct',E+'fn w(o: [int], b: Box) {\n\tparallel for i in 0..20000 { o[i] = b.xs[(i+1)%20000] }\n}','let o = array(20000, 0)\nw(o, Box { xs: o, n: 1 })\nprint("ok")')
T('slot param and map',E+'fn w(o: [int], b: {str: [int]}) {\n\tparallel for i in 0..20000 { o[i] = b["a"][(i+1)%20000] }\n}','let o = array(20000, 0)\nw(o, {"a": o})\nprint("ok")')
T('slot param and closure',E+'fn w(o: [int], f: fn(int) -> int) {\n\tparallel for i in 0..20000 { o[i] = f(i) }\n}','let o = array(20000, 0)\nw(o, k => o[(k+1)%20000])\nprint("ok")')
T('two slot params',E+'fn w(o: [int], b: [int]) {\n\tparallel for i in 0..20000 {\n\t\to[i] = busy(i)%2+i\n\t\tb[i] = i+1\n\t}\n}','let o = array(20000, 0)\nw(o, o)\nprint("ok")')
P('slot fresh struct item','let o = map(range(0, 20000), i => mk(i))','o[i] = mk(i)\no[i].v = 3')
P('slot shared struct then change','let s = mk(1)\nlet o = map(range(0, 20000), i => mk(i))','o[i] = s\no[i].v = i')
P('item stores shared, changes through it','let s = mk(1)\nlet o = map(range(0, 20000), i => mk(i))','let e = o[i]\ne.o = s\nif let q = e.o { q.v = i }')
P('item stores neighbour','let o = map(range(0, 20000), i => mk(i))','o[i].o = o[(i+1)%20000]\nif let q = o[i].o { q.v = i }')
P('item reads via local','let o = map(range(0, 20000), i => mk(i))','let q = o[(i+1)%20000]\no[i].v = q.v')
P('item reads via str()','let o = map(range(0, 20000), i => mk(i))\nlet k = map(o, e => e)','o[i].v = k[(i+1)%20000].v')
P('item array replaced, other reads','let o = map(range(0, 20000), i => mk(i))','o[i].a = [i]\nlet z = o[(i+1)%20000].a[0]')
P('item array via fn','let o = map(range(0, 20000), i => mk(i))','st(o[i], o[(i+1)%20000])','','fn st(e: E, f: E) { e.v = f.v }\n')
P('item via returned','let o = map(range(0, 20000), i => mk(i))','pick(o, i+1).v = i','','fn pick(o: [E], i: int) -> E = o[i%20000]\n')
P('copy of other while change','let o = map(range(0, 20000), i => mk(i))','let c = copy(o[(i+1)%20000])\no[i].v = c.v')
P('eq of other while change','let o = map(range(0, 20000), i => mk(i))','if o[i]==o[(i+1)%20000] { o[i].v = 1 }')
P('local wraps shared','let a = [1, 2]','let w = Box { xs: a, n: 0 }\nw.n = i\npush(w.xs, i)')
P('local wraps shared, assign field','let a = [1, 2]','let w = Box { xs: a, n: 0 }\nw.xs = [i]\npush(w.xs, i)')
P('local maybe shared','let a = [1, 2]','var w = [i]\nif i%2==0 { w = a }\nw[0] = i')
P('local maybe shared later','let a = [1, 2]','var w = [i]\nfor k in 0..2 {\n\tw[0] = i\n\tw = a\n}')
P('match payload shared','let a: [int]? = [1, 2]','if let w = a { w[0] = i }')
P('closure local changes outside','let a = [1, 2]','let f: fn(int) -> int = k => push1(a, k)\nf(i)','','fn push1(a: [int], k: int) -> int {\n\ta[0] = k\n\treturn 0\n}\n')
P('fn value from struct changes','let a = [1, 2]\nlet h = H { f: k => push1(a, k) }','h.f(i)','','struct H { f: fn(int) -> int }\nfn push1(a: [int], k: int) -> int {\n\ta[0] = k\n\treturn 0\n}\n')
P('fn value param','let a = [1, 2]','ap(k => push1(a, k), i)','','fn ap(f: fn(int) -> int, i: int) -> int = f(i)\nfn push1(a: [int], k: int) -> int {\n\ta[0] = k\n\treturn 0\n}\n')
P('sort shared','let a = [2, 1]','sort(a)'); P('for var alias','let a = [[1], [2]]','for x in a { x[0] = i }')
P('nested parallel slot','let a = map(range(0, 200), i => array(200, 0))','if i<200 { parallel for j in 0..200 { a[i][j] = j } }')
P('nested parallel wrong row','let a = map(range(0, 200), i => array(200, 0))','if i<200 { parallel for j in 0..200 { a[j][i] = j } }')
P('map read while main','let m = {"a": 1}\nlet o = array(20000, 0)','o[i] = m["a"]+get(m, "b", 2)')
P('two loops row same array','let r = map(range(0, 20000), i => [0])\nlet q = r[0]\nlet z = 1','fl(r[i], z)','print(q[0])','fn fl(r: [int], z: int) { for j in 0..len(r) { r[j] = r[j]+z } }\n')
P('text caches','let s = "abc"+str(len(args()))\nlet o = array(20000, 0)','o[i] = len(s)+len(split(s, "b"))+int(hash(s)%2)')
P('map iteration','let m = {"a": 1, "b": 2}\nlet o = array(20000, 0)','for k, v in m { o[i] += v }')
P('option field','let o = map(range(0, 20000), i => mk(i))\nlet s = mk(5)','o[i].o = s\nlet z = o[i].o==none')
B='parallel {\n\tf(%s)\n\tg(%s)\n}\nprint("ok")'
for n,pre,a,b in (('block same','let a = [1]','a','a'),('block alias','let a = [1]\nlet b = a','a','b'),('block wrapped','let a = [1]\nlet w = [a]','a','w[0]')): T(n,'fn f(a: [int]) { for i in 0..1000 { a[0] = i } }\nfn g(a: [int]) { var t = 0\n\tfor i in 0..1000 { t = a[0] } }',pre+'\n'+B%(a,b))
G='let g = graph()\njob(g, () => f(%s))\njob(g, () => h(%s))\nfor i in 0..50 { run(g) }\nprint("ok")'
top='struct W { a: [int], o: W? }\nfn f(a: [int]) { for i in 0..1000 { a[0] = i } }\nfn h(w: W) { var t = 0\n\tfor i in 0..1000 { t = w.a[0] } }\nfn h2(w: [fn(int) -> int]) { let z = w[0]\n\tfor i in 0..1000 { z(i) } }\n'
T('graph through struct',top,'let a = [1]\nlet w = W { a: a, o: none }\n'+G%('a','w'))
T('graph link made later',top,'let a = [1]\nlet w = W { a: [2], o: none }\nlet g = graph()\njob(g, () => f(a))\njob(g, () => h(w))\nrun(g)\nw.a = a\nfor i in 0..50 { run(g) }\nprint("ok")')
T('graph through closure',top,'let a = [1]\nlet l: [fn(int) -> int] = [k => a[0]+k]\nlet g = graph()\njob(g, () => f(a))\njob(g, () => h2(l))\nfor i in 0..50 { run(g) }\nprint("ok")')
T('graph links during run',top+'fn ln(w: W, v: W) { w.a = v.a }\n','let a = [1]\nlet v = W { a: a, o: none }\nlet w = W { a: [2], o: none }\nlet g = graph()\njob(g, () => ln(w, v))\njob(g, () => f(a))\njob(g, () => h(w))\nfor i in 0..50 { run(g) }\nprint("ok")')
T('spawn fn captured',top,'let a = [1]\nlet q: fn(int) -> int = k => st(a, k)\nlet t = spawn q(1)\nfor i in 0..1000 { a[0] = i }\nwait(t)\nprint(a[0])'.replace('st(','st('))
L[-1]=(L[-1][0],L[-1][1].replace('fn main','fn st(a: [int], k: int) -> int {\n\tfor i in 0..1000 { a[0] = k }\n\treturn a[0]\n}\nfn main'))
T('frozen share','fn f(a: [int]) -> int {\n\tvar t = 0\n\tfor x in a { t += x%2 }\n\treturn t\n}','let a = freeze(range(0, 5000))\nlet ts = map(range(0, 4), i => spawn f(a))\nprint(sum(map(ts, t => wait(t))))')
T('lock leak by if let','struct S { o: [int]? }\nfn f(m: mutex[S]) {\n\tfor i in 0..500 { lock m as s { if let q = s.o { push(q, i) } } }\n}','let m = mutex(S { o: [1] })\nlet t = spawn f(m)\nvar k: [int] = []\nfor i in 0..500 { lock m as s { if let q = s.o { k = q } }\n\tpush(k, 1) }\nwait(t)\nprint("ok")')
T('lock leak by return','struct S { o: [int] }\nfn f(m: mutex[S]) {\n\tfor i in 0..500 { lock m as s { push(s.o, i) } }\n}\nfn out(m: mutex[S]) -> [int] {\n\tlock m as s { return s.o }\n\treturn []\n}','let m = mutex(S { o: [1] })\nlet t = spawn f(m)\nfor i in 0..500 { let k = out(m)\n\tpush(k, 1) }\nwait(t)\nprint("ok")')
T('lock leak by closure','fn f(m: mutex[[int]]) {\n\tfor i in 0..500 { lock m as s { push(s, i) } }\n}','let m = mutex([1])\nlet t = spawn f(m)\nvar g: fn() -> int = () => 0\nlock m as s { g = () => len(s) }\nfor i in 0..500 { g() }\nwait(t)\nprint("ok")')
T('lock leak by call','struct K { a: [int] }\nfn keep(k: K, a: [int]) { k.a = a }\nfn f(m: mutex[[int]]) {\n\tfor i in 0..500 { lock m as s { push(s, i) } }\n}','let m = mutex([1])\nlet t = spawn f(m)\nlet k = K { a: [] }\nlock m as s { keep(k, s) }\nfor i in 0..500 { push(k.a, i) }\nwait(t)\nprint("ok")')
T('lock leak by chan','fn f(m: mutex[[int]]) {\n\tfor i in 0..500 { lock m as s { push(s, i) } }\n}','let m = mutex([1])\nlet c: chan[[int]] = channel(1)\nlet t = spawn f(m)\nlock m as s { send(c, s) }\nif let k = receive(c) { for i in 0..500 { push(k, i) } }\nwait(t)\nprint("ok")')
def run(c,**k):
    try: r=subprocess.run(c,capture_output=True,timeout=40,**k)
    except subprocess.TimeoutExpired: return 1,'timeout'
    return r.returncode,(r.stdout+r.stderr).decode('utf8','replace')
def one(k):
    i,(n,src)=k; f=f'{i}.fdg'; open(f,'w').write(src)
    c,o=run([F,'build','--release',f,'-o',f'{i}x','--emit-c',f'{i}.c'])
    if c: m=re.search(r'"code":"(FDG\d+)","message":"((?:[^"\\]|\\.)*)',o); return n,'refused '+(m[1]+' '+m[2][:150] if m else o[:200])
    c,o=run(['clang','-O1','-g','-fsanitize=thread','-fwrapv','-w',f'{i}.c','-o',f'{i}t','-lm','-pthread','-ldl'])
    if c: return n,'cc '+o[:200]
    c,o=run([f'./{i}t'],env=dict(os.environ,TSAN_OPTIONS='exitcode=66 halt_on_error=0'))
    q=re.findall(r'WARNING: ThreadSanitizer: ([^\n(]+)',o); return n,f'ran exit {c} '+(f'TSAN {len(q)} {set(q)} ' if q else '')+o[:120].replace('\n',' ')
sel=sys.argv[1] if len(sys.argv)>1 else ''
with ThreadPoolExecutor(4) as ex:
    for n,r in ex.map(one,[(i,x) for i,x in enumerate(L) if sel in x[0]]): print(f'{n:36}',r)
