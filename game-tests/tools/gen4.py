"""gen4.py: short flat functions: two or three variables of a type and statements that pass values, parts of them and new ones between them; body also in the loop itself, or stored by the function"""
import os,sys,random,gen2
from gen2 import *
AV=os.environ.get('AVOID')
PRE='''fn pick(w: W, i: int) -> U? {
	for u in w.us { if u.hp > i%9 { return u } }
	return none
}
fn pickold(w: W, i: int) -> U? {
	if i%3 == 0 { return w.o }
	if i%3 == 1 { return w.sel.target }
	return w.us[i%5].target
}
fn mix(w: W, i: int) -> U? {
	if i%3 == 0 { return w.c }
	return w.us[i%5]
}
fn either(a: U?, b: U?, i: int) -> U? = i%2 == 0 ? a : b
fn same(u: U) -> U = u
fn near(w: W, i: int) -> [U] {
	let out: [U] = []
	for u in w.us { if u.hp > i%7 { push(out, u) } }
	return out
}
fn oldnear(w: W, i: int) -> [U] = i%2 == 0 ? w.near : w.g[i%3]
fn state(w: W, e: E, i: int) -> E {
	if i%4 == 0 { return e }
	if i%4 == 1 { return One(w.us[i%5]) }
	if i%4 == 2 { return Two(w.sel, $"state {i} of") }
	return Say($"state {i} say")
}
fn newe(w: W, i: int) -> E = i%2 == 0 ? One(w.us[i%5]) : Lst(w.near)
fn deepe(w: W, i: int) -> E = i%2 == 0 ? Ints([i, 2, 3]) : Bag(Hit { u: w.sel, at: i, s: "deep", p: P { x: i, y: 1 } })
fn hit(w: W, i: int) -> Hit = Hit { u: w.us[i%5], at: i, s: $"hit {i} new", p: P { x: i, y: 2 } }
fn hits(w: W, i: int) -> [Hit] {
	let out: [Hit] = []
	for u in w.us { if u.hp > i%7 { push(out, Hit { u: u, at: i, s: u.name, p: u.pos }) } }
	return out
}
fn list(w: W, i: int) -> L {
	var l = i%2 == 0 ? w.l : w.ls[0]
	for u in w.us { if u.hp > i%7 { l = Cons(u, l) } }
	return l
}
fn add(w: W, i: int) -> U {
	let u = mu(i+30)
	push(w.near, u)
	if len(w.near) > 6 { w.near = [] }
	return u
}
fn reg(w: W, i: int) -> U {
	let u = mu(i+40)
	w.m[i%4] = u
	return u
}
fn addh(w: W, i: int) -> Hit {
	let h = Hit { u: w.us[i%5], at: i, s: $"addh {i} new", p: P { x: i, y: 2 } }
	w.hit = h
	return h
}
fn row(w: W, i: int) -> [U] {
	let r = [mu(i+50), mu(i+51)]
	w.g[i%3] = r
	return r
}
'''
# type: values, statements over @ and # (variables of the type; $ a unit from a pattern), results stored
F={
'U?':dict(v=['pick(w, i)','pick(w, i+1)','pickold(w, i)','mix(w, i)','w.o','w.c','none','w.sel.target','w.us[i%5]'],
 s=['if let x = @ { # = x.target }','if let x = @ { # = x.target }','if let x = @ { # = x }','if let x = @ { x.target = # }','if CC { # = @ }','if CC { # = @ }','# = @','# = either(@, #, i)','if let x = @ { # = either(x.target, @, i) }','if let x = @ { # = same(x) }','if let x = @ { w.sel = x }','if let x = @ { x.hp += 1 }','if let x = @ { x.name = $"n{i} new name" }','if let x = @ { if let y = x.target { # = y } }','if CC { return @ }','if let x = @ { if CC { return x.target } }','for x in w.us { if x.hp > i%8 { # = x } }','for x in w.us { if x.hp > i%8 { # = x.target } }','w.us[i%5] = mu(i)'],
 p=['w.o','w.c','w.sel.target','w.us[i%5].target']),
'[U]':dict(v=['near(w, i)','near(w, i+1)','oldnear(w, i)','w.near','w.us','[w.sel, w.us[1]]','[]','copy(w.us)','filter(w.us, q => q.hp > i%5)','map(w.row, q => w.us[q%5])','map(w.us, q => q)','near(w, i)[..1]','row(w, i)','[mu(i)]','w.g[1][..len(w.g[1])/2]','map(w.hs, q => q.u)'],
 s=['if CC { # = @ }','# = @','# = @[..len(@)/2]','# = copy(@)','if len(@) > 0 { push(#, @[0]) }','push(#, w.sel)','push(@, add(w, i))','push(#, mu(i))','if len(@) > 0 { @[0] = w.us[2] }','if len(@) > 0 { @[0].name = $"n{i} new name" }','if len(@) > 1 { w.sel = @[1] }','for x in @ { if x.hp > i%5 { w.sel = x } }','if len(@) > 0 { w.o = @[len(@)-1] }','sort_by(@, q => q.hp*50+q.id)','reverse(@)','if CC { return @ }','if len(@) > 2 { return @[..2] }','if len(@) > 1 { push(#, pop(@)) }','if len(@) > 1 { w.sel = remove(@, 0) }','# = filter(@, q => q.id > i%6)','# = map(@, q => q)','if len(@) > 0 { # = @[0].pals }','if len(@) > 0 { w.sel.pals = [@[0]] }','w.us[i%5] = mu(i)','insert(@, 0, w.us[3])','if len(@) > 0 { @[0] = mu(i+3) }'],
 p=['w.near','w.g[i%3]','w.sel.pals','w.hm[i%3]','w.g[1]']),
'E':dict(v=['state(w, w.e, i)','state(w, w.e2, i+1)','newe(w, i)','deepe(w, i)','w.e','w.es[i%3]','Non','One(w.us[i%5])','Two(w.sel, $"lit {i} two")','Lst(near(w, i))','Say(w.log)','w.sel.e','Ints([i, i])','One(add(w, i))','Bag(hit(w, i))'],
 s=['if CC { # = @ }','if CC { # = @ }','# = @','# = state(w, @, i)','match @ { One(x) => { # = x.e } _ => {} }','match @ { One(x) => { # = One(x) } _ => {} }','match @ { Two(x, s) => { # = Say(s) } _ => {} }','match @ { Two(x, s) => { w.sel = x } _ => {} }','match @ { Two(x, s) => { w.log = s } _ => {} }','match @ { Lst(z) => { w.near = z } _ => {} }','match @ { Lst(z) => { if len(z) < 7 { push(z, w.sel) } } _ => {} }','match @ { Ints(z) => { push(z, 7) } _ => {} }','match @ { Bag(h) => { h.at += 1 } _ => {} }','match @ { Bag(h) => { w.hit = h } _ => {} }','match @ { Lst(z) => { # = Lst(z[..len(z)/2]) } _ => {} }','if CC { return @ }','w.e2 = @','w.us[i%5] = mu(i)','w.sel.e = #','for x in w.us { if x.hp > i%8 { # = One(x) } }','for x in w.us { if x.hp > i%8 { # = x.e } }','match @ { One(x) => { x.e = # } _ => {} }','match @ { Say(s) => { # = Two(w.sel, s) } _ => {} }'],
 p=['w.e','w.e2','w.es[i%3]','w.sel.e','w.me[i%3]','w.tr.e']),
'Hit':dict(v=['hit(w, i)','hit(w, i+1)','w.hit','addh(w, i)','Hit { u: w.us[1], at: i, s: "lit", p: P { x: 1, y: i } }','Hit { u: add(w, i), at: i, s: "lit", p: P { x: 1, y: i } }'],
 s=['if CC { # = @ }','# = @','@.at += 1','@.u = w.us[i%5]','@.s = $"s{i} new text"','w.sel = @.u','@.u.name = $"n{i} new name"','@.u = add(w, i)','w.log = @.s','@.p = w.us[1].pos','if CC { return @ }','w.us[i%5] = mu(i)','#.u = @.u','w.e = Bag(@)','w.ho = @','push(w.hs, @)','if len(w.hs) > 4 { w.hs = [] }','if let x = w.ho { # = x }'],
 p=['w.hit','w.ho','w.hit']),
'[Hit]':dict(v=['hits(w, i)','hits(w, i+1)','w.hs','[w.hit]','[hit(w, i)]','copy(w.hs)','filter(w.hs, q => q.at > i%4)','hits(w, i)[..1]'],
 s=['if CC { # = @ }','# = @','push(@, hit(w, i))','push(@, w.hit)','if len(@) > 0 { @[0].at += 1 }','if len(@) > 0 { w.hit = @[0] }','if len(@) > 0 { w.sel = @[0].u }','if len(@) > 0 { push(#, @[0]) }','# = @[..len(@)/2]','sort_by(@, q => q.at)','if len(@) > 0 { @[0].s = $"s{i} new text" }','if len(@) > 1 { push(#, pop(@)) }','if CC { return @ }','for h in @ { h.u.hp += 1 }','for h in @ { if h.at > 3 { w.ho = h } }','w.us[i%5] = mu(i)','if len(@) > 0 { @[0] = addh(w, i) }'],
 p=['w.hs','w.hs']),
'L':dict(v=['list(w, i)','list(w, i+1)','w.l','w.ls[1]','Nil','Cons(w.sel, w.l)','Cons(add(w, i), Nil)'],
 s=['if CC { # = @ }','# = @','match @ { Cons(x, t) => { # = t } Nil => {} }','match @ { Cons(x, t) => { w.sel = x } Nil => {} }','match @ { Cons(x, t) => { # = Cons(x, w.ls[1]) } Nil => {} }','# = Cons(w.us[i%5], @)','if CC { return @ }','w.us[i%5] = mu(i)','w.ls[1] = @'],
 p=['w.l','w.ls[0]','w.ls[1]']),
'U':dict(v=['w.sel','w.us[i%5]','add(w, i)','reg(w, i)','same(w.us[1])','near(w, 1)[0]','pick(w, 1) ?? w.sel','hit(w, i).u','addh(w, i).u','row(w, i)[1]','mu(i)','oldnear(w, 0)[..0] == 0 ? w.sel : w.sel' if 0 else 'w.hit.u','same(add(w, i+1))'],
 s=['if CC { # = @ }','# = @','@.name = $"n{i} new name"','@.target = #','#.pals = [@]','#.pals = near(w, i)','if let x = @.target { # = x }','w.o = @','push(w.near, @)','w.near = [@, #]','w.near = []','w.m[i%4] = @','if CC { return @ }','w.us[i%5] = mu(i)','@.tags = [i, i]','push(@.tags, i)','@.e = One(#)','w.us[i%5] = @','w.sel = mu(i+5)','# = same(@)','if len(w.near) > 2 { # = pop(w.near) }'],
 p=['w.sel','w.us[i%5]','w.hit.u','w.tr.u','w.m[i%4]','w.o'])}
FALL={'U?':'none','[U]':'w.us[..2]','E':'Non','Hit':'w.hit','[Hit]':'w.hs','L':'Nil','U':'w.sel'}
class Q:
    def __init__(s,seed,k): s.r=random.Random(f'q{seed}/{k}'); s.k=k; s.n=0
    def body(s,ind,t,ret,dead):
        r=s.r; f=F[t]; vs=['a','b','c'][:r.choice([2,2,3])]; l=[]; ok=set(vs)
        young=r.random()<.12
        V=[x for x in f['v'] if young or 'mu(i)' not in x]; ST=[x for x in f['s'] if young or not (('mu(i)' in x or 'mu(i+3)' in x) and 'w.us[i%5] = ' not in x)]
        pool=r.sample(V,min(len(V),r.choice([1,2,2,3]))); st=r.sample(ST,min(len(ST),r.choice([2,3,4,5])))
        for v in vs: l.append(f'{ind}var {v}: {t} = {r.choice(pool)}')
        for _ in range(r.randint(1,5)):
            x=r.choice(st); a,b=r.choice(vs),r.choice(vs)
            if r.random()<.8 and a==b: b=[q for q in vs if q!=a][0]
            if 'return' in x and ret is None: x='w.log = $"no return {i}"'
            if AV:
                whole=[a] if ('= @ ' in x+' ' or '(@,' in x or ', @,' in x or 'return @' in x or 'w, @' in x or '= @' in x) else []
                if any(q in dead for q in whole): continue
            if ('if let' in x or 'match @' in x) and AV:
                if ', @,' in x: continue
                dead.add(a)
            y=x.replace('@',a).replace('#',b).replace('CC',f'(i*{r.choice([3,5,7])}/2+{r.randint(0,3)})%{r.choice([2,3])} == 0')
            if t=='[U]' or t=='[Hit]':
                if 'push(' in y or 'insert(' in y:
                    q=b if 'push(#' in x else a
                    if y.startswith('if '): y=y.replace('if ',f'if len({q}) < 7 && ',1)
                    else: y=f'if len({q}) < 7 {{ {y} }}'
            if 'push(w.near' in y: y=f'if len(w.near) < 7 {{ {y} }}'
            if 'push(w.hs' in y: y=f'if len(w.hs) < 7 {{ {y} }}'
            if 'match' in y: y=y.replace('} _ =>','}\n'+ind+T+'_ =>').replace('} Nil =>','}\n'+ind+T+'Nil =>').replace('{ ','{\n'+ind+T,1); y=y[:-1].rstrip()+'\n'+ind+'}'
            l.append(ind+y)
        live=[v for v in vs if v not in dead] if AV else vs
        return l,(r.choice(live) if live else None)
    def case(s):
        r=s.r; t=r.choice(list(F)); k=s.k; out=[]; ind=T*2; p=r.choice(F[t]['p']); w=r.random()
        if w<.6:
            l,v=s.body(T,t,t,set()); out.append(f'fn f{k}(w: W, i: int) -> {t} {{\n'+'\n'.join(l)+f'\n{T}return {v or FALL[t]}\n}}\n')
            b=[f'{ind}{p} = f{k}(w, i)']
            if r.random()<.3: b.append(f'{ind}{r.choice(F[t]["p"])} = f{k}(w, i+1)')
            if r.random()<.2: b=[f'{ind}let z = f{k}(w, i)',f'{ind}{p} = z']+([f'{ind}{r.choice(F[t]["p"])} = z'] if r.random()<.4 else [])
        elif w<.8:
            l,v=s.body(T,t,None,set()); out.append(f'fn f{k}(w: W, i: int) {{\n{T}for u in w.us {{ if u.hp > 9000 {{ return }} }}\n'+'\n'.join(l)+f'\n{T}{p} = {v or FALL[t]}\n}}\n')
            b=[f'{ind}f{k}(w, i)']+([f'{ind}if i%3 == 1 {{ f{k}(w, i+1) }}'] if r.random()<.5 else [])
        else:
            l,v=s.body(ind,t,None,set()); b=l+[f'{ind}{p} = {v or FALL[t]}']
        if r.random()<.35: b.append(ind+r.choice(['w.us[i%5] = mu(i+7)','w.log = $"log of {i} here"','w.near = [w.us[i%5]]','w.sel.name = $"sel {i} here"','w.e = Say($"e {i} here")']))
        pre=''
        if r.random()<.2:
            pre=f'{T}var out: {t} = {FALL[t]}\n'; b.append(f'{ind}if i%3 == 0 {{ out = {r.choice(F[t]["v"])} }} else if i%3 == 1 {{ {p.replace("w.sel.pals","w.near")} = out }}')
        out.append(f'fn run{k}(w: W) {{\n{pre}{T}for i in 0..10 {{\n{ind}let was = junk(i)+hw(w)\n'+'\n'.join(b)+f'\n{ind}print(was+hw(w))\n{T}}}\n}}\n')
        return ''.join(out)
def prog(seed,only=None):
    ks=range(int(os.environ.get('K','40'))) if only is None else [only]
    j=gen2.HEAD.replace('range(0, 14)','range(0, i*5%9+9)')
    return j+PRE+''.join(Q(seed,k).case() for k in ks)+'fn main() {\n'+''.join(f'\tprint("case {k}")\n\trun{k}(world())\n' for k in ks)+'}\n'
gen2.prog=prog
if __name__=='__main__':
    CS=sys.argv[1].split(','); A,B=int(sys.argv[2]),int((sys.argv+['0'])[3]); MODE=(sys.argv+['','run'])[4] if len(sys.argv)>4 else 'run'
    if os.environ.get('SHOW'): print(prog(A,int(os.environ['ONLY']) if 'ONLY' in os.environ else None)); sys.exit()
    n={}
    for seed in range(A,B):
        r=gen2.test(CS,seed,MODE)
        k=r[0].split()[0] if r else 'ok'; n[k]=n.get(k,0)+1
        if r: print(seed,' && '.join(r)[:700].replace('\n','|'),flush=True)
        if seed%20==0: print('..',seed,n,flush=True)
    print(n)
