"""odd_limits.py COMPILER [NAME..]: programs at odd limits (types without end, hundreds of parameters, very long names and numbers).
Prints what check, run, --interpret, fmt and build --release say; CRASH and SLOW are finds."""
import subprocess,sys,time
G=sys.argv[1]; j=lambda f,n,s=', ':s.join(f(i) for i in range(n))
P={
'value struct in itself':'value struct V { a: int, b: V }\n\nfn main() { print(1) }',
'value struct loop':'value struct V { a: int, b: W }\n\nvalue struct W { v: V }\n\nfn main() { print(1) }',
'type alias loop':'type A = [B]\ntype B = [A]\n\nfn main() { print(1) }',
'const loop':'const A = B+1\nconst B = A+1\n\nfn main() { print(A) }',
'params 300':f'fn f({j(lambda i:f"a{i}: int",300)}) -> int = a0+a299\n\nfn main() {{ print(f({j(str,300)})) }}',
'params f64 text':f'fn f({j(lambda i:f"a{i}: f64, t{i}: str",150)}) -> int = int(a0+a149)+len(t149)\n\nfn main() {{ print(f({j(lambda i:f"{i}.5, str({i})",150)})) }}',
'value struct 1000':'value struct V { '+j(lambda i:f'a{i}: int',1000)+' }\n\nfn g(v: V) -> V {\n\tvar w = v\n\tw.a999 += 1\n\treturn w\n}\n\nfn main() {\n\tvar v = V { '+j(lambda i:f'a{i}: {i}',1000)+' }\n\tfor _i in 0..5 { v = g(v) }\n\tlet l = [v, g(v)]\n\tprint(l[1].a999, v.a0)\n}',
'value nested 2^16':'value struct V0 { a: int, b: int }\n\n'+j(lambda i:f'value struct V{i+1} {{ a: V{i}, b: V{i} }}',14,'\n\n')+'\n\nfn main() {\n\tlet l: [V14] = []\n\tprint(len(l))\n}',
'value nested 2^40':'value struct V0 { a: int, b: int }\n\n'+j(lambda i:f'value struct V{i+1} {{ a: V{i}, b: V{i} }}',40,'\n\n')+'\n\nfn main() {\n\tlet l: [V40] = []\n\tprint(len(l))\n}',
'value nested 2^30 used':'value struct V0 { a: int, b: int }\n\n'+j(lambda i:f'value struct V{i+1} {{ a: V{i}, b: V{i} }}',20,'\n\n')+'\n\nfn g(l: [V20]) -> int = l[0].a.a.a.a.a.a.a.a.a.a.a.a.a.a.a.a.a.a.a.a.a\n\nfn main() {\n\tlet l: [V20] = []\n\tprint(len(l) == 0 ? 5 : g(l))\n}',
'types deep':'fn main() {\n\tlet a: '+'['*500+'int'+']'*500+' = []\n\tprint(len(a))\n}',
'types deep opt':'fn main() {\n\tlet a: {int: '*1+'{int: '*150+'int'+'}'*151+' = {}\n\tprint(len(a))\n}',
'fn type deep':'fn main() {\n\tlet a: ['+'fn('*150+'int'+') -> int'*150+'] = []\n\tprint(len(a))\n}',
'name long':'fn main() {\n\tlet '+'a'*100000+' = 3\n\tprint('+'a'*100000+')\n}',
'fn name long':'fn '+'f'*70000+'() -> int = 3\n\nfn main() { print('+'f'*70000+'()) }',
'int literal long':'fn main() { print('+'9'*5000+') }',
'float literal long':'fn main() { print(0.'+'3'*5000+') }',
'float exp':'fn main() { print(1.0e'+'9'*50+') }',
'array fill':'fn main() { let a = array(2000000000, 0)\n\tprint(len(a)) }',
'range neg':'fn main() { let a = array(0-5, 0)\n\tprint(len(a)) }',
'comment nest':'/*'*50000+'*/'*50000+'\nfn main() { print(1) }',
'only braces':'{'*100000,
'only parens':'fn main() { print('+'('*100000,
'only strings':'fn main() { print($"{$"{$"'*3000,
'nested templates':'fn main() { print('+'$"{'*100+'1'+'}"'*100+') }',
'unary':'fn main() { print('+'-'*5000+'1) }',
'not':'fn main() { print('+'!'*5000+'true) }',
'poly one':'fn f[T](x: T, n: int) -> int {\n\tif n == 0 { return 0 }\n\treturn f([x], n-1)+1\n}\n\nfn main() { print(f(1, 3)) }',
'poly struct':'struct P[T] { a: T, b: T }\n\nfn f[T](x: T, n: int) -> int {\n\tif n == 0 { return 0 }\n\treturn f(P { a: x, b: x }, n-1)+1\n}\n\nfn main() { print(f(1, 3)) }',
'poly two':'fn f[T](x: T, n: int) -> int = n == 0 ? 0 : g([x], n-1)\n\nfn g[T](x: T, n: int) -> int = n == 0 ? 1 : f({1: x}, n-1)+f([x], n-1)\n\nfn main() { print(f(1, 3)) }',
'poly self two':'fn f[T](x: T, n: int) -> int {\n\tif n == 0 { return 0 }\n\treturn f([x], n-1)+f({1: x}, n-1)\n}\n\nfn main() { print(f(1, 3)) }',
'poly pair':'struct P[A, B] { a: A, b: B }\n\nfn f[A, B](x: A, y: B, n: int) -> int {\n\tif n == 0 { return 0 }\n\treturn f(P { a: x, b: y }, P { a: y, b: x }, n-1)+1\n}\n\nfn main() { print(f(1, "a", 3)) }',
'generic type grows':'struct N[T] { v: T, next: N[[T]]? }\n\nfn main() {\n\tlet a = N { v: 1, next: none }\n\tprint(a.v)\n}',
'generic type grows two':'struct N[T] { v: T, l: N[[T]]?, r: N[{int: T}]? }\n\nfn main() {\n\tlet a = N { v: 1, l: none, r: none }\n\tprint(a.v)\n}',
'generic type grows pair':'struct N[A, B] { a: A, b: B, next: N[[A], N[B, A]]? }\n\nfn main() {\n\tlet a = N { a: 1, b: "", next: none }\n\tprint(a.a)\n}',
'vself used':'value struct V { a: int, b: V }\n\nfn f(v: V) -> int = v.a\n\nfn main() {\n\tlet l: [V] = []\n\tif len(l) > 0 { print(f(l[0])) }\n\tprint(len(l))\n}',
'vself opt':'value struct V { a: int, b: V? }\n\nfn f(v: V) -> int = v.a\n\nfn main() {\n\tvar l: [V] = []\n\tvar x = V { a: 1, b: none }\n\tfor i in 0..3 { x = V { a: i, b: x } }\n\tpush(l, x)\n\tprint(f(l[0]))\n\tlet y = l[0].b\n\tprint(y?.a ?? 9)\n}',
'vself opt mut':'value struct V { a: int, b: V? }\n\nfn main() {\n\tvar x = V { a: 1, b: none }\n\tx = V { a: 2, b: x }\n\tvar y = x\n\tif var z = y.b { z.a = 7 }\n\ty.a = 5\n\tprint(x.a, y.a, x.b?.a ?? 9, y.b?.a ?? 9)\n}',
'vself enum':'enum E { A, B(V) }\n\nvalue struct V { a: int, e: E }\n\nfn main() {\n\tvar x = V { a: 1, e: A }\n\tx = V { a: 2, e: B(x) }\n\tvar y = x\n\ty.a = 9\n\tprint(x.a, y.a)\n\tmatch y.e { B(v) => print(v.a)\n\tA => print("a") }\n}',
'vself array':'value struct V { a: int, l: [V] }\n\nfn main() {\n\tvar x = V { a: 1, l: [] }\n\tx = V { a: 2, l: [x, x] }\n\tvar y = x\n\ty.l[0].a = 7\n\tprint(x.a, len(y.l), x.l[0].a, x.l[1].a)\n}',
'enum match nest':'enum E { A, B(E) }\n\nfn main() {\n\tlet e = '+'B('*150+'A'+')'*150+'\n\tlet k = match e { A => 1, B(_) => 2 }\n\tprint(k)\n}',
'pattern nest':'enum E { A, B(E) }\n\nfn main() {\n\tlet e = B(B(A))\n\tlet k = match e { '+'B('*150+'A'+')'*150+' => 1, _ => 2 }\n\tprint(k)\n}',
'captures 300':'fn main() {\n\t'+j(lambda i:f'let a{i} = len(args())+{i}',300,'\n\t')+'\n\tlet f = (x: int) => x+'+j(lambda i:f'a{i}',300,'+')+'\n\tprint(f(1))\n}',
'lambda nest':'fn main() {\n\tlet f = map([1], x => '+'len(map([1], x => '*90+'x'+'))'*90+')\n\tprint(len(f))\n}',
'vself mutual':'value struct V { a: int, b: W }\n\nvalue struct W { c: U, d: int }\n\nvalue struct U { v: V }\n\nfn main() { print(1) }',
'vself generic':'value struct V[T] { a: T, b: V[T] }\n\nfn main() {\n\tlet l: [V[int]] = []\n\tprint(len(l))\n}',
'vself generic loop':'value struct A { b: G[int] }\n\nvalue struct G[T] { a: A, t: T }\n\nfn main() {\n\tprint(1)\n}',
'vself fine':'value struct A { x: int }\n\nvalue struct B { a: A, b: A }\n\nvalue struct C { a: B, b: B, c: A }\n\nfn main() {\n\tlet a = A { x: 1 }\n\tlet b = B { a: a, b: a }\n\tprint(C { a: b, b: b, c: a }.b.b.x)\n}',
'poly ten':'fn f[T](x: T, n: int) -> int {\n\tif n == 0 { return 0 }\n\treturn '+j(lambda i:f'f({"["*(i+1)}x{"]"*(i+1)}, n-1)',10,'+')+'\n}\n\nfn main() { print(f(1, 3)) }',
'poly also bad':'fn f[T](x: T, n: int) -> int {\n\tif n == 0 { return zz }\n\treturn f([x], n-1)+f({1: x}, n-1)\n}\n\nfn main() { print(f(1, 3)) }',
'poly and good':'fn f[T](x: T, n: int) -> int {\n\tif n == 0 { return 0 }\n\treturn f([x], n-1)+f({1: x}, n-1)\n}\n\n'+j(lambda i:f'fn g{i}[T](x: T) -> T = g{i+1}(x)',20,'\n\n')+'\n\nfn g20[T](x: T) -> T = x\n\nfn main() {\n\tprint(f(1, 3))\n\tprint(g0("a"))\n}',
'chain 30':j(lambda i:f'fn g{i}[T](x: T) -> T = g{i+1}(x)',30,'\n\n')+'\n\nfn g30[T](x: T) -> T = x\n\nfn main() {\n\tprint(g0("a"), g3(1), g0(2.5))\n}',
'const loop fn':'const A = f(1)\n\nfn f(x: int) -> int = x+A\n\nfn main() { print(A) }',
}
for k,s in P.items():
    if len(sys.argv)>2 and k not in sys.argv[2:]: continue
    open('q.fdg','w').write(s+'\n'); r=[]
    for m,c in (('check',[G,'check','q.fdg']),('run',[G,'run','q.fdg']),('int',[G,'run','--interpret','q.fdg']),('fmt',[G,'fmt','--check','q.fdg']),('rel',[G,'build','--release','q.fdg','-o','q.o'])):
        t=time.time()
        try: p=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=40); o=p.stdout+p.stderr; x=('CRASH ' if p.returncode<0 or 'overflow' in o or 'panicked' in o else '')+o.strip()[:230].replace('\n',' ')
        except subprocess.TimeoutExpired: x='SLOW'
        if m=='rel' and '"ok":true' in x:
            p=subprocess.run(['./q.o'],capture_output=True,text=True,errors='replace',timeout=40); x=(p.stdout+p.stderr).strip()[:150]+(f' rc{p.returncode}' if p.returncode else '')
        t=time.time()-t; r.append(f'{m}: {x[:230]}'+(f' [{t:.1f}s]' if t>3 else ''))
        if m=='check' and '"ok":true' not in x: break
    print(f'## {k}\n   '+'\n   '.join(r),flush=True)
