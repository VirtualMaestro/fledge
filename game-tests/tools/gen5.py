"""gen5.py: gen4 with several types in one function: options, enums in enums, lists, `let` arrays, cycles between variables"""
import os,sys,random,gen2,gen4
from gen4 import PRE,FALL,F as F4
T='\t'
PRE5='''fn eith(a: E, b: E, i: int) -> E = i%2 == 0 ? a : b
fn lith(a: L, b: L, i: int) -> L {
	if i%2 == 0 { return a }
	return b
}
fn aith(a: [U], b: [U], i: int) -> [U] {
	for u in a { if u.hp == i%5 { return a } }
	return b
}
fn head(l: L) -> U? = match l {
	Nil => none
	Cons(u, _) => u
}
fn rest(l: L) -> L = match l {
	Nil => Nil
	Cons(_, t) => t
}
fn unit(e: E) -> U? = match e {
	One(u) => u
	Two(u, _) => u
	_ => none
}
fn wrap(e: E, i: int) -> E = In(e, i)
fn unwrap(e: E) -> E = match e {
	In(x, _) => x
	_ => e
}
'''
NEW={'U?':['pick(w, i)','mix(w, i)','none','w.us[i%5]','pickold(w, i)','w.o','unit(w.e)'],
'E':['newe(w, i)','state(w, w.e, i)','One(w.us[i%5])','In(w.e, i)','In(One(w.sel), i)','In(In(w.e2, 1), i)','Lst(near(w, i))','Non','w.e','w.es[i%3]','deepe(w, i)','wrap(w.e2, i)','unwrap(w.e)'],
'L':['list(w, i)','Cons(w.sel, w.l)','Nil','w.ls[1]','rest(w.l)','Cons(w.us[1], Cons(w.us[2], w.l))','Cons(add(w, i), w.l)'],
'[U]':['near(w, i)','filter(w.us, q => q.hp > i%5)','copy(w.us)','w.near','map(w.row, q => w.us[q%5])','w.us[1..3]','[w.sel]','row(w, i)'],
'U':['w.us[i%5]','w.sel','add(w, i)','w.hit.u']}
# (from, to): statements
M={('U?','U?'):['# = @','CC # = @','if let x = @ { # = x.target }','if let x = @ { # = x }','if let x = @ { # = either(x.target, @, i) }','# = either(@, #, i)'],
('E','E'):['# = @','CC # = @','match @ { In(x, _) => { # = x } _ => {} }','match @ { In(x, k) => { # = In(x, k+1) } _ => {} }','# = In(@, i)','CC # = In(@, 2)','NEST In(y, _)|In(x, _)|# = x','NEST In(y, _)|In(_, k)|# = In(@, k)','# = eith(@, #, i)','match @ { One(x) => { # = x.e } _ => {} }','match @ { In(x, _) => { # = eith(x, @, i) } _ => {} }','# = unwrap(@)','# = wrap(@, i)'],
('L','L'):['# = @','CC # = @','match @ { Cons(_, t) => { # = t } _ => {} }','match @ { Cons(x, t) => { # = Cons(x, t) } _ => {} }','# = Cons(w.us[i%5], @)','NEST Cons(_, y)|Cons(_, t)|# = t','match @ { Cons(x, t) => { # = lith(t, @, i) } _ => {} }','# = rest(@)','# = lith(@, #, i)','CC # = Cons(w.sel, @)'],
('[U]','[U]'):['# = @','CC # = @','for x in @ { # = x.pals }','if len(@) > 0 { # = @[0].pals }','# = @[..len(@)/2]','# = filter(@, q => q.id > i%6)','# = aith(@, #, i)','if len(@) > 0 { # = aith(@[0].pals, @, i) }'],
('U','U'):['CC # = @','if let x = @.target { # = x }','# = same(@)'],
('U?','E'):['if let x = @ { # = One(x) }','if let x = @ { # = x.e }','if let x = @ { # = Two(x, x.name) }'],
('E','U?'):['match @ { One(x) => { # = x } _ => {} }','match @ { One(x) => { # = x.target } _ => {} }','NEST In(y, _)|One(x)|# = x','# = unit(@)','match @ { Lst(z) => { if len(z) > 0 { # = z[0] } } _ => {} }','match @ { Bag(h) => { # = h.u } _ => {} }'],
('E','[U]'):['match @ { Lst(z) => { # = z } _ => {} }','match @ { One(x) => { # = x.pals } _ => {} }','NEST In(y, _)|Lst(z)|# = z'],
('[U]','E'):['# = Lst(@)','if len(@) > 0 { # = One(@[0]) }','for x in @ { # = x.e }','for x in @ { CC # = One(x) }'],
('[U]','U?'):['if len(@) > 0 { # = @[0] }','for x in @ { CC # = x }','for x in @ { CC # = x.target }'],
('[U]','L'):['for x in @ { # = Cons(x, #) }','if len(@) > 1 { # = Cons(@[1], Nil) }'],
('L','U?'):['match @ { Cons(x, _) => { # = x } _ => {} }','# = head(@)','match @ { Cons(x, _) => { # = x.target } _ => {} }','NEST Cons(_, y)|Cons(x, _)|# = x'],
('U?','L'):['if let x = @ { # = Cons(x, #) }','if let x = @ { # = Cons(x, w.l) }'],
('U','U?'):['# = @','# = @.target'],('U','E'):['# = One(@)','# = @.e'],('U','[U]'):['# = @.pals','# = [@]'],('U','L'):['# = Cons(@, #)'],
('U?','U'):['if let x = @ { # = x }','# = @ ?? #'],('E','U'):['match @ { One(x) => { # = x } _ => {} }'],('[U]','U'):['for x in @ { # = x }','if len(@) > 0 { # = @[0] }'],('L','U'):['match @ { Cons(x, _) => { # = x } _ => {} }'],
('U?','[U]'):['if let x = @ { # = x.pals }'],('L','E'):['match @ { Cons(x, _) => { # = One(x) } _ => {} }'],('E','L'):['match @ { One(x) => { # = Cons(x, #) } _ => {} }'],('L','[U]'):['match @ { Cons(x, _) => { # = x.pals } _ => {} }']}
ST={'U?':['w.o = @','w.sel.target = @','w.c = @','if let x = @ { w.us[i%5].target = x.target }','if let x = @ { w.sel = x }'],'E':['w.e2 = @','w.e = @','w.es[i%3] = @','w.sel.e = @','match @ { In(x, _) => { w.e = x } _ => {} }'],'L':['w.l = @','w.ls[0] = @','match @ { Cons(_, t) => { w.ls[1] = t } _ => {} }'],'[U]':['w.near = @','w.g[i%3] = @','if len(@) > 0 { w.sel.pals = [@[0]] }','if len(@) > 0 { w.o = @[0] }'],'U':['w.sel = @','w.tr.u = @','w.o = @']}
SIDE=['w.us[i%5] = mu(i)','w.near = [w.us[i%5]]','w.log = $"side {i} log"','w.e = Say($"side {i} say")','w.sel.name = $"n{i} new name"','w.us[i%5].e = One(w.us[(i+1)%5])','w.us[i%5].pals = [w.us[(i+2)%5]]','w.us[i%5].target = w.us[(i+3)%5]']
class Q:
    def __init__(s,seed,k): s.r=random.Random(f'g5 {seed}/{k}'); s.k=k
    def fill(s,x,a,b,ind):
        r=s.r; cc=f'(i*{r.choice([3,5,7])}/2+{r.randint(0,3)})%{r.choice([2,3])} == 0'
        y=x.replace('@',a).replace('#',b)
        if y.startswith('CC '): y=f'if {cc} {{ {y[3:]} }}'
        elif 'CC ' in y:
            h,t=y.split('CC ',1); y=f'{h}if {cc} {{ {t} }}' if not h.endswith('{ ') else f'{h}if {cc} {{ {t[:-2]} }} }}'
        if y.startswith('NEST '):
            p,q,z=y[5:].split('|'); return f'{ind}match {a} {{\n{ind+T}{p} => {{\n{ind+T*2}match y {{\n{ind+T*3}{q} => {{ {z} }}\n{ind+T*3}_ => {{}}\n{ind+T*2}}}\n{ind+T}}}\n{ind+T}_ => {{}}\n{ind}}}'
        if y.startswith('match'): y=y.replace('} _ =>','}\n'+ind+T+'_ =>').replace('{ ','{\n'+ind+T,1)[:-1].rstrip()+'\n'+ind+'}'
        return ind+y
    def body(s,ind,ret,ts):
        r=s.r; vs=[]; l=[]
        for n,t in zip('abcde',ts):
            const=r.random()<(.55 if t=='[U]' else .2); prev=[v for v in vs if v[1]==t]
            e=r.choice(prev)[0] if prev and r.random()<.25 else r.choice(NEW[t])
            l.append(f'{ind}{"let" if const else "var"} {n}: {t} = {e}'); vs.append((n,t,const))
        for _ in range(r.randint(2,6)):
            if r.random()<.06: l.append(ind+r.choice(SIDE)); continue
            for _ in range(20):
                a,b=r.choice(vs),r.choice(vs)
                if not b[2] and (a[1],b[1]) in M and (a!=b or r.random()<.3): break
            else: continue
            l.append(s.fill(r.choice(M[a[1],b[1]]),a[0],b[0],ind))
            if ret and r.random()<.08:
                c=[v for v in vs if v[1]==ret]; l.append(s.fill(f'CC return {r.choice(c)[0]}',"","",ind))
        return l,vs
    def case(s):
        r=s.r; k=s.k; t=r.choice(['U?','U?','E','E','L','[U]','U']); ts=[t]+[r.choice([t,t,'U?','E','L','[U]','U']) for _ in range(r.choice([1,2,2,3]))]; r.shuffle(ts); q=r.random(); I=T*2; out=''; 
        pre=''
        if q<.55:
            l,vs=s.body(T,t,ts); c=[v[0] for v in vs if v[1]==t]
            out=f'fn fx{k}(w: W, i: int) -> {t} {{\n'+'\n'.join(l)+f'\n{T}return {r.choice(c)}\n}}\n'
            b=[I+r.choice([x for x in ST[t] if x.endswith('= @')]).replace('@',f'fx{k}(w, i)')]
            if r.random()<.3: b.append(I+r.choice([x for x in ST[t] if x.endswith('= @')]).replace('@',f'fx{k}(w, i+1)'))
            if r.random()<.2: b=[f'{I}let z = fx{k}(w, i)']+[s.fill(r.choice(ST[t]),'z','',I) for _ in range(r.randint(1,2))]
        else:
            ind=T if q<.75 else I; l,vs=s.body(ind,None,ts)
            for _ in range(r.randint(1,3)): v=r.choice(vs); l.append(s.fill(r.choice(ST[v[1]]),v[0],'',ind))
            if q<.75:
                out=f'fn fx{k}(w: W, i: int) {{\n{T}for u in w.us {{ if u.hp > 9000 {{ return }} }}\n'+'\n'.join(l)+'\n}\n'; b=[f'{I}fx{k}(w, i)']+([f'{I}if i%3 == 1 {{ fx{k}(w, i+1) }}'] if r.random()<.5 else [])
            else: b=l
        if r.random()<.3: b.append(I+r.choice(SIDE))
        return out+f'fn run{k}(w: W) {{\n{T}for i in 0..10 {{\n{I}let was = junk(i)+hw(w)\n'+'\n'.join(b)+f'\n{I}print(was+hw(w))\n{T}}}\n}}\n'
W0='''fn world2() -> W {
	let w = world()
	for i in 0..5 {
		w.us[i].e = One(w.us[(i+2)%5])
		w.us[i].pals = [w.us[(i+1)%5]]
		if i > 1 { w.us[i].target = w.us[i-1] }
	}
	w.l = Cons(w.us[0], Cons(w.us[1], Cons(w.us[2], Nil)))
	w.e = In(In(One(w.us[1]), 4), 5)
	return w
}
'''
def prog(seed,only=None):
    ks=range(int(os.environ.get('K','40'))) if only is None else [only]
    return gen2.HEAD.replace('range(0, 14)','range(0, i*5%9+9)').replace('In(x, k) => (d>0?he(x, d-1)*31:7)+k','In(x, k) => ((d>0?he(x, d-1)*31:7)+k)%1000003')+PRE+PRE5+W0+''.join(Q(seed,k).case() for k in ks)+'fn main() {\n'+''.join(f'\tprint("case {k}")\n\trun{k}(world2())\n' for k in ks)+'}\n'
gen2.prog=prog
if __name__=='__main__':
    CS=sys.argv[1].split(','); A,B=int(sys.argv[2]),int((sys.argv+['0'])[3]); MODE=(sys.argv+['','run'])[4] if len(sys.argv)>4 else 'run'
    if os.environ.get('SHOW'): print(prog(A,int(os.environ['ONLY']) if 'ONLY' in os.environ else None)); sys.exit()
    n={}
    for seed in range(A,B):
        r=gen2.test(CS,seed,MODE)
        k=r[0].split()[0] if r else 'ok'; n[k]=n.get(k,0)+1
        if r: print(seed,' && '.join(r)[:900].replace('\n','|'),flush=True)
        if seed%20==0: print('..',seed,n,flush=True)
    print(n)
