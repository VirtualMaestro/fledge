"""shuffled.py COMPILER FILE..: the top-level things of a program in another order. Nothing may change but line numbers.
MODE=test|run|release, SEED."""
import sys,os,re,random,concurrent.futures as cf
sys.argv,av=[sys.argv[0],sys.argv[1]],sys.argv[2:]
import with_vector as w
def parts(s):
    o=[];cur=[]
    for l in s.split('\n'):
        top=l and not l[0] in ' \t})]/'
        if top and not (cur and all(x.startswith('//') or x.startswith('@') or not x for x in cur)): o.append(cur); cur=[]
        elif l.startswith('//') and cur and not any(x.startswith('//') and i==len(cur)-1 for i,x in enumerate(cur)): o.append(cur); cur=[]
        cur.append(l)
    return [p for p in o+[cur] if any(p)]
def mix(s):
    p=parts(s); head=[x for x in p if not re.search(r'^(fn|struct|enum|test|interface|impl|const|@)',''.join(l+'\n' for l in x if not l.startswith('//')))]
    rest=[x for x in p if x not in head]; tests=[x for x in rest if any(l.startswith('test') for l in x)]; rest=[x for x in rest if x not in tests]
    random.Random(int(os.environ.get('SEED','1'))).shuffle(rest)
    return '\n\n'.join('\n'.join(x).strip('\n') for x in head+rest+tests)+'\n'
import subprocess
def go(f,m):
    g=os.path.join(os.path.dirname(os.path.abspath(f)),f'zzs{os.getpid()}_{os.path.basename(f)}'); s=open(f).read()
    open(g,'w').write(mix(s) if m else s)
    try:
        a=[w.C,w.M,g]
        if w.M=='release':
            r=subprocess.run([w.C,'build','--release',g,'-o',g[:-4]],capture_output=True,text=True,errors='replace',env=w.E)
            a=[g[:-4]]
            if r.returncode: return r.returncode,re.sub(r'\d+','N',r.stdout+r.stderr)
        r=subprocess.run(a+w.ARGS,capture_output=True,text=True,errors='replace',env=w.E,timeout=120,stdin=subprocess.DEVNULL)
        return r.returncode,re.sub(r'"at":"[^"]*"|"line":\d+|:\d+:\d+|"source":"(\\.|[^"])*"|"more_lines":\[[^\]]*\]','',r.stdout+r.stderr)
    except subprocess.TimeoutExpired: return 'slow',''
    finally:
        for x in (g,g[:-4]):
            if os.path.exists(x): os.remove(x)
def one(f):
    a,b=go(f,0),go(f,1)
    if a==b: return f,'same' if not a[0] or '"tests"' in a[1] or 'runtime_error' in a[1] else 'refused'
    if a!=go(f,0): return f,'changes by itself'
    return f,'DIFFERENT\n   '+str(a)[-300:]+'\n   '+str(b)[-300:]
n={}
with cf.ThreadPoolExecutor(int(os.environ.get('J','3'))) as px:
    for f,r in px.map(one,av):
        n[r[:9]]=n.get(r[:9],0)+1
        if r[:4]=='DIFF': print(f,r)
print(n)
