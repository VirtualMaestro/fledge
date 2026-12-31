#!/usr/bin/env python3
"""stmts.py COMPILER [pairs N SEED]: loops of one statement, or of N random pairs of them: bytes that stay per round in
release, run and --interpret. Prints what keeps more than 4 bytes."""
import sys, subprocess, random, tempfile, os, concurrent.futures as cf
C=os.path.abspath(sys.argv[1]); H=os.path.dirname(os.path.abspath(__file__))
HEAD='''struct V { x: int, name: str }
value struct P { x: f64, y: f64 }
enum E { Off, On(int), Say(str), Many([int]) }
struct W { n: int, t: str, a: [int], b: [str], m: {str: int}, ms: {int: str}, vs: [V], v: V, o: V?, e: E, es: [E], g: [[int]], mm: {str: {str: int}}, ml: {str: [int]}, p: vec3, ps: [vec3], mv: {str: vec3}, mp: {str: P}, f: f64, os: str?, mo: {str: V} }
fn mv(i: int) -> V = V { x: i, name: $"v {i}" }
fn pick(w: W, i: int) -> V = w.vs[i%len(w.vs)]
fn setn(v: V, s: str) { v.name = s }
fn world() -> W { let w = W { n: 0, t: "", a: array(20, 1), b: array(20, "b"), m: {}, ms: {}, vs: map(range(0, 20), k => mv(k)), v: mv(1), o: none, e: Off, es: array(20, Off), g: map(range(0, 20), k => array(5, k)), mm: {}, ml: {}, p: vec3(0.0), ps: array(20, vec3(0.0)), mv: {}, mp: {}, f: 0.0, os: none, mo: {} }
	for k in 0..20 { w.mm[$"k{k}"] = {"a": 1} ; w.ml[$"k{k}"] = [1] ; w.m[$"k{k}"] = 1 ; w.ms[k] = "x" ; w.mo[$"k{k}"] = mv(k) }
	return w }
'''
S=['w.m[$"k{i%20}"] = i','w.mm[$"k{i%20}"]["a"] = i','w.mm[$"k{i%20}"][$"b{i%5}"] = i','w.ml[$"k{i%20}"] = [i]','w.ml[$"k{i%20}"][0] = i','w.mv[$"k{i%20}"] = vec3(1.0)','w.mp[$"k{i%20}"] = P { x: 1.0, y: 2.0 }',
'w.mo[$"k{i%20}"].x = i','w.mo[$"k{i%20}"] = mv(i)','w.mo[$"k{i%20}"] = w.v','w.mo[$"k{i%20}"].name = str(i)','push(w.ml[$"k{i%20}"], i)\npop(w.ml[$"k{i%20}"])','remove(w.m, $"k{i%20}")\nw.m[$"k{i%20}"] = 1',
'if has(w.m, $"k{i%30}") { w.n += 1 }','w.n = get(w.m, $"k{i%30}", 0)','w.n = w.m[$"k{i%20}"]','w.ms[i%20] = str(i)','w.ms[i%20] += "x"\nif len(w.ms[i%20]) > 9 { w.ms[i%20] = "" }','w.t = str(i)','w.t = $"{w.f} {i}"','w.t += "x"\nif len(w.t) > 50 { w.t = "" }',
'w.a[i%20] = len(str(i))','w.b[i%20] = str(i)','w.b[i%20] = w.b[(i+1)%20]','w.b[i%20] = upper(w.b[i%20])','w.vs[i%20] = mv(i)','w.vs[i%20].name = str(i)','setn(w.vs[i%20], str(i))','setn(pick(w, i), $"n{i}")','w.v = pick(w, i)','w.v = mv(i)','w.o = mv(i)','w.o = none','w.o = pick(w, i)',
'if let x = w.o { x.x = i }','w.e = On(i)','w.e = Say(str(i))','w.e = Many([i])','w.es[i%20] = Say(str(i))','w.es[i%20] = w.e','match w.e {\nSay(s) => w.t = s\nOn(k) => w.n = k\n_ => {}\n}','w.g[i%20] = array(5, i)','w.g[i%20][1] = i','w.g[i%20] = copy(w.g[(i+1)%20])','w.g[i%20] = w.g[(i+1)%20]',
'w.p = vec3(float(i))','w.ps[i%20] = w.p*2.0','w.ps[i%20].x += 1.0','w.f += sqrt(f64(i))','w.os = str(i)','w.os = none','if let s = w.os { w.n = len(s) }','push(w.a, i)\nremove(w.a, 0)','push(w.b, str(i))\nremove(w.b, 0)','push(w.vs, mv(i))\nremove(w.vs, 0)','push(w.vs, w.vs[0])\nremove(w.vs, 0)','insert(w.b, 0, str(i))\npop(w.b)',
'push(w.vs, remove(w.vs, 0))','push(w.b, remove(w.b, 0))','let x = remove(w.vs, 0)\nx.name = $"r{i}"\npush(w.vs, x)','sort(w.a)','sort(w.b)','reverse(w.vs)','w.a = filter(w.a, x => x != 5)\nif len(w.a) < 20 { push(w.a, i) }','w.b = map(w.a, x => str(x))','w.vs = filter(w.vs, x => x.x%7 != 3)\nif len(w.vs) < 20 { push(w.vs, mv(i)) }',
'for k in keys(w.m) { w.n = len(k) }','w.b = keys(w.m)','w.b = split("a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,q,r,s,t,u,v", ",")','w.t = join(w.b[..3], "-")','let c = copy(w.a)\nw.a = c','swap(w.vs, i%20, 3)' ,'let t = w.vs[i%20]\nw.vs[i%20] = w.vs[3]\nw.vs[3] = t','w.n = len(w.t[..1])+i%3','let f: fn(int) -> int = x => x+i\nw.n = f(1)','if w.t == str(i) { w.n = 1 }','w.v = V { x: i, name: w.v.name }','w.v = V { x: w.v.x+1, name: w.t }','w.v.name = w.t','w.t = w.v.name','w.t = w.b[i%20]',
'w.b[i%20] = w.t','w.ms[i%20] = w.t','var s = ""\nfor k in 0..3 { s += str(k) }\nw.t = s','w.m = {}\nfor k in 0..20 { w.m[$"k{k}"] = 1 }','w.mm[$"k{i%20}"] = {"a": i}','let d: {int: int} = {}\nd[i] = 1\nw.n = len(d)','w.t = trim($" {i} ")','w.t = replace(w.b[0], "b", "c")','w.t = chr(65+i%20)','w.n = int(str(i%100))','w.b[i%20] = slice($"abc{i}", 1, 3)','let x = mv(i)\nw.v = x\nw.vs[3] = x','let x = mv(i)\nw.o = x']
def one(b):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg','w').write(HEAD+'fn main() {\n\tlet n = int(args()[0])\n\tlet w = world()\n\tfor i in 0..n {\n'+b+'\n\t}\n\tprint(w.n >= 0)\n}\n')
        r=subprocess.run([C,'build','--release',d+'/x.fdg','-o',d+'/x'],capture_output=True,text=True)
        if r.returncode: return b,'refused '+r.stdout[:200]
        o=[]
        for c in ([d+'/x'],[C,'run',d+'/x.fdg'],[C,"run","--interpret",d+"/x.fdg"])[:2 if len(sys.argv)>3 else 3]:
            p=[]
            for n in (40000,240000):
                q=subprocess.run([H+'/peak',*c,str(n)],capture_output=True,text=True); 
                try: p.append(int((q.stdout+q.stderr).split()[-2]))
                except Exception: return b,'error '+q.stdout[-200:]
            o.append(round((p[1]-p[0])*1024/200000,1))
        return b,o
if len(sys.argv)>3:
    r=random.Random(int(sys.argv[4])); L=['\n'.join('if true {\n'+x+'\n}' for x in r.sample(S,2)) for _ in range(int(sys.argv[3]))]
else: L=[x for x in S if len(sys.argv)<3 or sys.argv[2] in x]
with cf.ThreadPoolExecutor(4) as x:
    n=0
    for b,o in x.map(one,L):
        if isinstance(o,str) or max(o[0],o[1])>4 or (len(sys.argv)<=3 and o[2]>4): print(o,'  ',b.replace('\n',' ; '))
        else: n+=1
print(n,'flat')
