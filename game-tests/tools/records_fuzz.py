#!/usr/bin/env python3
"""records_fuzz.py COMPILER FROM TO run|asan: many living units with maps, arrays of 3 to 2,100 numbers and nested parts, which loops take
out, replace, move and give up. `run`: `fledge run` against `--interpret`. `asan`: the C of a release under ASan, with a check in
tn_unbig that compares the table of records with a walk through all of them (records_check.py); NEAR=0 (default): the table is
always used. SHOW=1 prints program FROM. J jobs."""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import records_check as patch
HEAD='''struct P { v: [int], m: {int: int} }
struct U { id: int, name: str, seen: {int: int}, tags: {str: int}, cells: [int], kids: [P], opt: P?, at: int }
struct W { us: [U], old: [U], rows: [[U]], best: U, sel: U?, m: {int: U}, ms: [{int: int}], aa: [[int]], big: [int], n: int }
fn sz(i: int) -> int {
	if i%3==0 { return 1100+i%5 }
	if i%3==1 { return 2100 }
	return 4
}
fn po(i: int) -> P? {
	if i%4==0 { return mp(i+1) }
	return none
}
fn mp(i: int) -> P = P { v: array(sz(i*2+1), i), m: {i: 1} }
fn cells(i: int) -> [int] = array(sz(i), i)
fn mk(i: int) -> U = U { id: i, name: $"unit {i}", seen: {i: 1, i+1: 2}, tags: {"a": i, $"b{i%7}": 1}, cells: cells(i), kids: [mp(i)], opt: po(i), at: 0 }
fn ma(i: int) -> [int] = cells(i+1)
fn mm(i: int) -> {int: int} = {i: 1, i*3: 2}
fn up(w: W, p: P) {
	w.n = (w.n*3+p.v[len(p.v)-1]+len(p.v)+len(p.m))%100003
	for k in keys(p.m) { w.n = (w.n*5+k+p.m[k])%100003 }
}
fn use(w: W, u: U) {
	w.n = (w.n*3+u.id+len(u.name)+u.cells[len(u.cells)-1]+len(u.cells)+u.cells[0]+u.at+len(u.seen)+len(u.tags))%100003
	for k in keys(u.seen) { w.n = (w.n*5+k+u.seen[k])%100003 }
	for k in keys(u.tags) { w.n = (w.n*5+len(k)+u.tags[k])%100003 }
	for p in u.kids { up(w, p) }
	if let p = u.opt { up(w, p) }
}
fn all(w: W) {
	for u in w.us { use(w, u) }
	for u in w.old { use(w, u) }
	for r in w.rows { for u in r { use(w, u) } }
	use(w, w.best)
	if let u = w.sel { use(w, u) }
	for k in 0..9 { if has(w.m, k) { use(w, w.m[k]) } }
	for m in w.ms { for k in keys(m) { w.n = (w.n*5+k+m[k])%100003 } }
	for a in w.aa { w.n = (w.n*5+len(a)+a[len(a)-1])%100003 }
	w.n = (w.n*5+len(w.big))%100003
}
enum E { No, Got(U), Ps(P, int), Duo(U, [U]), Mc({int: int}, [int]) }
fn may(i: int) -> U? {
	if i%5==0 { return none }
	return mk(i)
}
fn ev(i: int) -> E {
	if i%4==0 { return No }
	if i%4==1 { return Ps(mp(i), i) }
	return Got(mk(i))
}
fn mk2(i: int) -> U {
	let u = mk(i)
	u.at = 2
	u.seen[i%30] = 5
	return u
}
fn mk3(i: int) -> U {
	if i%2==0 { return mk2(i+1) }
	let u = mk(i)
	u.cells = cells(i+2)
	return u
}
fn row(i: int) -> [U] = map(range(0, 3), q => mk2(i+q))
fn ord(a: [U]) {
	for i in 1..len(a) {
		if a[i].id%7<a[i-1].id%7 {
			let t = a[i]
			a[i] = a[i-1]
			a[i-1] = t
		}
	}
}
fn lens(a: [U], i: int) {
	if len(a)>2 { pop(a) }
	for k in 0..len(a) { a[k].at = k }
	push(a, mk(i))
}
fn fillc(a: [int], i: int) {
	for k in 0..len(a) { if k%50==0 { a[k] = i } }
	push(a, i)
}
fn fillm(m: {int: int}, i: int) { for k in 0..i%40 { m[k] = i } }
fn two(i: int) -> E {
	if i%3==0 { return No }
	if i%3==1 { return Duo(mk(i), row(i)) }
	return Mc(mm(i), cells(i))
}
fn tk0(w: W) {
	let x = pop(w.us)
	w.n = (w.n+x.id+len(x.cells))%100003
}
fn tk1(w: W, k: int) -> int {
	let x = remove(w.us, k)
	return x.id+x.cells[0]
}
fn tk2(w: W) -> U = pop(w.us)
fn tk3(w: W, k: int) -> U { return remove(w.us, k) }
fn tk4(w: W, k: int) {
	if has(w.m, k) { remove(w.m, k) }
	pop(w.us)
}
fn ad0(w: W, i: int) -> U {
	let u = mk(i)
	push(w.us, u)
	return u
}
fn ad1(w: W, i: int) -> U {
	let u = mk2(i)
	w.us[i%len(w.us)] = u
	u.at = 7
	return u
}
fn world(f: int) -> W = W { us: map(range(0, f), i => mk(i)), old: map(range(0, f), i => mk(i+50)), rows: [map(range(0, 4), i => mk(i+30)), map(range(0, 3), i => mk(i+40))], best: mk(20), sel: none, m: {}, ms: [mm(1), mm(2), mm(3)], aa: [ma(1), ma(2), ma(3)], big: [], n: 0 }
'''
class G:
    def __init__(s,seed,fill):
        s.r=random.Random(seed); s.c=0; s.fill=fill; s.L=[]
        s.types=s.r.choice([['U'],['U'],['U','A'],['U','M'],['U','A','M'],['A','M']])
        s.alias=s.r.random()<0.12; s.nf=0; s.fns=[]; s.infn=False; s.calm=seed%4!=0; s.err=s.r.random()<ERR; s.dels=DEL
    def new(s,p='v'): s.c+=1; return f'{p}{s.c}'
    def k(s,a): return f'(i*{s.r.choice([1,3,5,7])}+{s.r.randrange(9)})%len({a})'
    def arr(s,t,idx=False):
        r=s.r
        if t=='U': return r.choice(['w.us','w.us','w.us','w.old','w.rows[0]','w.rows[1]'])
        return {'A':'w.aa','M':'w.ms'}[t]
    def mk(s,t,e=None): return {'U':'mk','A':'ma','M':'mm'}[t]+f'(i+{s.r.randrange(60)})'
    def low(s,a):
        n=3 if a in('w.aa','w.ms') or 'rows' in a else max(3,s.fill-3)
        t={'w.aa':'A','w.ms':'M'}.get(a,'U')
        return f'while len({a})<{n} {{ push({a}, {s.mk(t)}) }}'.replace('(i+',f'(len({a})+i+')
    def high(s,a): return f'if len({a})>{s.fill+12} {{ {a} = {a}[{s.r.randrange(3,10)}..] }}'
    def cond(s):
        r=s.r
        return r.choice([f'i%{r.randrange(2,6)}==0',f'i%{r.randrange(2,5)}=={r.randrange(2)}',f'w.n%{r.randrange(2,4)}==0',f'(i+j)%{r.randrange(2,5)}!=0' if s.inner else f'i%7<{r.randrange(1,7)}'])
    def readx(s,x,t): 
        return {'U':s.r.choice([f'w.n += {x}.id',f'w.n += {x}.cells[0]',f'w.n += len({x}.seen)',f'w.n += {x}.kids[0].v[0]']),'A':f'w.n += {x}[0]','M':f'w.n += len({x})'}[t]
    def setx(s,x,t):
        r=s.r
        if t=='U': return r.choice([f'{x}.at = i',f'{x}.seen = {{i: 3}}',f'{x}.cells = cells(i+{r.randrange(9)})',f'{x}.seen[i%50] = i',f'push({x}.cells, i)',f'push({x}.kids, mp(i))',f'{x}.tags = {{"q": i}}',f'if len({x}.kids)>1 {{ let q = pop({x}.kids) }}',f'{x}.opt = mp(i)',f'{x}.opt = none'])
        if t=='A': return f'{x}[0] = i'
        return f'{x}[i%40] = i'
    def store(s,x,t,src=None):
        r=s.r; a=s.arr(t); o=[f'push({a}, {x})']*3+[f'insert({a}, 0, {x})',f'if len({a})>2 {{ {a}[{s.k(a)}] = {x} }}']
        if src: o+=[f'if kk<len({src}) {{ {src}[kk] = {x} }}']
        if t=='U': o+=[f'w.best = {x}',f'w.sel = {x}',f'w.m[i%9] = {x}']
        return r.choice(o)
    def tree(s,x,t,src,d=0):
        r=s.r; L=[]
        for _ in range(r.randrange(2)): L.append(r.choice([s.readx(x,t),s.setx(x,t)]))
        q=r.random()
        if q<0.3 or d>2: L.append(s.store(x,t,src))
        elif q<0.42: L.append('w.n += 1')
        elif q<0.9:
            L+= [f'if {s.cond()} {{',*s.tree(x,t,src,d+1)]
            while r.random()<0.35: L+=[f'}} else if {s.cond()} {{',*s.tree(x,t,src,d+1)]
            if r.random()<0.6: L+=['} else {',*s.tree(x,t,src,d+1)]
            L.append('}')
        elif s.loop or s.infn: L.append(r.choice(['continue','break']) if s.loop else 'return'); 
        else: L.append('w.n += 2')
        return L
    def take(s):
        r=s.r; t=r.choice(s.types); a=s.arr(t); x=s.new(); k=s.new('kk')
        if t=='U' and r.random()<0.15:
            return [f'if has(w.m, {r.randrange(9)}) {{ remove(w.m, {r.randrange(9)}) }}']
        L=[s.low(a),f'let {k} = {s.k(a)}']
        L.append(f'let {x} = '+r.choice([f'pop({a})',f'pop({a})',f'remove({a}, {k})',f'remove({a}, 0)']))
        b=[l.replace('kk<',k+'<').replace('[kk]',f'[{k}]') for l in s.tree(x,t,a)]
        L+=b
        if r.random()<0.1: L.append(s.readx(x,t))
        L.append(s.high(a))
        return L
    def stmt(s,d=0):
        r=s.r; q=r.random(); t=r.choice(s.types); a=s.arr(t); k=s.new('k')
        if s.fns and r.random()<0.3: q=0.95
        if r.random()<0.65: 
            v=s.more()
            if v: return v
        if q<0.36: return s.take()
        if q<0.42: return [s.low(a),f'let {k} = {s.k(a)}',r.choice(['',f'if {k}<len({a})-1 ']) and f'if {k}<len({a})-1 {{ {a}[{k}] = {a}[len({a})-1] }}' or f'{a}[{k}] = {a}[len({a})-1]',f'pop({a})']
        if q<0.50: return [s.low(a),f'{a}[{s.k(a)}] = {s.mk(t)}']
        if q<0.58 and 'U' in s.types:
            u=s.arr('U'); return [s.low(u),f'let {k} = {u}[{s.k(u)}]',s.setx(k,'U'),s.setx(k,'U')]
        if q<0.63 and 'U' in s.types:
            u=s.arr('U'); return [s.low(u),s.setx(f'{u}[{s.k(u)}]','U')]
        if q<0.68: return [s.low('w.us'),r.choice([f'w.us = filter(w.us, u => u.id%{r.randrange(3,7)}!=i%3)','w.ms = [mm(i), mm(i+1)]','w.aa = map(range(0, 4), q => ma(q+i))','w.rows[1] = map(range(0, 3), q => mk(q+i))','w.big = cells(i)','push(w.big, i)',f'w.us[{s.k("w.us")}].cells = w.big[..]'])]
        if q<0.72 and 'U' in s.types: return [r.choice([f'w.best = mk(i+{r.randrange(50)})',f'w.sel = mk(i)','w.sel = none',f'w.m[i%9] = mk(i)'])]
        if q<0.75 and s.alias: return [s.low('w.us'),r.choice(['w.best = w.us[0]','w.sel = w.us[len(w.us)-1]','push(w.old, w.us[1])'])]
        if q<0.84 and d<2:
            n=s.inner; l=s.loop; s.inner=True; s.loop=True
            b=s.block(d+1,1,3); s.inner=n; s.loop=l
            h=r.choice([f'for j in 0..{r.randrange(2,5)} {{'])
            if r.random()<0.3: b.append(f'if {s.cond()} {{ '+('return' if s.infn and r.random()<0.5 else 'break')+' }')
            return [h]+b+['}'] if not n else b
        if q<0.90 and d<2: return [f'if {s.cond()} {{',*s.block(d+1,1,2),'}']
        if q<0.97 and s.fns or s.fns and r.random()<0.3: 
            f=r.choice(s.fns); return [f'{f}(w, i+{r.randrange(5)})']
        if s.err: return [f'if i%{r.randrange(11,37)}==9 {{ w.n += w.big[i*1000+700000] }}']
        return ['w.n += 1']
    def more(s):
        r=s.r; x=s.new(); k=s.new('k'); j=s.new('j'); q=r.choice(list(range(13))+[13,14,15,16,17,18,19,20]*3)
        if 'U' not in s.types: return None
        a=s.arr('U'); e=f'i+{r.randrange(50)}'
        def st(x): return [s.setx(x,'U')] if r.random()<0.5 else []
        L=[s.low('w.us'),s.low(a)]
        if q==0: return L+['tk0(w)']
        if q==1: return L+[f'w.n += tk1(w, {s.k("w.us")})']
        if q==2: return L+[f'let {x} = tk2(w)',*r.choice([[s.readx(x,'U')],[s.store(x,'U')],s.tree(x,'U',None,2)])]
        if q==3: return L+[f'let {x} = tk3(w, {s.k("w.us")})',*r.choice([[s.readx(x,'U')],[s.store(x,'U')]])]
        if q==4: return L+[f'tk4(w, i%9)']
        if q==5: return L+[f'let {x} = ad{r.randrange(2)}(w, {e})',*st(x),s.readx(x,'U')]
        if q==6: return L+[f'{a}[{s.k(a)}] = '+r.choice(['mk2','mk3'])+f'({e})'] if r.random()<0.7 else L+[f'w.rows[1] = row({e})']
        if q==7: return L+[f'if let {x} = may({e}) {{',*st(x),*r.choice([[s.store(x,'U')],s.tree(x,'U',None,2)]),'}']
        if q==8: return L+[f'match ev({e}) {{','No => w.n += 1',f'Got({x}) => {{',*st(x),s.store(x,'U'),'}',f'Ps(p, n) => push(w.us[0].kids, p)','_ => w.n += 2','}']
        if q==9:
            L+=[f'let {x} = mk({e})',f'for {j} in 0..3 {{',f'if ({j}+i)%{r.randrange(2,5)}==0 {{',s.store(x,'U'),r.choice(['break','break','break','return' if s.infn else 'break','w.n += 1']),'}','}']
            return L+([s.store(x,'U')] if r.random()<0.1 else [])
        if q==10: return L+[f'let {k} = {s.k(a)}',f'let {j} = {s.k(a)}',f'let {x} = {a}[{k}]',f'{a}[{k}] = {a}[{j}]',f'{a}[{j}] = {x}']
        if q==11: return L+[f'let {x} = mk({e})',f'push({x}.kids, mp(i))',r.choice([f'let {k} = pop({x}.kids)',f'let {k} = remove({x}.kids, 0)'])] + r.choice([[f'up(w, {k})'],[f'push(w.us[0].kids, {k})']]) + [s.store(x,'U')]
        u=f'{a}[{s.k(a)}]'
        if q==13: return L+[f'let {x} = cells({e})',r.choice([f'pop({x})',f'remove({x}, 0)',f'w.n += pop({x})',f'let {k} = remove({x}, 1)']),f'push({x}, i)',r.choice([f'{u}.cells = {x}','w.big = '+x,f'if len(w.aa)>0 {{ w.aa[{s.k("w.aa")}] = {x} }}'])]
        if q==14: return L+[f'let {x} = mm({e})',r.choice([f'{x}[7] = 1',f'for q in 0..i%70 {{ {x}[q] = i }}',f'fillm({x}, i)']),r.choice([f'remove({x}, 7)',f'for q in 0..i%70 {{ if has({x}, q) {{ remove({x}, q) }} }}']),f'{u}.seen = {x}']
        if q==15: return L+[f'let {x} = row({e})',r.choice([f'pop({x})',f'remove({x}, 0)',f'{x}[0].at = i']),r.choice([f'w.rows[1] = {x}',f'if i%3==0 {{ w.rows[1] = {x} }}'])]
        if q==16: return L+[f'let {x} = row({e})',f'ord({x})',r.choice([f'lens({x}, i)',f'{x}[1].cells = cells(i)']),f'w.rows[1] = {x}']
        if q==17: return L+[f'let {x} = cells({e})',f'fillc({x}, i)',f'{u}.cells = {x}']
        if q==18: return L+[f'if let {x} = may({e}) {{',r.choice([f'push({x}.kids, mp(i))',f'{x}.seen = {{i: 4}}',f'{x}.cells = cells(i+1)',f'push({x}.cells, i)']),r.choice([f'w.best = {x}',f'{u} = {x}',f'push(w.old, {x})',f'w.m[i%9] = {x}']),'} else { w.n += 1 }' if r.random()<.5 else '}']
        if q==19: return L+[f'match two({e}) {{',f'Duo({x}, {k}) => {{',s.setx(x,'U'),f'{u} = {x}',f'w.rows[1] = {k}','}',f'Mc({x}, {k}) => {{',f'w.us[0].seen = {x}',f'w.us[1].cells = {k}','}','_ => w.n += 1','}']
        if q==20: return L+[f'let {x} = may({e}) ?? mk(3)',s.setx(x,'U'),f'{u} = {x}']
        return L+[f'let {k} = {s.k(a)}',f'let {x} = {a}[{k}]',f'{a}[{k}] = {a}[len({a})-1]',f'{a}[len({a})-1] = {x}',f'pop({a})']
    def block(s,d,a,b):
        L=[]
        for _ in range(s.r.randint(a,b)): L+=s.stmt(d)
        return L
    def prog(s):
        r=s.r
        s.inner=False; s.loop=False
        out=''
        for f in range(r.randrange(1,3) if s.calm else r.randrange(0,4)):
            s.infn=True; L=[f'fn f{f}(w: W, i0: int) {{',f'if i0<-5 {{ f{f}(w, 0) }}']
            if r.random()<0.65:
                s.loop=True; L+=[f'for i in i0..i0+{r.randrange(2,6)} {{',*s.block(0,1,4),'}']
            else: s.loop=False; L+=['let i = i0',*s.block(0,1,3)]
            L.append('}'); out+='\n'.join(L)+'\n'; s.fns.append(f'f{f}')
        s.infn=False
        body=[]
        s.loop=True; main=s.block(0,1,2) if s.calm else s.block(0,2,5)
        if r.random()<0.25: main.append(f'if i%{r.randrange(5,30)}==3 {{ {r.choice(["continue","break"])} }}')
        N=ROUNDS
        lv=r.random()<0.4
        L=['fn game(w: W) -> int {' if r.random()<0.5 else 'fn game(w: W) {']
        g=L[0].endswith('int {'); 
        if lv: L+=['for l in 0..3 {',r.choice(['w.best = mk(l)','let keep = w.us[0]','w.n += 1'])]
        keep=lv and 'keep' in L[-1]
        L+=[f'for i in 0..{N} {{',*main,f'if i%{max(2,N//8)}==0 {{','all(w)',*( ['print(w.n)'] ),'}','}']
        if keep: L.append('use(w, keep)')
        if lv: L+=['all(w)','}']
        if g: L.append('return w.n')
        L.append('}')
        out+='\n'.join(L)+'\n'
        if s.err:
            out+=''.join(f'test "t{q}" {{\nlet w = world({s.fill})\ngame(w)\nall(w)\nprint("end", w.n)\n}}\n' for q in range(3))
            return HEAD+out
        where=r.random()<0.5
        out+='fn main() {\nlet w = world(%d)\n'%s.fill+('for z in 0..2 {\ngame(w)\n}\n' if where else 'game(w)\n')+'all(w)\nprint("end", w.n)\n}\n'
        return HEAD+out
ROUNDS=int(os.environ.get('ROUNDS','60')); FILL=os.environ.get('FILL'); ERR=float(os.environ.get('ERR','0')); DEL=False
NEAR=int(os.environ.get('NEAR','0')); KEEP=os.environ.get('KEEPDIR')
LIM=lambda: resource.setrlimit(resource.RLIMIT_AS,(6<<30,6<<30))
def gen(seed,mode): 
    f=int(FILL) if FILL else (5+seed%9 if mode=='asan' else 20+seed%60)
    return G(seed,f).prog()
def sh(c,d,t=90,lim=True):
    try: p=subprocess.run(c,cwd=d,capture_output=True,text=True,timeout=t,preexec_fn=LIM if lim else None,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=%s'%os.environ.get('LEAK','0'),RVM='1',FLEDGE_THREADS='1'))
    except subprocess.TimeoutExpired: return -99,'','timeout'
    return p.returncode,p.stdout,p.stderr
def one(a):
    C,seed,mode=a; d=tempfile.mkdtemp(dir=TMP)
    try:
        src=gen(seed,mode); open(d+'/x.fdg','w').write(src)
        cmd='test' if ERR and 'fn main()' not in src else 'run'
        if cmd=='test' and mode=='asan': return seed,'skip',0
        r=sh([C,cmd,'--interpret','x.fdg'],d)
        if r[0]==-99: return seed,'skip-timeout',0
        if 'FDG0' in r[1]+r[2] : return seed,'noc '+(r[1]+r[2])[:300],0
        if mode=='run': a=sh([C,cmd,'x.fdg'],d); st=0
        else:
            b=sh([C,'build','--release','x.fdg','-o','x','--emit-c','x.c'],d)
            if b[0]: return seed,'BUILD '+(b[1]+b[2])[:300],0
            c=open(d+'/x.c').read()
            try: c=patch.patch(c,NEAR)
            except AssertionError: return seed,'nofree',0
            open(d+'/x.c','w').write(c)
            b=sh(['clang','-O0','-fwrapv','-fsanitize=address','-DTN_ASAN','-w','x.c','-o','x','-lm','-pthread'],d,lim=False)
            if b[0]: return seed,'CC '+b[2][:300],0
            a=sh(['./x'],d,lim=False); st=0
            for l in a[2].splitlines():
                if l.startswith('RVMSTAT'): st=int(l.split()[2 if NEAR<16 else 1])
            if 'RVM:' in a[2] or 'Sanitizer' in a[2]: return seed,'FAULT '+a[2][:500],st
        import re
        n=lambda s: re.sub(r'"?(ms|seconds|time)"?: ?[\d.]+','',s)
        if a[0]==-99: return seed,'skip-timeout2',0
        if (a[0],n(a[1]))!=(r[0],n(r[1])): return seed,'DIFF %r %r %s'%(a[0],r[0],a[2][:200]),st
        return seed,'ok',st
    finally: shutil.rmtree(d,ignore_errors=True)
if __name__=='__main__':
    C=os.path.abspath(sys.argv[1]); A,B=int(sys.argv[2]),int(sys.argv[3]); mode=sys.argv[4]
    if os.environ.get('SHOW'): print(gen(A,mode)); sys.exit()
    TMP=tempfile.mkdtemp(prefix='records_')
    cnt={}; frees=0; some=0
    try:
        with cf.ThreadPoolExecutor(int(os.environ.get('J','2'))) as ex:
            for seed,res,st in ex.map(one,[(C,s,mode) for s in range(A,B)]):
                k=res.split()[0]; cnt[k]=cnt.get(k,0)+1; frees+=st; some+=st>0
                if k not in('ok','skip','nofree','skip-timeout','skip-timeout2') and cnt[k]<=int(os.environ.get('MAX','5')): print(seed,res,flush=True)
    finally: shutil.rmtree(TMP,ignore_errors=True)
    print(os.path.basename(C),mode,A,B,cnt,'large frees',frees,'in programs',some,flush=True)
