"""all_fuzz.py COMPILER SECONDS [GENERATOR..]: runs the generators that only print a program, one after the other, and compares
each program: `run --interpret` says what is right; `run`, `run` with FLEDGE_SPLICE=all, `build --release`, and for one in ASAN
(default 12) the C under ASan and UBSan must give the same. J jobs, FROM first seed. Programs that differ stay in OUT."""
import sys,os,subprocess,tempfile,time,re,resource,concurrent.futures as cf
C,SECS=os.path.abspath(sys.argv[1]),float(sys.argv[2]); HERE=os.path.dirname(os.path.abspath(__file__))
ALL={'callee_fuzz':[60],'callee_fuzz_mild':[60],'loop_fuzz':[60],'data_fuzz':[60],'setter_fuzz':[60],'index_fuzz':[],'interp_fuzz':[],'linked_fuzz':[],'mixed_fuzz':[]}
G=sys.argv[3:] or list(ALL); J=int(os.environ.get('J','3')); A=int(os.environ.get('ASAN','12')); OUT=os.environ.get('OUT','/tmp/all_fuzz'); FROM=int(os.environ.get('FROM','1')); os.makedirs(OUT,exist_ok=True)
E={k:v for k,v in os.environ.items() if not k.endswith('_BASE_URL')}
def lim(): resource.setrlimit(resource.RLIMIT_AS,(3<<30,3<<30))
def run(c,d,env={},t=40,l=True):
    try: r=subprocess.run(c,cwd=d,capture_output=True,text=True,errors='replace',timeout=t,env={**E,**env},preexec_fn=lim if l else None); return r.returncode,r.stdout,r.stderr[-1500:]
    except subprocess.TimeoutExpired: return 'slow','',''
def norm(r):  # the same text, and the same error code
    m=re.search(r'"code":"(FDG[013]\d+)"',r[1][-3000:]+r[2]); return re.sub(r'\{"ok":false.*','',r[1],flags=re.S),m and m[1]
def one(x):
    g,s=x
    with tempfile.TemporaryDirectory() as d:
        src=subprocess.run([sys.executable,f'{HERE}/{g}.py',str(s)]+[str(a) for a in ALL[g]],capture_output=True,text=True).stdout; open(d+'/x.fdg','w').write(src)
        w=run([C,'run','--interpret','x.fdg'],d)
        if w[0]=='slow': return x,'slow'
        if '"errors"' in w[1]+w[2]: return x,'refused'
        if 'FDG1021' in w[1]+w[2]: return x,'memory'
        w=norm(w); bad=[]
        for n,env in (('run',{}),('splice',{'FLEDGE_SPLICE':'all'})):
            r=run([C,'run','x.fdg'],d,env)
            if r[0]!='slow' and norm(r)!=w: bad.append((n,norm(r)))
        b=run([C,'build','--release','x.fdg','-o','x','--emit-c','x.c'],d,t=90)
        if b[0]!=0: bad.append(('build',(b[1]+b[2])[:300]))
        else:
            r=run(['./x'],d)
            if r[0]!='slow' and norm(r)!=w: bad.append(('release',norm(r)))
            if s%A==0:
                k=run(['clang','-w','-O0','-fwrapv','-g','-fsanitize=address,undefined','-fno-sanitize-recover=undefined','x.c','-o','y','-lm','-ldl','-lpthread'],d,t=120,l=False)
                if k[0]==0:
                    r=run(['./y'],d,{'ASAN_OPTIONS':'detect_leaks=0:detect_stack_use_after_return=1'},t=90,l=False)
                    if r[0]!='slow' and norm(r)!=w: bad.append(('asan',r[1][-100:]+r[2]))
                elif k[0]!='slow': bad.append(('clang',k[2]))
        if bad: open(f'{OUT}/{g}_{s}.fdg','w').write(src); return x,'WRONG '+' '.join(n for n,_ in bad)+' '+str(bad[0][1])[-300:]
        return x,'ok asan' if s%A==0 else 'ok'
def many(g):
    end=time.time()+SECS; n={}
    def f(s): return one((g,s)) if time.time()<end else None
    with cf.ThreadPoolExecutor(J) as ex:
        for r in ex.map(f,range(FROM,FROM+4000)):
            if r:
                k=r[1].split()[0] if r[1].startswith('WRONG') else r[1]; n[k]=n.get(k,0)+1
                if k=='WRONG': print(*r[0],r[1],flush=True)
    print(g,n,flush=True)
for g in G: many(g)
