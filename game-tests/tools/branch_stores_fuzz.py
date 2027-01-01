#!/usr/bin/env python3
"""branch_stores_fuzz.py FLEDGE FROM TO [run|asan]: random `if` trees between `let x = pop(a)` and the one store of x; AFTER=0.04 also reads x
after the tree. Compares `run` (and release with ASan) with `--interpret`."""
import concurrent.futures as cf, os, random, subprocess, sys, tempfile, re
if len(sys.argv) < 4: sys.exit(__doc__)
C=os.path.abspath(sys.argv[1]); del sys.argv[1]; W=tempfile.mkdtemp(); MODE=sys.argv[3] if len(sys.argv)>3 else 'run'
HEAD='''struct B { v: [f64] }
enum E { No, Hold([int], str), Has(B), Of(U) }
struct U { id: int, name: str, tags: [int], kids: [U], box: B, opt: B?, at: int }
struct Pr { u: U, n: int, s: str }
struct W { us: [U], old: [U], best: U, sel: U?, pr: Pr, prs: [Pr], bs: [B], box: B, bo: B?, oks: [U?], m: {int: U}, aa: [[int]], ab: [[int]], ac: [int], ms: [{str: int}], mb: [{str: int}], mc: {str: int}, es: [E], eb: [E], ec: E, g: [f64], n: int }
fn mb(i: int) -> B = B { v: [f64(i), 2.0] }
fn mk(i: int) -> U = U { id: i, name: $"unit {i}", tags: [i, i+1, i+2], kids: [], box: mb(i), opt: none, at: 0 }
fn mu(i: int) -> U = U { id: i, name: $"top {i}", tags: [i], kids: [mk(i+1)], box: mb(i), opt: mb(i+2), at: 1 }
fn ma(i: int) -> [int] = [i, i+1, i+2]
fn mm(i: int) -> {str: int} = {"k": i, $"z{i}": i}
fn me(i: int) -> E {
	if i%3==0 { return Hold([i, i+1], $"h{i}") }
	if i%3==1 { return Has(mb(i)) }
	return Of(mk(i))
}
fn ue(w: W, e: E) {
	match e {
		No => w.n += 1
		Hold(a, s) => w.n = (w.n*3+a[0]+len(s)+a[len(a)-1])%100003
		Has(b) => w.n = (w.n*3+int(b.v[0]))%100003
		Of(u) => use(w, u)
	}
}
fn txt(s: str) -> int {
	var n = len(s)
	for c in s { n = (n*7+int(c))%10007 }
	return n
}
fn use(w: W, u: U) {
	w.n = (w.n*3+u.id+txt(u.name)+int(sum(u.tags))+int(u.box.v[0])+u.at)%100003
	if let b = u.opt { w.n += int(b.v[0]) }
	for k in u.kids { w.n = (w.n*3+k.id+txt(k.name)+int(sum(k.tags)))%100003 }
}
fn ua(w: W, a: [int]) { w.n = (w.n*5+int(sum(a))+len(a))%100003 }
fn um(w: W, m: {str: int}) {
	for k in keys(m) { w.n = (w.n*5+txt(k)+m[k])%100003 }
}
fn ub(w: W, b: B) { w.n = (w.n*5+int(b.v[0]))%100003 }
fn all(w: W) {
	for u in w.us { use(w, u) }
	for u in w.old { use(w, u) }
	use(w, w.best)
	use(w, w.pr.u)
	for p in w.prs {
		use(w, p.u)
		w.n += txt(p.s)+p.n
	}
	if let u = w.sel { use(w, u) }
	for o in w.oks { if let u = o { use(w, u) } }
	for k in 0..6 { if has(w.m, k) { use(w, w.m[k]) } }
	for a in w.aa { ua(w, a) }
	for a in w.ab { ua(w, a) }
	ua(w, w.ac)
	for a in w.ms { um(w, a) }
	for a in w.mb { um(w, a) }
	um(w, w.mc)
	for e in w.es { ue(w, e) }
	for e in w.eb { ue(w, e) }
	ue(w, w.ec)
	for b in w.bs { ub(w, b) }
	ub(w, w.box)
	if let b = w.bo { ub(w, b) }
	w.n = (w.n+int(w.g[0])+len(w.us)+len(w.old)*3+len(w.aa)*5+len(w.bs)*7)%100003
}
fn room(w: W, i: int) {
	while len(w.us)<6 { push(w.us, mu(i+len(w.us))) }
	while len(w.old)<5 { push(w.old, mk(i+len(w.old)+20)) }
	while len(w.aa)<6 { push(w.aa, ma(i+len(w.aa))) }
	while len(w.ab)<5 { push(w.ab, ma(i+len(w.ab))) }
	while len(w.ms)<6 { push(w.ms, mm(i+len(w.ms))) }
	while len(w.mb)<5 { push(w.mb, mm(i+len(w.mb))) }
	while len(w.es)<6 { push(w.es, me(i+len(w.es))) }
	while len(w.eb)<5 { push(w.eb, me(i+len(w.eb))) }
	while len(w.bs)<6 { push(w.bs, mb(i+len(w.bs))) }
	while len(w.us)>12 { pop(w.us) }
	while len(w.old)>12 { pop(w.old) }
	while len(w.aa)>12 { pop(w.aa) }
	while len(w.ab)>12 { pop(w.ab) }
	while len(w.ms)>12 { pop(w.ms) }
	while len(w.mb)>12 { pop(w.mb) }
	while len(w.es)>12 { pop(w.es) }
	while len(w.eb)>12 { pop(w.eb) }
	while len(w.bs)>12 { pop(w.bs) }
	while len(w.prs)>12 { pop(w.prs) }
	while len(w.oks)>12 { pop(w.oks) }
}
fn grow(w: W, i: int) -> bool {
	push(w.us, mk(i+500))
	return i%2==0
}
fn shrink(w: W, i: int) -> bool {
	if len(w.us)>5 { pop(w.us) }
	return i%3==0
}
fn again(w: W, i: int) -> bool {
	w.us = map(range(0, 6), j => mk(i+j))
	return i%2==1
}
fn tick(w: W, i: int) -> bool {
	w.n += 1
	w.box = mb(i)
	return i%2==0
}
fn mv[T](a: [T], b: [T], k: int) {
	let x = pop(a)
	if k%3==0 { push(b, x) } else if k%3==1 { b[0] = x }
}
'''
# type: arrays, constructor, use, stores, literal stores, numbers of x, texts of x, field stores
T={
'U':dict(a=['w.us','w.us','w.us','w.old'],mk=['mk','mu'],use='use',st=['push(w.old, X)','w.us[0] = X','w.old[K%3] = X','insert(w.old, 0, X)','w.best = X','w.m[K%5] = X','if K<len(w.us) { w.us[K] = X }'],
  lit=['w.sel = X','w.pr = Pr { u: X, n: 3, s: "q" }','w.pr = Pr { u: X, n: X.id, s: X.name }','push(w.prs, Pr { u: X, n: len(X.tags), s: $"s{K}" })','push(w.oks, X)','w.ec = Of(X)','push(w.eb, Of(X))','w.old = [X]','w.best.kids = [X]','push(w.best.kids, X)'],
  num=['X.id','len(X.name)','X.tags[0]','len(X.tags)','int(sum(X.tags))','len(X.kids)','int(X.box.v[0])','X.at'],txt=['X.name','X.name+"a"'],
  put=['X.at = K','X.name = "zz"','X.name += "+"','X.name = $"n{K}"','push(X.tags, K)','X.tags = [K]','X.box = mb(K)','X.opt = mb(K)','X.opt = none','push(X.kids, mk(K))','X.kids = [mk(K)]','X.box.v = [f64(K)]','X.tags[0] = K','X.kids = []']),
'A':dict(a=['w.aa','w.aa','w.ab'],mk=['ma'],use='ua',st=['push(w.ab, X)','w.aa[0] = X','w.ab[K%3] = X','insert(w.ab, 0, X)','w.ac = X','if K<len(w.aa) { w.aa[K] = X }'],lit=['w.ab = [X]','w.best.tags = X','w.ec = Hold(X, "h")','push(w.eb, Hold(X, $"h{K}"))'],
  num=['X[0]','len(X)','int(sum(X))'],txt=['$"{X[0]}"'],put=['X[0] = K','push(X, K)','X[len(X)-1] += 1']),
'M':dict(a=['w.ms','w.ms','w.mb'],mk=['mm'],use='um',st=['push(w.mb, X)','w.ms[0] = X','w.mb[K%3] = X','insert(w.mb, 0, X)','w.mc = X'],lit=['w.mb = [X]'],num=['len(X)','(X["k"]??0)' if 0 else 'X["k"]'],txt=['$"{len(X)}"'],put=['X["k"] = K','X[$"q{K%3}"] = K']),
'E':dict(a=['w.es','w.es','w.eb'],mk=['me'],use='ue',st=['push(w.eb, X)','w.es[0] = X','w.eb[K%3] = X','insert(w.eb, 0, X)','w.ec = X'],lit=['w.eb = [X]'],num=['K'],txt=['$"e{K}"'],put=['w.n += 1']),
'B':dict(a=['w.bs'],mk=['mb'],use='ub',st=['push(w.bs, X)','w.bs[0] = X','insert(w.bs, 0, X)','w.box = X','w.best.box = X','w.us[0].box = X'],lit=['w.bo = X','w.bs = [X, mb(K), mb(K), mb(K)]','w.ec = Has(X)','w.best.opt = X'],num=['int(X.v[0])','len(X.v)'],txt=['$"{int(X.v[0])}"'],put=['X.v[0] = 3.0','X.v = [f64(K)]','push(X.v, 2.0)']),
}
class G:
    def __init__(s,r): s.r=r; s.v=0; s.fns=[]; s.nums=['i']; s.calm=r.random()<.8; s.budget=r.choice([1,2,2,3])
    def new(s,p): s.v+=1; return f'{p}{s.v}'
    def num(s): return s.r.choice(s.nums)
    def rep(s):
        k=s.num(); r=s.r
        L=s.reps
        return r.choice(L).replace('K',k)
    def junk(s,d,loop,x=None,t=None):
        r=s.r; q=r.random()
        if q<.25: return [f'w.n = (w.n*3+{s.num()})%100003']
        if q<.5: return [s.rep()]
        if q<.62 and d<4:
            j=s.new('j'); n=s.nums; s.nums=n+[j]; b=[s.rep() for _ in range(r.choice([1,1,2]))]+([f'w.n += len($"garbage {{{j}}}")'])
            if r.random()<.4: b.append(f'push(w.{r.choice(["us","aa","bs"])}, '+'X)')
            b=[z.replace('push(w.us, X)',f'push(w.us, mk({j}))').replace('push(w.aa, X)',f'push(w.aa, ma({j}))').replace('push(w.bs, X)',f'push(w.bs, mb({j}))') for z in b]
            if r.random()<.25 and s.budget>0: b+=s.take(d+1,True)
            s.nums=n; return [f'for {j} in 0..{r.choice([2,3,12])} {{']+b+['}']
        if q<.7 and loop: return [f'if {s.num()}%{r.choice([3,4,5])}==1 {{ {r.choice(["continue","break","continue"])} }}']
        if q<.74 and not loop: return [f'if {s.num()}%5==1 {{ return }}']
        if q<.8 and s.budget>0 and d<4: return s.take(d+1,loop)
        if q<.85 and s.fns and not s.infn: return [f'f{r.randrange(len(s.fns))}(w, {s.num()})']
        if q<.9: return [f'mv({r.choice(["w.us, w.old","w.aa, w.ab","w.es, w.eb"])}, {s.num()})'] if r.random()<.5 else ['w.n += 2']
        return ['room(w, i)'] if r.random()<.3 else ['w.n += 1']
    def cond(s,x,t):
        r=s.r; k=s.num(); q=r.random()
        if q<.45: return r.choice([f'{k}%2==0',f'{k}%3==0',f'{k}%3!=1',f'{k}<0',f'{k}>=0',f'({k}+1)%2==0'])
        if q<.65 and x: return r.choice(T[t]['num']).replace('X',x).replace('K',k)+r.choice(['%2==0','%3==0','>3','%5!=1'])
        if q<.8: return r.choice([f'{k}%4<len(w.us)',f'{k}%7<len(w.old)',f'len(w.aa)>5',f'{k}%9<len(w.bs)'])
        return r.choice(['grow','shrink','again','tick'] if not s.calm else ['grow','shrink','tick','tick'])+f'(w, {k})'
    def touch(s,x,t):
        r=s.r; k=s.num(); D=T[t]; q=r.random()
        if q<.35: return f'w.n += '+r.choice(D['num']).replace('X',x).replace('K',k)
        if q<.6: return r.choice(D['put']).replace('X',x).replace('K',k)
        if q<.8:
            n=s.new('t'); s.names.append(n); return f'let {n} = '+r.choice(D['txt']).replace('X',x).replace('K',k)
        if q<.9 and s.outs: return f'{r.choice(s.outs)} = '+r.choice(D['txt']).replace('X',x).replace('K',k)
        return f'let l{x}{s.new("q")} = len(w.us)'
    def name(s): return [f'w.n += txt({s.r.choice(s.names)})'] if s.names and s.r.random()<.5 else []
    def tree(s,x,t,d,loop):
        """statements with the one store of x in some branch"""
        r=s.r; L=[]; n0=len(s.names)
        for _ in range(r.choice([0,0,1,1,2])): L.append(s.touch(x,t))
        if r.random()<.3: L+=s.junk(d,loop)
        if d>=s.deep or r.random()<.15:
            k=s.num(); L.append((r.choice(T[t]['st'] if r.random()<.6 else T[t]['lit'])).replace('X',x).replace('K',k))
            if r.random()<.3 and not L[-1].startswith('if '): L.append(s.touch(x,t))
            L+=s.name(); s.names=s.names[:n0]; return L
        sub=s.tree(x,t,d+1,loop)
        def other():
            o=[]
            for _ in range(r.choice([0,1,1,2])): o+=s.junk(d+1,loop)
            return o+s.name()
        c=s.cond(x,t); q=r.random()
        if q<.35: L+=[f'if {c} {{']+sub+['}']+((['else {']+other()+['}']) if r.random()<.4 else [])
        elif q<.65: L+=[f'if {c} {{']+(other() or ['w.n += 1'])+['} else {']+sub+['}']
        else:
            L+=[f'if {c} {{']+(other() or ['w.n += 1'])
            for _ in range(r.choice([0,1,2])): L+=[f'}} else if {s.cond(x,t)} {{']+(other() or ['w.n += 1'])
            L+=[f'}} else if {s.cond(x,t)} {{']+sub+['}']+((['else {']+other()+['}']) if r.random()<.4 else [])
        if r.random()<.4: L+=s.junk(d,loop)
        if r.random()<float(os.environ.get("AFTER","0")): L.append(s.touch(x,t))
        L+=s.name(); s.names=s.names[:n0]; return L
    def take(s,d,loop):
        r=s.r; s.budget-=1; t=r.choice(s.types); D=T[t]; a=r.choice(D['a']); x=s.new('x'); mk=r.choice(D['mk'])
        s.deep=d+r.choice([1,1,2,3])
        op=lambda a: r.choice([f'pop({a})',f'pop({a})',f'remove({a}, {r.randrange(3)})',f'remove({a}, {s.num()}%3)'])
        L=[f'while len({a})<4 {{ push({a}, {mk}({s.num()}+len({a}))) }}']
        if r.random()<.12 and t=='U':
            # two at once under one if
            y=s.new('x'); L+=[f'let {x} = {op(a)}',f'let {y} = {op(a)}']; 
            p=s.tree(x,t,d+1,loop); q=s.tree(y,t,d+1,loop)
            return L+[f'if {s.cond(x,t)} {{']+p+['} else {']+q+['}'] if r.random()<.6 else L+[f'if {s.cond(y,t)} {{']+p+['}']+[f'if {s.cond(None,t)} {{']+q+['}']
        return L+[f'let {x} = {op(a)}']+s.tree(x,t,d,loop)
    def held(s):
        r=s.r; h=s.new('h'); k=s.num()
        p,u=r.choice([('w.us[len(w.us)-1]','use')]*3+[('w.us[0]','use'),('w.old[0]','use'),('w.best','use'),('w.box','ub'),('w.aa[0]','ua'),('w.aa[len(w.aa)-1]','ua'),('w.us[len(w.us)-1].tags','ua'),('w.us[len(w.us)-1].name','txt'),('w.us[0].box','ub'),('w.bs[0]','ub'),('w.es[0]','ue'),('w.ms[0]','um')])
        L=[r.choice([f'push(w.us, mk({k}+100))',f'push(w.aa, ma({k}+100))',f'push(w.us, mu({k}))'])] if r.random()<.6 else []
        return L+[f'let {h} = {p}'],[f'{u}(w, {h})' if u!='txt' else f'w.n += txt({h})']
    def body(s,d,loop):
        r=s.r; h,e=s.held() if r.random()<.4 else ([],[])
        o=[]; L=list(h)
        if r.random()<.25: v=s.new('o'); s.outs.append(v); L+=[f'var {v} = ""']; o=[f'w.n += txt({v})']
        n=r.choice([1,1,2])
        for _ in range(n):
            q=r.random()
            if d<2 and q<.6:
                j=s.new('k'); n0=s.nums; s.nums=n0+[j]; L+=[f'for {j} in 0..{r.choice([2,3,3,8,20])} {{']+s.body(d+1,True)+['}']; s.nums=n0
            else:
                s.budget=max(s.budget,1); T0=s.take(1,loop); L+=T0
                L+=s.junk(1,loop)
        if o: s.outs.remove(v)
        return L+o+e
    def prog(s):
        r=s.r; s.types=r.choice([['U'],['U'],['U'],['U','B'],['A'],['M'],['E'],['B'],['U','A','M','E','B']])
        R=['w.box = mb(K)','w.g = [f64(K), 1.0]','w.best = mk(K)','w.best.name = $"b{K}"','w.best.tags = [K]','w.us[0] = mk(K)','w.us[0].box = mb(K)','w.us[1].name = $"r{K}"','w.ac = ma(K)','w.aa[0] = ma(K)','w.ec = me(K)','w.es[0] = me(K)','w.sel = mk(K)','w.sel = none','w.pr = Pr { u: mk(K), n: K, s: "a" }','w.mc = mm(K)','w.ms[1] = mm(K)','w.bs[0] = mb(K)','w.bo = mb(K)','w.m[K%5] = mk(K)','remove(w.m, K%5)','w.best.opt = mb(K)','w.old = []','w.g[0] = f64(K)']
        s.reps=r.sample(R,r.choice([1,2,2,4,8])); s.names=[]; s.outs=[]; out=[]
        nf=r.choice([0,1,1,2,3])
        for n in range(nf):
            s.nums=['i']; s.infn=r.random()<.3; s.budget=r.choice([1,2]); s.names=[]
            b=s.body(r.choice([0,1,1,2]),False)
            out+=[f'fn f{n}(w: W, i: int) {{']+b+['}']; s.fns.append(n)
        s.infn=False; s.nums=['i']; s.budget=r.choice([1,2,3]); s.names=[]
        if nf and r.random()<.6:
            h,e=s.held() if r.random()<.4 else ([],[])
            b=h+[f'f{nf-1}(w, i)']+(s.junk(1,True))+e
            if r.random()<.4: b=['for q in 0..3 {',f'f{nf-1}(w, i+q)']+([f'f0(w, q)'] if r.random()<.5 else [])+['}']+b
        else: b=s.body(r.choice([0,1,2]),True)
        out+=['fn main() {','let w = W { us: [], old: [], best: mk(90), sel: none, pr: Pr { u: mk(91), n: 0, s: "s" }, prs: [], bs: [], box: mb(3), bo: none, oks: [], m: {}, aa: [], ab: [], ac: [1], ms: [], mb: [], mc: {}, es: [], eb: [], ec: No, g: [1.0], n: 0 }','room(w, 1)',f'for i in 0..{r.choice([4,9,20])} {{','room(w, i)']+b+(['all(w)','print(w.n)'] if r.random()<.6 else ['if i%4==3 {','all(w)','print(w.n)','}'])+['}','all(w)','print(w.n)','}']
        return HEAD+'\n'.join(out).replace('}\nelse {','} else {')+'\n'
def text(n): return G(random.Random(n)).prog()
def one(n):
    with tempfile.TemporaryDirectory(dir=W) as d:
        f=d+'/a.fdg'; open(f,'w').write(text(n))
        def go(*a,t=60,**k):
            try: p=subprocess.run(a,capture_output=True,timeout=t,**k); return p.returncode,p.stdout,p.stderr
            except subprocess.TimeoutExpired: return 'time',b'',b''
        i=go(C,'run','--interpret',f,t=20)
        if b'"errors"' in i[1][:200]: return n,'compile '+i[1][:400].decode()
        if i[0]=='time': return n,'slow'
        if MODE=='run': q=go(C,'run',f)
        else:
            b=go(C,'build','--release','--emit-c',d+'/x.c',f,'-o',d+'/x',t=200)
            if b[0]: return n,'build '+b[1][:300].decode()+b[2][:600].decode()
            s=open(d+'/x.c').read()
            s=s.replace('static inline __attribute__((always_inline)) void tn_freed(tn_frees *f, void *p, int64_t k) {','#include <stdio.h>\nstatic long fl_cnt; __attribute__((destructor)) static void fl_out(void) { fprintf(stderr, "FREED %ld\\n", fl_cnt); }\nstatic inline void tn_freed(tn_frees *f, void *p, int64_t k) { fl_cnt++;',1)
            open(d+'/x.c','w').write(s)
            z=go(d+'/x')
            if z[0]!=i[0] or z[1]!=i[1]: return n,f'BADREL {i[0]} {z[0]} '+z[2][:300].decode(errors='replace')
            c=go('clang','-w','-O0','-g','-fsanitize=address','-fwrapv',d+'/x.c','-o',d+'/a','-lm','-lpthread',t=200)
            if c[0]: return n,'cc '+c[2][:300].decode()
            q=go(d+'/a',env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},t=200)
        if q[0]!=i[0] or q[1]!=i[1]: return n,f'BAD {i[0]} {q[0]} '+q[2][:600].decode(errors='replace')+q[1][-200:].decode(errors='replace')
        m=re.search(rb'FREED (\d+)',q[2]); return n,('ok' if i[0]==0 else 'err ')+(i[1][-160:].decode() if i[0] else ' %s'%(m and m[1].decode()))
if __name__=='__main__':
    A,B=int(sys.argv[1]),int(sys.argv[2])
    if os.environ.get('SHOW'): print(text(A)); sys.exit()
    from collections import Counter
    c=Counter()
    with cf.ThreadPoolExecutor(4) as ex:
        for n,r in ex.map(one,range(A,B)):
            c[r.split()[0]]+=1
            if MODE!='run' and r.startswith('ok') and int(r.split()[1]): c['frees']+=1
            if not r.startswith(('ok','err')) and 'FDG0030' not in r: print(n,r[:700],flush=True)
            pass
    print(dict(c))
