"""with_vector.py COMPILER FILE..: adds a function with a vector to each program. The rest of the program must give the same
result with it, also its errors. MODE=run|test|release. WITH=operator: a struct with an operator and an interface instead."""
import sys,os,subprocess,tempfile,re,concurrent.futures as cf
C=os.path.abspath(sys.argv[1]); M=os.environ.get('MODE','run'); E={k:v for k,v in os.environ.items() if not k.endswith('_BASE_URL')}
V='\nfn zz_vector(x: f64) -> f64 {\n\tlet v = vec3(1.0, 2.0, 3.0)\n\treturn x+f64(v.x+v.y)\n}\n'
if os.environ.get('WITH')=='operator': V='\nstruct ZzP { x: int }\n\nfn +(a, b: ZzP) -> ZzP = ZzP { x: a.x+b.x }\n\ninterface ZzShown {\n\tfn shown(x: Self) -> int\n}\n\nimpl ZzShown for ZzP {\n\tfn shown(x: Self) -> int = x.x\n}\n\nfn zz_vector(x: f64) -> f64 = x\n'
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
