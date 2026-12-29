#!/usr/bin/env python3
"""quiet_fuzz.py FLEDGE SEED COUNT: `place = f(w)` and `place op= f(w)` on fields of values in arrays, maps and objects, where the f call each
other and some change the place (by a parameter, another name, a module variable, a function value, a loop, a match, a method of a map ..)
and most only compute. The same program with `let t = f(w)` written before the store says what is right (no f puts another object, array or map in a field: the store goes to the one read first); run, --interpret, --release."""
import os,random,re,subprocess,sys,tempfile,collections,concurrent.futures as cf
fl,a,n=os.path.abspath(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]); E={k:v for k,v in os.environ.items() if not k.endswith('_BASE_URL')}
HEAD='''use math

value struct V {
	a: int
	p: vec3
}

struct N {
	v: V
	hp: int
}

struct W {
	v: V
	n: N
	vs: [V]
	m: {str: V}
	k: int
}

let G = make()

fn make() -> W = W { v: V { a: 1, p: vec3(1.0) }, n: N { v: V { a: 2, p: vec3(2.0) }, hp: 3 }, vs: [V { a: 4, p: vec3(4.0) }, V { a: 5, p: vec3(5.0) }], m: {"a": V { a: 6, p: vec3(6.0) }, "b": V { a: 7, p: vec3(7.0) }}, k: 0 }

fn bend(x: int) -> int = int(math.sin(f64(x%7))*3.0)
fn wv(x: int) -> V = V { a: x%50, p: vec3(f32(x%9), 1.0, 2.0) }
'''
def program(s):
    r=random.Random(s); c=r.choice; F=[]; k=r.randint(3,9)
    def harm(w): # changes something that others see
        x=r.randint(1,9); return c([f'{w}.v = wv({x})',f'{w}.vs[0] = wv({x})',f'{w}.m["a"] = wv({x})',f'{w}.n.v = wv({x})',f'{w}.m["a"].a = {x}',f'{w}.vs[0].p.y = 9.0',f'push({w}.vs, wv({x}))',f'{w}.m["c{x}"] = wv(1)',f'{w}.v.p.xz = vec2({x}.0)',f'{w}.n.v.a += {x}',f'for q in keys({w}.m) {{ {w}.m[q] = wv({x}) }}',f'reverse({w}.vs)',f'insert({w}.vs, 0, wv({x}))'])
    def pure(i): # changes only its own variables
        x=r.randint(1,9); call=lambda:f'f{r.randrange(i)}(w, {c(["x","x+1","2"])})' if i else 'x'
        return c([f'y += {call()}%20',f'y += bend(x+{x})',f'y += w.v.a+w.vs[0].a',f'var u = w.v\n\tu.p.x = {x}.0\n\tu.p.yz = vec2(1.0)\n\ty += int(u.p.x)',f'let l = [1, 2, x]\n\ty += len(l)+l[2]',f'if x>{x} {{ y -= {call()}%10 }}',f'for q in 0..3 {{ y += {call()}%7+q }}',f'y += len(w.m)+max(x, w.n.hp)',f'match x%3 {{\n\t\t0 => {{ y += 1 }}\n\t\t_ => {{ y += {call()}%5 }}\n\t}}',f'if has(w.m, "a") {{ y += get(w.m, "a", w.v).a }}',f'y += int(sum(map(w.vs, e => e.a))%30)'])
    for i in range(k):
        B=[pure(i) for _ in range(r.randint(0,3))]
        if r.random()<.22: h=c([harm('w'),harm('G'),harm('o') and 'let o = w\n\t'+harm('o'),f'let g: fn(int) -> int = z => hurt(w, z)\n\ty += g(x)','let e = w.n\n\te.hp += 1\n\te.v = wv(3)',f'let e = w.vs\n\te[0] = wv(8)']); B.insert(r.randint(0,len(B)),h if r.random()<.6 else f'if x%2=={r.randint(0,1)} {{\n\t\t'+h.replace('\n\t','\n\t\t')+'\n\t}')
        if i and r.random()<.2: B.append(f'if x>0 {{ y += f{i}(w, x-6)%10 }}')
        # names made in one block are used once each
        t='\n\t'.join(f'if true {{\n\t\t'+z.replace('\n\t','\n\t\t')+'\n\t}' if '\n' in z or z.startswith('let') else z for z in B)
        F.append(f'fn {c(["f","f","f"])}{i}(w: W, x: int) -> int {{\n\tvar y = x\n\t{t}\n\treturn y%40+1\n}}\n')
    F.append('fn hurt(w: W, z: int) -> int {\n\t'+harm('w')+'\n\treturn z\n}\n')
    A=[];B=[]
    for j in range(r.randint(3,8)):
        w=c(['w','w','G']); e=f'f{r.randrange(k)}({c(["w","w","G"])}, {r.randint(0,9)})'; e=c([e,e,f'{e}+1',f'{e}*2+{w}.k',f'max({e}, 3)'])
        i=c(['int','int','f','v2','v3','V']); base=c(['v','n.v','vs[0]','m["a"]','vs[1]','m["b"]'])
        if i=='v2' and (w=='G' or base[0]=='m'): i='v3'
        if i=='int': p,t,op=f'{w}.{c([base]*4+["n"])}',e,c(['=','=','+=','-='])
        else: p,t,op=f'{w}.{base}',{'f':f'f32({e})','v2':f'vec2(f32({e}), 1.0)','v3':f'vec3(f32({e}))','V':f'wv({e})'}[i],c(['=','+=','=']) if i!='V' else '='
        if i=='V' and base!='n.v': i='v3'; t=f'vec3(f32({e}))'
        far=w=='G' or base[0]=='m'
        if far and i=='v3': op='='
        p+={'int':'.hp' if p.endswith('.n') else '.a','f':c(['.p.x','.p.z',*([] if far else ['.p[1]'])]),'v2':c(['.p.xy','.p.zx']),'v3':'.p','V':''}[i]
        A.append(f'\t{p} {op} {t}\n'); o=op[0] if op!='=' else ''
        B.append('\tif true {\n'+(f'\t\tlet old = {p}\n' if o else '')+f'\t\tlet t = {t}\n\t\t{p} = '+(f'old{o}t' if o else 't')+'\n\t}\n'); z=f'\tprint({j}, show(w), show(G))\n'; A.append(z); B.append(z)
    H=HEAD+'\nfn show(w: W) -> str {\n\tlet o: [str] = []\n\tfor v in w.vs { push(o, $"{v.a}/{v.p.x},{v.p.y},{v.p.z}") }\n\tfor q in keys(w.m) { push(o, $"{q}:{w.m[q].a}/{w.m[q].p.x},{w.m[q].p.y},{w.m[q].p.z}") }\n\treturn $"{w.v.a}/{w.v.p.x},{w.v.p.y},{w.v.p.z} {w.n.hp} {w.n.v.a}/{w.n.v.p.x},{w.n.v.p.y},{w.n.v.p.z} "+join(o, " ")\n}\n\n'+'\n'.join(F)
    M='\nfn main() {\n\tlet w = W { v: wv(11), n: N { v: wv(12), hp: 13 }, vs: [wv(14), wv(15)], m: {"a": wv(16), "b": wv(17)}, k: 1 }\n'
    return H+M+''.join(A)+'}\n',H+M+''.join(B)+'}\n'
def run(c,d,**k):
    try: p=subprocess.run(c,cwd=d,capture_output=True,text=True,errors='replace',timeout=60,env={**E,**k})
    except subprocess.TimeoutExpired: return 'slow',None
    m=re.search(r'"code":"(FDG[13]\d+)"',p.stdout+p.stderr); return re.sub(r'\{"ok":false.*','',p.stdout,flags=re.S),m and m[1]
def one(s):
    with tempfile.TemporaryDirectory() as d:
        x,y=program(s); open(d+'/x.fdg','w').write(x); open(d+'/y.fdg','w').write(y)
        for f in 'xy':
            c=subprocess.run([fl,'check',f+'.fdg'],cwd=d,capture_output=True,text=True)
            if '"ok":true' not in c.stdout: return s,'refused',c.stdout[:300]
        w=run([fl,'run','y.fdg'],d); bad=[]; w2=run([fl,'run','--interpret','y.fdg'],d)
        if w!=w2: bad.append('the plain program')
        for m,c in (('run',[fl,'run','x.fdg']),('interpret',[fl,'run','--interpret','x.fdg'])):
            if run(c,d)!=w: bad.append(m)
        if s%3==0:
            subprocess.run([fl,'build','--release','x.fdg','-o','xr'],cwd=d,capture_output=True)
            if run(['./xr'],d)!=w: bad.append('release')
        return s,'bad' if bad else w[1] or 'ok',bad
if __name__=='__main__':
    if os.environ.get('SHOW'): print(program(a)[0]); sys.exit()
    k=collections.Counter()
    with cf.ThreadPoolExecutor(int(os.environ.get('J','4'))) as ex:
        for s,v,b in ex.map(one,range(a,a+n)):
            k[v]+=1
            if v=='bad' and k[v]<12 or v=='refused' and k[v]<4: print(s,v,b,flush=True)
    print(dict(k)); sys.exit(k['bad']>0)
