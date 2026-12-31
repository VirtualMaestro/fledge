#!/usr/bin/env python3
"""gen.py COMPILERS(comma) FROM TO [run|release|asan]  env: J, ROUNDS, SHOW, NOREC=1 (no value of a type inside the same type out of a pattern)"""
import concurrent.futures as cf, os, random, resource, subprocess, sys, tempfile
V='/tmp/claude-0/s/906597951745/scratchpad/at/vg/'
NOREC=os.environ.get('NOREC')
AVOID=os.environ.get('AVOID') # a variable that a pattern looked into is not used as a whole after that (the known fault of `seen`)
OPT=os.environ.get('OPT')
HEAD='''value struct P { x: int, y: int }
struct U { id: int, hp: int, name: str, target: U?, tags: [int], pals: [U], e: E, pos: P }
struct Hit { u: U, at: int, s: str, p: P }
enum L { Nil, Cons(U, L) }
enum E { Non, One(U), Two(U, str), Say(str), Lst([U]), Ints([int]), Bag(Hit), Pt(P, int), In(E, int) }
struct Tree { u: U, kids: [Tree], e: E }
struct W { us: [U], sel: U, near: [U], o: U?, c: U?, hit: Hit, ho: Hit?, hs: [Hit], e: E, e2: E, es: [E], l: L, ls: [L], log: str, logs: [str], m: {int: U}, ms: {str: U}, me: {int: E}, g: [[U]], gi: [[int]], tr: Tree, row: [int], hm: {int: [U]} }
fn mu(i: int) -> U = U { id: i, hp: i*7%11, name: $"unit {i}", target: none, tags: [i, i+1], pals: [], e: Non, pos: P { x: i, y: 1 } }
fn hs(t: str) -> int {
	var h = len(t)
	for c in t { h = (h*31+c)%1000003 }
	return h
}
fn hi(a: [int]) -> int {
	var h = len(a)
	for x in a { h = (h*31+x)%1000003 }
	return h
}
fn hu(u: U, d: int) -> int {
	var h = (u.id*31+u.hp*7+hs(u.name)+hi(u.tags)*3+u.pos.x*5+u.pos.y)%1000003
	if d > 0 {
		if let t = u.target { h = (h*31+hu(t, d-1))%1000003 }
		for x in u.pals { h = (h*31+hu(x, d-1))%1000003 }
		h = (h*31+he(u.e, d-1))%1000003
	}
	return h
}
fn ha(a: [U]) -> int {
	var h = len(a)
	for u in a { h = (h*31+hu(u, 1))%1000003 }
	return h
}
fn hh(x: Hit) -> int = (hu(x.u, 1)+x.at*7+hs(x.s)+x.p.x*3+x.p.y)%1000003
fn hl(l: L, d: int) -> int = match l {
	Nil => 3
	Cons(u, t) => d>5 ? 1 : (hu(u, 1)*31+hl(t, d+1))%1000003
}
fn he(e: E, d: int) -> int = match e {
	Non => 1
	One(u) => hu(u, d>0?1:0)+2
	Two(u, s) => hu(u, d>0?1:0)+hs(s)
	Say(s) => hs(s)
	Lst(a) => d>0?ha(a):len(a)
	Ints(a) => hi(a)
	Bag(h) => d>0?hh(h):h.at
	Pt(p, k) => p.x*3+p.y+k
	In(x, k) => (d>0?he(x, d-1)*31:7)+k
}
fn ht(t: Tree) -> int {
	var h = hu(t.u, 1)+he(t.e, 1)
	for k in t.kids { h = (h*31+ht(k))%1000003 }
	return h
}
fn hw(w: W) -> int {
	var h = ha(w.us)
	h = (h*31+hu(w.sel, 2))%1000003
	h = (h*31+ha(w.near))%1000003
	if let x = w.o { h = (h*31+hu(x, 1))%1000003 }
	if let x = w.c { h = (h*31+hu(x, 1))%1000003 }
	if let x = w.ho { h = (h*31+hh(x))%1000003 }
	h = (h*31+hh(w.hit))%1000003
	for x in w.hs { h = (h*31+hh(x))%1000003 }
	h = (h*31+he(w.e, 2)*3+he(w.e2, 2))%1000003
	for x in w.es { h = (h*31+he(x, 2))%1000003 }
	h = (h*31+hl(w.l, 0))%1000003
	for x in w.ls { h = (h*31+hl(x, 0))%1000003 }
	h = (h*31+hs(w.log)+hi(w.row))%1000003
	for x in w.logs { h = (h*31+hs(x))%1000003 }
	for k in keys(w.m) { h = (h*31+k+hu(w.m[k], 1))%1000003 }
	for k in keys(w.ms) { h = (h*31+hs(k)+hu(w.ms[k], 1))%1000003 }
	for k in keys(w.me) { h = (h*31+k+he(w.me[k], 1))%1000003 }
	for k in keys(w.hm) { h = (h*31+k+ha(w.hm[k]))%1000003 }
	for x in w.g { h = (h*31+ha(x))%1000003 }
	for x in w.gi { h = (h*31+hi(x))%1000003 }
	return (h*31+ht(w.tr))%1000003
}
fn world() -> W {
	let us = map(range(0, 5), k => mu(k))
	return W { us: us, sel: mu(9), near: [us[1]], o: none, c: us[2], hit: Hit { u: us[0], at: 0, s: "", p: P { x: 1, y: 1 } }, ho: none, hs: [], e: Non, e2: Say("s"), es: [Non, One(us[1]), Non], l: Nil, ls: [Nil, Cons(us[3], Nil)], log: "", logs: [], m: {}, ms: {}, me: {}, g: [[], [us[1]], []], gi: [[1], [2], []], tr: Tree { u: us[0], kids: map(range(0, 3), k => Tree { u: us[k+1], kids: [], e: Non }), e: Non }, row: [1, 2], hm: {} }
}
fn junk(i: int) -> int {
	let a = map(range(0, 14), k => mu(k+i*1000))
	let b = map(range(0, 14), k => [k, i, i])
	let c = map(range(0, 9), k => Two(a[k], $"junk {k} {i}"))
	let d = map(range(0, 9), k => Hit { u: a[k], at: 5, s: "zz", p: P { x: 9, y: 9 } })
	return len(a)+len(b)+len(c)+len(d)
}
'''
T=chr(9)
# places by type; I an index 0..4, J 0..2
PL={'U':['w.sel','w.us[I]','w.hit.u','w.tr.u','w.tr.kids[J].u','w.m[i%4]','w.ms[KEY]','X.pals0'],
'U?':['w.o','w.c','w.sel.target','X.target'],'[U]':['w.near','w.g[J]','X.pals','w.hm[i%3]'],'Hit':['w.hit'],'Hit?':['w.ho'],'[Hit]':['w.hs'],
'E':['w.e','w.e2','w.es[J]','X.e','w.me[i%3]','w.tr.e','w.tr.kids[J].e'],'L':['w.l','w.ls[i%2]'],'str':['w.log','X.name','w.hit.s'],'[int]':['w.row','w.gi[J]','X.tags'],'[E]':['w.es2']}
PL['[E]']=[]
TY=['U','U?','[U]','Hit','Hit?','[Hit]','E','L','str','[int]']
class G:
    def __init__(s,seed):
        s.r=random.Random(seed); s.n=0; s.f=[]; s.procs=[]; s.out=[]
        s.young=s.r.choice([0,0,0,.04,.12,.3])
        s.focus=s.r.sample(TY,s.r.randint(2,5)) if s.r.random()<.8 else TY
        s.base=s.r.choice([0,1,2,2,2])
        s.small=s.p(.7)
        if s.small: s.focus=s.r.sample(TY,s.r.randint(1,3))
        if OPT: s.focus=s.r.sample(['U?','U?','E','E','Hit?','U','[U]','str'],s.r.randint(1,4)); s.young=s.r.choice([0,0,.05])
    def v(s): s.n+=1; return f'v{s.n}'
    def p(s,x): return s.r.random()<x
    def I(s): return s.r.choice(['i%5','(i+1)%5','(i+3)%5','0','2'])
    def J(s): return s.r.choice(['i%3','(i+1)%3','0','1'])
    def key(s): return s.r.choice(['$"key {i%4}"','"fix"',f'{s.r.choice(["w.sel","w.us[i%5]"])}.name'])
    def vs(s,env,t): return [n for n,x,_ in env if x==t]
    def txt(s): return f'$"{s.r.choice("abcdefgh")}{s.v()} text {{i}} long enough"'
    def lit(s,t,env,d):
        """a new value around others"""
        r=s.r; e=lambda t: s.ex(t,env,d+1)
        if t=='U': return 'mu(i+%d)'%r.randint(1,90) if s.p(.7) else f'U {{ id: i, hp: 3, name: {e("str")}, target: {e("U?")}, tags: [i, 5], pals: {e("[U]")}, e: {e("E")}, pos: P {{ x: i, y: 2 }} }}'
        if t=='U?': return s.ex('U',env,d+1)
        if t=='[U]': return r.choice(['[]',f'[{e("U")}]',f'[{e("U")}, {e("U")}]'])
        if t=='Hit': return f'Hit {{ u: {e("U")}, at: i, s: {e("str")}, p: P {{ x: i, y: 3 }} }}'
        if t=='Hit?': return e('Hit')
        if t=='[Hit]': return f'[{e("Hit")}]'
        if t=='E':
            return r.choice([lambda:'Non',lambda:f'One({e("U")})',lambda:f'One({e("U")})',lambda:f'Two({e("U")}, {e("str")})',lambda:f'Say({e("str")})',lambda:f'Lst({e("[U]")})',lambda:f'Ints({e("[int]")})',lambda:f'Bag({e("Hit")})',lambda:f'Pt({e("U")}.pos, i)',lambda:f'In({e("E")}, i)'])()
        if t=='L': return r.choice(['Nil',f'Cons({e("U")}, {e("L")})',f'Cons({e("U")}, {e("L")})'])
        if t=='str': return s.txt()
        if t=='[int]': return r.choice(['[i, 7, 8]','[i]'])
        raise Exception(t)
    def ex(s,t,env,d=None):
        r=s.r; o=[]
        if d is None: d=s.base
        loc=s.vs(env,t)
        if d>3:
            return {'U':'w.sel','U?':'none','[U]':'w.near','Hit':'w.hit','Hit?':'none','[Hit]':'w.hs','E':'w.e','L':'w.l','str':'w.log','[int]':'w.row'}[t]
        if t=='U' and s.p(s.young): return s.lit(t,env,d)
        x=r.random()
        if loc and x<.38: return r.choice(loc)
        us=s.vs(env,'U'); hs=s.vs(env,'Hit'); a=s.vs(env,'[U]')
        fs=[f for f in s.f if f[1]==t]
        if fs and x<(.85 if d<=s.base else .6):
            return s.call(r.choice(fs),env,d)
        if x<.68 and d<2: return f'(i%{r.randint(2,4)} == {r.randint(0,1)} ? {s.ex(t,env,d+1)} : {s.ex(t,env,d+1)})'
        if t=='U':
            o=['w.sel',f'w.us[{s.I()}]',f'w.us[{s.I()}]','w.hit.u','w.tr.u',f'w.tr.kids[{s.J()}].u']+[h+'.u' for h in hs]
            if x<.75: return f'({s.opt("U?",env,d+1)} ?? {r.choice(o)})'
            for y in a: o.append(f'(len({y}) > 0 ? {y}[0] : w.sel)')
            if s.p(.12): 
                y=r.choice(['w.near',f'w.g[{s.J()}]']+a); o=[f'(len({y}) > 1 ? {r.choice([f"pop({y})",f"remove({y}, 0)"])} : w.sel)']
            if s.p(.1): o=[f'(has(w.m, i%4) ? w.m[i%4] : w.sel)','(has(w.ms, "fix") ? w.ms["fix"] : w.sel)']
            return r.choice(o)
        if t=='U?':
            o=['w.o','w.c','w.sel.target',f'w.us[{s.I()}].target','none']+[u+'.target' for u in us]
            if x<.85: return s.ex('U',env,d+1)
            return r.choice(o)
        if t=='[U]':
            o=['w.near','w.us',f'w.g[{s.J()}]','w.sel.pals']+[u+'.pals' for u in us]+a
            y=r.choice(o)
            if x<.92:
                return r.choice([f'filter({y}, q => q.hp > i%{r.randint(2,9)})',f'copy({y})',f'{y}[..len({y})/2]',f'{y}[len({y})/2..]',f'map({r.choice(["w.row","w.gi[0]"])}, q => w.us[q%5])',f'map({r.choice(["w.hs","w.tr.kids"])}, q => q.u)',f'filter(copy({y}), q => q.id%2 == 0)',f'map({y}, q => q)', s.lit(t,env,d)])
            return y
        if t=='Hit':
            if x<.85: return s.lit(t,env,d)
            return r.choice(['w.hit','w.hit','(len(w.hs) > 0 ? w.hs[0] : w.hit)','(w.ho ?? w.hit)'])
        if t=='Hit?':
            if x<.8: return s.lit(t,env,d)
            return r.choice(['w.ho','none','w.hit'])
        if t=='[Hit]':
            if x<.75: return s.lit(t,env,d)
            return r.choice(['w.hs','filter(w.hs, q => q.at%2 == 0)','w.hs[..len(w.hs)/2]','copy(w.hs)'])
        if t=='E':
            if x<.88: return s.lit(t,env,d)
            return r.choice(['w.e','w.e2',f'w.es[{s.J()}]','w.sel.e','w.tr.e']+[u+'.e' for u in us])
        if t=='L':
            if x<.82: return s.lit(t,env,d)
            return r.choice(['w.l','w.ls[0]','w.ls[1]'])
        if t=='str':
            if x<.8: return s.txt()
            return r.choice(['w.log','w.sel.name','w.hit.s']+[u+'.name' for u in us]+[h+'.s' for h in hs])
        if t=='[int]':
            if x<.8: return s.lit(t,env,d)
            return r.choice(['w.row','w.gi[0]','w.sel.tags','copy(w.row)']+[u+'.tags' for u in us])
    def opt(s,t,env,d=0):
        o=s.vs(env,t); fs=[f for f in s.f if f[1]==t]
        if fs and s.p(.6): return s.call(s.r.choice(fs),env,d)
        o+=['w.ho'] if t=='Hit?' else ['w.o','w.c','w.sel.target',f'w.us[{s.I()}].target']+[u+'.target' for u in s.vs(env,'U')]
        return s.r.choice(o)
    def call(s,f,env,d):
        n,_,ex=f
        a=['w',s.ex('U',env,max(d+1,2)),s.r.choice(['i','i','i+1'])]+[s.ex(t,env,max(d+1,2)) for t in ex]
        return f'{n}({", ".join(a)})'
    def place(s,t,env):
        us=s.vs(env,'U')+['w.sel']
        p=s.r.choice(PL[t])
        p=p.replace('KEY',s.key()).replace('[I]',f'[{s.I()}]').replace('[J]',f'[{s.J()}]').replace('X',s.r.choice(us))
        if p.endswith('.pals0'):
            q=p[:-1]; return f'if len({q}) > 0 {{ {q}[0] = ',' }'
        return p+' = ',''
    def ty(s): return s.r.choice(s.f)[1] if s.f and s.p(.65) else s.r.choice(s.focus)
    def store(s,env,ind):
        t=s.ty(); a,b=s.place(t,env); return [f'{ind}{a}{s.ex(t,env)}{b}']
    def change(s,n,t,env,ind):
        r=s.r
        if t=='U':
            return [ind+r.choice([f'{n}.hp += 3',f'{n}.name = {s.txt()}',f'{n}.target = {s.ex("U?",env)}',f'if len({n}.tags) < 6 {{ push({n}.tags, i) }}',f'{n}.pos.x += 1',f'{n}.tags = [i]',f'{n}.e = {s.ex("E",env)}',f'if len({n}.pals) < 4 {{ push({n}.pals, {s.ex("U",env)}) }}'])]
        if t=='[U]': return [ind+r.choice([f'if len({n}) < 6 {{ push({n}, {s.ex("U",env)}) }}',f'if len({n}) > 0 {{ {n}[0] = {s.ex("U",env)} }}',f'sort_by({n}, q => q.hp*100+q.id)',f'reverse({n})',f'if len({n}) > 0 {{ {n}[len({n})-1].name = {s.txt()} }}',f'if len({n}) > 1 {{ remove({n}, 0) }}',f'if len({n}) < 6 {{ insert({n}, 0, {s.ex("U",env)}) }}'])]
        if t=='Hit': return [ind+r.choice([f'{n}.at += 3',f'{n}.u = {s.ex("U",env)}',f'{n}.s = {s.txt()}',f'{n}.p.y += 1'])]
        if t=='[Hit]': return [ind+r.choice([f'if len({n}) > 0 {{ {n}[0].at += 2 }}',f'if len({n}) < 5 {{ push({n}, {s.ex("Hit",env)}) }}',f'if len({n}) > 0 {{ {n}[0] = {s.ex("Hit",env)} }}'])]
        if t=='[int]': return [f'{ind}if len({n}) < 7 {{ push({n}, i) }}']
        return []
    def stmt(s,env,ind,d,ret):
        """gives lines; may add to env"""
        r=s.r; x=r.random(); sub=ind+T
        if x<.27: return s.store(env,ind)
        if x<.42:
            t=s.ty(); n=s.v(); m=r.random()<.4
            l=[f'{ind}{"var" if m else "let"} {n}: {t} = {s.ex(t,env)}']
            env.append((n,t,m)); return l
        if x<.5:
            m=[(n,t) for n,t,q in env if q]
            if m:
                n,t=r.choice(m); return [f'{ind}{n} = {s.ex(t,env)}']
            return s.store(env,ind)
        if x<.62:
            m=[(n,t) for n,t,q in env if t in('U','[U]','Hit','[Hit]','[int]')]
            if m:
                n,t=r.choice(m); return s.change(n,t,env,ind)
            return s.change(r.choice(['w.near',f'w.g[{s.J()}]']),'[U]',env,ind)
        if x<.68:
            n,t=r.choice([('w.near','U'),(f'w.g[{s.J()}]','U'),('w.hs','Hit'),('w.logs','str'),('w.sel.pals','U'),('w.es','E')])
            if n=='w.es': return [f'{ind}push(w.es, {s.ex(t,env)})',f'{ind}if len(w.es) > 5 {{ remove(w.es, 0) }}']
            return [f'{ind}if len({n}) < 6 {{ push({n}, {s.ex(t,env)}) }} else {{ '+r.choice([f'remove({n}, 0)',f'{n} = []',f'pop({n})'])+' }']
        if d<3 and x<.76:
            n=s.v()
            t,a=r.choice([('U',s.ex('[U]',env)),('U','w.us'),('U','w.us'),('Hit',s.ex('[Hit]',env))])
            if a=='[]' : a='w.near'
            if a.startswith('[') or a in s.vs(env,'[U]') or a in s.vs(env,'[Hit]') or a not in ('w.us',): a=f'({a})[..{r.randint(1,3)}*0+min(3, len({s.r.choice(["w.near","w.us"])}))*0]' if False else a
            env2=env+[(n,t,False)]
            # the array may grow while it is walked: at most 5 rounds
            c=s.v()
            return [f'{ind}var {c} = 0',f'{ind}for {n} in {a} {{',f'{sub}{c} += 1',f'{sub}if {c} > 4 {{ break }}']+s.block(env2,sub,d+1,ret,True)+[ind+'}']
        if d<3 and x<.84:
            n=s.v(); t=r.choice(['U','U','Hit'])
            q=s.opt(t+"?",env,s.base)
            if AVOID: env[:]=[x for x in env if x[0]!=q]
            l=[f'{ind}if let {n} = {q} {{']+s.block(env+[(n,t,False)],sub,d+1,ret)
            if s.p(.3): l+=[ind+'} else {']+s.block(list(env),sub,d+1,ret)
            return l+[ind+'}']
        if d<3 and x<.9:
            e=s.vs(env,'E'); q=r.choice(e) if e and s.p(.6) else s.ex('E',env)
            if q.startswith('('): q=q
            if AVOID: env[:]=[x for x in env if x[0]!=q]
            n=s.v(); L=[f'{ind}match {q} {{']
            for pat,b in (('One(#)',[('#','U')]),('Two(#, #s)',[('#','U'),('#s','str')]),('Lst(#)',[('#','[U]')]),('Bag(#)',[('#','Hit')]),('Say(#)',[('#','str')]),('Ints(#)',[('#','[int]')]),('In(#, _)',[('#','E')])):
                if NOREC and pat.startswith('In'): continue
                if s.p(.4): L+=[f'{sub}{pat.replace("#",n)} => {{']+s.block(env+[(a.replace('#',n),t,False) for a,t in b],sub+T,d+1,ret,n=(1,2))+[sub+'}']
            return L+[f'{sub}_ => {{}}',ind+'}']
        if d<3 and x<.92 and not NOREC:
            e=s.vs(env,'L'); q=r.choice(e) if e and s.p(.7) else s.ex('L',env); n=s.v()
            return [f'{ind}match {q} {{',f'{sub}Cons({n}, {n}t) => {{']+s.block(env+[(n,'U',False),(n+'t','L',False)],sub+T,d+1,ret,n=(1,2))+[sub+'}',f'{sub}Nil => {{}}',ind+'}']
        if d<3 and x<.95:
            return [f'{ind}if i%{r.randint(2,5)} == {r.randint(0,1)} {{']+s.block(list(env),sub,d+1,ret)+[ind+'}']
        if s.procs and x<.98:
            q=r.choice(s.procs); return [ind+s.call(q,env,s.base)]
        us=s.vs(env,'U')
        if us: return [f'{ind}print(hu({r.choice(us)}, 2))']
        return s.store(env,ind)
    def block(s,env,ind,d,ret,loop=False,n=(1,3)):
        env=list(env); l=[]
        for _ in range(s.r.randint(*n)): l+=s.stmt(env,ind,d,ret)
        if d and s.p(.12): l.append(f'{ind}if i%{s.r.randint(2,5)} == 1 {{ {"return "+s.ex(ret,env) if ret else "return"} }}' if ret!='main' else '')
        elif loop and s.p(.2): l.append(f'{ind}if i%{s.r.randint(2,4)} == 1 {{ {s.r.choice(["break","continue"])} }}')
        if not any(x.strip() for x in l): l=[f'{ind}w.sel.hp += 1']
        return [x for x in l if x]
    def func(s,k):
        r=s.r; t=s.ty(); n=f'f{k}'; ex=[s.ty() for _ in range(r.choice([0,0,0,1,1,2]))]
        env=[('u','U',False)]+[(f'p{j}',q,False) for j,q in enumerate(ex)]
        l=[]; x=r.random()
        if x<.2 and t in('U','U?','E','L','[U]','[Hit]','Hit'):
            b=s.v(); init={'U':s.ex('U',env),'U?':'none','E':'Non','L':r.choice(['Nil','w.l']),'[U]':r.choice(['[]','[]',s.ex('[U]',env)]),'[Hit]':'[]','Hit':s.ex('Hit',env)}[t]
            env.append((b,t,True)); y=s.v(); env2=env+[(y,'U',False)]
            up={'U':y,'U?':y,'E':r.choice([f'One({y})',f'Two({y}, {y}.name)']),'L':f'Cons({y}, {b})','Hit':None}.get(t)
            up=f'{b} = {up}' if up else (f'{b}.u = {y}' if t=='Hit' else f'if len({b}) < 6 {{ push({b}, {y if t=="[U]" else f"Hit {{ u: {y}, at: i, s: {y}.name, p: {y}.pos }}"}) }}')
            l=[f'{T}var {b}: {t} = {init}',f'{T}for {y} in w.us {{',f'{T}{T}if {y}.hp > i%{r.randint(3,9)} {{ {up} }}',T+'}']
            if s.p(.3): l+=s.block(env,T,1,t,n=(1,1))
            l.append(f'{T}return {b if s.p(.85) else s.ex(t,env)}')
        elif x<.4: # make, store, give back
            b=s.v(); l=[f'{T}let {b}: {t} = {s.lit(t,env,s.base)}']; env.append((b,t,False))
            if s.p(.3): l+=s.change(b,t,env,T)
            if s.p(.2): l+=s.block(env,T,1,t,n=(1,1))
            if t in('U','Hit') and s.p(.5): l.append(f'{T}push({"w.near" if t=="U" else "w.hs"}, {b})')
            else:
                a,c=s.place(t,env); l.append(f'{T}{a}{b}{c}')
            if s.p(.35): l+=s.block(env,T,1,t,n=(1,2))
            l.append(f'{T}return {b}')
        elif x<.5: # calls itself
            c=f'{n}(w, {s.ex("U",env,2)}, i-1{"".join(", "+s.ex(q,env,2) for q in ex)})'
            l=[f'{T}if i%4 == 0 || i < 1 {{ return {s.ex(t,env,1)} }}',f'{T}return {c}']
        else:
            for _ in range(r.randint(0,2)): l+=s.stmt(env,T,1,t)
            for _ in range(r.randint(0,2)): l.append(f'{T}if i%{r.randint(2,5)} == {r.randint(0,1)} {{ return {s.ex(t,env)} }}')
            l.append(f'{T}return {s.ex(t,env)}')
        s.out.append(f'fn {n}(w: W, u: U, i: int{"".join(f", p{j}: {q}" for j,q in enumerate(ex))}) -> {t} {{\n'+'\n'.join(l)+'\n}\n')
        s.f.append((n,t,ex))
    def proc(s,k):
        n=f'act{k}'; ex=[s.ty() for _ in range(s.r.choice([0,0,1]))]
        env=[('u','U',False)]+[(f'p{j}',q,False) for j,q in enumerate(ex)]
        s.out.append(f'fn {n}(w: W, u: U, i: int{"".join(f", p{j}: {q}" for j,q in enumerate(ex))}) {{\n'+'\n'.join(s.block(env,T,0,None))+'\n}\n')
        s.procs.append((n,None,ex))
    def prog(s,rounds):
        r=s.r
        for k in range(r.randint(1,2 if s.small else 4)): s.func(k)
        for k in range(r.choice([0,0,1] if s.small else [0,1,1,2])): s.proc(k)
        env=[]; pre=[]
        for _ in range(r.choice([0,0,1,2])):
            t=s.ty(); n=s.v(); pre.append(f'{T}var {n}: {t} = {s.ex(t,[]).replace("i%","1%").replace("(i+","(1+").replace("{i","{1").replace("i,","1,").replace("[i]","[1]").replace("i+","1+")}'); env.append((n,t,True))
        body=s.block(env,T*2,1,'main',n=(1,2 if s.small else s.r.choice([2,3,5])))
        for f in s.f:
            if s.p(.6):
                a,b=s.place(f[1],env); m=r.random()
                if m<.5: body.insert(0,f'{T*2}{a}{s.call(f,env,s.base)}{b}')
                else:
                    n=s.v(); q=[f'{T*2}{"let" if m<.8 else "var"} {n}: {f[1]} = {s.call(f,env,s.base)}']
                    e2=env+[(n,f[1],m>=.8)]
                    if m>=.8: q.append(f'{T*2}if i%3 == 1 {{ {n} = {s.ex(f[1],env)} }}')
                    if s.p(.5): q+=s.change(n,f[1],e2,T*2)
                    q.append(f'{T*2}{a}{n}{b}' if s.p(.7) else f'{T*2}if i%4 < 3 {{ {a}{n}{b} }}')
                    if s.p(.3): q+=s.change(n,f[1],e2,T*2)
                    if s.p(.3): q+=s.stmt(e2,T*2,1,'main')
                    body=q+body
        tail=[f'{T*2}print({ {"U":f"hu({n}, 2)","[U]":f"ha({n})","E":f"he({n}, 2)","L":f"hl({n}, 0)","Hit":f"hh({n})","str":f"hs({n})","[int]":f"hi({n})"}.get(t,"0")})' for n,t,_ in env]
        pre=[x.replace(', i)',', 1)') for x in pre]
        loop=pre+[f'{T}for i in at..at+{rounds} {{',f'{T*2}let was = hw(w)+junk(i)']+tail+body+[f'{T*2}t += junk(i+7)',f'{T*2}print(was+hw(w)+t%1000)']+tail+[T+'}']
        if s.p(.5):
            return HEAD+''.join(s.out)+'fn rounds(w: W, at: int) -> int {\n\tvar t = 0\n'+'\n'.join(loop)+'\n\treturn t\n}\nfn main() {\n\tlet w = world()\n\tfor k in 0..2 { print(rounds(w, k*20)) }\n\tprint(hw(w))\n}\n'
        return HEAD+''.join(s.out)+'fn main() {\n\tlet w = world()\n\tlet at = 0\n\tvar t = 0\n'+'\n'.join(loop)+'\n\tprint(hw(w))\n}\n'
if __name__=='__main__':
    CS=sys.argv[1].split(','); A,B=int(sys.argv[2]),int((sys.argv+[0,0])[3]); MODE=sys.argv[4] if len(sys.argv)>4 else 'run'
    N=int(os.environ.get('ROUNDS','14'))
    if os.environ.get('SHOW'): print(G(A).prog(N)); sys.exit()
    def run(c,d,t=20):
        e=dict(os.environ,ASAN_OPTIONS='detect_leaks=0',FLEDGE_THREADS='1')
        lim=None if MODE=='asan' else lambda: resource.setrlimit(resource.RLIMIT_AS,(3<<30,3<<30))
        try:
            r=subprocess.run(c,cwd=d,capture_output=True,text=True,errors='replace',timeout=t,env=e,preexec_fn=lim); return r.returncode,r.stdout,r.stderr[-1500:]
        except subprocess.TimeoutExpired: return 'slow','',''
    def one(seed):
        with tempfile.TemporaryDirectory(dir='/tmp/claude-0/s/906597951745/scratchpad/rev14') as d:
            open(d+'/x.fdg','w').write(G(seed).prog(N))
            w=run([V+CS[0],'run','--interpret','x.fdg'],d)
            if w[0]=='slow': return seed,'slow'
            if '"errors"' in w[1]: return seed,'refused '+w[1][:500]
            res='ok' if w[0]==0 else 'stopped '+w[2][:150]
            if MODE=='asan' and w[0]: return seed,res
            code={}
            for c in CS:
                if MODE=='run': g=run([V+c,'run','x.fdg'],d)
                else:
                    b=run([V+c,'build','--release','x.fdg','-o','x','--emit-c','x.c'],d,90)
                    if b[0]: return seed,'WRONG build '+c+b[1][:200]
                    if MODE=='code':
                        code[c]=open(d+'/x.c').read(); continue
                    if MODE=='asan':
                        if c=='last':
                            code[hash(open(d+'/x.c').read())]=c; continue
                        k=code.setdefault(hash(open(d+'/x.c').read()),c)
                        if k!=c: continue
                        b=run(['clang','-O0','-fwrapv','-fsanitize=address','-w','x.c','-o','x','-lm','-pthread'],d,90)
                        if b[0]: return seed,'refused clang '+b[2][:200]
                    g=run([d+'/x'],d)
                if g[0]=='slow': return seed,'slow'
                if (g[0]==0)!=(w[0]==0) or g[1]!=w[1]: res='WRONG '+c+f' {w[0]} {g[0]} {g[2][:300]!r}' if not res.startswith('WRONG') else res+' + '+c
            if MODE=='code': return seed,'same' if len(set(code.values()))==1 else 'differ'
            if MODE=='asan' and res=='ok': res='ok' if len(code)>1 else 'same'
            return seed,res
    n={}
    with cf.ThreadPoolExecutor(int(os.environ.get('J','2'))) as x:
        for seed,r in x.map(one,range(A,B)):
            k=r.split()[0]; n[k]=n.get(k,0)+1
            if k=='WRONG' or k in('refused','stopped') and n[k]<8: print(seed,r,flush=True)
            if seed%50==0: print('..',seed,n,flush=True)
    print(n)
