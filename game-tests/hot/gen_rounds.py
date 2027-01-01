"""Programs whose loops make things in each round and give them to small functions; an edit changes what such a function
stores or gives back. program(seed) gives the versions, a function that makes the model, and rounds between reloads."""
import random,os
TAKE=os.environ.get('TAKE') # takes out of the list whose item a branch stores or gives up
TYPES='''struct Row {
	n: int
	xs: [int]
	t: str
}

struct W {
	n: int
	a: Row
	b: Row
	list: [Row]
	t: str
	xs: [int]
	names: [str]
	m: {str: Row}
	o: Row?
	f: fn(int) -> int
}

'''
FIXED='''fn row(i: int) -> Row {
	return Row { n: i, xs: [i, i+1, i+2], t: "row"+str(i) }
}

fn rs(r: Row) -> int {
	var s = r.n+len(r.t)*3
	for x in r.xs {
		s = (s*7+x)%1000003
	}
	return s
}

fn ts(t: str) -> int {
	var s = len(t)
	for i in 0..len(t) {
		s = (s*31+t[i])%1000003
	}
	return s
}

fn xsum(xs: [int]) -> int {
	var s = len(xs)
	for x in xs {
		s = (s*7+x)%1000003
	}
	return s
}

fn all(w: W) -> int {
	var s = w.n+rs(w.a)*3+rs(w.b)*5+ts(w.t)*7+ts(w.a.t)+ts(w.b.t)+xsum(w.xs)+w.f(2)
	for r in w.list {
		s = (s*11+rs(r)+ts(r.t))%1000003
	}
	for t in w.names {
		s = (s*13+ts(t))%1000003
	}
	s += rs(w.m["k"])
	if let r = w.o {
		s += rs(r)
	}
	return s%1000003
}

'''
# header and bodies: first those that store nothing old, then the others
Rnew=['row(i)','Row { n: i, xs: [i, 4], t: "n"+str(i) }','Row { n: r.n, xs: map(r.xs, x => x+1), t: r.t+"!" }','Row { n: r.n, xs: [r.n], t: "lit" }']
Rold=['r','w.a','w.b','w.list[0]','Row { n: 1, xs: r.xs, t: "p" }','Row { n: 2, xs: [i], t: r.t }','Row { n: 3, xs: w.xs, t: w.t }','(w.o ?? r)']
Tnew=['"c"','str(i)+"t"','r.t+"y"','upper(r.t)','slice(r.t, 0, 2)']
Told=['r.t','w.t','w.a.t','w.names[0]']
Xnew=['[i, 2]','map(r.xs, x => x*2)','filter(r.xs, x => x%2 == 0)','map(range(0, 4), k => k+i)']
Xold=['r.xs','w.xs','w.a.xs','w.b.xs']
def exprs(r):
    def R(): return r.choice(Rnew if r.random()<.5 else Rold)
    def T(): return r.choice(Tnew if r.random()<.5 else Told)
    def X(): return r.choice(Xnew if r.random()<.5 else Xold)
    return R,T,X
def stmt(r,row='r'):
    if TAKE and r.random()<.4: return '\n	'.join(takes(r,'r','i'))
    R,T,X=exprs(r)
    s=r.choice([lambda:f'w.a = {R()}',lambda:f'w.b = {R()}',lambda:f'w.list[i%2] = {R()}',lambda:f'push(w.list, {R()})\n	remove(w.list, 0)',lambda:f'w.t = {T()}',lambda:f'w.xs = {X()}',
      lambda:f'w.names[i%2] = {T()}',lambda:f'w.m["k"] = {R()}',lambda:f'w.o = {R()}',lambda:f'r.xs = {X()}',lambda:f'r.t = {T()}',lambda:f'w.a.xs = {X()}',lambda:f'w.b.t = {T()}',lambda:'push(r.xs, i)',lambda:'push(w.xs, i)\n	remove(w.xs, 0)',
      lambda:'w.n += r.n',lambda:'w.f = x => x+i',lambda:'w.f = x => x+r.n',lambda:'w.f = x => x+1',lambda:f'let q@ = {R()}\n	w.n += rs(q@)',lambda:f'let q@ = {R()}\n	w.a = q@\n	w.b = q@',lambda:f'w.xs = filter(w.xs, x => x != i)\n	push(w.xs, i)',
      lambda:f'let q@ = w.a\n	w.a = {R()}\n	w.n += rs(q@)',lambda:'w.o = none',lambda:'w.n = 0'])()
    return s
def takes(r,row,i):
    # the list has two items before and after
    R=r.choice(Rnew).replace('r.',row+'.').replace('i',i) if row!='r' else r.choice(Rnew)
    if row!='r': R=r.choice([f'row({i})',f'row({i}+2)'])
    Q='q@'; c=r.choice([f'{i}%2==0',f'{i}%3==0','w.n%2==0',f'rs({Q})%2==0',f'{Q}.n>3',f'{i}<9'])
    st=r.choice([f'w.a = {Q}',f'w.b = {Q}',f'w.list[0] = {Q}',f'w.list[{i}%2] = {Q}',f'w.o = {Q}',f'w.m["k"] = {Q}',f'w.list[len(w.list)-1] = {Q}'])
    el=r.choice(['w.n += 1','w.n = 0',f'w.t = str({i})',f'w.n += {Q}.n',f'w.a = {R}'])
    L=[f'push(w.list, {R})',f'let {Q} = '+r.choice(['pop(w.list)','remove(w.list, 0)','remove(w.list, 1)'])]
    if r.random()<.3: L.append(f'{Q}.n = {i}')
    if r.random()<.3: L.append(f'{Q}.t = "k"+str({i})')
    L+=r.choice([[f'if {c} {{','	'+st,'}'],[f'if {c} {{','	'+st,'} else {','	'+el,'}'],[f'if {c} {{','	'+el,'} else {','	'+st,'}'],
       [f'if {c} {{','	'+el,f'}} else if {i}%5!=1 {{','	'+st,'}'],[f'if {c} {{',f'	if {i}%2==1 {{','		'+st,'	}','}'],[st],[f'w.n += rs({Q})']])
    return L
def program(seed):
    r=random.Random(seed); c=[0]
    R,T,X=exprs(r)
    def st():
        c[0]+=1; return '	'+stmt(r).replace('@',str(c[0]))
    H={'put':('fn put(w: W, r: Row, i: int) -> int {',lambda:['return r.n','return rs(r)','return i'][r.randrange(3)],2),
       'put2':('fn put2(w: W, r: Row, i: int) -> int {',lambda:'return put(w, r, i)',1),
       'get':('fn get(w: W, r: Row, i: int) -> Row {',lambda:'return '+R(),1),
       'txt':('fn txt(w: W, r: Row, i: int) -> str {',lambda:'return '+T(),1),
       'arr':('fn arr(w: W, r: Row, i: int) -> [int] {',lambda:'return '+X(),1),
       'fun':('fn fun(w: W, r: Row, i: int) -> fn(int) -> int {',lambda:'return '+r.choice(['x => x+1','x => x+i','x => x+r.n','x => x+len(w.t)','w.f']),1),
       'may':('fn may(w: W, r: Row, i: int) -> Row? {',lambda:'return '+r.choice(['none',R(),R()]),1)}
    def body(k):
        _,ret,most=H[k]; L=[st() for _ in range(r.choice([0,0,0,1,1,2][:4+most]))]
        if k=='put2' and r.random()<.5: L.append('	return put(w, get(w, r, i), i)')
        else: L.append('	'+ret())
        return L
    base={k:body(k) for k in H}
    def change(cur):
        k=r.choice(list(H)); d=dict(cur); L=list(d[k]); x=r.randrange(4)
        if x==0: L=body(k)
        elif x==1 and len(L)>1: del L[r.randrange(len(L)-1)]
        elif x==2: L[-1]='	'+H[k][1]()
        else: L.insert(0,st())
        d[k]=L; return d
    V=[base]
    for _ in range(14): V.append(change(r.choice([V[-1],base,base])))
    runs=''
    def loop(ind,i,row,deep):
        t='	'*ind; L=[]; use=[row]
        for _ in range(r.randrange(2,6)):
            c[0]+=1; q=f'v{c[0]}'; u=r.choice(use); a=f'(w, {u}, {i})'
            L+=r.choice([[f's += put{a}'],[f's += put2{a}'],[f'let {q} = get{a}',f's += rs({q})'],[f'let {q} = txt{a}',f's += ts({q})'],[f'let {q} = arr{a}',f's += xsum({q})'],
              [f'let {q} = fun{a}',f's += {q}(1)'],[f'w.a = get{a}'],[f'w.list[{i}%2] = get{a}'],[f'w.t = txt{a}'],[f'w.xs = arr{a}'],[f'w.f = fun{a}'],[f'w.o = may{a}'],[f'last = get{a}'],[f'name = txt{a}'],[f'nums = arr{a}'],
              [f'if let {q} = may{a} {{','	s += rs('+q+')','}'],[f'let {q} = get{a}','swap()',f's += rs({q})'],[f'let {q} = row({i}+1)',f's += put(w, {q}, {i})',f's += rs({q})'],['swap()'],[f's += rs({u})'],
              [f'for x in arr{a} {{','	s += x','	swap()','}'],[f'push(w.list, get{a})','remove(w.list, 0)'],[f'w.xs = filter(w.xs, x => x != {i})',f'push(w.xs, {i})'],
              *([[f'for j in 0..3 {{']+loop(1,'j','z@',0)+['}']]*2 if deep else [])])
            if TAKE and r.random()<.4:
                c[0]+=1; x=[y.replace('q@',f'v{c[0]}') for y in takes(r,u,i)]
                for y in range(r.choice([0,0,1])): x.insert(r.randrange(1,3) if x[-1]!='}' else 2,'swap()')
                L+=x
            if L[-1].endswith(f'rs({q})') and not L[-1].startswith('	') : use.append(q)
        return [t+x for x in [f'let {row} = '+r.choice([f'row({i})',f'row({i}*3)'])]+L]
    n=r.randrange(1,4)
    for k in range(n):
        lines='\n'.join(loop(2,'i','r0',1)); c[0]+=1; lines=lines.replace('z@',f'z{c[0]}')
        runs+=f'''fn run{k}() -> int {{
	let w = W {{ n: 0, a: row(1), b: row(2), list: [row(3), row(4)], t: "tt", xs: [1, 2, 3], names: ["n0", "n1"], m: {{"k": row(5)}}, o: none, f: x => x }}
	var s = 0
	var last = row(9)
	var name = "name"
	var nums = [7, 8]
	for i in 0..30 {{
{lines}
		swap()
		s = (s*3+all(w)+rs(last)+ts(name)+xsum(nums))%1000003
		note(s)
	}}
	return s
}}

'''
    def text(d): return TYPES+FIXED+'\n'.join(H[k][0]+'\n'+'\n'.join(d[k])+'\n}\n' for k in H)+'\n'+runs
    def model(used):
        m=TYPES+FIXED
        for k in H:
            h=H[k][0]+'\n'; bs=[]
            for n in used:
                if V[n][k] not in bs: bs.append(V[n][k])
            if len(bs)==1: m+=h+'\n'.join(bs[0])+'\n}\n'; continue
            m+=h+'	let v = ver()\n'
            for j,b in enumerate(bs[1:],1): m+='	if '+' || '.join(f'v == {n}' for n in used if V[n][k]==b)+f' {{\n		return {k}_{j}(w, r, i)\n	}}\n'
            m+=f'	return {k}_0(w, r, i)\n}}\n'
            for j,b in enumerate(bs): m+=h.replace(f'fn {k}(',f'fn {k}_{j}(')+'\n'.join(b)+'\n}\n'
        return m+runs
    return [text(d) for d in V],model,r.choice([1,2,3,5,9])
