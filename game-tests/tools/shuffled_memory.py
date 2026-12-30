"""shuffled_memory.py COMPILER PEAK FILE..: peak memory and output of release programs with their functions in other orders."""
import sys,os,subprocess,tempfile,concurrent.futures as cf
C,P,F=sys.argv[1],sys.argv[2],sys.argv[3:]; sys.argv=[sys.argv[0],C]
import shuffled as h
def one(f):
    s=open(f).read(); r=[]
    with tempfile.TemporaryDirectory() as d:
        for k in ('0','1','2','3'):
            os.environ['SEED']=k; t=h.mix(s) if k!='0' else s
            g=f'{d}/p{k}'; open(g+'.fdg','w').write(t)
            b=subprocess.run([C,'build','--release',g+'.fdg','-o',g],capture_output=True,text=True,env=h.w.E)
            if b.returncode: return f,'refused '+(b.stdout+b.stderr)[:200] if k=='0' else 'order '+b.stdout[60:200]
            try: q=subprocess.run([P,g],capture_output=True,text=True,env=h.w.E,timeout=90,cwd=d,stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired: return f,'slow'
            l=(q.stdout.strip().split('\n') or [''])[-1].split(); r.append((int(l[0]) if l and l[0].isdigit() else -1,' '.join(l[1:])))
    m=[x[0] for x in r]
    return f,('DIFFERENT ' if len({x[1] for x in r})>1 else 'MEMORY ' if max(m)>min(m)*1.3+2000 else 'same ')+str(r)
n={}
for f in F:   # one after the other: SEED is of the process
    f,r=one(f); k=r.split()[0]; n[k]=n.get(k,0)+1
    if k!='same': print(f,r[:400],flush=True)
print(n)
