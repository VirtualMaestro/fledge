"""Statements of spec/concurrency.md as small programs in three modes. Usage: python3 spec_probe_concurrency.py FLEDGE"""
import subprocess,os,re,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
F=os.path.abspath(sys.argv[1]); os.chdir(tempfile.mkdtemp())
def T(name,main,want,top=''): L.append((name,top+'\nfn main() {\n'+''.join('\t'+l+'\n' for l in main.strip().split('\n'))+'}\n',want))
L=[]; X=lambda c:('ERR',c)

NP='enum K { Go, Stop }\nstruct N { v: int, path: [int], sub: N? }\nstruct St { hits: long, pages: [str] }\n'
# copies
T('spawn copies args','let a = [1, 2]\nlet t = spawn grow(a)\nprint(wait(t))\nprint(len(a))','3 2','fn grow(a: [int]) -> int {\n\tpush(a, 9)\n\treturn len(a)\n}')
T('send copies','let c: chan[[int]] = channel(2)\nlet a = [1]\nsend(c, a)\na[0] = 7\nif let b = receive(c) { print(b[0]) }','1')
T('wait result is a copy / same value again','let t = spawn mk()\nlet a = wait(t)\npush(a, 5)\nprint(len(wait(t)))\nprint(len(a))',None,'fn mk() -> [int] = [1, 2]')
T('mutex holds a copy','let a = [1]\nlet m = mutex(a)\npush(a, 2)\nlock m as s { print(len(s)) }','1')
T('lock copies out','let m = mutex([1])\nvar o: [int] = []\nlock m as s { o = s }\npush(o, 2)\nlock m as s { print(len(s)) }\nprint(len(o))','1 2')
T('lock copies in by push','let m: mutex[[[int]]] = mutex([])\nlet a = [1]\nlock m as s { push(s, a) }\npush(a, 2)\nlock m as s { print(len(s[0])) }','1')
T('lock assign s','let m = mutex(3)\nlock m as s { s = s+4 }\nlock m as s { print(s) }','7')
T('lock return frees','print(g(M { m: mutex(1) }))\nprint("ok")','2 ok','struct M { m: mutex[int] }\nfn g(x: M) -> int {\n\tfor i in 0..3 { lock x.m as s {\n\t\tif i==0 { continue }\n\t\tif i==1 { break }\n\t} }\n\tlock x.m as s { return s+1 }\n\treturn 0\n}')
T('error frees the lock','let m = mutex([1])\nlet t = spawn bad(m)\nwhile atomic_get(z(m))==0 { }\nprint(1)',None,'fn z(m: mutex[[int]]) -> atomic = atomic(1)\nfn bad(m: mutex[[int]]) { lock m as s { s[5] = 1 } }')
# parallel
T('par slot and sum','let out = array(1000, 0)\nvar t: long = 0\nparallel for i in 0..1000 {\n\tout[i] = i*2\n\tt += long(i)\n}\nprint(sum(out))\nprint(t)','999000 499500')
T('par u64 total','var t: u64 = u64(0)\nparallel for i in 0..1000 { t += u64(i) }\nprint(t)','499500')
T('par int total refused','var t = 0\nparallel for i in 0..10 { t += i }',X('FDG0011')); T('par f64 total refused','var t = 0.0\nparallel for i in 0..10 { t += 1.0 }',X('FDG0011'))
T('par wrong slot','let o = array(10, 0)\nparallel for i in 0..9 { o[i+1] = i }',X('FDG0011'))
T('par slot not fresh (alias)','let o = array(10, 0)\nlet b = o\nparallel for i in 0..9 { o[i] = i }\nprint(len(b))',None)
T('par slot given to a call before','let o = array(10, 0)\nf(o)\nparallel for i in 0..9 { o[i] = i }\nprint(o[8])',None,'fn f(a: [int]) { push(a, 1) }')
T('par slot after len sum for','let o = array(10, 1)\nfor x in o { print(x*0) }\nif sum(o)+len(o)>0 { parallel for i in 0..9 { o[i] = i } }\nprint(o[8])','0 0 0 0 0 0 0 0 0 0 8')
T('par push outside','let o = [1]\nparallel for i in 0..9 { push(o, i) }',X('FDG0011')); T('par var outside','var x = 0\nparallel for i in 0..9 { x = i }',X('FDG0011'))
T('par wrapped alias','let xs = [1, 2]\nlet w = [xs]\nparallel for i in 0..2 { w[0][0] += 1 }',X('FDG0011'))
T('par break','parallel for i in 0..9 { break }',X('FDG0012')); T('par return','parallel for i in 0..9 { return }',X('FDG0012'))
T('par continue','let o = array(4, 9)\nparallel for i in 0..4 {\n\tif i==2 { continue }\n\to[i] = i\n}\nprint(join(map(o, x => str(x)), ""))','0193')
T('par first failing item','let a = [1, 2]\nlet o = array(5000, 0)\nparallel for i in 0..5000 { o[i] = i<3000 ? 1 : a[i] }',X('FDG1001'))
T('par first error is by order','let o = array(4000, 0)\nparallel for i in 0..4000 {\n\tassert i<1000, "at "+str(i)\n\to[i] = 1\n}',None)
T('par for x in','let es = map(range(0, 9), i => N { v: i, path: [], sub: none })\nparallel for e in es {\n\te.v += 1\n\te.path = [e.v]\n}\nprint(sum(map(es, e => e.path[0])))','45',NP)
T('par push item field','let es = [N { v: 1, path: [], sub: none }]\nparallel for e in es { push(e.path, 1) }',X('FDG0011'),NP)
T('par same struct twice','let e = N { v: 1, path: [], sub: none }\nlet es = [e, e]\nparallel for x in es { x.v += 1 }',X('FDG1034'),NP)
T('par reads changed field of other','let es = map(range(0, 9), i => N { v: i, path: [], sub: none })\nparallel for i in 0..8 { es[i].v = es[i+1].v }',X('FDG0011'),NP)
T('par row','let r = map(range(0, 100), i => array(10, i))\nparallel for i in 0..len(r) { fill(r[i]) }\nprint(r[99][9])','51','fn fill(row: [int]) { for j in 0..len(row) { row[j] = j+42 } }')
T('par row twice','let q = [0]\nlet r = map(range(0, 100), i => q)\nparallel for i in 0..len(r) { fill(r[i]) }',X('FDG1034'),'fn fill(row: [int]) { for j in 0..len(row) { row[j] = j+42 } }')
T('array(n,[0]) independent rows','let r = array(100, [0])\nr[0][0] = 5\nprint(r[1][0])\nparallel for i in 0..len(r) { fill(r[i]) }\nprint(r[7][0])','0 42','fn fill(row: [int]) { for j in 0..len(row) { row[j] = j+42 } }')
T('row repeat outside range fine','let q = [0]\nlet r = [[1], [2], q, q]\nparallel for i in 0..2 { fill(r[i]) }\nprint(r[1][0]+r[2][0])','42','fn fill(row: [int]) { for j in 0..len(row) { row[j] = j+42 } }')
T('par block','parallel {\n\tlet a = f(1)\n\tlet b = f(2)\n}\nprint(a+b)','30','fn f(x: int) -> int = x*10')
T('par block other line','parallel {\n\tlet a = f(1)\n\tlet b = f(a)\n}\nprint(b)',X('FDG0012'),'fn f(x: int) -> int = x*10')
T('par block first error','parallel {\n\tlet a = f(1)\n\tlet b = f(2)\n}\nprint(a+b)',X('FDG'),'fn f(x: int) -> int {\n\tassert x==0, "line "+str(x)\n\treturn x\n}')
T('par global let','print(g())','6','let T = [1, 2, 3]\nfn g() -> long {\n\tvar t: long = 0\n\tparallel for i in 0..3 { t += long(T[i]) }\n\treturn t\n}')
T('par global var refused','c = 2\nlet o = array(3, 0)\nparallel for i in 0..3 { o[i] = c }\nprint(o[2])',X('FDG'),'var c = 1')
# spawn
T('spawn error in wait','let t = spawn bad()\nprint(wait(t))',X('FDG1001'),'fn bad() -> int {\n\tlet a = [1]\n\treturn a[len(a)]\n}')
T('spawn error only ends task','let t = spawn bad()\nprint("alive")',None,'fn bad() -> int {\n\tlet a = [1]\n\treturn a[len(a)]\n}')
T('spawn T! wait','let t = spawn f(1)\nif let x = wait(t) { print(x) } else e { print(e) }','no','fn f(x: int) -> int! {\n\tif x==1 { fail("no") }\n\treturn x\n}')
T('spawn fn variable','let k = 3\nlet f: fn(int) -> int = x => x*k\nlet t = spawn f(4)\nprint(wait(t))','12')
T('spawn no call','let t = spawn 3',X('FDG0012')); T('spawn stmt drop result','spawn f()',None,'fn f() -> int = 1')
T('main waits for tasks','spawn f()','late','use time\nfn f() {\n\ttime.sleep(0.05)\n\tprint("late")\n}')
T('exit in task','spawn f()\nlet c: chan[int] = channel(1)\nreceive(c)',None,'fn f() { exit(3) }')
T('map wait','let ts = map(range(0, 9), i => spawn f(i))\nprint(sum(map(ts, t => wait(t))))','72','fn f(i: int) -> int = i*2')
T('cancel twice','let c: chan[int] = channel(1)\nlet t = spawn f(c)\nprint(cancel(t))\nprint(cancel(t))\nclose(c)\nprint(wait(t))\nprint(cancel(t))\nprint(cancelled())','true false true false false','fn f(c: chan[int]) -> bool {\n\treceive(c)\n\treturn cancelled()\n}')
T('cancelled in parallel, not in spawn','let c: chan[int] = channel(1)\nlet t = spawn f(c)\ncancel(t)\nclose(c)\nprint(wait(t))','20','fn q() -> bool = cancelled()\nfn f(c: chan[int]) -> int {\n\treceive(c)\n\tlet o = array(20, 0)\n\tparallel for i in 0..20 { o[i] = cancelled() ? 1 : 0 }\n\tlet s = spawn q()\n\treturn int(sum(o))+(wait(s) ? 100 : 0)\n}')
# channels
T('chan n>=1','let c: chan[int] = channel(0)\nsend(c, 1)',X('FDG')); T('chan type','let c = channel(1)',X('FDG'))
T('chan close leftovers','let c: chan[int] = channel(3)\nsend(c, 1)\nsend(c, 2)\nclose(c)\nfor x in c { print(x) }\nprint(receive(c)==none)','1 2 true')
T('send closed','let c: chan[int] = channel(1)\nclose(c)\nsend(c, 1)',X('FDG1019')); T('close closed','let c: chan[int] = channel(1)\nclose(c)\nclose(c)',X('FDG1019'))
T('deadlock recv','let c: chan[int] = channel(1)\nreceive(c)',X('FDG1020')); T('deadlock relock','let m = mutex(1)\nlock m as a { lock m as b { print(b) } }',X('FDG1020'))
T('chan of optional','let c: chan[int?] = channel(1)',None)
T('chan enum','let c: chan[K] = channel(2)\nsend(c, Stop)\nclose(c)\nfor k in c { match k {\n\tGo => print("go")\n\tStop => print("stop")\n} }','stop',NP)
T('task == refused','let t = spawn f()\nprint(t==t)',X('FDG0012'),'fn f() -> int = 1'); T('print chan refused','let c: chan[int] = channel(1)\nprint(c)',X('FDG0012')); T('mutex == refused','let m = mutex(1)\nprint(m==m)',X('FDG0012')); T('atomic print refused','let m = atomic(1)\nprint(m)',X('FDG0012'))
# atomics
T('atomic ops','let a = atomic(5)\nprint(atomic_add(a, 2))\nprint(atomic_cas(a, 7, 1))\nprint(atomic_cas(a, 7, 2))\nprint(atomic_get(a))\natomic_set(a, 9)\nprint(atomic_get(a))','7 true false 1 9')
T('atomics','let a = atomics(4)\nparallel for i in 0..4000 { atomic_add(a, i%4, i) }\nprint(len(a))\nprint(atomic_get(a, 3))\nprint(atomic_cas(a, 0, 1998000, 1))','4 2001000 true')
T('atomics range','let a = atomics(4)\natomic_add(a, 4, 1)',X('FDG1001')); T('atomics neg range','let a = atomics(4)\nprint(atomic_get(a, -1))',X('FDG1001'))
T('atomics 0','print(len(atomics(0)))',None)
# freeze
T('freeze change','let a = freeze([1, 2])\na[0] = 3',X('FDG1029')); T('freeze push in fn','f(freeze([1, 2]))',X('FDG1029'),'fn f(a: [int]) { push(a, 1) }')
T('freeze field and map','let a = freeze(N { v: 1, path: [], sub: none })\na.v = 3',X('FDG1029'),NP); T('freeze map store','let m = freeze({"a": 1})\nm["b"] = 2',X('FDG1029'))
T('freeze is a copy','let a = [1, 2]\nlet b = freeze(a)\na[0] = 9\nprint(b[0])\nlet c = copy(b)\nc[0] = 4\nprint(c[0])','1 4')
T('freeze sort','let a = freeze([2, 1])\nsort(a)',X('FDG1029')); T('freeze pop','let a = freeze([2, 1])\npop(a)',X('FDG1029')); T('freeze reverse','let a = freeze([2, 1])\nreverse(a)',None); T('freeze remove key','let m = freeze({"a": 1})\nremove(m, "a")',X('FDG1029')); T('freeze insert','let a = freeze([2, 1])\ninsert(a, 0, 1)',X('FDG1029')); T('freeze empty push','let e: [int] = []\nlet a = freeze(e)\npush(a, 1)',X('FDG1029')); T('freeze empty map','let e: {str: int} = {}\nlet a = freeze(e)\na["x"] = 1',X('FDG1029'))
T('freeze nested','let a = freeze([[1], [2]])\npush(a[1], 1)',X('FDG1029')); T('freeze fn refused','let f: fn(int) -> int = x => x\nlet a = freeze([f])',X('FDG0012'))
T('freeze holds mutex','let a = freeze([mutex(1)])\nlock a[0] as s { s += 1 }\nlock a[0] as s { print(s) }','2')
T('freeze to task','let a = freeze(range(0, 1000))\nlet ts = map(range(0, 4), i => spawn f(a))\nprint(sum(map(ts, t => wait(t))))','1998000','fn f(a: [int]) -> int = int(sum(a))')
T('freeze sort changed in task','let a = freeze([3, 1])\nlet t = spawn f(a)\nwait(t)',X('FDG1029'),'fn f(a: [int]) { a[0] = 1 }')
# moves
T('move fresh send','let c: chan[[int]] = channel(4)\nfor k in 0..3 {\n\tlet b = array(3000, 0)\n\tfor i in 0..3000 { b[i] = k }\n\tsend(c, b)\n}\nclose(c)\nvar t: long = 0\nfor b in c {\n\tb[0] = 100\n\tt += sum(b)\n}\nprint(t)','9297')
T('send twice same array','let c: chan[[int]] = channel(4)\nlet b = array(3000, 1)\nsend(c, b)\nsend(c, b)\nclose(c)\nvar t: long = 0\nfor x in c {\n\tt += sum(x)\n\tx[0] = 50\n}\nprint(t)','6000')
# rings
T('ring','let r: ring[int] = ring(4)\nprint(ring_write(r, [1, 2, 3, 4, 5]))\nprint(len(r))\nprint(ring_push(r, 9))\nlet o = array(3, 0)\nprint(ring_read(r, o))\nprint(o[2])\nprint(ring_pop(r)??-1)\nprint(ring_pop(r)??-1)\nprint(ring_read(r, o))','4 4 false 3 3 4 -1 0')
T('ring size 3 and 1','let r: ring[int] = ring(3)\nprint(ring_write(r, [1, 2, 3, 4, 5]))\nlet q: ring[int] = ring(1)\nprint(ring_push(q, 1))\nprint(ring_push(q, 1))','3 true false')
T('ring 0','let r: ring[int] = ring(0)\nprint(ring_push(r, 1))',None); T('ring str refused','let r: ring[str] = ring(3)',X('FDG0012')); T('ring enum','let r: ring[K] = ring(3)\nring_push(r, Stop)\nprint(ring_pop(r)??Go)','Stop',NP); T('ring type','let r = ring(3)',X('FDG'))
# graphs
T('graph order','let a = [1]\nlet g = graph()\nprint(job(g, () => dbl(a)))\nprint(job(g, () => inc(a)))\nfor i in 0..3 { run(g) }\nprint(a[0])','0 1 15','fn dbl(a: [int]) { a[0] = a[0]*2 }\nfn inc(a: [int]) { a[0] = a[0]+1 }')
T('graph alias order','let a = [1]\nlet w = [a]\nlet g = graph()\njob(g, () => dbl(w[0]))\njob(g, () => inc(a))\nfor i in 0..3 { run(g) }\nprint(a[0])','15','fn dbl(a: [int]) { a[0] = a[0]*2 }\nfn inc(a: [int]) { a[0] = a[0]+1 }')
T('graph bad after','let g = graph()\njob(g, () => f(), [3])',X('FDG1030'),'fn f() { }'); T('graph global var refused','let g = graph()\njob(g, () => f())\nrun(g)',X('FDG0012'),'var c = 1\nfn f() { c += 1 }')
T('graph error skips dependents','let g = graph()\nlet a = job(g, () => bad())\njob(g, () => say("dep"), [a])\njob(g, () => say("free"))\nrun(g)',None,'fn bad() { assert false, "bad" }\nfn say(s: str) { print(s) }')
T('graph number captured by copy','var n = 1\nlet g = graph()\njob(g, () => say(n))\nn = 5\nrun(g)','1','fn say(s: int) { print(s) }')
T('job in parallel refused','let g = graph()\nparallel for i in 0..3 { run(g) }',X('FDG0012')); T('empty graph','let g = graph()\nrun(g)\nprint(1)','1')
T('graph with parallel inside','let v = array(1000, 1)\nlet o = atomics(1)\nlet g = graph()\njob(g, () => f(v, o))\njob(g, () => f(v, o))\nrun(g)\nprint(atomic_get(o, 0))','2000','fn f(v: [int], o: atomics) { parallel for i in 0..1000 { atomic_add(o, 0, v[i]) } }')
for w,c in (('go f(1)','go'),('let t = thread::spawn(|| f(1))','ts'),('let t = tokio::spawn(f(1))','tk')): T('habit '+c,w,X('FDG0003'),'fn f(x: int) -> int = x')
for w,c in (('let r = await t','await'),('let r = t.await','.await'),('let r = t.join()','join'),('let r = t.join().unwrap()','join unwrap')): T('habit '+c,'let t = spawn f(1)\n'+w,X('FDG0003'),'fn f(x: int) -> int = x')
for w in ('let c = make(chan int, 10)','let c = mpsc::channel()','let c = sync_channel(10)','let c: chan int = channel(1)','let c: Sender<int> = channel(1)','let m = Mutex::new(1)','let m = AtomicI64::new(0)','select { }','let m = mutex(1)\nm.lock()','let c: chan[int] = channel(1)\nc <- 1','let c: chan[int] = channel(1)\nlet x = <-c','let c: chan[int] = channel(1)\nc.send(1)','let c: chan[int] = channel(1)\nlet x = c.recv()','let a = atomic(0)\na.fetch_add(1)'): T('habit '+w.split('\n')[-1],w,X('FDG0003'))
def run(c):
    try: r=subprocess.run(c,capture_output=True,timeout=60)
    except subprocess.TimeoutExpired: return 'timeout'
    o=(r.stdout+r.stderr).decode('utf8','replace'); m=re.search(r'"code":"(FDG[01]\d+)","message":"((?:[^"\\]|\\.)*)',o)
    return m[1]+': '+m[2] if m else ' '.join(o.split())[:300]+(f' (exit {r.returncode})' if r.returncode else '')
def one(k):
    i,(n,src,w)=k; f=f'{i}.fdg'; open(f,'w').write(src); a=[run([F,'run',f]),run([F,'run','--interpret',f])]
    b=run([F,'build','--release',f,'-o',f'{i}x']); a.append(run([f'./{i}x']) if os.path.exists(f'{i}x') else b); return n,w,a
with ThreadPoolExecutor(4) as ex: R=list(ex.map(one,enumerate(L)))
for n,w,a in R:
    ok='?' if w is None else 'ok' if (a[0].startswith(w[1]) if isinstance(w,tuple) else a[0]==w) else 'BAD'
    same=len(set(a))==1
    if ok!='ok' or not same: print(ok,'' if same else 'MODES DIFFER',n,'| want',w,'| got',a[0][:260] if same else a)
print(len(R),'cases,',sum(1 for r in R if r[1] is not None),'with a claim')
