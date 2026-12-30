"""with_vector.py COMPILER FILE..: adds a function with a vector to each program. The rest of the program must give the same
result with it, also its errors. MODE=run|test|release. WITH=NAME: another thing instead, see A."""
import sys,os,subprocess,tempfile,re,concurrent.futures as cf
C=os.path.abspath(sys.argv[1]); M=os.environ.get('MODE','run'); E={k:v for k,v in os.environ.items() if not k.endswith('_BASE_URL')}
V='\nfn zz_vector(x: f64) -> f64 {\n\tlet v = vec3(1.0, 2.0, 3.0)\n\treturn x+f64(v.x+v.y)\n}\n'
A={'operator':"struct ZzP { x: int }\n\nfn +(a, b: ZzP) -> ZzP = ZzP { x: a.x+b.x }\n",
'interface':"struct ZzP { x: int }\n\ninterface ZzShown {\n\tfn shown(x: Self) -> int\n}\n\nimpl ZzShown for ZzP {\n\tfn shown(x: Self) -> int = x.x\n}\n\nfn zz_sum(a: [ZzShown]) -> int {\n\tvar n = 0\n\tfor x in a { n += shown(x) }\n\treturn n\n}\n",
'global':"var zz_count = 0\n\nfn zz_more() { zz_count += 1 }\n",
'parallel':"fn zz_par(n: int) -> [int] {\n\tlet a = array(n, 0)\n\tparallel for i in 0..n { a[i] = i*2 }\n\treturn a\n}\n",
'delete':"struct ZzD { x: int, a: [int] }\n\nfn zz_del(n: int) {\n\tlet d = ZzD { x: n, a: [n] }\n\tdelete d\n}\n",
'delete_data':"fn zz_del(n: int) {\n\tlet d = [n]\n\tdelete d\n\tlet m = {n: n}\n\tdelete m\n}\n",
'contract':"fn zz_root(n: int) -> int requires n >= 0 ensures result >= 0 {\n\treturn n/2\n}\n\nstruct ZzC { lo: int, hi: int, invariant lo <= hi }\n",
'generic':"fn zz_first[T](a: [T]) -> T = a[0]\n\nfn zz_two() -> int = zz_first([1, 2])+len(zz_first([\"a\"]))\n",
'spawn':"fn zz_task(n: int) -> int {\n\tlet t = spawn zz_sq(n)\n\treturn wait(t)\n}\n\nfn zz_sq(n: int) -> int = n*n\n",
'stream':"use fs\n\nfn zz_all(p: str) -> int {\n\tvar s = 0\n\tfor x in fs.lines(p) { s += len(x) }\n\treturn s\n}\n",
'callback':"fn zz_each(a: [int], f: fn(int)) { for x in a { f(x) } }\n\nfn zz_c(a: [int]) -> int {\n\tlet b: [int] = []\n\tzz_each(a, x => push(b, x))\n\treturn len(b)\n}\n",
'try':"fn zz_may(n: int) -> int! {\n\tif n < 0 { fail(\"no\") }\n\treturn n\n}\n\nfn zz_try(n: int) -> int = zz_may(n) ?? 1\n",
'mutex':"fn zz_lock(n: int) -> int {\n\tlet m = mutex([n])\n\tlock m as x { push(x, 1) }\n\tvar k = 0\n\tlock m as x { k = len(x) }\n\treturn k\n}\n",
'wide':"fn zz_wide(a: i128, b: u64) -> i128 = a*i128(b)\n"}
W=os.environ.get('WITH')
if W: V='\n'+A[W]
def go(f,add,args):
    s=open(f).read(); g=os.path.join(os.path.dirname(os.path.abspath(f)),f'zzv{os.getpid()}_{os.path.basename(f)}')
    open(g,'w').write(s+(V if add else '\nfn zz_vector(x: f64) -> f64 = x\n'))
    try:
        if M=='release':
            r=subprocess.run([C,'build','--release',g,'-o',g[:-4]],capture_output=True,text=True,errors='replace',env=E,timeout=300)
            if not r.returncode: r=subprocess.run([g[:-4]]+args,capture_output=True,text=True,errors='replace',env=E,timeout=60,stdin=subprocess.DEVNULL)
        else: r=subprocess.run([C,M]+[g]+args,capture_output=True,text=True,errors='replace',env=E,timeout=120,stdin=subprocess.DEVNULL)
        return r.returncode,re.sub(r'"(ms|ns|seconds|us)":[\d.]+|\d+(\.\d+)? ?ms','',r.stdout+r.stderr)
    except subprocess.TimeoutExpired: return 'slow',''
    finally:
        for x in (g,g[:-4]):
            if os.path.exists(x): os.remove(x)
def one(f):
    a,b=go(f,0,ARGS),go(f,1,ARGS)
    if a==b: return f,'same' if '"tests"' in a[1] or M!='test' or '"passed"' in a[1] else 'refused '
    if a!=go(f,0,ARGS): return f,'changes by itself'
    return f,'DIFFERENT\n   '+str(a)[-300:]+'\n   '+str(b)[-300:]
ARGS=os.environ.get('ARGS','').split()
if __name__=='__main__':
    n={}
    with cf.ThreadPoolExecutor(int(os.environ.get('J','3'))) as px:
        for f,r in px.map(one,sys.argv[2:]):
            n[r[:9]]=n.get(r[:9],0)+1
            if r[:4]=='DIFF': print(f,r)
    print(n)
