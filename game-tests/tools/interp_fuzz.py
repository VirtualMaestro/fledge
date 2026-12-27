#!/usr/bin/env python3
# interp_fuzz.py SEED: variations of the loops whose rounds the interpreters reclaim (spec/memory.md, "Limits"):
# `x = value`, `p.f = value`, `a[i%k] = value`, `m[i%k] = value`, queues, globals, with other names of the data.
import random,sys
r=random.Random(int(sys.argv[1])); c=r.choice
T={'str':lambda d:c(['str(i)','"a"+str(i*7)','text(i)','$"{i}-{j}"','keep[0]','up(text(i+j))','last','(i%2==0 ? str(i) : keep[1])','slice(text(i), 0, 2)','trim(" "+str(i)+" ")','join([str(i), text(j)], "-")','w.name','gname','note(w, i)','upper(text(i))','wide(i)']),
 'arr':lambda d:c(['[i, j]','range(0, i%5+1)','nums(i)','w.xs','copy(w.xs)','map(w.xs, x => x+i)','same(w.xs)','same([i])','filter(range(0, 9), x => x%2==i%2)','gxs','put(w, i)','sorted(i)','[len(text(i))]']),
 'P':lambda d:c(['P { s: str(i), xs: [i], q: none }','point(i)','w.p','P { s: "q", xs: w.xs, q: none }','P { s: text(i), xs: nums(i), q: w.p }','P { s: str(i), xs: [j], q: point(i) }','hold(w, i)','gp','twice(point(i))','pick(w.p, point(i), i)'])}
ty={'str':'str','arr':'[int]','P':'P'}
def show(t,x): return {'str':x,'arr':f'total({x})','P':f'sum_p({x})'}[t]
print('''struct P { s: str, xs: [int], q: P? }

struct W { name: str, xs: [int], p: P, all: [P], log: [str] }

var gname = "g"
var gxs: [int] = [1, 2]
var gp = P { s: "gp", xs: [1], q: none }
var gs: [str] = ["", "", "", "", "", ""]
var gm: {int: str} = {}

fn text(i: int) -> str = "t"+str(i%1000)+"x"
fn wide(i: int) -> str = "0123456789012345678901234567890123456789"+str(i)
fn up(s: str) -> str = s
fn nums(i: int) -> [int] = [i, i+1, i+2]
fn same(a: [int]) -> [int] = a
fn sorted(i: int) -> [int] {
	let a = [i%7, 3, i%5]
	sort(a)
	return a
}
fn point(i: int) -> P = P { s: "p"+str(i), xs: [i], q: none }
fn twice(p: P) -> P = P { s: p.s+p.s, xs: p.xs, q: p }
fn pick(a: P, b: P, i: int) -> P = i%3==0 ? a : b
fn total(a: [int]) -> int = int(sum(a)%1000003)+len(a)
fn sum_p(p: P) -> str {
	let s = p.s+":"+str(total(p.xs))
	if let q = p.q { return s+"/"+q.s+str(total(q.xs)) }
	return s
}
fn note(w: W, i: int) -> str {
	let s = "n"+str(i)
	if i%4==0 { w.log[0] = s }
	return s
}
fn put(w: W, i: int) -> [int] {
	let a = [i, 2]
	if i%3==0 { w.xs = a }
	return a
}
fn hold(w: W, i: int) -> P {
	let p = point(i)
	if i%5==0 { w.p = p }
	return p
}
fn set_s(p: P, s: str) { p.s = s }
fn set_xs(p: P, a: [int]) { p.xs = a }
fn set_m(m: {int: str}, k: int, s: str) { m[k] = s }
fn set_mp(m: {int: P}, k: int, s: P) { m[k] = s }
fn churn(n: int) -> int {
	var t = 0
	for i in 0..n {
		let s = "zz"+str(i*31)
		let b = [i, i, i]
		t = (t+len(s)+b[1])%1000003
	}
	return t
}
''')
o=[]; n=[0]
def p(s,i=1): o.append('\t'*i+s)
def v(k): n[0]+=1; return f'{k}{n[0]}'
def extra(t,x):
    if r.random()<.35: p(c([f'keep[i%2] = str(i)','s = (s+churn(3))%1000003','if i==7 { continue }','if i==n-2 { break }','w.name = str(i)','gname = str(i)','gxs = [i]','gp = point(i)','w.p = point(i)','w.xs = [i, 9]','last = text(i)','let u = text(i)+text(j)\n\t\ts += len(u)',f'print({show(t,x)})' if x else 's += 1']),2)
def after(t,xs):
    p('s = (s+churn(20))%1000003')
    for x in xs: p(f'print({show(t,x)})')
def shape():
    t=c(['str','str','arr','P']); k=c([1,2,3,5]); val=T[t]; lo=c(['0','0','0','1','2','n-3']); hi=c(['n','n','n','2','k','0'])
    f=r.randrange(9); hdr=f'for i in {lo}..{hi} {{'
    if f==0:
        x=v('x'); y=v('y'); p(f'var {x}: {ty[t]} = {val(0).replace("last",chr(34)+"l"+chr(34))}'); al=r.random()<.4
        if al: p(f'let {y} = {x}')
        p(hdr); extra(t,None); p(f'{x} = {val(0)}',2); extra(t,x); p('}'); after(t,[x]+([y] if al else []))
    elif f==1:
        x=v('p'); fld,ft=c([('s','str'),('xs','arr'),('q','P')]); al=r.random()<.35
        p(f'let {x} = {c(["P { s: str(j), xs: [j], q: none }","point(j)","P { s: gname, xs: gxs, q: gp }"])}')
        if al: y=v('y'); p(f'let {y} = {c([x,x+".xs" if ft=="arr" else x+".s" if ft=="str" else x+".q"])}')
        p(hdr); extra('P',None)
        w=T[ft](0); p(f'set_{fld}({x}, {w})' if fld!='q' and r.random()<.3 else f'{x}.{fld} = {w}',2); extra('P',x); p('}'); after('P',[x])
        if al: p(f'print({y}==none)' if False else f'print({show("P",y) if o and f"let {y} = {x}" in chr(10).join(o).split(chr(9)) else 1})')
    elif f in (2,3):
        x=v('a'); m=c([k,k+1]); init=c([f'array({m}, {val(0).replace("last","text(j)")})',f'map(range(0, {m}), z => {val(0).replace("last","text(j)")})'])
        p(f'let {x} = {init}'); al=r.random()<.3
        if al: y=v('y'); p(f'let {y} = {c([x,x+"[0]"])}'); g=o[-1].endswith('[0]')
        p(hdr); extra(t,None); p(f'{x}[i%{k}] = {val(0)}',2); extra(t,x+'[0]'); p('}'); after(t,[f'{x}[{z}]' for z in range(m)])
        if al: p(f'print({show(t,y if g else y+"[0]")})')
    elif f==4:
        x=v('b'); m=k+1; p(f'let {x} = map(range(0, {m}), z => {c(["P { s: str(z), xs: [z], q: none }","point(z)"])})')
        if r.random()<.3: y=v('y'); p(f'let {y} = {x}[0]'); 
        else: y=None
        fld,ft=c([('s','str'),('xs','arr')]); p(hdr); p(f'{x}[i%{k}].{fld} = {T[ft](0)}',2); extra('P',x+'[0]'); p('}'); after('P',[f'{x}[{z}]' for z in range(m)]+([y] if y else []))
    elif f==5:
        x=v('m'); key,kt=c([(f'i%{k}','int'),(f'str(i%{k})','str'),(f'"k"+str(i%{k})','str')])
        lit={'int':'1','str':'"1"'}[kt]
        p(f'let {x}: {{{kt}: {ty[t]}}} = {{}}')
        if r.random()<.5: p(f'{x}[{lit}] = {val(0).replace("last","text(j)")}')
        p(hdr); extra(t,None)
        if kt=='int' and t in('str','P') and r.random()<.4: p(f'set_{"m" if t=="str" else "mp"}({x}, {key}, {val(0)})',2)
        else: p(f'{x}[{key}] = {val(0)}',2)
        extra(t,None); p('}'); p('s = (s+churn(20))%1000003'); p(f'for z in keys({x}) {{ print($"{{z}} {{{show(t,x+"[z]")}}}") }}')
    elif f==6:
        x=v('q'); p(f'let {x}: [{ty[t]}] = []'); p(hdr); extra(t,None); p(f'push({x}, {val(0)})',2); p(f'if len({x})>{k} {{ remove({x}, 0) }}',2); extra(t,x+'[0]' if False else None); p('}'); p('s = (s+churn(20))%1000003'); p(f'for z in {x} {{ print({show(t,"z")}) }}')
    elif f==7:
        g,ft=c([('gname','str'),('gxs','arr'),('gp','P'),(f'gs[i%{k}]','str'),(f'gm[i%{k}]','str')]); al=c([None,'gname','gp','gxs']); 
        if al: y=v('y'); p(f'let {y} = {al}')
        p(hdr); extra('str',None); p(f'{g} = {T[ft](0)}',2); extra('str',None); p('}'); after('str',['gname','gs[0]','gs[1]','sum_p(gp)','str(total(gxs))']); p('for z in keys(gm) { print($"{z} {gm[z]}") }')
        if al: p(f'print({show({"gname":"str","gp":"P","gxs":"arr"}[al],y)})')
    else:
        x=v('x'); y=v('y'); p(f'var {x}: {ty[t]} = {val(0).replace("last","text(j)")}'); p(f'var {y} = {x}'); p(hdr); p(f'{y} = {x}',2); p(f'{x} = {val(0)}',2); extra(t,y); p('}'); after(t,[x,y])
for _ in range(c([1,1,2,3])): shape()
print('fn go(w: W, n: int, j: int) -> int {\n\tvar s = 0\n\tlet i = 3\n\tlet k = 2\n\tlet keep = ["k0", "k1"]\n\tvar last = "l"')
print('\n'.join(o)); print('\tprint($"{keep[0]} {keep[1]} {last} {w.name} {w.log[0]} {gname} {total(w.xs)} {total(gxs)} {sum_p(w.p)} {sum_p(gp)}")\n\treturn s\n}\n')
print('fn main() {\n	let w = W { name: "w", xs: [4, 5], p: point(50), all: [], log: ["l"] }\n	for n in [0, 1, 2, 5, 12, 40] { print(go(w, n, n+1)) }\n}')
