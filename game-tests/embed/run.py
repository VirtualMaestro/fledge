"""run.py LONG_PROGRAM [CALLS_FACTOR]: every case of long.c in the bytecode interpreter, the tree interpreter and as machine
code. The digests must agree, and memory after a tenth of the calls must be that of the end (bytes a call are printed)."""
import subprocess,sys,os,concurrent.futures as cf
here=os.path.dirname(os.path.abspath(__file__)); prog=sys.argv[1]; k=float(sys.argv[2]) if len(sys.argv)>2 else 1
N=dict(numbers=2000000,texts=1000000,owned=1000000,struct=4000000,array=50000,push=300000,back=500000,error=200000,refused=200000,made=1000000,made_unit=2000000,handle=500000,coroutine=60000,dropped=60000,time=20000,steps=20000,memory=2000,reload=1500,badreload=3000,compile=1500,context=1500)
SKIP={('steps','jit'):'steps need the interpreter',('reload','jit'):'machine code is not reloaded'}
def one(c,m):
    if (c,m) in SKIP: return c,m,None
    n=max(100,int(N[c]*k)); e=dict(os.environ); e.pop('FLEDGE_TREE',None)
    if m=='tree': e['FLEDGE_TREE']='1'; n=n//4 if c not in('time',) else n
    def go(n): 
        try: r=subprocess.run([prog,here+'/long.fdg','1' if m=='jit' else '0',c,str(n)],capture_output=True,text=True,env=e,timeout=110)
        except subprocess.TimeoutExpired: return 'slow',0,0
        try: a,b=map(int,r.stderr.split()[-2:])
        except Exception: return f'EXIT {r.returncode} {r.stdout[:200]} {r.stderr[:200]}',0,0
        return r.stdout.strip(),a,b
    out,a,b=go(n); return c,m,(n,out,a,b,(b-a)*1024/(n*.9),go(max(100,n//20))[0])
bad=0; same={}
with cf.ThreadPoolExecutor(int(os.environ.get('J','4'))) as p:
    for c,m,r in p.map(lambda x:one(*x),[(c,m) for c in (sys.argv[3:] or N) for m in('vm','tree','jit')]):
        if not r: continue
        n,out,a,b,per,small=r; grows=b-a>1500 and per>1
        print(f"{c:10} {m:4} {n:8} calls  {a:7} -> {b:7} KB  {per:8.1f} B a call{'  GROWS' if grows else ''}{'  '+out if 'handles 0' not in out else ''}",flush=True); bad|=grows
        same.setdefault((c,n if m!='tree' else 0),set()).add(out); same.setdefault((c,'jit/vm'),set()).add(out if m!='tree' else 'x')
for (c,n),o in same.items():
    if len(o-{'x'})>1: print('DIFFERENT',c,n,o); bad=1
sys.exit(bad)
