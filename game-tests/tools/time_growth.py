"""time_growth.py COMPILER [PART]: how the time of a loop over n things grows. Each program runs with n, 4n and 16n; a step of 4 that
costs more than 7 times the processor time is listed (4 is linear, 16 is a square). MODES=release,run,interpret. N0=first n."""
import sys,os,subprocess,tempfile,resource,concurrent.futures as cf
C=os.path.abspath(sys.argv[1]); PART=sys.argv[2] if len(sys.argv)>2 else ''; MODES=os.environ.get('MODES','release').split(','); N0=int(os.environ.get('N0','3000'))
E={k:v for k,v in os.environ.items() if not k.endswith('_BASE_URL')}; E['FLEDGE_THREADS']='1'
H='''use json
struct Row { name: str, tags: {str: int}, k: int }
struct Tab { rows: [Row], texts: [str], big: [[int]], maps: {int: {int: int}}, by: {str: Row}, t: str, one: Row?, q: [Row] }
struct Node { kids: [Node], v: int }
fn row(i, r: int) -> Row = Row { name: str(i), tags: {"a": i, "b": r}, k: i }
fn tab() -> Tab = Tab { rows: [], texts: [], big: [], maps: {}, by: {}, t: "", one: none, q: [] }
fn put(t: Tab, i: int) { t.maps[i] = {i: 1} }
fn each(a: [Row], f: fn(Row)) { for x in a { f(x) } }
fn may(i: int) -> int! {
	let m = {i: 1}
	if i%2 == 0 { fail("odd") }
	return len(m)
}
'''
P={
'mutex replaced':'let l = map(range(0, n), i => mutex(i))\nfor i in 0..n*4 { l[i*7%n] = mutex(i) }\nk = len(l)',
'channel map':'let l: {int: chan[int]} = {}\nfor i in 0..n*4 { let c: chan[int] = channel(1)\nl[i%n] = c }\nk = len(l)',
'tasks':'let l = map(range(0, n/10), i => spawn row(i, 1))\nfor x in l { k += wait(x).k%2 }',
'functions kept':'let l: [fn(int) -> int] = []\nfor i in 0..n*4 { push(l, x => x+i) }\nfor g in l { k = g(k)%1000 }',
'functions replaced':'let l: [fn(int) -> int] = []\nfor i in 0..n { push(l, x => x+i) }\nfor i in 0..n*4 { l[i*7%n] = x => x+i }\nfor g in l { k = g(k)%1000 }',
'text by byte':'let s = join(map(range(0, n*4), i => str(i)), ",")\nfor i in 0..len(s) { if s[i] == 44 { k += 1 } }',
'text by find':'let s = join(map(range(0, n*4), i => str(i)), ",")\nvar at = 0\nwhile at < len(s) {\nlet e = find(s[at..min(at+40, len(s))], ",")\nif e < 0 { break }\nk += e\nat += e+1\n}',
'text cut from front':'var s = join(map(range(0, n), i => str(i)), ",")\nwhile len(s) > 8 { s = s[5..]\nk += 1 }',
'lines':'let s = join(map(range(0, n*4), i => str(i)), "\\n")\nfor l in split(s, "\\n") { k += len(l) }',
'bytes':'var a: [u8] = []\nfor i in 0..n*8 { push(a, i&127) }\nk = len(str(a))',
'parse back':'t.rows = map(range(0, n), i => row(i, 0))\nlet s = json.write(t.rows)\nlet b = json.read([Row], s) ?? []\nk = len(b)',
'unique':'t.texts = map(range(0, n*4), i => str(i%n))\nk = len(unique(t.texts))',
'keys each time':'for i in 0..100 { t.maps[i] = {i: 1} }\nfor i in 0..n { k += len(keys(t.maps))%7 }',

'queue map':'for i in 0..n { t.maps[i] = {i: 1} }\nfor i in n..n*5 { t.maps[i] = {i: 1}\nremove(t.maps, i-n) }',
'dfs':'let g = map(range(0, n), i => [(i*2+1)%n, (i*2+2)%n])\nlet seen = array(n, false)\nlet st = [0]\nwhile len(st) > 0 {\nlet x = pop(st)\nif seen[x] { continue }\nseen[x] = true\nfor y in g[x] { push(st, y) }\nk += 1\n}',
'copies':'t.rows = map(range(0, n), i => row(i, 0))\nfor r in 0..4 { let c = map(t.rows, x => Row { name: x.name, tags: copy(x.tags), k: r })\nt.rows = c }',
'delete maps':'for i in 0..n { t.maps[i] = {i: 1} }\nfor i in 0..n { delete t.maps[i]\nt.maps[i] = {i: 2} }',
'errors with data':'for i in 0..n { t.maps[i] = {i: may(i) ?? 0} }',
'nested rounds':'for i in 0..n {\nlet g: {int: {int: int}} = {}\nfor j in 0..20 { g[j%5] = {j: i} }\nk += len(g)\n}',
'two levels':'for i in 0..n/20 { t.big = map(range(0, 40), j => array(1030, j))\nfor j in 0..20 { t.maps[i*20+j] = {j: i} } }',
'rows of map':'for r in 0..4 { t.rows = map(range(0, n), i => row(i, r)) }',
'field':'t.rows = map(range(0, n), i => row(i, 0))\nfor r in 0..4 { for x in t.rows { x.tags = {"c": r} } }',
'text field':'t.rows = map(range(0, n), i => row(i, 0))\nfor r in 0..4 { for x in t.rows { x.name = $"{r} {x.k}" } }',
'long texts':'let w = join(map(range(0, 500), i => "0123456789"), "")\nt.texts = map(range(0, n/10), i => w)\nfor r in 0..n { t.texts[r*7%len(t.texts)] = w+str(r) }',
'push pop':'for r in 0..4 {\nfor i in 0..n { push(t.rows, row(i, r)) }\nfor i in 0..n { let x = pop(t.rows)\nk += x.k%3 }\n}',
'pop front':'for i in 0..n { push(t.rows, row(i, 0)) }\nfor i in 0..n { let x = pop(t.rows)\npush(t.q, x) }\nk = len(t.q)',
'swap remove':'for i in 0..n { push(t.rows, row(i, 0)) }\nfor i in 0..n { let j = i*7%len(t.rows)\nt.rows[j] = t.rows[len(t.rows)-1]\npop(t.rows) }',
'map put remove':'for r in 0..4 {\nfor i in 0..n { t.maps[i] = {i: r} }\nfor i in 0..n { remove(t.maps, i) }\n}',
'map put in fn':'for r in 0..4 { for i in 0..n { put(t, i) } }',
'map of rows':'for r in 0..4 { for i in 0..n { t.by[str(i)] = row(i, r) } }',
'map oldest out':'for i in 0..n*4 {\nt.maps[i] = {i: 1}\nif i >= n { remove(t.maps, i-n) }\n}',
'optional':'for i in 0..n*4 { t.one = row(i, i) }',
'window':'for i in 0..n*4 {\npush(t.q, row(i, 1))\nif len(t.q) > 100 { t.q = t.q[50..] }\n}',
'filter each round':'t.rows = map(range(0, n), i => row(i, 0))\nfor r in 0..8 { t.rows = filter(t.rows, x => x.k%8 != r) }',
'big arrays':'for i in 0..n/4 { push(t.big, array(1100, i)) }\nfor i in 0..n { t.big[i*7%len(t.big)] = array(1100, i) }',
'arrays grow':'for i in 0..n/8 { push(t.big, array(0, 0)) }\nfor i in 0..n/8 { for j in 0..1100 { push(t.big[i], j) } }',
'callback':'t.rows = map(range(0, n), i => row(i, 0))\neach(t.rows, x => put(t, x.k))',
'callback replace':'t.rows = map(range(0, n), i => row(i, 0))\nfor r in 0..4 { each(t.rows, x => put(t, x.k)) }',
'errors':'for i in 0..n*4 { k += may(i) ?? 1 }',
'local maps':'for i in 0..n*4 { let m = {i: i}\nk += len(m) }',
'locals kept':'var m = {0: 0}\nfor i in 0..n*4 { m = {i: i, 1: 2} }\nk = len(m)',
'text add':'var s = ""\nfor i in 0..n*4 { s += "abc" }\nk = len(s)',
'field add':'for i in 0..n*4 { t.t += "abc" }\nk = len(t.t)',
'item add':'push(t.texts, "")\nfor i in 0..n { t.texts[0] += "abc" }\nk = len(t.texts[0])',
'nodes':'let root = Node { kids: [], v: 0 }\nfor r in 0..4 { root.kids = map(range(0, n), i => Node { kids: [Node { kids: [], v: i }], v: r }) }\nk = len(root.kids)',
'chain':'var h = Node { kids: [], v: 0 }\nfor i in 0..n*2 { h = Node { kids: [h], v: i } }\nk = h.v',
'parallel':'for r in 0..4 { let l = array(n, 0)\nparallel for i in 0..n { l[i] = len(row(i, r).name) }\nk += l[0] }',
'parallel map put':'t.rows = map(range(0, n), i => row(i, 0))\nfor r in 0..4 { for x in t.rows { x.tags["z"] = r\nx.tags[str(r)] = 1 } }',
'delete':'for r in 0..4 {\nvar es: [Row] = []\nfor i in 0..n { push(es, row(i, r)) }\nfor x in es { delete x }\n}',
'split':'let w = join(map(range(0, n*4), i => str(i)), ",")\nt.texts = split(w, ",")\nk = len(t.texts)',
'sort rows':'t.rows = map(range(0, n), i => row(i*7919%n, 0))\nsort_by(t.rows, x => x.k)',
'group':'let g: {int: [Row]} = {}\nfor i in 0..n*2 {\nlet x = row(i, 0)\nif has(g, i%97) { push(g[i%97], x) } else { g[i%97] = [x] }\n}\nk = len(g)',
'mutex rows':'let l = map(range(0, n), i => mutex(i))\nk = len(l)',
'channels':'for i in 0..n { let c: chan[int] = channel(1)\nsend(c, i)\nk += receive(c) ?? 0 }',
'json':'t.rows = map(range(0, n), i => row(i, 0))\nlet s = json.write(t.rows)\nk = len(s)',
}
def prog(b): return H+'fn main() {\n\tlet n = int(args()[0])\n\tlet t = tab()\n\tvar k = 0\n'+b+'\n\tprint(k, len(t.rows), len(t.maps))\n}\n'
def cpu(c,n,lim=60):
    r,w=os.pipe(); pid=os.fork()
    if not pid:
        try:
            resource.setrlimit(resource.RLIMIT_CPU,(lim,lim)); d=os.open('/dev/null',os.O_WRONLY); os.dup2(d,1); os.dup2(w,2); os.close(r); os.environ.clear(); os.environ.update(E); os.execvp(c[0],c+[str(n)])
        finally: os._exit(99)
    os.close(w); err=b''
    while b:=os.read(r,65536): err=(err+b)[-300:]
    os.close(r); _,st,u=os.wait4(pid,0); return (u.ru_utime+u.ru_stime, err.decode(errors='replace') if st and os.WIFEXITED(st) else '')
def one(a):
    m,name=a
    with tempfile.TemporaryDirectory() as d:
        f=d+'/p.fdg'; open(f,'w').write(prog(P[name])); c=[C,'run']+(['--interpret'] if m=='interpret' else [])+[f]
        if m=='release':
            r=subprocess.run([C,'build','--release',f,'-o',d+'/p'],capture_output=True,text=True,env=E)
            if r.returncode: return m,name,'refused',(r.stdout+r.stderr)[:260].split('"code"',1)[-1]
            c=[d+'/p']
        base=min(cpu(c,1)[0] for _ in range(3)); v=[]
        for n in (N0,N0*4,N0*16):
            t=[cpu(c,n) for _ in range(2 if n<N0*16 else 1)]
            if t[0][1]: return m,name,'stops',t[0][1]
            v.append(max(min(x[0] for x in t)-base,.0005))
            if v[-1]>30: break
        q=[b/a for a,b in zip(v,v[1:])]
        return m,name,'SQUARE' if any(x>7 and v[i+1]>.03 for i,x in enumerate(q)) else 'ok',' '.join(f'{x:.3f}' for x in v)
if __name__=='__main__':
    n={}
    with cf.ThreadPoolExecutor(int(os.environ.get('J','2'))) as px:
        for r in px.map(one,[(m,k) for m in MODES for k in P if PART in k]):
            n[r[2]]=n.get(r[2],0)+1
            if r[2]!='ok' or os.environ.get('SHOW'): print(*r,flush=True)
    print(n)
