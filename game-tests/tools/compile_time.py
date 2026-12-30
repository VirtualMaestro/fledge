"""compile_time.py COMPILER [PART]: how the time of check, run and build --release grows with the size of a program. MODES=check,run,release"""
import sys,os,subprocess,tempfile,time,concurrent.futures as cf
C=sys.argv[1]; PART=sys.argv[2] if len(sys.argv)>2 else ''; N0=int(os.environ.get('N0','500')); LIM=float(os.environ.get('LIM','60'))
j=lambda f,n,s='\n': s.join(f(i) for i in range(n)); M=lambda b,top='': top+'\nfn main() {\n'+b+'\n}\n'
P={
'functions':lambda n:M('print(f0(1))',j(lambda i:f'fn f{i}(x: int) -> int {{\n\tif x > {i} {{ return x+{i} }}\n\treturn x\n}}',n)),
'call chain':lambda n:M('print(f0(1))',j(lambda i:f'fn f{i}(x: int) -> int = f{i+1}(x)+1',n)+f'\nfn f{n}(x: int) -> int = x'),
'call chain data':lambda n:M('print(len(f0([1])))',j(lambda i:f'fn f{i}(x: [int]) -> [int] {{\n\tpush(x, {i})\n\treturn f{i+1}(x)\n}}',n)+f'\nfn f{n}(x: [int]) -> [int] = x'),
'mutual ring':lambda n:M('print(len(f0([1], 5)))',j(lambda i:f'fn f{i}(x: [int], d: int) -> [int] {{\n\tif d == 0 {{ return x }}\n\tpush(x, {i})\n\treturn f{(i+1)%n}(x, d-1)\n}}',n)),
'one calls all':lambda n:M(j(lambda i:f'k += f{i}(k)',n).replace('k +=','k = k%1000+',1) and 'var k = 1\n'+j(lambda i:f'k = f{i}(k)%1000',n)+'\nprint(k)',j(lambda i:f'fn f{i}(x: int) -> int = x+{i}',n)),
'statements':lambda n:M('var k = 1\n'+j(lambda i:f'k = (k*3+{i})%1000',n)+'\nprint(k)'),
'locals':lambda n:M('let a0 = 1\n'+j(lambda i:f'let a{i+1} = (a{i}+{i})%1000',n)+f'\nprint(a{n})'),
'local arrays':lambda n:M('let a0 = [1]\n'+j(lambda i:f'let a{i+1} = [len(a{i}), {i}]',n)+f'\nprint(a{n}[0])'),
'ifs':lambda n:M('var k = len(args())\n'+j(lambda i:f'if k == {i} {{ k += 2 }}',n)+'\nprint(k)'),
'else ifs':lambda n:M('var k = len(args())\n'+j(lambda i:f'if k == {i+5} {{ k += 2 }}',min(n,900),' else ')+'\nprint(k)'),
'loops':lambda n:M('var k = 0\n'+j(lambda i:f'for i in 0..3 {{ k = (k+i*{i})%1000 }}',n)+'\nprint(k)'),
'loops data':lambda n:M('let d: [str] = [""]\n'+j(lambda i:f'for i in 0..3 {{ d[0] = str(i+{i}) }}',n)+'\nprint(d[0])'),
'structs':lambda n:M('print(S0 { a: 1, b: "" }.a)',j(lambda i:f'struct S{i} {{ a: int, b: str }}',n)),
'nested structs':lambda n:M('print(1)',j(lambda i:f'struct S{i} {{ a: int, b: [S{i+1}] }}',n)+f'\nstruct S{n} {{ a: int }}'),
'struct fields':lambda n:M('let s = S { '+j(lambda i:f'a{i}: {i}',n,', ')+' }\nprint('+j(lambda i:f's.a{i}',min(n,900),'+').replace('s.a','s.a')+')','struct S { '+j(lambda i:f'a{i}: int',n,', ')+' }'),
'field access':lambda n:M('let s = S { '+j(lambda i:f'a{i}: {i}',n,', ')+' }\nvar k = 0\n'+j(lambda i:f'k = (k+s.a{i})%1000',n)+'\nprint(k)','struct S { '+j(lambda i:f'a{i}: int',n,', ')+' }'),
'enum variants':lambda n:M('var k = 0\nfor e in [V0, '+f'V{n-1}'+'] { k += match e { '+j(lambda i:f'V{i} => {i}',n,', ')+' } }\nprint(k)','enum E { '+j(lambda i:f'V{i}',n,', ')+' }'),
'enum data':lambda n:M('var k = 0\nfor e in [V0(1), '+f'V{n-1}(2)'+'] { k += match e { '+j(lambda i:f'V{i}(x) => x+{i}',n,', ')+' } }\nprint(k)','enum E { '+j(lambda i:f'V{i}(int)',n,', ')+' }'),
'match ints':lambda n:M('print(match len(args()) { '+j(lambda i:f'{i} => {i+1}',n,', ')+', _ => 0 })'),
'match texts':lambda n:M('print(match "k"+str(len(args())) { '+j(lambda i:f'"k{i}" => {i+1}',n,', ')+', _ => 0 })'),
'array ints':lambda n:M('let a = ['+j(lambda i:str(i),n*8,', ')+']\nprint(len(a))'),
'array texts':lambda n:M('let a = ['+j(lambda i:f'"t{i}"',n*4,', ')+']\nprint(len(a))'),
'array rows':lambda n:M('let a = ['+j(lambda i:f'R {{ a: {i}, b: "x{i}", c: [{i}] }}',n,',\n')+']\nprint(len(a))','struct R { a: int, b: str, c: [int] }'),
'map literal':lambda n:M('let a = {'+j(lambda i:f'"t{i}": {i}',n*4,', ')+'}\nprint(len(a))'),
'long text':lambda n:M('print(len("'+'abcdefgh'*n*20+'"))'),
'long sum':lambda n:M('let x = len(args())\nprint('+j(lambda i:f'x',min(n,2000),'+')+')'),
'text sum':lambda n:M('let x = "a"\nprint(len('+j(lambda i:f'x',min(n,2000),'+')+'))'),
'template':lambda n:M('let x = "a"\nprint(len($"'+'{x}b'*n+'"))'),
'globals':lambda n:M('print(g0+g1)',j(lambda i:f'var g{i} = {i}',n)),
'consts':lambda n:M(f'print(C{n-1})','const C0 = 0\n'+j(lambda i:f'const C{i+1} = C{i}+1',n-1)),
'generic uses':lambda n:M('var k = 0\n'+j(lambda i:f'k += len(two(S{i} {{ a: {i} }}))',n)+'\nprint(k)','fn two[T](x: T) -> [T] = [x, x]\n'+j(lambda i:f'struct S{i} {{ a: int }}',n)),
'interfaces':lambda n:M('var k = 0\nlet a: [Shown] = []\n'+j(lambda i:f'push(a, S{i} {{ a: {i} }})',n)+'\nfor x in a { k = (k+shown(x))%1000 }\nprint(k)','interface Shown {\n\tfn shown(x: Self) -> int\n}\n'+j(lambda i:f'struct S{i} {{ a: int }}\nimpl Shown for S{i} {{\n\tfn shown(x: Self) -> int = x.a+{i}\n}}',n)),
'lambdas':lambda n:M('var k = 0\nlet a = [1, 2]\n'+j(lambda i:f'k = (k+sum(map(a, x => x+{i})))%1000',n)+'\nprint(k)'),
'closures':lambda n:M('let f: [fn(int) -> int] = []\n'+j(lambda i:f'push(f, x => x+{i})',n)+'\nprint(f[1](2))'),
'comments':lambda n:'// a line of text\n'*n*20+M('print(1)'),
'errors':lambda n:M(j(lambda i:f'print(nothing{i})',n)),
'type errors':lambda n:M(j(lambda i:f'let a{i}: int = "x"',n)),
'near names':lambda n:M(j(lambda i:f'print(value_{i}x)',n),j(lambda i:f'fn value_{i}(x: int) -> int = x',n)),
'imports':lambda n:'use json\nuse regex\nuse url\n'+M('print(1)',j(lambda i:f'fn f{i}(x: str) -> str = url.encode(x)+"{i}"',n)),
'json types':lambda n:'use json\n'+M('print(json.write(S0 { a: 1, b: [] }))',j(lambda i:f'struct S{i} {{ a: int, b: [S{i+1}] }}',n)+f'\nstruct S{n} {{ a: int }}'),
'optionals':lambda n:M('let m = {1: 2}\nvar k = 0\n'+j(lambda i:f'if let v = get(m, {i}) {{ k += v }}',n)+'\nprint(k)'),
'tests':lambda n:j(lambda i:f'test "t{i}" {{\n\tassert {i}+1=={i+1}\n}}',n),
}
def one(a):
    m,k=a; t=[]; o=[]
    with tempfile.TemporaryDirectory() as d:
        f=d+'/p.fdg'
        for n in (N0,N0*4,N0*16):
            open(f,'w').write(P[k](n)); c=[C,'test',f] if k=='tests' else [C,'check',f] if m=='check' else [C,'run',f] if m=='run' else [C,'build','--release',f,'-o',d+'/p']
            b=time.time()
            try: r=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=LIM)
            except subprocess.TimeoutExpired: t.append(LIM); o.append('slow'); break
            t.append(round(time.time()-b,2)); o.append((r.stdout+r.stderr).strip()[:100 if r.returncode else 12].replace('\n',' '))
            if r.returncode<0: return m,k,'CRASH',n,r.returncode,r.stderr[-200:]
    bad=o[-1]=='slow' or len(t)==3 and t[2]>1 and t[2]>6.5*max(t[1],.03)
    return m,k,'SQUARE' if bad else 'ok',t,o if bad or os.environ.get('SHOW') else [o[0][:70] if 'ok":false' in o[0] else '']
n={}
with cf.ThreadPoolExecutor(int(os.environ.get('J','3'))) as px:
    for r in px.map(one,[(m,k) for m in os.environ.get('MODES','check,run').split(',') for k in P if PART in k]):
        n[r[2]]=n.get(r[2],0)+1
        if r[2]!='ok' or os.environ.get('SHOW') or r[4][0]: print(*r,flush=True)
print(n)
